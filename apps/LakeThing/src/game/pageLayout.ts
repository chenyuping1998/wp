/**
 * Where everything on the page stands, in CANVAS pixels: the board, the wall over it (`lake`), the lead in the left margin,
 * the logo and the spin count. One pure function; every layer asks it (stateGameDerived.page()).
 *
 *   spread   landscape. The wall and the board in the middle, the lead on the left, the logo and the feature's plate on
 *            the right.
 *   column   tall phones. The wall with the cabinet is a low one, with a birch rail along its top; over it is the room behind it. The
 *            lead stands in there, seen from the waist up, and the logo or the plate hangs beside it.
 *   strip    short phones and tablets held upright. Over the wall one line for the clock and the logo or the plate. There
 *            is no room for the lead.
 *
 * The wall is as wide as the reels, a place on it over every one of them: what goes up over a reel stays over it.
 * Plain node loads this file (design/check_page_layout.mjs, design/layout_table.mjs).
 */
import { CABINET, HIGHEST, LABEL, NUMBER, OUTLINE, STOOL, TAG, TALL, WRONG } from './cabinet';
import { nightDoor } from './sceneArt';
import { wordsWidth } from './wordWidth';

export type Rect = { x: number; y: number; width: number; height: number };
/** the main game, LEAVE IT UP, TALLER THAN THE DOOR */
export type Scene = 'mg' | 'hold' | 'big';
export type PageKind = 'spread' | 'column' | 'strip';
/** `rail`: the birch along the top of the low wall. `shown`: the figure over it, as it stands. `room`: as far as it may reach in whatever it
 *  does: no further up, no nearer to the logo or the plate; what goes down goes behind the wall. `lift`: px the neighbour comes in higher by,
 *  before the board is put down on the rail */
export type Behind = { rail: Rect; shown: Rect; room: Rect; lift: number };
/** how much a lead is given of the way that its `hop` bone goes: the figure as a whole, a leap, a step back, a knock on the floor. 1: all of it.
 *  Whatever turns, blinks or is swapped stays as it is */
export type Travel = { left: number; right: number; up: number; down: number };
export type PageLayout = {
	kind: PageKind;
	/** one cell of the board */
	cell: number;
	/** the 6 x 4 cells */
	reels: Rect;
	/** the frame's painted band round them, and its outer edge */
	band: { x: number; y: number };
	frame: Rect;
	/** the wall over the reels, where the sections go up: its foot is the frame's upper edge. A seat is `cell` wide and all of it high */
	lake: Rect;
	/** landscape: where the bet bar's strip begins; null on an upright page */
	barTop: number | null;
	/** the standing figure, and the middle between its feet; null where there is no room for one. Its height is that of the man of the house
	 *  on the same floor: the neighbour's figure is lower */
	lead: (Rect & { foot: number }) | null;
	travel: Travel;
	/** column: the low wall, and what is seen of the lead over it */
	behind: Behind | null;
	logo: Rect | null;
	/** the spin count while a feature runs. What the six numbers make in TALLER THAN THE DOOR is on the cabinet itself */
	spins: Rect | null;
	/** the clock's line at the top left; `name`: the game's name fits beside it and no logo says it already */
	clock: { font: number; bottom: number; name: boolean };
	/** px a figure on the wall is high at the least, as far as its place has room for it */
	least: number;
};

const REELS = 6;
const ROWS = 4;
/** the wall's height, in cells */
const LAKE = HIGHEST;
/** width : height of a plate's canvas (hud/fs_plate) */
const PLATE = 3.24;
const LOGO = 1200 / 450;
/** the placeholder figure: its width in heights (design/slots: cast) */
const FIGURE = 0.5;
/** the low wall: the rail ends `gap` cells over the wall's own top and is `rail` cells high */
export const LOW = { gap: 0.06, rail: 0.15 } as const;
/**
 * The two behind it, in heights of the man of the house (research/cast.md): how wide, how high over the floor the head ends, how high the rail
 * is. He is cut off at the waist; she stands with the lower edge of the board she holds on the rail, and `lift` more is free over her head
 * for the board to come down from. `sway`: what her acts need beside that width, `inset` of it on the page's side: the board she holds tilts.
 * `acts`: how far any clip reaches beyond the figure at rest with its `hop` bone held still, and `hop`: how far that bone goes, when all of
 * its way is given. design/check_cast_room.mjs holds the clips to both.
 */
