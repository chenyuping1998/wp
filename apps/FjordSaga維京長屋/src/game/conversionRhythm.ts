/**
 * The conversion on the music's pulse (2026-11-23). The reveal used fixed gaps
 * (0.42 s base, 0.32 s free games) that had nothing to do with the BGM under it,
 * so its chimes fell between the beats. Now every step is a half beat of the
 * scene's own tempo (design/source/<theme>_audio/ARRANGEMENT.json `tempos`:
 * base, free games) and a cell gathers for three quarters of a beat, so each
 * outcome — the gold run, the ladder chime a half beat later, the seal — lands
 * on the sixteenth-note grid of the track that is playing. Turbo still scales
 * the whole thing (featureScaled at the call sites).
 */
import { BPM } from './musicClock';

export const conversionRhythm = (theme: string, mode: 'basegame' | 'freegame') => {
	const beat = 60 / (BPM[theme] ?? BPM.spray)[mode === 'basegame' ? 'base' : 'feature'];
	return {
		beat,
		/** cell to cell */
		step: beat / 2,
		/** a cell gathering before its outcome */
		charge: beat * 0.75,
		/** from the gold run to the ladder chime */
		chime: beat / 2,
	};
};
