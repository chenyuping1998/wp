/**
 * The music's own clock (12-25, 使用者：「音效節奏更對上節拍」「轉輪的節奏也加強」).
 *
 * The three loops (design/loot_knight_rhythm.py) are written in one key and one tempo: D minor at 132 bpm. The free
 * games are played 2 semitones up and the slash spin 3, each with its tempo raised by the same ratio. So `rate()` —
 * 1, 1.122 or 1.189 — is the playback rate that puts any cue of the rhythm set in time AND in tune with what is playing.
 *
 * Sound.svelte loops the BGM as an AudioBuffer and calls start() with the context time of beat 1. Everything here is
 * given back on performance.now()'s scale, which is what the reels, the figure and the lines run on. `ctx.currentTime`
 * moves in steps of one render block, so the offset between the two clocks is followed at its floor rather than read
 * raw (a raw read wobbles by up to ~10 ms).
 *
 * Without music — no Web Audio, a context the browser is still holding suspended, a loop that has not been decoded —
 * nothing waits: next() answers "now + lead", untilNext() answers 0. Muting does not stop the clock: the loop keeps
 * running silently, so the reels keep their rhythm.
 */
export type MusicTrack = 'base' | 'freespin' | 'slash';

const BASE_BPM = 132;
const SEMITONES: Record<MusicTrack, number> = { base: 0, freespin: 2, slash: 3 };
const rateOf = (track: MusicTrack) => 2 ** (SEMITONES[track] / 12);

type Playing = { ctx: BaseAudioContext; startAt: number };
let playing: Playing | null = null;
let track: MusicTrack = 'base';

/** performance.now() minus the context clock, ms: the smallest gap seen, allowed to creep up slowly */
let offset = Number.NaN;
const contextNow = (ctx: BaseAudioContext) => {
	const wall = performance.now();
	const raw = wall - ctx.currentTime * 1000;
	if (!(Math.abs(raw - offset) < 45)) offset = raw;
	else offset = raw < offset ? raw : offset + (raw - offset) * 0.02;
	return wall - offset;
};

const running = () => playing !== null && playing.ctx.state === 'running';

/** ms since beat 1 of the loop, on the wall clock's scale; null without music */
const elapsed = () => (running() ? contextNow(playing!.ctx) - playing!.startAt * 1000 : null);

export const musicClock = {
	start(ctx: BaseAudioContext, startAt: number, which: MusicTrack) {
		playing = { ctx, startAt };
		track = which;
		offset = Number.NaN;
	},
	stop() {
		playing = null;
	},
	/** the track the next cue belongs to, also while its loop is still being decoded */
	setTrack(which: MusicTrack) {
		track = which;
	},
	get track() {
		return track;
	},
	running,
	/** tempo and pitch of the playing track against the rhythm set as it was rendered */
	rate: () => rateOf(track),
	/** one beat, ms (also without music: the pace of the presentation does not depend on the sound) */
	beatMs: () => 60000 / BASE_BPM / rateOf(track),
	/**
	 * performance.now() of the first point of the `perBeat` grid (1 = beats, 2 = eighths, 4 = sixteenths) that is at
	 * least `leadMs` away. Without music: exactly `leadMs` away.
	 */
	next(leadMs = 0, perBeat = 1): number {
		const wall = performance.now();
		const at = elapsed();
		if (at === null) return wall + leadMs;
		const step = this.beatMs() / perBeat;
		// 1 ms of grace: a point asked for exactly on time is that point, not the one after
		return wall + Math.ceil((at + leadMs - 1) / step) * step - at;
	},
	/** ms until the next grid point; one that passed less than `graceMs` ago counts as now. 0 without music */
	untilNext(perBeat = 1, graceMs = 18): number {
		const at = elapsed();
		if (at === null) return 0;
		const step = this.beatMs() / perBeat;
		const into = ((at % step) + step) % step;
		return into <= graceMs ? 0 : step - into;
	},
	/** how far into the current stretch of `beats` beats the music is, ms (a one-bar loop joins at this point) */
	phaseMs(beats = 4): number {
		const at = elapsed();
		if (at === null) return 0;
		const span = this.beatMs() * beats;
		return ((at % span) + span) % span;
	},
	/** the context time of a performance.now() moment, to schedule a sound on it to the sample */
	contextTimeAt: (ctx: BaseAudioContext, at: number) => (contextNow(ctx) + at - performance.now()) / 1000,
	/** seconds from now to a performance.now() moment (never negative) */
	delayTo: (at: number) => Math.max(0, (at - performance.now()) / 1000),
	/** playback rate that puts a cue rendered on D on the n-th step of D minor pentatonic (D F G A C D F G A C D …) */
	step: (n: number) => {
		const scale = [0, 3, 5, 7, 10];
		const i = Math.max(0, Math.round(n));
		return 2 ** ((scale[i % 5] + 12 * Math.floor(i / 5)) / 12);
	},
};

export const wait = (ms: number) => new Promise<void>((resolve) => (ms > 0 ? setTimeout(resolve, ms) : resolve()));
/** resolves at a performance.now() moment: a timer to just short of it, then frames, so it is never early and at most one frame late */
export const until = (at: number) =>
	new Promise<void>((resolve) => {
		const left = at - performance.now();
		if (left <= 2) return resolve();
		const frame = () => (performance.now() >= at - 2 ? resolve() : requestAnimationFrame(frame));
		if (left > 40 && typeof document !== 'undefined' && !document.hidden) setTimeout(frame, left - 34);
		else setTimeout(resolve, left);
	});
