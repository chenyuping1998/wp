/**
 * The BGM's own clock (2026-11-28, after GalleryNight's game/musicClock.ts): where in its bar the music is, so a win
 * can land ON the beat instead of wherever the timers happen to fall.
 *
 * The Fang BGM (design/build_fang_audio_v3.py) is D-minor 6/8, 24 bars, every loop a whole number of bars from
 * sample 0. The pulse used here is the dotted quarter (two per bar): base .60 s, free spins .50 s, hold & spin .56 s.
 * Sound.svelte calls set() the moment a loop starts on the Web Audio clock and clear() when it retires it. Without
 * music (no audio context, music not started yet) untilNext() is 0, so nothing ever waits.
 *
 * Callers wait untilNext() on the wall clock and give the same delay to the sound (soundOnce `delay`), so picture
 * and sound arrive together.
 */
// 2026-12-20 Midnight Bloom (design/build_bloom_audio.py): F# minor 4/4, the pulse is the quarter note;
// base 92 BPM (12-20 re-arranged, was 84), both free-spin variations 96 BPM, 128 beats a loop. An eighth note is 1/2 pulse.
export const PULSE: Record<'base' | 'freespin' | 'hold', number> = { base: 60 / 92, freespin: 60 / 96, hold: 60 / 96 };

type Clock = { ctx: BaseAudioContext; startAt: number; loop: number; beat: number };
let clock: Clock | null = null;

export const musicClock = {
	set(ctx: BaseAudioContext, startAt: number, loopSeconds: number, beatSeconds: number) {
		clock = { ctx, startAt, loop: loopSeconds, beat: beatSeconds };
	},
	clear() {
		clock = null;
	},
	/** one pulse (dotted quarter) of the music that is playing, in seconds; null without music */
	beat(): number | null {
		return clock?.beat ?? null;
	},
	/**
	 * Seconds until the next multiple of `beats` pulses (1/3 = an eighth note, 2 = a bar line). A point passed less
	 * than `late` seconds ago counts as now, so a chain of waits re-locks onto the grid instead of drifting.
	 */
	untilNext(beats: number, late = 0.04): number {
		if (!clock) return 0;
		const grid = clock.beat * beats;
		const elapsed = clock.ctx.currentTime - clock.startAt;
		if (elapsed < 0 || grid <= 0) return 0;
		const into = (elapsed % clock.loop) % grid;
		return into < late ? 0 : grid - into;
	},
	/**
	 * 12-12: seconds to wait from now so that a point `offset` seconds after the wait falls on the grid of `beats`
	 * pulses (the Count's moves: start late enough that the move's accent hits the eighth note). 0 without music.
	 */
	shiftFor(beats: number, offset: number, late = 0.03): number {
		if (!clock) return 0;
		const grid = clock.beat * beats;
		const elapsed = clock.ctx.currentTime - clock.startAt;
		if (elapsed < 0 || grid <= 0) return 0;
		const into = ((elapsed + offset) % clock.loop) % grid;
		return into < late ? 0 : grid - into;
	},
};