export const BEHIND = {
	host: { wide: 0.316, head: 1, rail: 0.429, lift: 0, sway: 0, inset: 0, acts: { left: 0.015, right: 0.065, up: 0.01 }, hop: { left: 0.05, right: 0, up: 0.06, down: 0 } },
	neighbour: { wide: 0.47, head: 0.82, rail: 0.1, lift: 0.04, sway: 0.04, inset: 0.012, acts: { left: 0.033, right: 0.021, up: 0.03 }, hop: { left: 0, right: 0, up: 0, down: 0.095 } },
} as const;
/** px: under the clock; from the page's edge; between the figure and the logo or the plate; and the door of the night's room. `logo`: how much of its place beside the lead it takes */
const FREE = { clock: 4, edge: 8, aside: 6, logo: 0.8, down: 8, door: 4 } as const;

const rect = (x: number, y: number, width: number, height: number): Rect => ({ x, y, width, height });
export const centreOf = (box: Rect) => ({ x: box.x + box.width / 2, y: box.y + box.height / 2 });
/** the largest `ratio` box inside `box`, in its middle */
export const fitInto = (box: Rect, ratio: number): Rect => {
	const width = Math.min(box.width, box.height * ratio);
	const height = width / ratio;
	return rect(box.x + (box.width - width) / 2, box.y + (box.height - height) / 2, width, height);
};
/** centre of a cell of the board */
export const cellCentre = (page: PageLayout, reel: number, row: number) => ({
	x: page.reels.x + (reel + 0.5) * page.cell,
	y: page.reels.y + (row + 0.5) * page.cell,
});
/** the place over one reel */
export const seatOf = ({ lake, cell }: Pick<PageLayout, 'lake' | 'cell'>, reel: number): Rect => rect(lake.x + reel * cell, lake.y, cell, lake.height);

// ── what goes up on the wall ────────────────────────────────────────────────────────────────────────────────────────
/**
 * Its sizes are in game/cabinet.ts, in cells and measured UP from the frame's upper edge. All of it has to stay under the wall's height (LAKE).
 *
 * A cabinet is one piece: every section of it has the same height and the same doors, and it stands on legs, on the frame. The number stands
 * in the middle of its door. In TALLER THAN THE DOOR all six grow together: a slice of body goes in between the frame and the base board for
 * every 1 added, until there are `full` cells of them; from then on the slices are squashed, the door with the number never.
 */

/**
 * How high a figure's ink is, a share of the cell; on a small screen no smaller than `least` px (the page's), as far as its door or
 * label has room for it: `most`, a share of the cell.
 */
