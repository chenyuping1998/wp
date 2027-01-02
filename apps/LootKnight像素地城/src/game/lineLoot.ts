/**
 * What a paying line leaves on the board (WinLines.svelte), board units and performance.now() moments.
 *
 * 12-25 (使用者：「得分的線演繹要再精緻一點，可參考吸血鬼、英雄小隊、koarcade，來做出符合這款的演繹」): this game's line is a
 * treasure being cut open. The knight's crescent (lineFlight.ts) runs along it and
 *   - cuts the board from symbol to symbol, white-hot, then a fine inlay of gold. The cut lies between the symbols, never
 *     over one; what several lines share is cut once;
 *   - knocks loot out of every symbol it takes: coins, and stones of the colour of a paying gem. They leap from cell to
 *     cell along the line, off the beat between the blows, and come down on the amount's plate as it is stamped;
 *   - the first paying symbol pays in gold, the second in silver, a third in copper: cut, coins and plate.
 *
 * Pure: design/check_line_loot.mjs plays it in plain node, on every payline.
 */
import type { Point } from './lineFlight.ts';

/** the board's cell, in board units (constants.ts SYMBOL_WIDTH / SYMBOL_HEIGHT; the check compares them) */
export const CELL = { w: 224, h: 147, reels: 5, rows: 5 };
export const DOT = 3.5;

export type Metal = 'g' | 's' | 'c';
const METALS: Metal[] = ['g', 's', 'c'];
export const metalOf = (group: number): Metal => METALS[Math.min(group, METALS.length - 1)];

/** a line as the show plays it */
export type PaidLine = {
	symbol: string;
	/** which paying symbol, in the order they are shown */
	group: number;
	positions: { reel: number; row: number }[];
	/** the cells' centres */
	points: Point[];
	/** when each cell is hit, and when the group's amount is stamped */
	hits: number[];
	stamp: number;
	/** book units */
	win?: number;
};

// ── the cut ─────────────────────────────────────────────────────────────────────────────────────────────────────────

/** level, a row up, a row down: neighbouring cells of a payline are never further apart */
export type Way = 'F' | 'U' | 'D';
export type Cut = Point & {
	way: Way;
	metal: Metal;
	/** the crescent is on the cell before it, and on the cell after it */
	from: number;
	to: number;
	/** which stretch of its line it is */
	order: number;
	/** when its line's amount is stamped: a light runs along the line right after */
	stamp: number;
};

/** one for every stretch in use, however many lines share it */
export const cutsOf = (lines: readonly PaidLine[]): Cut[] => {
	const cuts = new Map<string, Cut>();
	for (const line of lines) {
		for (let i = 1; i < line.points.length; i++) {
			const [a, b] = [line.positions[i - 1], line.positions[i]];
			const key = `${line.group}:${a.reel},${a.row},${b.row}`;
			if (cuts.has(key)) continue;
			cuts.set(key, {
				x: (line.points[i - 1].x + line.points[i].x) / 2,
				y: (line.points[i - 1].y + line.points[i].y) / 2,
				way: b.row === a.row ? 'F' : b.row < a.row ? 'U' : 'D',
				metal: metalOf(line.group),
				from: line.hits[i - 1],
				to: line.hits[i],
				order: i - 1,
				stamp: line.stamp,
			});
		}
	}
	return [...cuts.values()];
};

/** the part of the way from cell to cell that is kept clear of the symbol, at either end (build_line_cut.py CLEAR) */
export const CLEAR = 0.23;
const COOL_MS = 46;
const GLINT_MS = 27;
const DRAIN_MS = 38;
/** the light sets out so long after the stamp */
const GLINT_AFTER = 50;
/** the light and the draining go from stretch to stretch */
const GLINT_STEP = GLINT_MS * 5;
const DRAIN_STEP = 50;
/** how long a line of so many stretches takes to drain away */
export const drainMs = (stretches: number) => 5 * DRAIN_MS + DRAIN_STEP * Math.max(0, stretches - 1);

/**
 * The drawing of a cut at `now`, or null while there is none. `tone`: whose blade is it, K the knight's, B the boss's.
 * `drain`: when the line begins to go.
 */
export const cutCel = (cut: Cut, now: number, tone: string, drain?: number): string | null => {
	const p = (now - cut.from) / (cut.to - cut.from);
	if (p < CLEAR) return null;
	if (drain !== undefined) {
		const k = Math.floor((now - drain - cut.order * DRAIN_STEP) / DRAIN_MS);
		if (k > 4) return null;
		if (k >= 0) return `${cut.way}${cut.metal}o${k}`;
	}
	if (p < 1 - CLEAR) return `${cut.way}${tone}k${Math.min(7, Math.floor(((p - CLEAR) / (1 - 2 * CLEAR)) * 8))}`;
	const cool = Math.floor((now - cut.from - (cut.to - cut.from) * (1 - CLEAR)) / COOL_MS);
	if (cool < 4) return `${cut.way}${tone}${cut.metal}c${cool}`;
	const g = Math.floor((now - cut.stamp - GLINT_AFTER - cut.order * GLINT_STEP) / GLINT_MS);
	return `${cut.way}${cut.metal}${g >= 0 && g < 6 ? `g${g}` : 'h'}`;
};

