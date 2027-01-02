import { ctxTimeAt, outputLagMs } from './audioClock';

/**
 * The BGM's own clock (2026-11-28, after GalleryNight's game/musicClock.ts): where in its bar the music is, so a win
 * can land ON the beat instead of wherever the timers happen to fall.
 *
 * design/scarlet/build_west_audio.py: E minor 4/4, 128 beats a loop from sample 0, the pulse is the quarter note.
 * Sound.svelte calls set() the moment a loop starts on the Web Audio clock and clear() when it retires it. Without
 * music (no audio context, music not started yet) untilNext() is 0, so nothing ever waits.
 *
 * 2027-01-02: RESULTS land on the beat, and everything before them is counted back from there. nextAt() gives the moment
 * (performance.now(), as heard) of the next grid point; game/beatPlan.ts turns that into the timetables of the reels, the
 * volleys, the tally and the big win, and a sound that belongs to such a moment is sent with `at` (Sound.svelte starts
 * it early by what the speakers take).
 */
export const PULSE: Record<'base' | 'fs_scarlett' | 'fs_delilah', number> = { base: 60 / 100, fs_scarlett: 60 / 126, fs_delilah: 60 / 108 };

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
	/** beats since the top of the loop as heard at `at` (performance.now()); null without music */
	beatsAt(at = performance.now()): number | null {
		if (!clock) return null;
		const t = ctxTimeAt(at);
		if (t === null) return null;
		const elapsed = t - clock.startAt;
		return elapsed < 0 ? elapsed / clock.beat : (elapsed % clock.loop) / clock.beat;
	},
	/** the first moment (performance.now()) at or after `from` that is on a multiple of `beats`; `from` itself without music */
	nextAt(beats: number, from = performance.now()): number {
		const b = this.beatsAt(from);
		if (b === null || !clock) return from;
		// a hair before the grid point is the grid point
		const steps = Math.ceil(b / beats - 0.02);
		return from + Math.max(0, steps * beats - b) * clock.beat * 1000;
	},
	/**
	 * Seconds until the next multiple of `beats` pulses (1/3 = an eighth note, 2 = a bar line). A point passed less
	 * than `late` seconds ago counts as now, so a chain of waits re-locks onto the grid instead of drifting.
	 */
	untilNext(beats: number, late = 0.04): number {
		if (!clock) return 0;
		const grid = clock.beat * beats;
		const elapsed = clock.ctx.currentTime - clock.startAt - outputLagMs() / 1000;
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
		const elapsed = clock.ctx.currentTime - clock.startAt - outputLagMs() / 1000;
		if (elapsed < 0 || grid <= 0) return 0;
		const into = ((elapsed + offset) % clock.loop) % grid;
		return into < late ? 0 : grid - into;
	},
};