const SIZE = { number: [NUMBER.high, NUMBER.most], total: [LABEL.figure, 0.42], tag: [TAG.figure, 0.3] } as const;
/** a phone 320 px wide has no room for more than 17 */
const LEAST = { narrow: 17, usual: 20 } as const;
/** size of the letters that make a figure that high */
export const letters = ({ cell, least }: Pick<PageLayout, 'cell' | 'least'>, what: keyof typeof SIZE) => Math.max(SIZE[what][0] * cell, Math.min(what === 'tag' ? TAG.least : least, SIZE[what][1] * cell)) / FIGURE_INK;
/** height of a figure's ink in letter sizes: a 0 (Josefin Sans 700; the others 0.663 to 0.689) */
export const FIGURE_INK = 0.671;
/** advance of a glyph in letter sizes: the face the figures are written in, and the game's own × */
const ADVANCE: Record<string, number> = { 0: 0.628, 1: 0.344, 2: 0.583, 3: 0.527, 4: 0.553, 5: 0.518, 6: 0.561, 7: 0.503, 8: 0.532, 9: 0.546, ',': 0.205, '.': 0.172, '\u00a0': 0.25, '×': 0.52 };
/** px a figure is wide, with its thin edge and `tracking` px after every glyph (components/InkText.svelte) */
export const figureWidth = (text: string, size: number, tracking = 1) => [...text].reduce((sum, glyph) => sum + (ADVANCE[glyph] ?? 0.6) * size + tracking, size * 0.06);
/** what is free before and after the ink of a glyph, in letter sizes (measured, like ADVANCE) */
const BEARING: Record<string, readonly [number, number]> = { 0: [0.035, 0.035], 1: [0.05, 0.095], 2: [0.035, 0.05], 3: [0.04, 0.06], 4: [0.01, 0.04], 5: [0.04, 0.05], 6: [0.03, 0.03], 7: [0.04, 0.015], 8: [0.015, 0.015], 9: [0.03, 0.015], '×': [0.08, 0.038] };
const freeOf = (text: string) => [BEARING[text[0]]?.[0] ?? 0, BEARING[text[text.length - 1]]?.[1] ?? 0];
/** px a figure's ink is wide, without an edge */
const inkWidth = (text: string, size: number) => figureWidth(text, size, 0) - size * (0.06 + freeOf(text)[0] + freeOf(text)[1]);
/** ... and how far to the right it has to go for its ink to stand in the middle, in letter sizes. A text comes out 0.012 too far to the right */
export const inkShift = (text: string) => (freeOf(text)[1] - freeOf(text)[0]) / 2 - 0.012;
/** how much narrower the number on a door is written: only two wide figures on a door that hangs, and they stay as high as all the others */
export const numberNarrow = (wall: Pick<PageLayout, 'cell' | 'least'>, reel: number, text: string) =>
	Math.min(1, ((WRONG[reel] === 'shut' ? NUMBER.wide : NUMBER.narrow) * wall.cell) / inkWidth(text, letters(wall, 'number')));

