import { CAST_APART, CAST_BEASTS, CAST_RIGS } from './castRigs';

/**
 * Where everything on the page stands, in CANVAS pixels: the board in the middle, the lead in the left margin, the six
 * beasts in the right one, the logo and the plates. One pure function; every layer asks it (stateGameDerived.page()), so
 * the board, the beasts, the projectiles between them and the plates can never disagree about a place.
 *
 *   spread   landscape. Left margin: the lead, about half the window high; in a feature the plates above the head.
 *            Right margin: the logo, under it the beasts, two columns by three rows (bosses on top).
 *   column   tall phones. Over the board: a line for the clock, a strip for the logo or the plates, then the lead on the
 *            left and the beasts three by two on the right.
 *   strip    short phones and tablets held upright. Over the board: one line (clock, logo or plates) and the beasts in
 *            one row of six. There is no room for the lead.
 *
 * GILT TRIP has no beasts: their place holds the big multiplier, and under it the ladder of pages where its rungs can be
 * read, a strip with the next page's multiplier where they cannot.
 *
 * The beasts are as large as they can be while NOTHING they ever do leaves their place: castRigs.ts has how far each of them
 * reaches, in all its clips and looks. Those of one row share a scale, and a
 * row that needs less width may be ROW_MORE larger. A clip in which one walks in is the only exception. The lead has
 * rules of its own (leadIn).
 *
 * The board is sized by BOTH the height over the bar and the width the margins leave. Plain node loads this file
 * (design/check_margin_layout.mjs).
 */
export type Rect = { x: number; y: number; width: number; height: number };
export type Scene = 'mg' | 'headcount' | 'gilt';
export type PageKind = 'spread' | 'column' | 'strip';
/** a beast on its floor: the middle between its feet, and px to a unit of its rig */
export type Body = { x: number; foot: number; k: number };
export type PageLayout = {
	kind: PageKind;
	/** one cell of the board */
	cell: number;
	/** the 7 x 5 cells */
	reels: Rect;
	/** the frame's painted band round them, and its outer edge */
	band: { x: number; y: number };
	frame: Rect;
	/** landscape: where the bet bar's strip begins; null on an upright page */
	barTop: number | null;
	/** by slot: 0 DRAGON 1 HARE 2 CAT 3 SNAIL 4 LION 5 OWL. Empty in GILT TRIP */
	beasts: Rect[];
	/** by slot: the figures in those places */
	bodies: Body[];
	/** the whole of the beasts' place (in GILT TRIP: the multiplier's, with the ladder or the strip under it) */
	margin: Rect;
	/** a stroke for every beast that has fallen in this spin; null where nothing is left for it */
	tally: Rect | null;
	/** the standing figure, and the middle between its feet; null where there is no room for one */
	lead: (Rect & { foot: number }) | null;
	logo: Rect | null;
	/** the multiplier and the spin count: where they stand while a feature runs */
	multiplier: Rect | null;
	spins: Rect | null;
	/** GILT TRIP: one of the two under its multiplier, neither where both would be too small to read */
	ladder: Rect | null;
	strip: Rect | null;
	/** a sum over the finished board: GILT TRIP's raw win and what it is multiplied to */
	sum: Rect;
	/** the clock's line at the top left; `name`: the game's name fits beside it and no logo says it already */
	clock: { font: number; bottom: number; name: boolean };
};

const REELS = 7;
const ROWS = 5;
/** width : height of a plate's canvas (headcount/plate, gilt/plate, hud/fs_plate are all close to it) */
const PLATE = 3.24;
const LOGO = 1200 / 450;
/** hud/title_plate */
const SUM_PLATE = 1078 / 364;
/** gilt/strip */
const STRIP = 260 / 56;
/** the ladder's rungs can be read from here on */
const LADDER = 320;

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

