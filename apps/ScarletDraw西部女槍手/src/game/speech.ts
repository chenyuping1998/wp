import { VOICE_LINES } from './voiceLines';

/**
 * What a gunslinger is saying right now, for her mouth (HostessVoice.svelte). Sound.svelte writes it when a line starts,
 * with the moment it is HEARD (performance.now()); the mouth track comes with the recording (build_west_voices.py).
 */
let line: { at: number; track: string } | null = null;

export const speak = (cue: string, at: number) => {
	const known = VOICE_LINES[cue];
	line = known ? { at, track: known[1] } : null;
};
export const hush = () => { line = null; };

/** open: 0..1 how far her mouth is open, wide: 0..1 how much of it is a spread ("ee") mouth */
export const mouthAt = (now: number) => {
	if (!line) return { open: 0, wide: 0, talking: false };
	const t = ((now - line.at) / 1000) * 30, i = Math.floor(t);
	if (t < 0) return { open: 0, wide: 0, talking: t > -4 };
	if (i >= line.track.length) return { open: 0, wide: 0, talking: false };
	const read = (n: number) => {
		const c = line!.track.charCodeAt(n);
		return Number.isNaN(c) ? [0, 0] : c >= 97 ? [(c - 96) / 9, 1] : [(c - 48) / 9, 0];
	};
	const [a, wa] = read(i), [b, wb] = read(i + 1), f = t - i;
	return { open: a + (b - a) * f, wide: wa + (wb - wa) * f, talking: true };
};