type Wall = Pick<PageLayout, 'lake' | 'cell' | 'least'>;
type Span = { from: number; to: number };
/** canvas y of something `up` cells over the frame */
export const wallY = ({ lake, cell }: Pick<PageLayout, 'lake' | 'cell'>, up: number) => lake.y + lake.height - up * cell;
/** the parts of a cabinet from its foot up, in cells. `height`: TALLER THAN THE DOOR's, when it is not the usual one */
export const buildOf = (height: number | null = null) => {
	const { legs, base, top } = height === null ? CABINET : TALL;
	const { frame } = CABINET;
	const stack = height === null ? 0 : Math.max(0, height - TALL.height);
	const foot = legs + base + stack;
	return { legs, base, top, frame, stack, foot, number: foot + frame / 2, height: foot + frame + top };
};
/** how high the cabinet of TALLER THAN THE DOOR stands with these numbers, in cells; `room`: the most it may */
export const growthOf = (numbers: readonly number[], room: number = TALL.height + TALL.full) => Math.min(room, TALL.height + TALL.slice * Math.max(0, Math.max(...numbers) - 1));
/** the label on a cabinet `up` cells high over the reels `from` to `to`, not paid yet: as wide as what is written on it, never wider than its cabinet */
export const labelOf = (wall: Wall, { from, to }: Span, text: string, up: number = CABINET.height): Rect => {
	const { lake, cell } = wall;
	const height = cell * LABEL.height;
	const width = Math.min((to - from + 1) * cell, Math.max(cell * 0.95, inkWidth(text, letters(wall, 'total')) + cell * LABEL.side * 2));
	return rect(lake.x + ((from + to + 1) / 2) * cell - width / 2, wallY(wall, up - LABEL.over) - height, width, height);
};
/** px its figure may take of it, with what is free round its ink */
export const labelRoom = ({ cell }: Pick<Wall, 'cell'>, label: Rect) => label.width - cell * LABEL.rim * 2;
/** ... and once it is paid, or on its way there: larger, from its foot */
export const grownLabel = (box: Rect, scale: number): Rect => rect(box.x - (box.width * (scale - 1)) / 2, box.y - box.height * (scale - 1), box.width * scale, box.height * scale);
/** how wide a slip is from end to end when it hangs over by `degrees` */
export const hungWidth = ({ width, height }: Pick<Rect, 'width' | 'height'>, degrees: number) => {
	const lean = (Math.abs(degrees) * Math.PI) / 180;
	return width * Math.cos(lean) + height * Math.sin(lean);
};
/** the small tag of a stool, before it is turned round its own middle by as much as the seat hangs over: then its lowest corner is at TAG.foot */
export const tagOf = (wall: Wall, reel: number, text: string): Rect => {
	const { lake, cell } = wall;
	const letter = letters(wall, 'tag');
	const height = letter * FIGURE_INK + cell * TAG.rim * 2;
	const lean = (STOOL.lean * Math.PI) / 180;
	const most = ((OUTLINE.width - TAG.spare) * cell - height * Math.sin(lean)) / Math.cos(lean);
	const width = Math.min(most, figureWidth(text, letter, 0) + cell * TAG.rim * 2);
	const high = height * Math.cos(lean) + width * Math.sin(lean);
	return rect(lake.x + (reel + 0.5) * cell - width / 2, wallY(wall, TAG.foot) - (high + height) / 2, width, height);
};
/** how much narrower than usual its figure is written, without a px between two glyphs: where it has to be, it comes nearer to the edges */
export const tagNarrow = (wall: Pick<Wall, 'cell' | 'least'>, tag: Rect, text: string) => Math.min(1, (tag.width - wall.cell * TAG.rim * 0.8) / figureWidth(text, letters(wall, 'tag'), 0));
/** how much larger it is once it is paid: as far as its place goes */
export const tagPaid = ({ cell }: Pick<Wall, 'cell'>, tag: Rect) => Math.min(TAG.paid, (OUTLINE.width * cell) / hungWidth(tag, STOOL.lean));
/** the place beside a label, on the side with more room. `free`: the reels it may stand over, those up to the next thing on the wall; `most`: cells */
const sideOf = (wall: Wall, label: Rect, free: Span = { from: 0, to: REELS - 1 }, most: number): Rect => {
	const { lake, cell } = wall;
	const paid = grownLabel(label, LABEL.paid);
	const gap = cell * 0.04;
	const left = paid.x - lake.x - free.from * cell;
	const right = lake.x + (free.to + 1) * cell - paid.x - paid.width;
	const width = Math.min(cell * most, Math.max(left, right) - gap);
	// as much on either side: on the right, where no leg stands on the top board
	return rect(right >= left - 0.5 ? paid.x + paid.width + gap : paid.x - gap - width, label.y, width, label.height);
};
/** that place for a line about the cabinet. Where there is less room than its letters need it goes higher, over the stools and the
 *  outlines: `clear`, the reels up to the next cabinet. With no room there either it is written smaller, down to `enough` of its
 *  size; null when even that is too wide */
export const lineBeside = (wall: Wall, label: Rect, words: string, free?: Span, clear = free, enough: number = LINE.enough): Rect | null => {
	const letter = lineLetters(wall);
	const wide = lineWidth(words, letter);
	const next = sideOf(wall, label, free, wide / wall.cell);
	// a label on a small phone is lower than two rows of letters: the paper stands on the same line and reaches higher, as far as the page goes
	const tall = Math.max(next.height, Math.min(LINE.high * letter, next.y + next.height - wall.lake.y));
	const beside = { ...next, y: next.y + next.height - tall, height: tall };
	const above = sideOf(wall, label, clear, wide / wall.cell);
	const foot = wallY(wall, LINE.foot);
	const height = Math.min(LINE.high * letter, foot - wall.lake.y);
	const raised = height >= LINE.low * letter ? { ...above, y: foot - height, height } : beside;
	return [beside, raised].find((box) => box.width >= wide * 0.99) ?? [beside, raised].find((box) => box.width >= wide * enough) ?? null;
};

/** a short line on the wall, on two rows: how large its letters are, how high the slip under them is and how much wider than the words
 *  (the edge round the letters, and paper on either side), in letter sizes. On a phone 12 px, as much as anything else there is to read.
 *  `foot`: cells over the frame, over the outlines and over what is stuck on a stool */
