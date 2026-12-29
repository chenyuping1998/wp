import { PANEL_SLICE, type Plate } from './artMetrics';

/**
 * A full-screen moment (the feature's card, its total, a big win): the lead stands at the left, facing the words; upright
 * the words are above and the lead stands under them.
 */
type Canvas = { width: number; height: number };
export type FullPage = { tall: boolean; /** the lead's feet and height */ lead: { x: number; y: number; height: number }; /** what is left for the words */ words: { x: number; y: number; width: number; height: number }; /** the middle of the line that says it goes on with a tap, and its size: under the words, or over them where the lead stands at the foot */ press: { x: number; y: number; size: number } };

export const fullPage = (canvas: Canvas): FullPage => {
	const tall = canvas.height > canvas.width;
	if (tall) {
		const height = canvas.height * 0.34;
		// under the clock
		const press = { x: canvas.width / 2, y: Math.max(54, canvas.height * 0.065), size: Math.max(16, canvas.width * 0.036) };
		const top = Math.max(press.y + press.size * 0.8 - canvas.height * 0.02, canvas.height * 0.06);
		return { tall, lead: { x: canvas.width / 2, y: canvas.height * 1.01, height }, words: { x: 0, y: top, width: canvas.width, height: canvas.height * 0.98 - height - top }, press };
	}
	const height = Math.min(canvas.height * 0.86, canvas.width * 0.42);
	const width = height * 0.72;
	return { tall, lead: { x: width * 0.56, y: canvas.height * 1.01, height }, words: { x: width, y: 0, width: canvas.width - width, height: canvas.height }, press: { x: (width + canvas.width) / 2, y: canvas.height * 0.952, size: Math.min(28, Math.max(13, canvas.height * 0.03)) } };
};

/** how the sheets of a card share the page: `split`, the first one's part of the room where the second is under it; `beside`: in a
 *  low window the second one beside the first, and the scribe has no room to stand there */
export type SheetPlan = { split?: number; beside?: boolean };
type Sheet = { x: number; y: number; width: number; height: number };
/** the second sheet's paper: its frame keeps its thickness at any height */
export const PAPER_FRAME = 0.62;
/** the sheets of a card on the screen, px, `k` px to one of the picture's own; `field` and `paper`: where the words go on either of
 *  them, in the picture's px. `below`: there is more to read than what stands on the first one */
export const sheetsOn = (canvas: Canvas, art: Plate, below: boolean, { split = 0.58, beside = false }: SheetPlan = {}) => {
	const { words, tall, press } = fullPage(canvas);
	const GAP = 10;
	const field = { width: art.w * art.fieldW, height: art.h * art.fieldH };
	const inner = (sheet: Sheet, k: number) => ({ width: sheet.width / k - PANEL_SLICE.inset * 2 * PAPER_FRAME, height: sheet.height / k - PANEL_SLICE.inset * 2 * PAPER_FRAME });
	if (beside) {
		const room = canvas.width - GAP * 2;
		const height = press.y - press.size * 0.85 - GAP * 1.5;
		const k = Math.min(1.35, (room * 0.41) / art.w, height / art.h);
		const y = GAP * 0.75 + height / 2;
		const first = { x: GAP * 0.75 + (room * 0.41) / 2, y, width: art.w * k, height: art.h * k };
		const width = room * 0.59;
		const second = { x: canvas.width - GAP * 0.75 - width / 2, y, width, height: Math.min(height, width * 0.95) };
		return { k, first, second, field, paper: inner(second, k) };
	}
	const room = words.height * (tall ? 1 : 0.88);
	const two = below && words.width / words.height < 1.15;
	const k = Math.min(1.35, (words.width * 0.94) / art.w, (room * (two ? split : 0.94)) / art.h);
	const width = art.w * k;
	const height = art.h * k;
	const x = words.x + words.width / 2;
	/** more of the page to the words: the second sheet is as wide as the page lets it */
	const wide = split < 0.58 ? Math.min(words.width * 0.94, art.w * 1.35) : width;
	const under = two ? Math.min(wide * (split < 0.58 ? 0.7 : 0.52), room - height - GAP) : 0;
	const middle = words.y + words.height * (tall ? 0.5 : 0.48) - (height + (two ? under + GAP : 0)) / 2;
	// the strip over them hides what is under it: the frame starts below it
	const top = tall ? Math.max(middle, press.y + press.size * 0.85 + 3) : middle;
	const first = { x, y: top + height / 2, width, height };
	const second = two ? { x, y: top + height + GAP + under / 2, width: wide, height: under } : null;
	return { k, first, second, field, paper: second && inner(second, k) };
};
