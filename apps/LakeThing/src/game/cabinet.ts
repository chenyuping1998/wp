/**
 * The cabinet over the board, in numbers: all of them are here and nowhere else. They are those of the drawings the pictures come from
 * (new-games/lake-thing/art/s8/cabinet.py, its table in s8/NOTES.md 3); design/slots/cabinet_table.py holds this file to them.
 *
 * UNITS. Lengths in CELLS: 1 is the width of one reel. Angles in DEGREES. Nothing here is in px but what says so.
 *   heights      measured UP from the frame's upper edge
 *   on a door    from the middle of its number, x to the right and y UP; angles COUNTER-CLOCKWISE (minus: clockwise)
 *   reels        counted from 0
 * Everything about a door is written with its hinges on the LEFT. A section whose hinges are on the right is the mirror image of that:
 * x and the angle change their sign.
 *
 * No runtime imports: plain node loads this file (design/check_page_layout.mjs, design/layout_table.mjs).
 */

// ── the body ─────────────────────────────────────────────────────────────────────────────────────────────────────
/**
 * One piece, from its foot: legs, base board, the frame with a door in it, top board. The frame meets both boards. `outline`: the pencil
 * lines of a place that is empty. `side`: how much thicker the body is at either end of a cabinet, `over`: how much further than that its
 * top board reaches; `wall`: what is body on either side of the opening, so there is twice that between two doors.
 */
export const CABINET = { outline: 1, height: 1.02, legs: 0.16, base: 0.09, frame: 0.66, top: 0.11, side: 0.03, over: 0.04, wall: 0.082 } as const;
/** TALLER THAN THE DOOR: legs and boards a little lower to make room, the same frame. `height`: where all six stand at 1; `slice`: one more;
 *  `full`: the most all slices are high; `shown`: more of them in one section than this are only a blur */
export const TALL = { height: 0.9, legs: 0.08, base: 0.07, top: 0.09, slice: 0.07, full: 0.28, shown: 5 } as const;
/** no state of it, its label included, is higher than this */
export const HIGHEST = 1.7;
/** the pencil outline of a place: a line along the top that reaches out at either end (`lip`), and two sides that end over the frame (`foot`).
 *  `air`: its picture goes on that much over the line */
export const OUTLINE = { width: 0.8, lip: 0.035, foot: 0.19, air: 0.04 } as const;
/**
 * One leg for all of them: wide behind the base board (`tuck` of it is hidden there), narrow on the frame. At an end of a cabinet it leans
 * outwards round its own middle, `end` from the edge of the last reel; the ones between stand straight under the joints before these reels.
 */
export const LEG = { width: 0.125, foot: 0.058, tuck: 0.04, lean: 14, end: 0.065 } as const;
export const MIDDLE_LEGS: readonly number[] = [2, 4];
/** the first reel has no leg at its end: books of instructions, `high` each at the most, `step` further to the right each. `x`: from the edge of
 *  the reel to the lowest one; `up`: how much higher than the legs they reach, behind the base board */
export const BOOK = { high: 0.085, width: 0.27, x: -0.03, step: 0.026, up: 0.012 } as const;

// ── the doors ────────────────────────────────────────────────────────────────────────────────────────────────────
/** the door lies in its opening with a dark line all round it. `thick`: of one that has come off its lower edge is seen */
export const DOOR = { width: 0.8, height: 0.62, thick: 0.024 } as const;
/** pictures with a painted edge have this much nothing round them, so that the edge is not cut: the door and everything that is screwed to it */
export const RIM = 0.01;
/** a hinge: a leaf on the body, a leaf on the door, the pin over the gap between them at `x`, `y` over and under the middle. `loose`: the leaf
 *  that has come off its door, bare, its two holes empty */
export const HINGE = { x: -0.409, y: 0.195, leaf: { width: 0.056, height: 0.15 }, pin: { width: 0.03, height: 0.17 }, loose: { width: 0.078, height: 0.15 } } as const;
/** where the leaves are: on the body, on the door, and the loose one */
export const LEAF = { body: -0.437, door: -0.381, loose: -0.361 } as const;
export const KNOB = { radius: 0.05, x: 0.334, y: 0.2 } as const;
/** where a screw was */
export const HOLE = { radius: 0.024, x: -0.372 } as const;

