/**
 * Hero Squad 12-12: the playing BGM's beat grid, so the win presentation lands on the music (音效對拍).
 *
 * Sound.svelte registers the <audio> element it plays and which track it is; the tracks are written by
 * design/build_hero_squad_audio.py at fixed tempos, bar 1 at t = 0, looping whole bars, so the beat is
 * currentTime / beat. The key table gives the pitches the scoring hits step through: G major pentatonic is also
 * E minor pentatonic (base camp G major, crystal cave E minor); the dragon lair is C minor.
 */
export type MusicTrack = 'base' | 'freespin' | 'super';

const BPM: Record<MusicTrack, number> = { base: 120, freespin: 132, super: 144 };
/** semitones above G for the scoring hits' steps (line_hit_* is rendered on G) */
const STEPS: Record<MusicTrack, readonly number[]> = {
	base: [0, 2, 4, 7, 9, 12, 14],
	freespin: [0, 2, 4, 7, 9, 12, 14],
	super: [0, 3, 5, 8, 10, 12, 15],
};

let audio: HTMLAudioElement | null = null;
let track: MusicTrack = 'base';

export const musicClock = {
	set(element: HTMLAudioElement | null, which: MusicTrack) {
		audio = element;
		track = which;
	},
	get track() {
		return track;
	},
	/** seconds per beat of the playing track */
	beat() {
		return 60 / BPM[track];
	},
	/**
	 * seconds until the next 1/`division` of a beat (2 = eighth notes, 4 = sixteenths); 0 when no music is
	 * playing (muted, not started, paused), so nothing waits on a clock that is not running
	 */
	untilNext(division = 4) {
		if (!audio || audio.paused || !Number.isFinite(audio.currentTime)) return 0;
		const step = this.beat() / division;
		const into = audio.currentTime % step;
		const left = step - into;
		// already on the grid (within 12 ms): go now
		return left > step - 0.012 ? 0 : left;
	},
	/** playback rate that puts a G-rooted sample on the `i`-th scale step of the playing track's key */
	stepRate(i: number) {
		const steps = STEPS[track];
		const semis = steps[Math.min(Math.max(0, i), steps.length - 1)];
		return 2 ** (semis / 12);
	},
};
