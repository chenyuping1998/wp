/**
 * The playing music's beat grid, so stops, acts, hits and wins land on the music.
 *
 * Sound.svelte registers what it plays; the tracks are written by design/build_mecha_squad_audio.py at
 * fixed tempos, bar 1 at t = 0, looping whole bars. The three tracks are in three keys; pitched cues are
 * rooted on A, Sound.svelte moves them by keyRate() and stepRate() walks them up the playing key's pentatonic.
 *
 * Everything is given on performance.now()'s scale. An <audio> element's currentTime moves in small jumps, so the
 * offset between the two clocks is followed slowly rather than read raw.
 *
 * Without music (muted in the browser, not started, paused) nothing waits: next() answers "now + lead", untilNext() 0.
 * Turning the music off in the game does not stop the clock.
 *
 * A big win and the feature's result have music of their own (the win_* and haul cues): `solo()` puts the grid on
 * those until `tutti()`.
 */
export type MusicTrack = 'base' | 'freespin' | 'super';
/** an <audio> element, or the clock of music played from a buffer */
type Playing = { readonly paused: boolean; readonly currentTime: number };

const BPM: Record<MusicTrack, number> = { base: 116, freespin: 138, super: 144 };
export const BASE_BPM = BPM.base;
/** the tracks' keys, semitones from A: A major, F minor, F sharp minor */
const KEY: Record<MusicTrack, number> = { base: 0, freespin: -4, super: -3 };
/** semitones above the key's root */
const STEPS: Record<MusicTrack, readonly number[]> = {
	base: [0, 2, 4, 7, 9, 12, 14],
	freespin: [0, 3, 5, 7, 10, 12, 15],
	super: [0, 3, 5, 7, 10, 12, 15],
};

let audio: Playing | null = null;
let track: MusicTrack = 'base';
let own: { bpm: number; startAt: number; name?: string } | null = null;

/** performance.now() minus the music's own clock, ms */
let offset = Number.NaN;
/** the music's position when it was last seen to move, and when that was */
let seen = { time: -1, wall: 0 };
/** is the music really going? An element that is still loading says it plays, and stands on one position. */
const moving = (wall: number) => {
	if (!audio || audio.paused || !Number.isFinite(audio.currentTime) || audio.currentTime <= 0) return false;
	if (audio.currentTime !== seen.time) seen = { time: audio.currentTime, wall };
	return wall - seen.wall < 150;
};
/**
 * ms since the music's beat 1. Music that is loading, paused or switched off does not take the beat with it: the clock
 * runs on from where it was (or from now), so what is heard still keeps time with itself; the music's own position
 * takes over as soon as it moves.
 */
const elapsed = (): number => {
	const wall = performance.now();
	if (own) return wall - own.startAt;
	if (moving(wall)) {
		const raw = wall - (audio as Playing).currentTime * 1000;
		if (!(Math.abs(raw - offset) < 60)) offset = raw;
		else offset += (raw - offset) * 0.06;
	} else if (!Number.isFinite(offset)) offset = wall;
	return wall - offset;
};
const mod = (v: number, m: number) => ((v % m) + m) % m;

export const musicClock = {
	set(element: Playing | null, which: MusicTrack) {
		audio = element;
		seen = { time: -1, wall: 0 };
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
	running: () => own !== null || moving(performance.now()),
	/** ms per beat, with or without music: the pace of the show does not depend on the sound */
	beatMs: () => 60000 / (own?.bpm ?? BPM[track]),
	/** seconds per beat */
	beat() {
		return this.beatMs() / 1000;
	},
	/** how much faster than the base game's music this is: the rate of an unpitched loop written at BASE_BPM */
	rate: () => (own?.bpm ?? BPM[track]) / BPM.base,
	/**
	 * performance.now() of the first point of the `perBeat` grid (1 beats, 2 eighths, 4 sixteenths) at least `leadMs`
	 * away.
	 */
	next(leadMs = 0, perBeat = 1): number {
		const wall = performance.now();
		const at = elapsed();
		const step = this.beatMs() / perBeat;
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
		const step = this.beatMs() / division;
		const into = mod(at + delay * 1000, step);
		return into < 6 || into > step - 6 ? 0 : (step - into) / 1000;
	},
	/** seconds into the current stretch of `beats` beats (a loop of that length joins there) */
	phase(beats: number) {
		const at = elapsed();
		return mod(at, this.beatMs() * beats) / 1000;
	},
	/** beats since beat 1 at a performance.now() moment (the probe in Sound.svelte) */
	beatsAt(when: number): number | null {
		return (elapsed() + when - performance.now()) / this.beatMs();
	},
	/** playback rate that moves a cue rooted on A to the playing track's key */
	keyRate: () => 2 ** (KEY[track] / 12),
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