export const LINE = { size: 0.2, least: 12, high: 2.45, low: 2.15, edge: 0.06, air: 0.42, enough: 0.84, foot: CABINET.outline + 0.08 } as const;
export const lineWidth = (words: string, letter: number) => Math.max(...words.split('\n').map((row) => wordsWidth(row, letter))) + (LINE.edge + LINE.air) * letter;
export const lineLetters = ({ cell }: Pick<PageLayout, 'cell'>) => Math.max(LINE.size * cell, Math.min(LINE.least, LINE.size * 1.3 * cell));
/** the letters on such a slip: smaller where the page ends just over the stools */
export const lineSize = (wall: Pick<PageLayout, 'cell'>, slip: Rect) => Math.min(lineLetters(wall), slip.height / LINE.low);
/**
 * What names the maximum win when a total says more than the round can pay. WIN takes less than that label, and a player has to be told why: so
 * this one always has a place, and is never written smaller than `least` px on any screen. `size`: px of its letters where the wall's own lines
 * are smaller than that; `high`: its paper on one row, in letter sizes, and `gap` px between that and the bar or the lead.
 */
export const NOTE = { least: 11.5, size: 12, high: 1.3, gap: 1 } as const;
/** its place: beside the label (two rows: the words, the figure), and where the words have no room there on one row right over WIN on the bar,
 *  on the lower edge of the frame, and beside the lead. One of the two, never both. `win`: where WIN is, and the upper edge of the bar there (game/barSpots.svelte.ts) */
export const maximumAt = (wall: Wall & Pick<PageLayout, 'lead' | 'behind'>, label: Rect, rows: readonly string[], win: { x: number; top: number }, free?: Span, clear?: Span): { box: Rect; rows: 1 | 2; letter: number } => {
	const own = lineLetters(wall);
	const beside = own < NOTE.least ? null : lineBeside(wall, label, rows.join('\n'), free, clear, Math.max(LINE.enough, Math.min(1, NOTE.size / own)));
	if (beside) return { box: beside, rows: 2, letter: lineSize(wall, beside) };
	const letter = Math.max(NOTE.size, own);
	const [width, height] = [lineWidth(rows.join(' '), letter), letter * NOTE.high];
	const from = wall.lead && !wall.behind ? wall.lead.x + wall.lead.width + NOTE.gap : 0;
	return { box: rect(Math.max(from, win.x - width / 2), win.top - NOTE.gap - height, width, height), rows: 1, letter };
};

/** over an empty place, or over a `stool`, which has nothing beside it: twice as much room. `away`: 1 or -1, a step to that side: a + stands on the other */
export const lineOver = (wall: Wall, reel: number, words: string, stool = false, away = 0): Rect => {
	const { lake, cell } = wall;
	const letter = lineLetters(wall);
	const width = Math.min(cell * (stool ? 2.16 : 1.08), lineWidth(words, letter));
	const foot = wallY(wall, LINE.foot);
	const height = Math.min(LINE.high * letter, foot - lake.y);
	const x = lake.x + (reel + 0.5 + away * 0.12) * cell - width / 2;
	return rect(Math.max(lake.x, Math.min(lake.x + lake.width - width, x)), foot - height, width, height);
};

const platesIn = (scene: Scene, box: Rect): Pick<PageLayout, 'spins'> => ({ spins: scene === 'mg' ? null : fitInto(box, PLATE) });
/** the lead in its place: on its floor, in the middle, as large as it fits. `door`: px from the page's left edge that the neighbour keeps clear of, whatever she does */
const standIn = (box: Rect, tallest: number, door = 0): Rect & { foot: number } => {
	const height = Math.min(box.height, box.width / FIGURE, tallest);
	const width = height * FIGURE;
	const { wide, acts } = BEHIND.neighbour;
	const x = Math.max(box.x + (box.width - width) / 2, door && door + FREE.door + (wide / 2 + acts.left) * height - width / 2);
	return { ...rect(x, box.y + box.height - height, width, height), foot: x + width / 2 };
};

