import { msToBeat } from './musicClock';
import { planStops, type StopTier } from './stopPlan';

/**
 * This spin's landings on the wall clock (2026-12-26). The reveal arms it; the first reel to ask fixes the whole
 * board at the moment the slides start. Reels from the first teased one on keep their own pace (no appointment).
 */
/** the picture lands this much before its beat, so a frame's rounding stays inaudible */
const AIM_EARLY_MS = 9;
/** a landing this far ahead of its appointment was cut short by the stop button */
const SLAM_MS = 60;
/** free spins start from rest: a short wind-up inside the same slide (the engine skips it when a slide is too short for one) */
const COLD = [{ ms: 150, back: 1.25, stagger: 30 }, { ms: 42, back: 1.25, stagger: 0 }, { ms: 15, back: 1.1, stagger: 0 }] as const;

let count = 0;
let cold = false;
let armed = false;
let slammed = false;
let at: number[] = [];

export const reelBeat = {
	arm(anticipation: number[], reels: number, fromRest: boolean) {
		const first = anticipation.findIndex(Boolean);
		count = first < 0 ? reels : first;
		cold = fromRest;
		armed = true;
		slammed = false;
		at = [];
	},
	/** performance.now() at which this reel must have landed; undefined = the engine's own timing */
	landAt(reel: number, tier: StopTier, feature: boolean): number | undefined {
		if (armed) {
			armed = false;
			const now = performance.now();
			const { beat, left } = msToBeat(feature);
			const events = Array.from({ length: count }, (_, i) => ({ reel: i, size: 1, mergeMs: 0 }));
			at = planStops(events, beat, left, tier, 0).map((stop) => now + stop.hit - AIM_EARLY_MS);
		}
		return at[reel];
	},
	launch(reel: number, tier: StopTier) {
		if (!cold || reel >= count) return undefined;
		const { ms, back, stagger } = COLD[tier];
		return { ms, back, delayMs: stagger * reel };
	},
	/** true when the stop button cut this reel short after another one: one hit, not a train of clicks */
	swallowed(reel: number) {
		if (at[reel] === undefined || at[reel] - performance.now() < SLAM_MS) return false;
		const again = slammed;
		slammed = true;
		return again;
	},
};