// ── the amounts ─────────────────────────────────────────────────────────────────────────────────────────────────────

/** the plate, in art dots: its height, its two ends, and where the figures begin (the heap of coins lies before them) */
export const TAG = { h: 17, left: 20, right: 7, text: 21, pad: 6 };
export type Tag = Point & {
	/** half its width, board units */
	half: number;
	/** where the loot comes down */
	heap: Point;
	amount: number;
	stamp: number;
	metal: Metal;
	group: number;
	/** in the middle of the board: the loot comes from both sides */
	middle?: boolean;
};
const halfOf = (textWidth: number) => Math.ceil(((TAG.text + TAG.pad) * DOT + textWidth) / 2 / DOT) * DOT;
/** from so many lines on, one amount a symbol (使用者, KO 12-19: the plates of single lines piled up over the board) */
export const MANY_LINES = 3;

/**
 * Where the amounts are said: on the seam under the last cell of a line, where no symbol stands. One or two lines have
 * an amount each (lines of one symbol that end on one cell share it); from three lines on there is one a symbol, all its
 * lines added up. `textWidth`: of an amount's figures, board units.
 */
export const tagsOf = (lines: readonly PaidLine[], textWidth: (amount: number) => number): Tag[] => {
	const paid = lines.filter((line) => line.win);
	const lastCell = (line: PaidLine) => line.positions[line.positions.length - 1];
	const parts = new Map<string, PaidLine[]>();
	for (const line of paid) {
		const end = lastCell(line);
		const key = paid.length < MANY_LINES ? `${line.group}:${end.reel},${end.row}` : `${line.group}`;
		parts.set(key, [...(parts.get(key) ?? []), line]);
	}
	const tags: Tag[] = [];
	for (const part of parts.values()) {
		const amount = part.reduce((sum, line) => sum + (line.win ?? 0), 0);
		const half = halfOf(textWidth(amount));
		// the cells its lines end on: the furthest reel first, then the one nearest to their middle
		const ends = [...new Map(part.map((line) => [`${lastCell(line).reel},${lastCell(line).row}`, lastCell(line)])).values()];
		const reel = Math.max(...ends.map((end) => end.reel));
		const last = ends.filter((end) => end.reel === reel);
		const middle = last.reduce((sum, end) => sum + end.row, 0) / last.length;
		last.sort((a, b) => Math.abs(a.row - middle) - Math.abs(b.row - middle) || b.row - a.row);
		const places = [...last, ...ends.filter((end) => end.reel !== reel)].flatMap((end) =>
			[end.row * CELL.h, (end.row - 1) * CELL.h].map((y) => ({ x: (end.reel + 0.5) * CELL.w, y })),
		);
		const width = CELL.w * CELL.reels;
		const free = (at: Point) => tags.every((tag) => Math.abs(tag.y - at.y) >= TAG.h * DOT || Math.abs(tag.x - at.x) >= tag.half + half + 2 * DOT);
		// (the plate is an odd number of dots high: half a dot down, its pixels lie on the board's)
		const inside = places.map((at) => ({ x: Math.min(width - half, Math.max(half, Math.round(at.x / DOT) * DOT)), y: at.y + DOT / 2 }));
		const at = inside.find(free) ?? inside[0];
		tags.push({ ...at, half, heap: { x: at.x - half + 10 * DOT, y: at.y }, amount, stamp: part[0].stamp, metal: metalOf(part[0].group), group: part[0].group });
	}
	return tags;
};

/** a capped board says one total, twice the size, in its middle (H16) */
export const cappedTag = (amount: number, stamp: number, textWidth: (amount: number) => number): Tag => {
	const half = halfOf(textWidth(amount));
	const at = { x: (CELL.w * CELL.reels) / 2, y: (CELL.h * CELL.rows) / 2 };
	return { ...at, half, heap: { x: at.x - 2 * (half - 10 * DOT), y: at.y }, amount, stamp, metal: 'g', group: 0, middle: true };
};

// ── the loot ────────────────────────────────────────────────────────────────────────────────────────────────────────

/** one coin or stone: where it comes down, and when; it leaps from one stop to the next */
export type Piece = {
	/** g / s / c a coin, L1-L4 a stone */
	kind: string;
	stops: Point[];
	at: number[];
	/** how high each leap is */
	rise: number[];
	/** its first drawing */
	turn: number;
	tag: Tag;
};

/** about so many pieces on the board at most */
export const MOST_LOOT = 24;
/** the leap that suits three quarters of a beat; a longer one goes higher, as things do */
const RISE = 96;

/** scattered, but the same on every showing of the same board */
const scatter = (n: number, k: number) => {
	const x = Math.sin(n * 127.1 + k * 311.7) * 43758.5453;
	return (x - Math.floor(x)) * 2 - 1;
};

