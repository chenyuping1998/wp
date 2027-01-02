/**
 * The playing music's beat grid, so hits, collects and wins land on the music.
 *
 * Sound.svelte registers the <audio> element it plays; the tracks are written by design/build_pixel_heist_audio.py at
 * fixed tempos, bar 1 at t = 0, looping whole bars, so the beat is currentTime / beat. Pitched cues are rooted on F and
 * step through the playing key's minor pentatonic: F minor in the bank and HOLD & SPIN, A flat minor in the richer two.
 */
export type MusicTrack = 'base' | 'freespin' | 'super';

const BPM: Record<MusicTrack, number> = { base: 104, freespin: 116, super: 120 };
/** semitones above F */
const STEPS: Record<MusicTrack, readonly number[]> = {
	base: [0, 3, 5, 7, 10, 12, 15],
	freespin: [0, 3, 5, 7, 10, 12, 15],
	super: [-2, 1, 3, 6, 8, 10, 13],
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
	/** Signed correction for a future contact. Quantize the image and sound together. */
	snapMs(aheadMs: number, division: number) {
		if (!audio || audio.paused || !Number.isFinite(audio.currentTime)) return 0;
		const step = this.beat() * 1000 / division;
		const at = audio.currentTime * 1000 + aheadMs;
		return Math.round(at/step)*step-at;
	},
	/** playback rate that puts an F-rooted sample on the `i`-th scale step of the playing track's key */
	stepRate(i: number) {
		const steps = STEPS[track];
		const semis = steps[Math.min(Math.max(0, i), steps.length - 1)];
		return 2 ** (semis / 12);
	},
};
