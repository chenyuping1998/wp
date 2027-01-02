/**
 * How a sword crescent flies for a paying line (WinLines.svelte), board units and performance.now() moments (12-25).
 *
 * It leaves the figure's hand on the stroke, crosses the board to the left, swings round the end of the row in half a
 * circle and takes the cells left to right at one pace: a single path walked by length, fast off the blade and down to
 * the line's own pace by the first cell, so it never stops or turns on the spot (12-19: 「劍氣也不順暢」).
 *
 * Pure: design/check_line_flight.mjs flies it in plain node.
 */
export type Point = { x: number; y: number };
/** the way to the first cell: points along it, the length walked at each, and when */
export type Way = { path: Point[]; lengths: number[]; from: number; to: number; /** pace at the first cell, units a ms */ pace: number; thrown: boolean };
export type Flight = { points: Point[]; /** when the crescent is on each cell */ hits: number[]; way?: Way };

/** past the last cell the crescent runs on and dies away for this long, ms */
export const OUT_MS = 150;
/** a crescent nobody threw comes in from the left within this, ms (game/winPhrase.ts leaves the room) */
const ENTRY_MS = 110;

const mix = (a: Point, b: Point, p: number): Point => ({ x: a.x + (b.x - a.x) * p, y: a.y + (b.y - a.y) * p });

/** the velocity between cell i - 1 and cell i, units a ms */
const velocityAt = ({ points, hits }: Flight, i: number): Point => {
	const ms = Math.max(1, hits[i] - hits[i - 1]);
	return { x: (points[i].x - points[i - 1].x) / ms, y: (points[i].y - points[i - 1].y) / ms };
};

const walk = (path: Point[], from: number, to: number, pace: number, thrown: boolean): Way => {
	const lengths = [0];
	for (let i = 1; i < path.length; i++) lengths.push(lengths[i - 1] + Math.hypot(path[i].x - path[i - 1].x, path[i].y - path[i - 1].y));
	return { path, lengths, from, to, pace, thrown };
};

/** Out of the hand to the left, round the end of the row, in at the first cell. `cell`: the height of a cell. */
export const throwFrom = (hand: Point, flight: Flight, from: number, cell: number): Way => {
	const first = flight.points[0];
	const velocity = velocityAt(flight, 1);
	const radius = cell * 0.62;
	/** round from below for a row above the hand, from above for one under it: the long way across never crosses itself */
	const side = first.y <= hand.y ? 1 : -1;
	const centre = { x: first.x - cell * 0.75, y: first.y + side * radius };
	const turn = { x: centre.x, y: centre.y + side * radius };
	const reach = Math.max(cell, hand.x - turn.x);
	const legs: [Point, Point, Point, Point] = [
		hand,
		{ x: hand.x - reach * 0.36, y: hand.y - cell * 0.5 },
		{ x: turn.x + reach * 0.4, y: turn.y },
		turn,
	];
	const path: Point[] = [];
	for (let i = 0; i <= 24; i++) {
		const u = i / 24;
		const v = 1 - u;
		const at = (k: 'x' | 'y') => v * v * v * legs[0][k] + 3 * v * v * u * legs[1][k] + 3 * v * u * u * legs[2][k] + u * u * u * legs[3][k];
		path.push({ x: at('x'), y: at('y') });
	}
	// half a circle, and the last stretch straight into the cell
	for (let i = 1; i <= 14; i++) {
		const a = (i / 14) * Math.PI;
		path.push({ x: centre.x - Math.sin(a) * radius, y: centre.y + side * Math.cos(a) * radius });
	}
	path.push(first);
	return walk(path, from, flight.hits[0], Math.hypot(velocity.x, velocity.y), true);
};

/** Nobody threw it: in from the left, already at the line's pace. */
export const comeIn = (flight: Flight): Way => {
	const first = flight.points[0];
	const velocity = velocityAt(flight, 1);
	const start = { x: first.x - velocity.x * ENTRY_MS, y: first.y - velocity.y * ENTRY_MS };
	return walk([start, first], flight.hits[0] - ENTRY_MS, flight.hits[0], Math.hypot(velocity.x, velocity.y), false);
};

