/**
 * The BGM's own clock (2026-11-24): where in its bar the music is, so a payout
 * can land ON the beat instead of wherever the timers happen to fall.
 *
 * Sound.svelte calls set() the moment it starts a loop on the Web Audio clock
 * (each loop is a whole number of bars from sample 0, design/source/<theme>_audio:
 * spray 32 × 4/4 at 90 / 100 BPM, gallery 24 × 3/4 at 84 / 104, fjord 16 × 4/4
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
	/**
	 * Seconds until the next multiple of `beats` (0.5 = an eighth note). A point
	 * passed less than `late` seconds ago counts as now, so a chain of waits
	 * re-locks onto the grid instead of drifting a frame per step.
	 */
	untilNext(beats: number, late = 0.04): number {
		if (!clock) return 0;
		const grid = clock.beat * beats;
		const elapsed = clock.ctx.currentTime - clock.startAt;
		if (elapsed < 0 || grid <= 0) return 0;
		const pos = elapsed % clock.loop;
		const into = pos % grid;
		if (into < late) return 0;
		return grid - into;
	},
};