/** the lead behind the low wall whose top edge is at `top`: its head just under the clock, or lower where it would come too near to `next` */
const standBehind = (who: keyof typeof BEHIND, top: number, clockBottom: number, next = Infinity) => {
	const { wide, head, rail, lift, sway, inset } = BEHIND[who];
	const highest = clockBottom + FREE.clock;
	const height = Math.min((top - highest) / (head - rail + lift), (next - FREE.aside - FREE.edge) / (wide + sway));
	const feet = top + rail * height;
	const shown = rect(FREE.edge + inset * height, feet - head * height, wide * height, top - feet + head * height);
	return { shown, highest, lift: lift * height, lead: { ...rect(shown.x, feet - height, shown.width, height), foot: shown.x + shown.width / 2 } };
};

const ALL: Travel = { left: 1, right: 1, up: 1, down: 1 };
/** ... behind the low wall: what the acts leave free of the room there is, in quarters (a tenth of a step is only a tremble). The neighbour's board stands on the rail: she does not go down at all */
const travelIn = (who: keyof typeof BEHIND, { shown, room }: Pick<Behind, 'shown' | 'room'>, height: number): Travel => {
	const { acts, hop } = BEHIND[who];
	const free = { left: shown.x - room.x, right: room.x + room.width - shown.x - shown.width, up: shown.y - room.y };
	const given = (side: keyof typeof free) => (hop[side] ? Math.max(0, Math.min(1, Math.floor((4 * (free[side] / height - acts[side])) / hop[side]) / 4)) : 1);
	return { left: given('left'), right: given('right'), up: given('up'), down: hop.down ? 0 : 1 };
};

