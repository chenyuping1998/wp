/**
 * The playing music's beat grid, so stops, acts, hits and wins land on the music.
 *
 * Sound.svelte registers what it plays; the tracks are written by design/build_zombie_siege_audio.py at
 * fixed tempos, bar 1 at t = 0, looping whole bars. Pitched cues are rooted on D and stepped through its minor
 * pentatonic, which sits in D minor and in G minor; the morning's is in G major.
 *
 * Everything is given on performance.now()'s scale, and is the moment the beat is HEARD (audioClock.ts has the lag
 * between playing and hearing). A cue has to be handed over that much earlier, so next() never answers sooner. An
 * <audio> element's currentTime moves in small jumps, so the offset between the two clocks is followed slowly.
 *
 * Without music (muted in the browser, not started, paused) nothing waits: next() answers "now + lead", untilNext() 0.
 * Turning the music off in the game does not stop the clock.
 *
 * A big win and the feature's result have music of their own (the win_* and haul cues): `solo()` puts the grid on
 * those until `tutti()`.
 */
import { outputLagMs } from './audioClock.ts';

export type MusicTrack = 'base' | 'freespin' | 'super' | 'dawn';
/** an <audio> element, or the clock of music played from a buffer */
type Playing = { readonly paused: boolean; readonly currentTime: number };

const BPM: Record<MusicTrack, number> = { base: 118, freespin: 126, super: 134, dawn: 126 };
/** semitones above the cue's own root */
const STEPS: Record<MusicTrack, readonly number[]> = {
	base: [0, 3, 5, 7, 10, 12, 15],
	freespin: [0, 3, 5, 7, 10, 12, 15],
	super: [0, 3, 5, 7, 10, 12, 15],
	dawn: [0, 2, 5, 7, 9, 12, 14],
};

let audio: Playing | null = null;
let track: MusicTrack = 'base';
let own: { bpm: number; startAt: number; name?: string } | null = null;

/** performance.now() minus the music's own clock, ms */
let offset = Number.NaN;
/** ms since the music's beat 1, null when there is none */
const elapsed = (): number | null => {
	const wall = performance.now();
	if (own) return wall - own.startAt;
	if (!audio || audio.paused || !Number.isFinite(audio.currentTime)) return null;
	const raw = wall - audio.currentTime * 1000;
	if (!(Math.abs(raw - offset) < 60)) offset = raw;
	else offset += (raw - offset) * 0.06;
	return wall - offset - outputLagMs();
};
const mod = (v: number, m: number) => ((v % m) + m) % m;

export const musicClock = {
	set(element: Playing | null, which: MusicTrack) {
		audio = element;
		track = which;
		offset = Number.NaN;
	},
	/** the grid of a cue with its own music, whose beat 1 is at `startAt` (performance.now()) */
	solo(bpm: number, startAt: number, name?: string) {
		own = { bpm, startAt, name };
	},
	/** back to the music's own; with a name, only if that one still has the grid */
	tutti(name?: string) {
		if (!name || own?.name === name) own = null;
	},
	get track() {
		return track;
	},
	running: () => elapsed() !== null,
	/** how long before its moment a cue has to be handed over, ms */
	leadMs: () => outputLagMs() + 12,
	/** ms per beat, with or without music: the pace of the show does not depend on the sound */
	beatMs: () => 60000 / (own?.bpm ?? BPM[track]),
	/** seconds per beat */
	beat() {
		return this.beatMs() / 1000;
	},
	/** how much faster than the base game's music this is: the rate of an unpitched loop written at 118 */
	rate: () => (own?.bpm ?? BPM[track]) / BPM.base,
	/**
	 * performance.now() of the first point of the `perBeat` grid (1 beats, 2 eighths, 4 sixteenths) at least `leadMs`
	 * away, and far enough for a cue to be heard on it. Without music: exactly `leadMs` away.
	 */
	next(leadMs = 0, perBeat = 1): number {
		const wall = performance.now();
		const at = elapsed();
		if (at === null) return wall + leadMs;
		const step = this.beatMs() / perBeat;
		leadMs = Math.max(leadMs, this.leadMs());
		// 6 ms of grace: a point asked for just on time is that point, not the one after
		return wall + Math.ceil((at + leadMs - 6) / step) * step - at;
	},
	/** seconds until the next 1/`division` of a beat; one within 12 ms is now */
	untilNext(division = 4) {
		return this.untilNextAfter(0, division);
	},
	/** the same for something due in `delay` seconds: how much later it has to come to land on the grid */
	untilNextAfter(delay: number, division = 4) {
		const at = elapsed();
		if (at === null) return 0;
		const step = this.beatMs() / division;
		const into = mod(at + delay * 1000, step);
		return into < 6 || into > step - 6 ? 0 : (step - into) / 1000;
	},
	/** seconds into the stretch of `beats` beats that plays `inMs` from now (a loop of that length joins there) */
	phase(beats: number, inMs = 0) {
		const at = elapsed();
		return at === null ? 0 : mod(at + inMs, this.beatMs() * beats) / 1000;
	},
	/** beats since beat 1 at a performance.now() moment; null without music (the probe in Sound.svelte) */
	beatsAt(when: number) {
		const at = elapsed();
		return at === null ? null : (at + when - performance.now()) / this.beatMs();
	},
	/** playback rate that puts a sample on the `i`-th scale step of the playing track's key */
	stepRate(i: number) {
		const steps = STEPS[track];
		const semis = steps[Math.min(Math.max(0, i), steps.length - 1)];
		return 2 ** (semis / 12);
	},
};

/** resolves at a performance.now() moment: a timer to just short of it, then frames */
export const until = (at: number) =>
	new Promise<void>((resolve) => {
		const left = at - performance.now();
		if (left <= 2) return resolve();
		const frame = () => (performance.now() >= at - 2 ? resolve() : requestAnimationFrame(frame));
		if (left > 40 && typeof document !== 'undefined' && !document.hidden) setTimeout(frame, left - 34);
		else setTimeout(resolve, left);
	});
/** seconds from now to a performance.now() moment, never negative: the `delay` of a sound due then */
export const delayTo = (at: number) => Math.max(0, (at - performance.now()) / 1000);