/** the line under a beast that holds its health: as high as the symbol at its left. What is over it is the beast's own */
export const healthLine = (box: Rect) => Math.min(box.height * 0.26, box.width * 0.3);
const rigOf = (slot: number) => CAST_RIGS[CAST_BEASTS[slot]];
/** a boss's chin, and the lower edge of its crown: units over the floor */
const CHIN = 480;
const CROWN = 850;
/** a plate that is lower than this cannot be read, px */
const READABLE = 21.6;
/** a beast's own piece of its row: up to where one of its neighbours can ever be, or the page of the board or the canvas ends */
export const zoneOf = ({ bodies, beasts, frame }: PageLayout, slot: number, canvasWidth: number) => {
	const { foot } = bodies[slot];
	const mates = bodies.map((body, other) => ({ ...body, reach: rigOf(other).reach })).filter((body, other) => other !== slot && Math.abs(body.foot - foot) < 1);
	const box = beasts[slot];
	/** where the row begins */
	const start = (box.x >= frame.x + frame.width ? frame.x + frame.width : 0) + 2;
	const x0 = Math.max(start, ...mates.filter(({ x }) => x < bodies[slot].x).map(({ x, k, reach }) => x + reach[2] * k));
	const x1 = Math.min(canvasWidth - 2, ...mates.filter(({ x }) => x > bodies[slot].x).map(({ x, k, reach }) => x + reach[0] * k));
	return { x0, x1, start };
};
/** the one a group is thrown at steps forward and is this much larger, at the most ... */
const NEAR = 1.26;
/**
 * ... and at the most so much that it stays under the health of the row over it, inside the window, and off the inner part of
 * the board's frame (as the lead does: STAND.into). It only breathes while it stands there; the blow throws it back.
 */
export const nearOf = ({ bodies, beasts, frame, band, kind }: PageLayout, slot: number, canvasWidth: number) => {
	const { x, foot, k } = bodies[slot];
	const [left, top, right] = rigOf(slot).idle!;
	const sides = (kind === 'spread' ? x - (frame.x + frame.width - STAND.into * band.x) : x - 2) / (-left * k);
	const lines = beasts.map((box) => box.y + box.height).filter((low) => low < foot - healthLine(beasts[slot]));
	const over = (foot - Math.max(0, ...lines) - 1) / (-top * k);
	return Math.max(1, Math.min(NEAR, sides, (canvasWidth - 2 - x) / (right * k), over));
};
/** how large a burst round `at` can be without a drop of it on a symbol: its drawings fill their square but for a hundredth */
export const blastOf = ({ frame, band, kind }: PageLayout, at: { x: number; y: number }) =>
	(2 / 0.98) * (kind === 'spread' ? at.x - (frame.x + frame.width - band.x) : frame.y + band.y - at.y);
/**
 * Where the LION or the OWL holds out its prize: before its own belly, under its face, in its own piece of the row; the
 * better the mark (1 to 3) the larger. Everybody's face and health, its neighbours, the logo, the plates and the board stay
 * in sight. In a small window the plate is as small as it can be read, a little wider than that piece, and where even that
 * would hide the face it hangs over it, before the crown.
 */
export const bossSign = (page: PageLayout, slot: number, mark: number, ratio: number, canvasWidth: number): Rect => {
	const { x, foot, k } = page.bodies[slot];
	const { x0, x1, start } = zoneOf(page, slot, canvasWidth);
	const h = Math.max(READABLE, (Math.min(x1 - x0, CHIN * k * ratio) / ratio) * (0.8 + mark / 15));
	const w = h * ratio;
	const spare = Math.max(0, x1 - x0 - w) / 2;
	const middle = Math.min(Math.max(x, (x0 + x1) / 2 - spare), (x0 + x1) / 2 + spare);
	return rect(Math.max(start, Math.min(middle, canvasWidth - 2 - w / 2) - w / 2), foot - (h > CHIN * k ? CROWN * k : 0) - h, w, h);
};

/** the top of the crown of a boss that only breathes, or of anybody's head */
export const crownOf = ({ foot, k }: Body, slot: number) => foot + (rigOf(slot).idle?.[1] ?? 0) * k;
/** the slip of the strokes for the fallen is this much higher than they are (components/Beasts.svelte) */
export const TALLY_SLIP = 1.24;
/** how high they are over the crowns of the bosses: as much lower as leaves room for the slips with their prizes (game/beastBox.ts)
 *  under them, if that is still high enough to count them */
const overCrowns = (room: number, cell: number) => {
	const left = (room - Math.max(14.5, 0.12 * cell)) / ((1 + TALLY_SLIP) / 2);
	return left < 0.13 * cell ? 0.26 * cell : Math.min(left, 0.26 * cell);
};

/**
 * The beasts on the floors of their places. `rows`: slots that stand side by side, left to right, which is always one after
 * the other (CAST_APART); `from`, `to`: what is between the things at either side of them.
 */