/** `boost`: how much taller than usual the bet bar stands (mummyBarGeometry barBoost, small pop-out windows) */
export const pageLayout = ({ width: W, height: H }: { width: number; height: number }, scene: Scene = 'mg', boost = 1): PageLayout => {
	const font = Math.round(Math.min(24, Math.max(14, H * 0.055)));
	const clockBottom = 7 + font * 1.1;
	const nameWidth = 20 + (300 * font) / 24;
	const least = W < 360 ? LEAST.narrow : LEAST.usual;
	/** `top`: where the wall begins */
	const board = (cell: number, frameX: number, top: number, bandX: number) => {
		const band = { x: bandX * cell, y: bandX * 1.25 * cell };
		const frame = rect(frameX, top + LAKE * cell, REELS * cell + band.x * 2, ROWS * cell + band.y * 2);
		return {
			cell,
			band,
			frame,
			lake: rect(frameX + band.x, top, REELS * cell, LAKE * cell),
			reels: rect(frameX + band.x, frame.y + band.y, REELS * cell, ROWS * cell),
		};
	};

	// ── landscape ────────────────────────────────────────────────────────────────────────────────────────────────
	if (W >= H) {
		const std = Math.min(W / 1920, H / 1080);
		const barTop = H - 180 * std * boost;
		const avail = barTop - 8 * std;
		const BAND = 0.2;
		const high = LAKE + ROWS + BAND * 2.5;
		const wide = REELS + BAND * 2;
		// the margins are at least 1.6 cells wide
		const cell = Math.min(avail / high, W / (wide + 3.2));
		const page = board(cell, (W - wide * cell) / 2, (avail - high * cell) / 2 + 4 * std, BAND);
		const { frame, lake } = page;
		const side = frame.x;
		const bottom = frame.y + frame.height;
		const gap = 0.12 * cell;
		// a pop-out window is too small for a logo anyone could read
		const tiny = W < 480;
		const right = rect(frame.x + frame.width + gap, lake.y, side - gap * 2, bottom - lake.y);
		const logo = tiny ? null : fitInto(rect(right.x, right.y, right.width, 1.2 * cell), LOGO);
		const under = logo ? logo.y + logo.height + gap : right.y;
		const plates = rect(right.x, under, right.width, Math.min(bottom - under, 2.4 * cell));
		const left = rect(gap, Math.max(lake.y, clockBottom + 4), side - gap * 2, 0);
		left.height = bottom - left.y;
		return {
			kind: 'spread',
			...page,
			barTop,
			lead: standIn(left, 0.62 * H, scene === 'hold' ? nightDoor({ width: W, height: H }) : 0),
			travel: ALL,
			behind: null,
			logo,
			...platesIn(scene, plates),
			clock: { font, bottom: clockBottom, name: !logo && (nameWidth < side || clockBottom + 4 < lake.y) },
			least,
		};
	}

	// ── portrait ─────────────────────────────────────────────────────────────────────────────────────────────────
	const std = Math.min(W / 1080, H / 1920);
	/** how far down the board may come: the WIN plate stands under it */
	const lowest = H - 440 * std - 8;
	const TOP = 34;
	const GAP = 5;
	const BAND = 0.2;
	const wide = (W * 0.975) / (REELS + BAND * 2);
	const high = (cell: number) => (LAKE + ROWS + BAND * 2.5) * cell;
	const room = lowest - TOP - high(wide) - GAP;
	if (room >= 1.35 * wide) {
		const cell = wide;
		const strip = Math.min(room, 3 * cell);
		// what is left is shared out: over the strip, and between the board and the bar
		const spare = (room - strip) / 2;
		const y = TOP + spare;
		const page = board(cell, (W - (REELS + BAND * 2) * cell) / 2, y + strip + GAP, BAND);
		const railFoot = page.lake.y - LOW.gap * cell;
		const rail = rect(0, railFoot - LOW.rail * cell, W, LOW.rail * cell);
		// the logo's place is measured beside him, clear of the wrench he holds up, and the plate hangs in the same one: where that is narrow she is
		// a little smaller
		const { shown: from, lead: him } = standBehind('host', rail.y, clockBottom);
		const left = from.x + from.width + FREE.aside;
		const clear = left + BEHIND.host.acts.right * him.height;
		const width = Math.min(fitInto(rect(0, 0, W * 0.66 - 8, strip), LOGO).width * FREE.logo, W - FREE.edge - clear);
		const height = width / LOGO;
		const beside = rect(Math.max(clear, (left + W - FREE.edge - width) / 2), (clockBottom + rail.y - height) / 2 + FREE.down, width, height);
		const plates = platesIn(scene, beside);
		const { shown, highest, lift, lead } = scene === 'mg' ? standBehind('host', rail.y, clockBottom) : standBehind('neighbour', rail.y, clockBottom, beside.x);
		const behind = { rail, shown, room: rect(0, highest, (plates.spins ?? beside).x - FREE.aside, rail.y - highest), lift };
		return {
			kind: 'column',
			...page,
			barTop: null,
			lead,
			travel: travelIn(scene === 'mg' ? 'host' : 'neighbour', behind, lead.height),
			behind,
			logo: scene === 'mg' ? beside : null,
			...plates,
			clock: { font, bottom: clockBottom, name: false },
			least,
		};
	}
	const top = Math.max(TOP, 0.5 * wide);
	const cell = wide * Math.min(1, (lowest - top - GAP) / high(wide));
	const over = lowest - top - GAP - high(cell);
	// height left over makes the top line a line for the logo first; then half of it goes over the wall
	const line = top + Math.min(over, Math.max(0, 1.35 * cell - top));
	const page = board(cell, (W - (REELS + BAND * 2) * cell) / 2, line + GAP + (over - (line - top)) / 2, BAND);
	const clockWidth = 20 + (76 * font) / 24;
	const lineBox = rect(clockWidth, 3, W - clockWidth - 8, line - 4);
	const logoFits = line >= 44;
	return {
		kind: 'strip',
		...page,
		barTop: null,
		lead: null,
		travel: ALL,
		behind: null,
		logo: scene === 'mg' && logoFits ? fitInto(lineBox, LOGO) : null,
		...platesIn(scene, lineBox),
		clock: { font, bottom: clockBottom, name: scene === 'mg' && !logoFits && nameWidth < W },
		least,
	};
};
