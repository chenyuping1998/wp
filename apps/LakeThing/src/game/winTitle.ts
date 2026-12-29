import { SHEET_ART } from './artMetrics';
import type { FullPage } from './fullPage';

/**
 * The sheet of a big win, and how the title lands on it. The sheet is folded across its middle: over the fold the printed cabinet in its green
 * field, under it clean paper for the title and the amount, printed straight on it, down to the green band at the sheet's foot (win/lower).
 *
 * The title comes down much larger than it stays, and all of it is on the page all the way: over a page that is not wide
 * enough for that where it stands, it comes from its middle, and from above. It never hides the lead's face.
 * Plain node loads this file (design/check_page_layout.mjs).
 */
type Canvas = { width: number; height: number };
type Box = { x: number; y: number; width: number; height: number };
/**
 * `x` and `y`: the middle of the fold; `titleY`, `amountY` and `band` from there: the middle of either line, and the upper edge of the band. `titleH`, `amountH`:
 * the size of their letters, px; `width`, `amountW`: the widest either may be. A longer amount has smaller letters (amountSize).
 */
export type TitlePlates = { x: number; y: number; width: number; titleH: number; amountW: number; amountH: number; titleY: number; amountY: number; band: number; /** the whole sheet, and the print over its fold */ paper: Box; print: Box; /** how far to the left the title and the amount may come: the lead stands before the sheet as far as that */ from: number };
/** a share of the page: a wide one's lead stands in front of the sheet up to here, so nothing is written there */
export const CLEAR = 0.3;
/** px between the title and the edge of the page; and between what an amount can reach and the band under it: at the least */
const EDGE = 4;
export const OVER_BAND = 6;
/**
 * How far the ink of a line goes from its middle, in sizes of its letters (Josefin Sans 700, as Pixi sets a line of it): a capital; one with a mark over or under
 * it (É, Ç); and an amount: the $ up, a comma's tail down.
 */
export const REACH = { capital: { up: 0.4, down: 0.38 }, marked: { up: 0.6, down: 0.58 }, amount: { up: 0.47, down: 0.49 } } as const;
/** the title grows with every one that comes (titleAt), and breathes */
const TITLE_BREATH = 0.018;
export const TITLE_LARGEST = 1.12 * (1 + TITLE_BREATH);
/** the amount breathes too, once it is all there: never smaller than it was as it was counted */
const BREATH = { middle: 1.04, by: 0.03 };
export const AMOUNT_LARGEST = BREATH.middle + BREATH.by;

export const titlePlates = ({ words, tall }: FullPage): TitlePlates => {
	const wide = Math.min(words.width * 0.8, words.height * (tall ? 0.76 : 0.86), 1000);
	const paper = { width: words.width * 0.95, height: words.height * (tall ? 0.99 : 0.95), x: 0, y: 0 };
	paper.x = words.x + (words.width - paper.width) / 2;
	paper.y = words.y + (words.height - paper.height) / 2;
	const half = paper.height / 2;
	const x = words.x + words.width / 2;
	const y = paper.y + half;
	const { print: shape, field } = SHEET_ART;
	const across = Math.min(paper.width * 0.9, paper.width - 2 * field.side * half, (field.foot - field.top) * half * shape);
	const print = { width: across, height: across / shape, x: x - across / 2, y: paper.y + (half * (field.top + field.foot) - across / shape) / 2 };
	const titleH = wide * 0.1;
	const titleY = wide * 0.103;
	// the amount has what is left between the title and the band, and stands a little nearer to the band
	const band = half * SHEET_ART.band;
	const room = band - titleY - titleH * TITLE_LARGEST * REACH.capital.down;
	const { up, down } = REACH.amount;
	const amountH = Math.min(room * 0.86, wide * 0.3, (room - OVER_BAND) / ((up + down) * AMOUNT_LARGEST));
	const spare = room - amountH * (up + down) * AMOUNT_LARGEST;
	const amountY = band - Math.max(OVER_BAND, spare * 0.36) - amountH * down * AMOUNT_LARGEST;
	return { x, y, width: wide * 0.9, titleH, paper, print, band, titleY, amountW: paper.width * 0.93, amountH, amountY, from: tall ? 0 : Math.max(words.x, (words.x + words.width) * CLEAR) };
};
/**
 * The letters of an amount, px: as large as there is room for, once and for the whole count, so that no figure changes its size as the number gets longer. `ems`: how
 * wide the last amount is with the widest figure in every place, in sizes of its letters.
 */
export const amountSize = ({ amountW, amountH }: Pick<TitlePlates, 'amountW' | 'amountH'>, ems: number) => Math.min(amountH, amountW / (ems * AMOUNT_LARGEST));
/** ... that amount: the widest figure is the 0 */
export const widestOf = (amount: string) => amount.replace(/\d/g, '0');

/** it dips by less than it has grown since the title before: no title is ever smaller than the last one */
const slam = (u: number) => 1 + 1.8 * (u - 1) ** 3 + 0.8 * (u - 1) ** 2;
/** a title that cannot come in as large as it should falls instead: by this much of its height for every time its size it lacks */
const DROP = 3;
/**
 * `since`: s since the title came in; `lands`: s until it is down, as the fold under it lies flat; `power`: 1 to 5, every title lands harder than the one before it; `t`: s of the whole banner.
 * `scale`, `x` and `y` are the title's, `shake` that of both lines.
 */
export const titleAt = (plates: TitlePlates, canvas: Canvas, { since, power, t, lands = 0.3 }: { since: number; power: number; t: number; lands?: number }) => {
	const landing = lands;
	const rest = 1 + 0.03 * (power - 1);
	const left = Math.max(0, 1 - since / (0.3 + 0.07 * power)) ** 2 * (plates.width / 858) * (4 + 5 * power);
	const shake = { x: Math.sin(since * 90) * Math.min(left, canvas.width / 2 - EDGE - (plates.width / 2) * rest), y: Math.cos(since * 73) * left };
	const cy = plates.y + plates.titleY;
	const most = Math.min(((canvas.width - plates.from) / 2 - left - EDGE) / (plates.width / 2), (Math.min(cy, canvas.height - cy) - left - EDGE) / (plates.titleH / 2));
	const wanted = 0.22 + 0.16 * power;
	const fall = Math.max(0, Math.min(wanted, most / rest - 1));
	const up = since < landing ? 1 - slam(Math.max(0, since) / landing) : 0;
	const scale = rest * (since < landing ? 1 + fall * up : 1 + TITLE_BREATH * Math.sin(t * 3.2));
	const reach = (plates.width / 2) * scale + Math.abs(shake.x) + EDGE;
	const above = cy - (plates.titleH / 2) * scale - left - EDGE;
	return {
		scale,
		shake,
		x: Math.max(plates.from + reach, Math.min(plates.x, canvas.width - reach)) - plates.x,
		y: -Math.max(0, Math.min(above, (wanted - fall) * DROP * plates.titleH * up)),
	};
};
/** the amount: `x` from the middle of the sheet, `y` from the fold. It is shaken with the title, but never down to the band */
export const amountAt = ({ amountY, amountH, band }: Pick<TitlePlates, 'amountY' | 'amountH' | 'band'>, { t, done, shake }: { t: number; done: boolean; shake: { x: number; y: number } }) => {
	const scale = done ? BREATH.middle + BREATH.by * Math.sin(t * 5) : 1;
	return { scale, x: shake.x, y: Math.min(amountY + shake.y, band - OVER_BAND - amountH * REACH.amount.down * scale) };
};