const ROW_MORE = 1.28;
/** ... and is still drawn sharp at two device px to one (castRigs' atlases have 0.35 px to the unit; design/check_cast.mjs) */
const ROW_SHARP = 0.175;
/** ... as long as the health it loses (beastBox.ts: 0.24 of its size, 15 px at the least) goes over the highest brow and stays in its place */
const underNumber = (room: number, deep: number) => Math.min((room - 16.5) / (850 + deep), (room - 0.5) / (1090 + deep));
const stand = (beasts: Rect[], rows: number[][], from: number, to: number): Body[] => {
	const left = (slot: number) => -rigOf(slot).reach[0];
	const right = (slot: number) => rigOf(slot).reach[2];
	const ways = rows.map((row) => row.slice(1).map((slot) => CAST_APART[slot - 1]));
	const units = rows.map((row, i) => left(row[0]) + ways[i].reduce((sum, way) => sum + way, 0) + right(row[row.length - 1]));
	const deep = Math.max(...beasts.map((_, slot) => rigOf(slot).reach[3]));
	const ks = rows.map((row, i) => Math.min((to - from) / units[i], ...row.map((slot) => (beasts[slot].height - healthLine(beasts[slot])) / (deep - rigOf(slot).reach[1]))));
	const least = Math.min(...ks);
	const bodies: Body[] = [];
	rows.forEach((row, i) => {
		const k = Math.max(least, Math.min(ks[i], least * ROW_MORE, ROW_SHARP, ...row.map((slot) => underNumber(beasts[slot].height - healthLine(beasts[slot]), deep))));
		const spare = to - from - units[i] * k;
		/** as far to the left as it can stand, and as the one before it lets it */
		let first = from + left(row[0]) * k;
		let next = -Infinity;
		row.forEach((slot, n) => {
			const box = beasts[slot];
			// over the middle of its health, or as near to that as the others let it
			const x = Math.min(Math.max(box.x + box.width / 2, first, next), first + spare);
			bodies[slot] = { x, foot: box.y + box.height - healthLine(box) - deep * k, k };
			const way = (ways[i][n] ?? 0) * k;
			next = x + way;
			first += way;
		});
	});
	return bodies;
};

/**
 * How large the lead stands, and where. Three sorts of what it does (castRigs.ts: `still`, `often`, `rare`; which clip is which:
 * design/cast_rig.mjs SORTS), each with its own limits:
 *   still   breathing, fidgeting, getting ready: whole on the page, and STAND.clear px clear of the board's frame;
 *   often   its work in every round (throw, flick, stamp, slash ...): may come over the outer STAND.into of the frame's band, never
 *           over a symbol; the edge of the window cuts nothing off it;
 *   rare    scared, a big win, a feature won, a beast fallen: the edge of the window may cut STAND.rare of its height off it.
 * Upright there is a beast at its right: nothing it does touches one that only breathes; the edge may cut as much off its work.
 *
 * It is as large as these let it be, up to half the window's height. So the rigs decide: 331 px at 1440 x 900 and 476 px at
 * 1920 x 1080 are the knight's hands, the near one up at his face in `scared` (left) and the far one held out in `ready` (right);
 * the scribe is a pixel larger, her veil in `win_big` (left) and the quill in `idle_fidget` (right). Whoever makes one of these
 * four reach further makes the lead smaller at every window. design/check_margin_layout.mjs holds the limits and the sizes.
 */
export const STAND = { clear: 3, into: 0.6, rare: 0.02 } as const;
/** `clear`: what is still ends here; `reach`: what moves ends here; `cut`: how much of its height the edge may take off its work */
const leadIn = (scene: Scene, bottom: number, tallest: number, room: { clear: number; reach: number; cut: number }) => {
	const { box, still, often, rare } = CAST_RIGS[scene === 'mg' ? 'knight' : 'scribe'];
	const tall = -box[1];
	// from the middle between its feet, in heights
	const left = [still![0], often![0] + room.cut * tall, rare![0] + STAND.rare * tall].map((x) => -x / tall);
	const right = [[still![2], room.clear], [often![2], room.reach], [rare![2], room.reach]].map(([x, end]) => ({ x: x / tall, end }));
	const l = Math.max(...left);
	const h = Math.min(tallest, ...right.map(({ x, end }) => end / (l + x)));
	const k = h / tall;
	// in the middle of its margin, or as near to that as the limits let it
	const foot = Math.min(Math.max(room.clear / 2, l * h), ...right.map(({ x, end }) => end - x * h));
	return { ...rect(foot + box[0] * k, bottom - h, (box[2] - box[0]) * k, h), foot };
};