const onWay = ({ path, lengths, from, to, pace }: Way, time: number): Point => {
	const p = Math.min(1, Math.max(0, (time - from) / Math.max(1, to - from)));
	const length = lengths[lengths.length - 1];
	const last = Math.min(length, pace * (to - from));
	const walked = last * p + (length - last) * (1 - (1 - p) * (1 - p));
	let i = 1;
	while (i < path.length - 1 && lengths[i] < walked) i++;
	const step = lengths[i] - lengths[i - 1];
	return mix(path[i - 1], path[i], step > 0 ? Math.min(1, (walked - lengths[i - 1]) / step) : 1);
};

/**
 * Where a line's crescent is at `time`, or null: one continuous flight. Afterimages and heading read the same function
 * a few ms back.
 */
export const flightAt = (flight: Flight, time: number): Point | null => {
	const { way, points, hits } = flight;
	if (!way || time < way.from) return null;
	if (time < way.to) return onWay(way, time);
	for (let i = 1; i < points.length; i++) if (time < hits[i]) return mix(points[i - 1], points[i], (time - hits[i - 1]) / (hits[i] - hits[i - 1]));
	const last = points.length - 1;
	const over = time - hits[last];
	if (over > OUT_MS) return null;
	const velocity = velocityAt(flight, last);
	return { x: points[last].x + velocity.x * over, y: points[last].y + velocity.y * over };
};

/** a crescent's drawing (design/build_line_cut.py): one of 7 headings in a quarter turn, mirrored for the other three */
export type CrescentCel = Point & { cel: string; flipX: boolean; flipY: boolean };
const HEADING = Math.PI / 12;
/** how far apart in time the crescent and the three drawings of its wake are, ms */
export const WAKE_MS = 30;
/** `wake`: 0 the crescent itself, 1-3 its wake (ask for them at `time - wake * WAKE_MS`) */
export const crescentAt = (flight: Flight, time: number, wake = 0): CrescentCel | null => {
	const at = flightAt(flight, time);
	if (!at) return null;
	const before = flightAt(flight, time - 24);
	const after = before ? null : flightAt(flight, time + 24);
	const dx = before ? at.x - before.x : after ? after.x - at.x : 1;
	const dy = before ? at.y - before.y : after ? after.y - at.y : 0;
	const h = Math.round(Math.atan2(Math.abs(dy), Math.abs(dx)) / HEADING);
	const over = time - flight.hits[flight.hits.length - 1];
	if (over > 0 && wake) return null;
	// nobody threw it: it gathers in three drawings; past the last cell it breaks up in four
	const young = flight.way && !flight.way.thrown ? time - flight.way.from : Infinity;
	const cel = wake
		? `w${h}${wake}`
		: over > 0
			? `x${h}${Math.min(3, Math.floor((over / OUT_MS) * 4))}`
			: young < 60
				? `w${h}${young < 30 ? 2 : 1}`
				: `${h}${Math.floor(time / 42) % 3}`;
	return { ...at, cel, flipX: dx < 0, flipY: dy < 0 };
};

/** the burst on a cell a crescent has taken */
export type Burst = Point & { id: number; at: number };
/** a burst is long over by then, ms */
const BURST_MS = 700;
let burstId = 0;
/**
 * The bursts on the board once the cells `taken` are hit. Several lines can take one cell at the same moment: it bursts
 * once, and every burst has a name of its own (12-25: two of one name stopped the whole layer on boards with crossing lines).
 */
export const burstsWith = (bursts: readonly Burst[], taken: readonly (Point & { at: number })[], now: number): Burst[] => {
	const list = bursts.filter((burst) => now - burst.at < BURST_MS);
	for (const cell of taken) {
		if (list.some((burst) => burst.x === cell.x && burst.y === cell.y && Math.abs(burst.at - cell.at) < 60)) continue;
		list.push({ x: cell.x, y: cell.y, at: cell.at, id: ++burstId });
	}
	return list;
};