/**
 * What was put together wrongly, always the same over the same reel. One door, one hinge, one knob for all six: only how they hang differs.
 *
 *   shut     as it should be
 *   corner   only the lower hinge holds: it has tipped over outwards, one corner over the base board; two empty holes at its upper one
 *   cross    put in sideways: too long, so it stands over the base board; too narrow, so there is a dark gap beside it
 *   fell     both hinges have stayed on the body, the whole door has dropped; a dark gap over it
 */
export type Wrong = 'shut' | 'corner' | 'cross' | 'fell';
export const WRONG: readonly Wrong[] = ['shut', 'corner', 'cross', 'shut', 'fell', 'shut'];
/** which side the hinges are on: 1 left, -1 right */
export const HINGED: readonly (1 | -1)[] = [1, 1, 1, -1, -1, -1];
type Spot = { x: number; y: number };
type Hang = Spot & { angle: number };
/**
 * `rests`: the middle of the door, and how it is turned; `low`: the same in TALLER THAN THE DOOR, whose legs are shorter. `knob` and `holes`: on
 * the door itself, they turn with it. `held`: the hinges that still hold it, `loose`: those it has come off (their pins stay on the body, the
 * loose leaf turned by `angle` and `down` lower); y over the middle. `leaf`: the y of the leaf that is still on the door, if there is one.
 * `tucks`: how much smaller it gets while it turns: it goes in, and no corner of it comes out of its place on the way. `jolts`: how much of the
 * way it is thrown back as it comes to hang (game/timing/lake.ts DROP); it stirs by as much now and then
 */
type Hung = { rests: Hang; low: Hang; knob: Spot; holes: readonly number[]; held: readonly number[]; loose: readonly { y: number; angle: number; down: number }[]; leaf: number | null; tucks: number; jolts: number };
export const HUNG: Record<Exclude<Wrong, 'shut'>, Hung> = {
	corner: {
		rests: { x: 0.051, y: -0.095, angle: -17.5 },
		low: { x: 0.044, y: -0.053, angle: -13 },
		knob: { x: KNOB.x, y: -0.12 },
		holes: [0.231, 0.159],
		held: [-HINGE.y],
		loose: [{ y: HINGE.y, angle: -10, down: 0.012 }],
		leaf: -0.234,
		tucks: 0,
		jolts: 0.14,
	},
	cross: {
		rests: { x: 0.08, y: -0.07, angle: -90 },
		low: { x: 0.08, y: -0.01, angle: -90 },
		knob: { x: KNOB.x, y: 0 },
		holes: [0.231, 0.159, -0.159, -0.231],
		held: [],
		loose: [0.225, -0.225].map((y) => ({ y, angle: 0, down: 0 })),
		leaf: null,
		tucks: 0.2,
		jolts: 0.05,
	},
	fell: {
		rests: { x: 0.1, y: -0.12, angle: -4.5 },
		low: { x: 0.1, y: -0.106, angle: -4 },
		knob: { x: KNOB.x, y: -0.1 },
		holes: [-0.165, -0.265],
		held: [],
		loose: [0.225, -0.225].map((y) => ({ y, angle: 0, down: 0 })),
		leaf: null,
		tucks: 0,
		jolts: 0.2,
	},
};
/** a door over this reel, `off` of the way from shut (0) to where it hangs (1): its middle, its angle and how large it is drawn. Hinges on the left */
export const doorAt = (wrong: Wrong, off: number, low = false): Hang & { size: number } => {
	if (wrong === 'shut') return { x: 0, y: 0, angle: 0, size: 1 };
	const { rests, low: lower, tucks } = HUNG[wrong];
	const { x, y, angle } = low ? lower : rests;
	return { x: x * off, y: y * off, angle: angle * off, size: 1 - tucks * Math.sin(Math.PI * Math.max(0, Math.min(1, off))) };
};
/** the corners of a door that hangs like that, from the middle of its number, hinges on the left. `grown`: how large it is while the blow falls */
export const cornersOf = ({ x, y, angle, size }: ReturnType<typeof doorAt>, grown = 1): Spot[] => {
	const [sin, cos] = [Math.sin((angle * Math.PI) / 180), Math.cos((angle * Math.PI) / 180)];
	const [w, h] = [(DOOR.width / 2) * size, (DOOR.height / 2) * size];
	return [[-w, h], [w, h], [w, -h], [-w, -h]].map(([a, b]) => ({ x: (x + a * cos - b * sin) * grown, y: (y + a * sin + b * cos) * grown }));
};
/** its number is counted: a shut door comes forward, no further than its opening goes; one that hangs is knocked back. The number itself is not held to that */
export const BLOW = { shut: 0.04, wrong: -0.05 } as const;

