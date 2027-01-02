/**
 * This spin's landings, on the wall clock and on the music's (2026-12-25).
 *
 * stopPlan.ts does the arithmetic; this keeps the answer while the round plays:
 *   - the reel engine asks WHEN each reel must be heard landing (`landingAt`), and times its last slide to it;
 *   - the stop handler (stateGame.onReelStopping) asks how hard this one lands and how long its sound still has
 *     to wait for the exact beat (`hit`): the picture is aimed a frame early, the audio clock closes the gap;
 *   - the wide reels get the beats that pass while a block spins on (`mergeTiming`, WideReels);
 *   - the win asks for the first beat after the last landing (`untilBeatAfterLastHit`), so what follows the reels
 *     carries on in the same time instead of after a fixed pause.
 *
 * Without sampled music (muted browser, no audio context) a silent clock at the same tempo is used, so the reels
 * keep their even run; there is only one code path.
 */
import symbolManifest from './artBriefSymbols.json';
import { BPM, musicClock } from './musicClock';
import { planStops, type PlannedStop, type StopEvent, type StopTier } from './stopPlan';

export type ReelHit = {
	/** seconds the sound waits on the audio clock to be exactly on its beat */
	delay: number;
	accent: PlannedStop['accent'];
	/** 0..1 how far along this board's run it is: the run swells into the last stop */
	climb: number;
	last: boolean;
	/** the player stopped the reels: 'first' of the reels it cut short, 'rest' for the others, null = on plan */
	slam: 'first' | 'rest' | null;
};

/** the picture lands this much before its beat, so a frame's worth of rounding stays inaudible */
export const AIM_EARLY_MS = 9;
/** a landing this far ahead of its plan was cut short by the stop button */
const SLAM_MS = 60;

const THEME = (symbolManifest as { theme?: string }).theme ?? 'gallery';

let stops: PlannedStop[] = [];
/** per reel: its stop's index in `stops` and its landing (performance.now) */
let byReel: { stop: number; at: number }[] = [];
let slammed = false;
let lastHitAt = -Infinity;

const tempo = (feature: boolean) => {
	const beat = musicClock.beat() ?? 60 / (BPM[THEME] ?? BPM.gallery)[feature ? 'feature' : 'base'];
	const phase = musicClock.running() ? musicClock.untilNext(1, 0) : beat - ((performance.now() / 1000) % beat);
	return { beat: beat * 1000, phase: phase * 1000 };
};

export const reelRhythm = {
	/** the slides start now: fix every landing of this board. Returns the stops with their wall-clock times. */
	plan(events: StopEvent[], tier: StopTier, feature: boolean, windUpMs = 0) {
		const t0 = performance.now();
		const { beat, phase } = tempo(feature);
		stops = planStops(events, beat, phase, tier, windUpMs);
		slammed = false;
		byReel = [];
		stops.forEach((stop, i) => {
			for (let k = 0; k < stop.size; k++) byReel[stop.reel + k] = { stop: i, at: t0 + stop.hit };
		});
		return stops.map((stop) => ({ ...stop, at: t0 + stop.hit, beatsAt: stop.beats.map((b) => t0 + b) }));
	},
	/** when this reel must be heard landing (performance.now), null before the first plan */
	landingAt(reel: number): number | null {
		return byReel[reel]?.at ?? null;
	},
	/** a reel (a block's first reel) has just landed */
	hit(reel: number): ReelHit {
		const now = performance.now();
		const planned = byReel[reel];
		lastHitAt = now;
		if (!planned) return { delay: 0, accent: 'pickup', climb: 0, last: false, slam: null };
		const stop = stops[planned.stop];
		const early = planned.at - now;
		const climb = stops.length > 1 ? planned.stop / (stops.length - 1) : 1;
		if (early > SLAM_MS) {
			const slam = slammed ? 'rest' : 'first';
			slammed = true;
			return { delay: 0, accent: stop.last ? 'beat' : 'pickup', climb, last: stop.last, slam };
		}
		const delay = Math.max(0, early) / 1000;
		lastHitAt = now + delay * 1000;
		return { delay, accent: stop.accent, climb, last: stop.last, slam: null };
	},
	/** performance.now() of the latest landing */
	get lastHitAt() {
		return lastHitAt;
	},
	/**
	 * Seconds from now to the first `beats` grid point at least `min` seconds after the last landing. With no
	 * music: exactly `min` after it.
	 */
	untilBeatAfterLastHit(min: number, beats = 1): number {
		const now = performance.now();
		const floor = Math.max(0, (lastHitAt + min * 1000 - now) / 1000);
		return floor + musicClock.untilNextAfter(floor, beats);
	},
};