/** `beat`: of the phrase (half as long in turbo). `quiet`: the idle replay, half as much. */
export const lootOf = (lines: readonly PaidLine[], tags: readonly Tag[], { beat, quiet }: { beat: number; quiet?: boolean }): Piece[] => {
	/** every paying cell once, with a line it lies on */
	const cells = new Map<string, { line: PaidLine; i: number }>();
	for (const line of lines) line.positions.forEach(({ reel, row }, i) => {
		const key = `${line.group}:${reel},${row}`;
		if (!cells.has(key)) cells.set(key, { line, i });
	});
	const each = !quiet && cells.size <= 5 ? 2 : 1;
	const wanted = [...cells.values()].flatMap((cell) => Array.from({ length: each }, (_, k) => ({ ...cell, k })));
	/** on a crowded board only so much of it leaps, of every symbol's its share, and something onto every plate */
	const share = Math.min(1, (quiet ? MOST_LOOT / 3 : MOST_LOOT) / Math.max(1, wanted.length));

	const pieces: Piece[] = [];
	for (const tag of tags) {
		const mine = wanted
			.filter(({ line }) => {
				const own = tags.filter((other) => other.group === line.group);
				if (own.length < 2) return tag === (own[0] ?? tags[0]);
				const end = line.points[line.points.length - 1];
				return tag === own.reduce((best, other) => (Math.hypot(other.x - end.x, other.y - end.y) < Math.hypot(best.x - end.x, best.y - end.y) ? other : best));
			})
			.sort((a, b) => a.line.hits[a.i] - b.line.hits[b.i] || a.k - b.k)
			// (a plate that had to make room stands further left than its line ends: nothing leaps back to it)
			.filter(({ line, i }) => tag.middle || line.points[i].x < tag.x + CELL.w)
			.filter((_, n, all) => {
				const kept = Math.max(1, Math.floor(all.length * share + 1e-9)) / all.length;
				return Math.floor(n * kept + 1e-9) !== Math.floor((n - 1) * kept + 1e-9);
			});
		mine.forEach(({ line, i, k }, rank) => {
			const seed = line.positions[i].reel * 7 + line.positions[i].row * 31 + k * 101;
			const gem = /^L[1-4]$/.test(line.symbol) && (each === 2 ? k === 1 : (line.positions[i].reel + line.positions[i].row) % 2 === 1);
			const start = line.hits[i] + (0.09 + 0.11 * k) * beat;
			// the first is on the plate as the amount is stamped, the others come rolling in after it
			const end = tag.stamp + (mine.length > 1 ? (rank / (mine.length - 1)) * 0.375 * beat : 0);
			const last = line.points.length - 1;
			const stops: Point[] = [{ x: line.points[i].x + scatter(seed, 1) * 12, y: line.points[i].y - 8 }];
			const at = [start];
			// far from the end it comes down once more on the way
			const half = i + Math.max(1, Math.round((last - i) / 2));
			if (end - start > 1.1 * beat && half < last && line.points[half].x < tag.x + CELL.w / 2) {
				stops.push({ x: line.points[half].x + scatter(seed, 2) * 20, y: line.points[half].y + 26 });
				at.push(start + (end - start) / 2);
			}
			stops.push({ x: tag.heap.x + scatter(seed, 3) * 14, y: tag.heap.y - 6 });
			at.push(end);
			const rise = at.slice(1).map((time, n) => {
				const beats = (time - at[n]) / beat;
				return Math.min(170, Math.max(44, RISE * (beats / 0.75) ** 2)) * (1 + 0.14 * scatter(seed, 4 + n));
			});
			pieces.push({ kind: gem ? line.symbol : tag.metal, stops, at, rise, turn: Math.floor((scatter(seed, 6) + 1) * 4), tag });
		});
	}
	return pieces;
};

/** where a piece is, or null before it is knocked out and once it lies on the plate */
export const lootAt = ({ stops, at, rise }: Piece, now: number): Point | null => {
	if (now < at[0] || now >= at[at.length - 1]) return null;
	const i = at.findLastIndex((time) => now >= time);
	const p = (now - at[i]) / (at[i + 1] - at[i]);
	return { x: stops[i].x + (stops[i + 1].x - stops[i].x) * p, y: stops[i].y + (stops[i + 1].y - stops[i].y) * p - 4 * rise[i] * p * (1 - p) };
};

/** its drawing: a coin turns over in `TURN_MS`, a stone tumbles */
const TURN_MS = 340;
export const lootCel = ({ kind, at, turn }: Piece, now: number) => {
	const cels = kind.length > 1 ? 4 : 8;
	return `${kind}${(Math.floor(((now - at[0]) / TURN_MS) * cels) + turn) % cels}`;
};

/** the heap on a plate: 0 nothing yet, 1 a coin, 2 a pile, 3 a heap */
export const heapOf = (tag: Tag, pieces: readonly Piece[], now: number) => {
	const own = pieces.filter((piece) => piece.tag === tag);
	const down = own.filter((piece) => now >= piece.at[piece.at.length - 1]).length;
	return down === 0 ? 0 : Math.max(1, Math.min(3, Math.ceil((down / Math.max(3, own.length)) * 3)));
};