/** the middle of the board, a plate of three quarters its width: the board has nothing left to do when a sum is shown */
const sumOver = (reels: Rect) => fitInto(rect(reels.x + reels.width / 8, reels.y, reels.width * 0.75, reels.height), SUM_PLATE);
/** two plates one over the other or side by side, whichever makes them larger; the first one gets the first place */
const pair = (box: Rect, gap: number): [Rect, Rect] => {
	const stacked = Math.min(box.width, ((box.height - gap) / 2) * PLATE);
	const beside = Math.min((box.width - gap) / 2, box.height * PLATE);
	if (stacked >= beside) {
		const height = stacked / PLATE;
		const top = box.y + (box.height - height * 2 - gap) / 2;
		const x = box.x + (box.width - stacked) / 2;
		return [rect(x, top, stacked, height), rect(x, top + height + gap, stacked, height)];
	}
	const height = beside / PLATE;
	const y = box.y + (box.height - height) / 2;
	const x = box.x + (box.width - beside * 2 - gap) / 2;
	return [rect(x, y, beside, height), rect(x + beside + gap, y, beside, height)];
};
/** the big multiplier with the ladder of pages under it, or with the strip, or alone in the middle */
const gilder = (box: Rect, gap: number): Pick<PageLayout, 'multiplier' | 'ladder' | 'strip'> => {
	const over = (width: number, under: number) => {
		const height = width / PLATE;
		return rect(box.x + (box.width - width) / 2, box.y + (box.height - height - under) / 2, width, height);
	};
	const width = Math.min(box.width, box.height * 0.4 * PLATE);
	const rest = box.height - width / PLATE - gap;
	if (rest >= LADDER) return { multiplier: over(width, rest + gap), ladder: rect(box.x, box.y + box.height - rest, box.width, rest), strip: null };
	// the strip is 0.86 of the plate's width
	const narrower = Math.min(box.width, (box.height - gap) / (1 / PLATE + 0.86 / STRIP));
	const height = (narrower * 0.86) / STRIP;
	if (height < 18) return { multiplier: over(width, 0), ladder: null, strip: null };
	const multiplier = over(narrower, gap + height);
	return { multiplier, ladder: null, strip: rect(box.x + (box.width - narrower * 0.86) / 2, multiplier.y + multiplier.height + gap, narrower * 0.86, height) };
};

/** the pages' plate of GILT TRIP in the line over it: the multiplier is the larger of the two */
const pagesIn = (box: Rect, multiplier: Rect | null) => {
	const width = Math.min(box.width, (multiplier?.width ?? box.width) * 0.8);
	return fitInto(rect(box.x + (box.width - width) / 2, box.y, width, box.height), PLATE);
};