// ── what is written on it ────────────────────────────────────────────────────────────────────────────────────────
/** the number on a door, always upright, in the middle of its section and at one height all along the cabinet, whatever its door does. `high`: its
 *  ink; on a small screen up to `most`, where a door that has dropped ends. `wide`, `narrow`: the most its ink takes on a shut door and on one that
 *  hangs: a wider one is written narrower, never lower */
export const NUMBER = { high: 0.34, most: 0.366, wide: 0.5, narrow: 0.4 } as const;
/** the paper label on a cabinet's top edge: how high it is, how far it reaches down over the edge, the paper on
 *  either side of its figure (it is .95 wide at the least; `rim`: where it cannot be wider than its cabinet), how much larger it is once it is
 *  paid (from its foot) */
export const LABEL = { height: 0.52, over: 0.02, figure: 0.34, side: 0.15, rim: 0.04, paid: 1.1 } as const;
/** the round dowel in a joint, on the line of the numbers. Its × is drawn, not written: `mark`, the box it fills, and how far over the middle of the
 *  dowel that is (`up`) */
export const DOWEL = { size: 0.236, mark: 0.15576, up: 0.00708 } as const;

// ── a stool ──────────────────────────────────────────────────────────────────────────────────────────────────────
/** a section on its own. Its picture hangs over to the right by `lean` as it is: the other way round it is turned over */
export const STOOL = { width: 0.9, height: 0.42, lean: 5.4 } as const;
/** which way the one over a reel hangs by itself: 1 to the right, -1 to the left */
export const STOOL_SIDE: readonly (1 | -1)[] = [1, 1, -1, -1, 1, 1];
/**
 * Its small tag, stuck on the edge of its seat: it hangs over with the stool. `foot`: where it begins; `rim`: the paper round its figure;
 * `least`: px that figure is high on the smallest screen. Hanging like that all of it is no wider than the outline of its place (`spare`: what
 * stays free), paid or not: a long figure is written narrower (pageLayout tagNarrow), never lower. `quiet`: how far over the seat its number stands
 * when no part of it is paid
 */
export const TAG = { foot: 0.335, figure: 0.24, rim: 0.05, least: 14, spare: 0.025, paid: 1.08, quiet: 0.2 } as const;

// ── the colours that are laid on by the code ─────────────────────────────────────────────────────────────────────
/** art/artlib.py. `thick`: the edge of a door that has come off; `pin`; `ink`: the numbers; `panel`, `panelDim`: what they stand on, lit and pressed
 *  back; `dim`: what a door without a part in this spin is pressed back to, by `dimBy`; `disc`: the end of a dowel */
export const PAINT = { thick: 0xcf9a4e, pin: 0xb63424, ink: 0x2b1b20, panel: 0xe9ba74, panelDim: 0x9e8d76, dim: 0x6c6f78, dimBy: 0.6, disc: 0xf0a08e, gap: 0x4a2018 } as const;
/** the pencil of the outlines, and of the number over a stool that has no part in this spin: by the wall it is on */
export const PENCIL = { mg: 0x7a6f68, hold: 0xa9bcc4, big: 0xdfe6c4 } as const;
