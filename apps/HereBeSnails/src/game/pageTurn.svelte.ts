import { createBeat, easeInOut, type Ease } from './animate';
import { millis } from './showClock';
import { FEATURE } from './showTiming';
import type { FeatureKey } from './typesBookEvent';

/**
 * The page that turns over the whole screen: the loading screen leaves under it, a feature begins and ends under it.
 * `cover` 0 = out of sight, 1 = the whole screen, everything under it can be changed; from 1 to 2 it goes over to the left.
 */
export const pageTurn = $state({ cover: 0, gilt: false, print: 'shell' as PagePrint });
/** what is printed on it, never nothing: the badge and the name of a feature on the way in and on the way to its total, the
 *  snail's shell on every other page */
export type PagePrint = FeatureKey | 'shell';
let beat = createBeat();

/** it comes loose slower than it goes over */
const peel: Ease = (u) => u ** 1.4;

const move = async (to: number, ms: number, ease: Ease) => {
	beat.skip();
	beat = createBeat();
	const from = pageTurn.cover;
	await beat.animate(ms, (u) => (pageTurn.cover = from + (to - from) * u), ease);
};
export const shutPage = async (gilt = false, print: PagePrint = 'shell') => {
	pageTurn.gilt = gilt;
	pageTurn.print = print;
	pageTurn.cover = 0;
	await move(1, millis(FEATURE.cover), easeInOut);
};
export const openPage = async () => {
	await move(2, millis(FEATURE.open), peel);
	pageTurn.cover = 0;
};