/** `boost`: how much taller than usual the bet bar stands (mummyBarGeometry barBoost, small pop-out windows) */
export const pageLayout = ({ width: W, height: H }: { width: number; height: number }, scene: Scene = 'mg', boost = 1): PageLayout => {
	const font = Math.round(Math.min(24, Math.max(14, H * 0.055)));
	const clockBottom = 7 + font * 1.1;
	const nameWidth = 20 + (300 * font) / 24;
	const board = (cell: number, frameX: number, frameY: number, bandX: number) => {
		const band = { x: bandX * cell, y: bandX * 1.25 * cell };
		return {
			cell,
			band,
			frame: rect(frameX, frameY, REELS * cell + band.x * 2, ROWS * cell + band.y * 2),
			reels: rect(frameX + band.x, frameY + band.y, REELS * cell, ROWS * cell),
		};
	};

	// ── landscape ────────────────────────────────────────────────────────────────────────────────────────────────
	if (W >= H) {
		const std = Math.min(W / 1920, H / 1080);
		const barTop = H - 180 * std * boost;
		const avail = barTop - 8 * std;
		// 7 cells and the band; two columns of beasts of 0.94 cell and their gaps on either side
		const cell = Math.min(avail / (ROWS + 0.625), W / (REELS + 0.5 + 2 * (2 * 0.94 + 0.18)));
		const height = (ROWS + 0.625) * cell;
		const page = board(cell, (W - (REELS + 0.5) * cell) / 2, (avail - height) / 2 + 4 * std, 0.25);
		const { frame } = page;
		const side = frame.x;
		const bottom = frame.y + frame.height;
		const gap = 0.08 * cell;
		// a pop-out window is too small for a logo anyone could read: the beasts take its place
		const tiny = W < 480;
		const top = frame.y + (tiny ? 0 : 0.95 * cell);
		const rowH = (bottom - top) / 3;
		const colW = Math.min((side - gap * 3) / 2, rowH * 1.3);
		/** over the heads of the bosses */
		const air = rowH - Math.min(colW * 1.04, rowH * 0.79) - rowH * 0.2;
		// where the strokes for the fallen find no room over the heads, the logo leaves it beside itself
		const logo = tiny ? null : fitInto(rect(frame.x + frame.width + gap, frame.y, side - gap * 2 - (air < 0.16 * cell ? 0.82 * cell : 0), 0.87 * cell), LOGO);
		const block = rect(frame.x + frame.width + (side - colW * 2 - gap) / 2, top, colW * 2 + gap, bottom - top);
		// bosses on top, CAT and SNAIL under them, DRAGON and HARE at the bottom
		const at = [[0, 2], [1, 2], [0, 1], [1, 1], [0, 0], [1, 0]];
		const beasts = at.map(([col, row]) => rect(block.x + col * (colW + gap), top + row * rowH, colW, rowH));
		const lead = tiny && scene !== 'mg' ? null : leadIn(scene, bottom, 0.5 * H, { clear: side - STAND.clear, reach: side + STAND.into * page.band.x, cut: 0 });
		const plates = rect(gap * 1.5, Math.max(frame.y, clockBottom + 4), side - gap * 3, 0);
		plates.height = (lead ? lead.y - Math.max(gap, lead.height * 0.05) : bottom) - plates.y;
		// the multiplier is the lower one: the scribe's quill knocks at it from under it
		const [second, first] = pair(plates, gap * 1.5);
		const down = lead ? Math.max(0, Math.min(plates.y + plates.height - first.y - first.height, lead.y - lead.height * 0.166 - first.y - first.height)) : 0;
		for (const plate of [first, second]) plate.y += down;
		const gilt = gilder(block, gap * 2);
		// beside the logo, or over the heads of the bosses, in the middle between the two
		const bodies = stand(beasts, [[4, 5], [2, 3], [0, 1]], frame.x + frame.width + 2, W - 2);
		const free = logo ? frame.x + frame.width + side - gap - (logo.x + logo.width) : 0;
		const tally = logo && free >= 0.8 * cell ? rect(logo.x + logo.width + gap, logo.y + logo.height * 0.3, free - gap, logo.height * 0.4) : air >= 0.16 * cell ? rect(block.x + colW * 0.5, top, block.width - colW, overCrowns(Math.min(...[4, 5].map((slot) => crownOf(bodies[slot], slot) - top)), cell)) : null;
		return {
			kind: 'spread',
			...page,
			barTop,
			beasts: scene === 'gilt' ? [] : beasts,
			bodies: scene === 'gilt' ? [] : bodies,
			margin: block,
			tally: scene === 'gilt' ? null : tally,
			lead,
			logo,
			multiplier: scene === 'headcount' ? first : scene === 'gilt' ? gilt.multiplier : null,
			spins: scene === 'headcount' ? second : scene === 'gilt' ? fitInto(plates, PLATE) : null,
			ladder: scene === 'gilt' ? gilt.ladder : null,
			strip: scene === 'gilt' ? gilt.strip : null,
			sum: sumOver(page.reels),
			clock: { font, bottom: clockBottom, name: nameWidth < side || clockBottom + 4 < frame.y },
		};
	}

	// ── portrait ─────────────────────────────────────────────────────────────────────────────────────────────────
	const std = Math.min(W / 1080, H / 1920);
	/** how far down the board may come: the WIN plate stands under it */
	const lowest = H - 440 * std - 8;
	const TOP = 34;
	const GAP = 5;
	const wide = (W * 0.975) / (REELS + 0.4);
	const boardH = (cell: number) => (ROWS + 0.5) * cell;
	const room = lowest - TOP - boardH(wide) - GAP * 2;
	if (room >= 4 * wide) {
		const cell = wide;
		const rowH = Math.min((room - 0.9 * cell) / 2, 2.25 * cell);
		const strip = Math.min(1.35 * cell, room - rowH * 2);
		// what is left is shared out: over the strip, and between the board and the bar
		const line = Math.min(0.3 * cell, room - rowH * 2 - strip);
		const spare = (room - rowH * 2 - strip - line) / 2;
		const stripBox = rect(8, TOP + spare, W - 16, strip);
		const y = stripBox.y + strip + GAP + line;
		const heroW = W * 0.285;
		const colW = (W - heroW - 10) / 3;
		const block = rect(heroW + 5, y, colW * 3, rowH * 2);
		// the hard ones on top: SNAIL, LION, OWL over DRAGON, HARE, CAT
		const beasts = [[0, 1], [1, 1], [2, 1], [0, 0], [1, 0], [2, 0]].map(([col, row]) => rect(block.x + col * colW, y + row * rowH, colW, rowH));
		const page = board(cell, (W - (REELS + 0.4) * cell) / 2, y + rowH * 2 + GAP, 0.2);
		const [first, second] = pair(stripBox, GAP * 2);
		const gilt = gilder(block, GAP * 2);
		const bodies = stand(beasts, [[3, 4, 5], [0, 1, 2]], heroW + 2, W - 2);
		/** where the beasts begin while they only breathe; the lead is as large in GILT TRIP, where there are none */
		const beside = Math.min(block.x, ...bodies.map(({ x, k }, slot) => x + rigOf(slot).idle![0] * k));
		return {
			kind: 'column',
			...page,
			barTop: null,
			beasts: scene === 'gilt' ? [] : beasts,
			bodies: scene === 'gilt' ? [] : bodies,
			margin: block,
			tally: scene === 'gilt' || line < 9 ? null : rect(block.x, stripBox.y + strip + GAP / 2, block.width, line),
			lead: leadIn(scene, y + rowH * 2, rowH * 2, { clear: beside, reach: beside, cut: STAND.rare }),
			logo: scene === 'mg' ? fitInto(stripBox, LOGO) : null,
			multiplier: scene === 'headcount' ? first : scene === 'gilt' ? gilt.multiplier : null,
			spins: scene === 'headcount' ? second : scene === 'gilt' ? pagesIn(stripBox, gilt.multiplier) : null,
			ladder: scene === 'gilt' ? gilt.ladder : null,
			strip: scene === 'gilt' ? gilt.strip : null,
			sum: sumOver(page.reels),
			clock: { font, bottom: clockBottom, name: false },
		};
	}
	const least = Math.max(TOP, 0.55 * wide);
	const cell = wide * Math.min(1, (lowest - least - GAP * 2) / (boardH(wide) + 1.9 * wide));
	const rowH = 1.9 * cell;
	const colW = Math.min((W - 10) / 6, 1.35 * cell);
	// height left over makes the top line a line for the logo first; then half of it goes over the beasts
	const over = lowest - least - GAP * 2 - boardH(cell) - rowH;
	const line = least + Math.min(over, Math.max(0, 1.35 * cell - least));
	const block = rect((W - colW * 6) / 2, line + GAP + (over - (line - least)) / 2, colW * 6, rowH);
	const beasts = [0, 1, 2, 3, 4, 5].map((slot) => rect(block.x + slot * colW, block.y, colW, rowH));
	const page = board(cell, (W - (REELS + 0.4) * cell) / 2, block.y + rowH + GAP, 0.2);
	const clockWidth = 20 + (76 * font) / 24;
	const lineBox = rect(clockWidth, 3, W - clockWidth - 8, line - 4);
	const [first, second] = pair(lineBox, GAP);
	const gilt = gilder(block, GAP * 2);
	const logoFits = line >= 44;
	return {
		kind: 'strip',
		...page,
		barTop: null,
		beasts: scene === 'gilt' ? [] : beasts,
		bodies: scene === 'gilt' ? [] : stand(beasts, [[0, 1, 2, 3, 4, 5]], 2, W - 2),
		margin: block,
		tally: scene === 'gilt' || block.y - line < 12 ? null : rect(block.x, block.y - Math.min(0.3 * cell, block.y - line - 1), block.width, Math.min(0.3 * cell, block.y - line - 1)),
		lead: null,
		logo: scene === 'mg' && logoFits ? fitInto(lineBox, LOGO) : null,
		multiplier: scene === 'headcount' ? first : scene === 'gilt' ? gilt.multiplier : null,
		spins: scene === 'headcount' ? second : scene === 'gilt' ? pagesIn(lineBox, gilt.multiplier) : null,
		ladder: scene === 'gilt' ? gilt.ladder : null,
		strip: scene === 'gilt' ? gilt.strip : null,
		sum: sumOver(page.reels),
		clock: { font, bottom: clockBottom, name: scene === 'mg' && !logoFits && nameWidth < W },
	};
};
