import { createBeat, easeInOut } from './animate';
import { millis, seconds } from './showClock';
import { FEATURE, FOLD_BEATS, FOLDS } from './showTiming';

/**
 * What closes over the whole screen while the page under it changes: the loading screen leaves under it, a feature begins
 * and ends under it. It is a folded sheet of instructions that opens over the page, two folds to a beat, and closes the same way
 * (components/SceneCover.svelte).
 * `shut` 0 = out of sight, 1 = the whole screen, everything under it can be changed. `leaving`: it is on its way out.
 */
export const sceneCover = $state({ shut: 0, leaving: false, /** shares of the whole: how long a beat is, and from one to the next */ beat: 1, gap: 0 });
let beat = createBeat();
const move = async (to: number, ms: number) => {
	beat.skip();
	beat = createBeat();
	const from = sceneCover.shut;
	const whole = seconds(FOLDS.gap) * (FOLD_BEATS - 1) + seconds(FOLDS.beat);
	Object.assign(sceneCover, { beat: seconds(FOLDS.beat) / whole, gap: seconds(FOLDS.gap) / whole });
	await beat.animate(ms, (u) => (sceneCover.shut = from + (to - from) * u));
};
/** how flat beat `n` of the sheet lies, 0 to 1, when so much of the whole is over */
export const foldAt = (n: number, whole: number) => easeInOut(Math.max(0, Math.min(1, (whole - n * sceneCover.gap) / sceneCover.beat)));
export const shutCover = () => {
	sceneCover.leaving = false;
	return move(1, millis(FEATURE.cover));
};
export const openCover = () => {
	sceneCover.leaving = true;
	return move(0, millis(FEATURE.open));
};
