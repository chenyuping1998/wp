/**
 * How large the quill that strikes out is drawn and where its tip stands at the end of each phase. For components/StrikeOut.svelte and
 * strike/quill_long (1280 x 960: the hand on the left half, its sleeve on the right one).
 *
 * `width` is still the width of the HAND'S half (QUILL_ART stays 640 x 960): the sprite is width * 2 wide and
 * width * 1.5 high, anchor (0, 1). Two things hold in every phase: the end of the sleeve is off the page, and while it
 * strikes the whole hand is on it.
 */
export type QuillAim = { x: number; y: number; size: number };
export type QuillPose = { x: number; y: number; turn: number };
export type QuillPlan = { width: number } & Record<'gone' | 'peek' | 'raised' | 'start' | 'stroke', QuillPose>;

/** px that stay free along the edge of the page: beside the word, beside the hand */
const EDGE = 8;
const HAND_EDGE = 3;
/** the hand and the end of its sleeve round the tip, of the hand's width, y downwards; and the far end of the sleeve */
export const HAND = [[0.24, -0.42], [0.3, -0.66], [0.9, -0.66], [0.9, -0.2]] as const;
export const SLEEVE_END = [[2, -1], [2, -0.41]] as const;
/** a point of the picture on the page, from the tip, when the quill leans by `turn` */
export const leant = ([x, y]: readonly [number, number], turn: number) => ({ x: x * Math.cos(turn) - y * Math.sin(turn), y: x * Math.sin(turn) + y * Math.cos(turn) });
const reachAt = (turn: number) => Math.max(...HAND.map((point) => leant(point, turn).x));
/** ... and the tip this far under the top of the page at the least */
const under = (y: number, turn: number, width: number) => Math.max(y, HAND_EDGE - width * Math.min(...HAND.map((point) => leant(point, turn).y)));
const STEEPEST = { turn: -0.85, reach: reachAt(-0.85) };
/** as it leans of itself, or as much steeper as the hand needs to be on the page: it has this much room at the right of the tip */
const leaning = (turn: number, room: number) => {
	let steep = turn;
	while (steep > STEEPEST.turn && reachAt(steep) > room) steep -= 0.01;
	return Math.max(steep, STEEPEST.turn);
};

export const quillPlan = ({ x, y, size }: QuillAim, canvas: { width: number }, kind: 'spread' | 'column' | 'strip'): QuillPlan => {
	const low = y + size * 0.2;
	const left = x - size * 0.6;
	if (kind === 'strip' || (canvas.width - left) / 1.84 > low / 0.74) {
		// six in one row under the top edge, or a very flat window (wider than 2.9 : 1): the sleeve leaves over the top, the
		// steeper the further right the beast is
		const turn = -(0.42 + (0.25 * x) / canvas.width);
		const width = Math.max(size * 1.1, low / 1.16);
		const far = canvas.width - width * 0.32;
		return {
			width,
			gone: { x: x + size * 0.5, y: -size * 0.12, turn },
			peek: { x: Math.min(x + size * 0.3, far), y: Math.max(y - size * 0.34, low * 0.84), turn },
			raised: { x: Math.min(x + size * 0.42, far), y: under(Math.max(y - size * 0.6, low * 0.75), turn, width), turn },
			start: { x: Math.min(x + size * 0.62, far), y: under(Math.max(y - size * 0.16, low * 0.75), turn, width), turn },
			stroke: { x: Math.max(left, size * 0.12), y: low, turn },
		};
	}
	const width = Math.max(size * 1.1, Math.min((y + size * 0.3) / 1.23, (canvas.width - left) / 0.82), (canvas.width - left) / 1.84);
	// over a beast at the page's edge the tip stays far enough in for the hand, and the hand stands steeper over it
	const far = canvas.width - HAND_EDGE - width * STEEPEST.reach;
	const pose = (tipX: number, tipY: number, turn: number): QuillPose => {
		const at = Math.min(tipX, far);
		const steep = leaning(turn, (canvas.width - HAND_EDGE - at) / width);
		return { x: at, y: under(tipY, steep, width), turn: steep };
	};
	return {
		width,
		gone: { x: x + width * 0.62, y: y - width * 0.93, turn: 0.1 },
		peek: { x: Math.min(x + size * 0.3, canvas.width - size * 0.42), y: y - size * 0.34, turn: 0.1 },
		raised: pose(x + size * 0.42, y - size * 0.6, 0.2),
		start: pose(x + size * 0.62, y - size * 0.16, 0.2),
		stroke: pose(left, low, -0.12),
	};
};

type Rect = { x: number; y: number; width: number; height: number };
/** strike/word.webp: how much of its width the letters are high, and half of what they take once the word leans */
const WORD = { lean: -0.1, half: 0.136 };
/**
 * STRUCK OUT: over the beast and the number it has lost, never over the beast, the board or the last px of the page. It falls
 * from `drop` times its size and keeps its foot on the same line all the way. `head`: the top of that number.
 */
export type StruckWord = { x: (scale: number) => number; y: (scale: number) => number; width: number; drop: number; lean: number };
export const struckWord = ({ x, size }: QuillAim, head: number, margin: Rect, canvas: { width: number }, spread: boolean): StruckWord => {
	const left = spread ? margin.x : EDGE;
	const right = canvas.width - EDGE;
	const width = Math.min(margin.width, right - left, size * 1.9, (head - EDGE / 2) / (WORD.half * 2));
	const drop = Math.min(1.7, (right - left) / width);
	return {
		x: (scale) => Math.min(Math.max(x, left + (width * scale) / 2), right - (width * scale) / 2),
		y: (scale) => head - 1 - width * scale * WORD.half,
		width,
		drop,
		lean: WORD.lean,
	};
};
