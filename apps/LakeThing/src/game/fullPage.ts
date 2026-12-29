import { PANEL_SLICE, type Plate } from './artMetrics';
import { BEHIND } from './pageLayout';
import { nightDoor } from './sceneArt';

/**
 * A full-screen moment (the feature's card, its total, a big win): the lead stands at the left, facing the words; upright
 * the words are above and the lead stands under them.
 */
type Canvas = { width: number; height: number };
export type FullPage = { tall: boolean; /** the lead's feet and height */ lead: { x: number; y: number; height: number }; /** what is left for the words */ words: { x: number; y: number; width: number; height: number }; /** the middle of the line that says it goes on with a tap, and its size: under the words, or over them where the lead stands at the foot */ press: { x: number; y: number; size: number } };

/** where the lead's soles are, of the page's height: on the page, all of them, so neither the window nor the foot of a page that rolls away cuts them */
const SOLES = 0.992;
export const fullPage = (canvas: Canvas): FullPage => {
	const tall = canvas.height > canvas.width;
	if (tall) {
		const height = canvas.height * 0.34;
		// under the clock
		const press = { x: canvas.width / 2, y: Math.max(54, canvas.height * 0.065), size: Math.max(16, canvas.width * 0.036) };
		const top = Math.max(press.y + press.size * 0.8 - canvas.height * 0.02, canvas.height * 0.06);
		return { tall, lead: { x: canvas.width / 2, y: canvas.height * SOLES, height }, words: { x: 0, y: top, width: canvas.width, height: canvas.height * 0.96 - height - top }, press };
	}
	const height = Math.min(canvas.height * 0.86, canvas.width * 0.42);
	const width = height * 0.72;
	return { tall, lead: { x: width * 0.56, y: canvas.height * SOLES, height }, words: { x: width, y: 0, width: canvas.width - width, height: canvas.height }, press: { x: (width + canvas.width) / 2, y: canvas.height * 0.952, size: Math.min(28, Math.max(13, canvas.height * 0.03)) } };
};

/** px from the page's edge, or from the painted door of the night's room; and how far all she does takes her out to either side, beyond half her width, shares of her height.
 *  In a window of 16 to 9 there is only just room for her between the door and the board: design/check_cast_room.mjs holds her clips to it */
const CLEAR = 1;
const SWINGS = { left: 0.028, right: 0.019 } as const;
/**
 * The same beside the sheets of a card, which stand in front of the game's page: she makes room for the board there, whose left edge is at `board`, as far as the page goes on
 * at the other side of her with all her acts. Where that is not enough (a window nearly as high as it is wide) all of her is drawn smaller, on the same floor, until it is.
 * The door counts in every room: she does not move when it changes.
 */
export const besideBoard = (canvas: Canvas, board: number): FullPage['lead'] => {
	const { tall, lead } = fullPage(canvas);
	if (tall) return lead;
	const { wide, acts } = BEHIND.neighbour;
	const from = nightDoor(canvas) + CLEAR;
	const height = Math.min(lead.height, (board - from) / (wide + SWINGS.left + SWINGS.right));
	const least = from + (wide / 2 + SWINGS.left) * height;
	return { x: Math.min(lead.x, Math.max(least, board - (wide / 2 + acts.right) * height)), y: lead.y, height };
};
/** the card has gone and she goes back to her place beside the board: where she is with `left` of the way to go, 1 (as she stood on the card) to 0. Between two places that are
 *  clear of the board every other one is too */
export const goesBack = (card: FullPage['lead'], home: FullPage['lead'], left: number): FullPage['lead'] => ({
	x: home.x + (card.x - home.x) * left,
	y: home.y + (card.y - home.y) * left,
	height: home.height + (card.height - home.height) * left,
});

/** how the sheets of a card share the page: `split`, the first one's part of the room where the second is under it; `beside`: in a
 *  low window the second one beside the first, and the lead has no room to stand there */
export type SheetPlan = { split?: number; beside?: boolean };
type Sheet = { x: number; y: number; width: number; height: number };
/** the second sheet's paper: its frame keeps its thickness at any height */
export const PAPER_FRAME = 0.62;
/** the sheets of a card on the screen, px, `k` px to one of the picture's own; `field` and `paper`: where the words go on either of
 *  them, in the picture's px. `below`: there is more to read than what stands on the first one */
export const sheetsOn = (canvas: Canvas, art: Plate, below: boolean, { split = 0.58, beside = false }: SheetPlan = {}) => {
	const { words, tall, press } = fullPage(canvas);
	const GAP = 10;
	/** the second sheet goes up behind the first one: they sway, and with a gap between them the board is seen through it as a dark line */
	const APART = -Math.max(5, canvas.height * 0.007);
	const field = { width: art.w * art.fieldW, height: art.h * art.fieldH };
	const { side, top: head, foot } = PANEL_SLICE.inset;
	/** `y`: its middle, from the sheet's */
	const inner = (sheet: Sheet, k: number) => ({ width: sheet.width / k - side * 2 * PAPER_FRAME, height: sheet.height / k - (head + foot) * PAPER_FRAME, y: ((head - foot) / 2) * PAPER_FRAME });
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
	const under = two ? Math.min(wide * (split < 0.58 ? 0.7 : 0.52), room - height - APART) : 0;
	const middle = words.y + words.height * (tall ? 0.5 : 0.48) - (height + (two ? under + APART : 0)) / 2;
	// the strip over them hides what is under it: the frame starts below it
	const top = tall ? Math.max(middle, press.y + press.size * 0.85 + 3) : middle;
	const first = { x, y: top + height / 2, width, height };
	const second = two ? { x, y: top + height + APART + under / 2, width: wide, height: under } : null;
	return { k, first, second, field, paper: second && inner(second, k) };
};
