/**
 * The BGM's own clock (2026-11-24): where in its bar the music is, so a payout
 * can land ON the beat instead of wherever the timers happen to fall.
 *
 * Sound.svelte calls set() the moment it starts a loop on the Web Audio clock
 * (each loop is a whole number of bars from sample 0, design/source/<theme>_audio:
 * spray 16 × 4/4 at 90 / 100 BPM, gallery 24 × 3/4 at 84 / 104, fjord 16 × 4/4
 * at 84 / 108), and clear() when it retires it. Without sampled music (media
 * fallback, no audio context) untilNext() is always 0, so nothing ever waits.
 *
 * Callers wait untilNext() on the wall clock and play their sound with the same
 * delay on the audio clock, so the picture and the sound arrive together.
 */
export const BPM: Record<string, { base: number; feature: number }> = {
	spray: { base: 90, feature: 100 },
	gallery: { base: 84, feature: 104 },
	fjord: { base: 84, feature: 108 },
};

/** how early moment() wakes, s */
const EARLY_S = 0.008;

type Clock = { ctx: BaseAudioContext; startAt: number; loop: number; beat: number };
let clock: Clock | null = null;

export const musicClock = {
	set(ctx: BaseAudioContext, startAt: number, loopSeconds: number, bpm: number) {
		clock = { ctx, startAt, loop: loopSeconds, beat: 60 / bpm };
	},
	clear() {
		clock = null;
	},
	/** one beat of the music that is playing, in seconds; null without sampled music */
	beat(): number | null {
		return clock?.beat ?? null;
	},
	/** where the music is, in beats from the top of its loop; null without sampled music */
	beats(): number | null {
		if (!clock || clock.ctx.state !== 'running') return null;
		const elapsed = clock.ctx.currentTime - clock.startAt;
		return elapsed < 0 ? null : (elapsed % clock.loop) / clock.beat;
	},
	/** the music is really moving (a suspended audio context holds its clock still) */
	running(): boolean {
		return Boolean(clock && clock.ctx.state === 'running' && clock.ctx.currentTime >= clock.startAt);
	},
	/**
	 * Seconds until the next multiple of `beats` (0.5 = an eighth note). A point
	 * passed less than `late` seconds ago counts as now, so a chain of waits
	 * re-locks onto the grid instead of drifting a frame per step.
	 */
	untilNext(beats: number, late = 0.04): number {
		if (!clock || clock.ctx.state !== 'running') return 0;
		const grid = clock.beat * beats;
		const elapsed = clock.ctx.currentTime - clock.startAt;
		if (elapsed < 0 || grid <= 0) return 0;
		const pos = elapsed % clock.loop;
		const into = pos % grid;
		if (into < late) return 0;
		return grid - into;
	},
	/**
	 * How much longer than `offset` seconds from now to wait so that the moment falls on a multiple of `beats`:
	 * an action whose accent comes `offset` in (a throw's release, a jump's landing) starts this much later and
	 * lands on the grid. 0 without sampled music.
	 */
	untilNextAfter(offset: number, beats: number, late = 0.03): number {
		if (!clock || clock.ctx.state !== 'running') return 0;
		const grid = clock.beat * beats;
		const elapsed = clock.ctx.currentTime - clock.startAt;
		if (elapsed < 0 || grid <= 0) return 0;
		const into = ((elapsed + offset) % clock.loop) % grid;
		return into < late ? 0 : grid - into;
	},
	/** the first multiple of `beats` at least `min` seconds away, on the wall clock (performance.now ms); without sampled music just `min` away */
	nextAt(beats: number, min = 0): number {
		return performance.now() + 1000 * (min + this.untilNextAfter(min, beats));
	},
};

/**
 * Wait until `at` (performance.now ms). It wakes a few ms early and resolves to the seconds still left, which the sound
 * takes as its delay on the audio clock: `const left = await moment(at); sound(name, left)`. A run of hits is laid out
 * from ONE beat with it; waits chained one after another add their lateness up.
 */
export const moment = async (at: number): Promise<number> => {
	const wait = at - performance.now() - EARLY_S * 1000;
	if (wait > 0) await new Promise((resolve) => setTimeout(resolve, wait));
	return Math.max(0, (at - performance.now()) / 1000);
};
