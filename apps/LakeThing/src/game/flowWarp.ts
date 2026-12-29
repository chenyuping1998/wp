/**
 * The drawn acts of the symbols (house rule C1b): eight drawings, and what lies between two of them. A symbol is a few pieces of cut paper,
 * back to front (a rod and its hexagon, three dowels, the two leaves of a hinge and its pin), never one picture bent as a whole.
 *
 *  1. A PIECE is one net of triangles that keeps its triangles for the whole act. It is stored as it lies at some POSITIONS of the act: 1 to 8
 *     are the drawings (1 and 8 the resting picture), and there may be more between two of them. What a piece in front of it hides goes on
 *     under that piece, so nothing opens when they part. What must not move (hinge pin, label, star, ribbon) lies at one position only.
 *  2. BETWEEN two positions a piece turns by its angle, travels with its middle and changes its shape, each on a monotone cubic: a log that
 *     falls over keeps its length, and nothing goes past the drawings on either side.
 *  3. SKINS: which drawing the net is filled from, and from where on. Its outline does not jump when the skin changes, there is one
 *     drawing at a time and no cross-fade.
 *  4. TIME: an act is one number that changes over time, the position p. A track (actTimeline.ts) gives p as keys [frame, p] joined by a
 *     monotone cubic, so speed, holds, anticipation and overshoot are all in the keys. p may run backwards. Past the end of its leg the
 *     piece leans on in the direction it came from, it does not begin the next drawing.
 *
 * The nets are cut by design/acts/cut_acts.py and packed by design/flat_acts.mjs. Coordinates are px of the act canvas (`size`), origin top
 * left; the resting picture covers the middle `rest` of it. Drawn by components/SymbolWarp.svelte.
 */
export type PackedSkin = {
	/** on show from this position of the act until the next one's */
	readonly from: number;
	/** 0 = the resting picture, 2..7 = acts/<symbol>_f<n> */
	readonly tex: number;
	/** which set of points of the piece it is cut from */
	readonly cut: number;
};
export type PackedPart = {
	readonly name: string;
	/** vertices, triangles, sets of points in `d` */
	readonly n: readonly [number, number, number];
	/** the positions of the act at which it is stored, and which set of points it lies on there */
	readonly at: readonly number[];
	readonly put: readonly number[];
	readonly skins: readonly PackedSkin[];
	/** on show while from <= position < to (left out = always) */
	readonly show?: readonly [number, number];
	/** the piece it is painted on, by its place in the list, one that is stored at the same positions: it is carried along by that one, and
	 * turns and travels on it by itself */
	readonly on?: number;
	/** six bits a character (`packBytes`): every set of points, 12 bits each for x and y (3 bytes a vertex), quarter px of the act canvas, 64 px added; then a byte per corner of a triangle */
	readonly d: string;
};
export type PackedSymbol = {
	/** side of the act canvas, px */
	readonly size: number;
	/** share of the canvas the resting picture takes */
	readonly rest: number;
	readonly parts: readonly PackedPart[];
};

/** at one position: its middle, how far it is turned, and every vertex as seen from its middle, not turned */
type Lie = { x: number; y: number; turn: number; local: Float32Array };
export type Skin = { from: number; tex: number; uv: Float32Array };
export type Part = {
	name: string;
	count: number;
	index: Uint16Array;
	at: readonly number[];
	lies: Lie[];
	/** ... and how fast each of it changes there */
	slopes: Lie[];
	skins: Skin[];
	show?: readonly [number, number];
	on?: Part;
};
export type FlowSymbol = { size: number; parts: Part[]; textures: number[] };

/** base64 with an alphabet of its own, without a vowel: packed numbers must not happen to spell a word that no player may read (design/check_social_words.mjs) */
const DIGITS = 'BCDFGHJKLMNPQRSTVWXZbcdfghjklmnpqrstvwxz0123456789+-_.,:;!~*()[]';
export const packBytes = (list: ArrayLike<number>) => {
	let out = '';
	for (let i = 0; i < list.length; i += 3) {
		const three = (list[i] << 16) | ((list[i + 1] ?? 0) << 8) | (list[i + 2] ?? 0);
		for (let k = 0; k < Math.min(4, list.length - i + 1); k++) out += DIGITS[(three >> (18 - 6 * k)) & 63];
	}
	return out;
};
const VALUES = new Uint8Array(128);
for (let i = 0; i < 64; i++) VALUES[DIGITS.charCodeAt(i)] = i;
const bytes = (packed: string) => {
	const out = new Uint8Array(Math.floor((packed.length * 3) / 4));
	const at = (i: number) => VALUES[packed.charCodeAt(i)] || 0;
	for (let i = 0, j = 0; i < packed.length; i += 4) {
		const four = (at(i) << 18) | (at(i + 1) << 12) | (at(i + 2) << 6) | at(i + 3);
		out[j++] = four >> 16;
		out[j++] = four >> 8;
		out[j++] = four;
	}
	return out;
};

/** the slope of a monotone cubic at a key (Fritsch-Butland): flat at every turning point, `h` how far apart the keys are, `d` the rise a unit */
const joint = (h0: number, d0: number, h1: number, d1: number) => (d0 * d1 <= 0 ? 0 : (3 * (h0 + h1)) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1));

const seenFrom = (x: number, y: number, turn: number, points: Float32Array): Lie => {
	const [c, s] = [Math.cos(turn), Math.sin(turn)];
	const local = new Float32Array(points.length);
	for (let i = 0; i < points.length; i += 2) {
		const [dx, dy] = [points[i] - x, points[i + 1] - y];
		local[i] = c * dx + s * dy;
		local[i + 1] = c * dy - s * dx;
	}
	return { x, y, turn, local };
};
const lie = (points: Float32Array, before: { lie: Lie; first: Float32Array } | null): Lie => {
	const n = points.length / 2;
	let [x, y] = [0, 0];
	for (let i = 0; i < points.length; i += 2) {
		x += points[i] / n;
		y += points[i + 1] / n;
	}
	// how far it is turned since the first position: the angle that fits best, unwound along the way
	let turn = 0;
	if (before) {
		const { first } = before;
		let [fx, fy, along, across] = [0, 0, 0, 0];
		for (let i = 0; i < points.length; i += 2) {
			fx += first[i] / n;
			fy += first[i + 1] / n;
		}
		for (let i = 0; i < points.length; i += 2) {
			const [ax, ay, bx, by] = [first[i] - fx, first[i + 1] - fy, points[i] - x, points[i + 1] - y];
			along += ax * bx + ay * by;
			across += ax * by - ay * bx;
		}
		turn = Math.atan2(across, along);
		turn += Math.round((before.lie.turn - turn) / (2 * Math.PI)) * 2 * Math.PI;
	}
	return seenFrom(x, y, turn, points);
};
const slopesOf = (at: readonly number[], lies: Lie[]): Lie[] =>
	lies.map((here, k) => {
		const [a, b] = [lies[k - 1], lies[k + 1]];
		if (!a || !b) return { x: 0, y: 0, turn: 0, local: new Float32Array(here.local.length) };
		const [h0, h1] = [at[k] - at[k - 1], at[k + 1] - at[k]];
		const slope = (u: number, v: number, w: number) => joint(h0, (v - u) / h0, h1, (w - v) / h1);
		return { x: slope(a.x, here.x, b.x), y: slope(a.y, here.y, b.y), turn: slope(a.turn, here.turn, b.turn), local: here.local.map((v, i) => slope(a.local[i], v, b.local[i])) };
	});

const part = (p: PackedPart, size: number, rest: number, under?: Part): Part => {
	const [count, triangles, sets] = p.n;
	const b = bytes(p.d);
	const points = Array.from({ length: sets }, (_, set) => {
		const o = new Float32Array(count * 2);
		for (let i = 0, j = set * count * 3; i < o.length; i += 2, j += 3) {
			o[i] = (b[j] | ((b[j + 1] & 15) << 8)) / 4 - 64;
			o[i + 1] = ((b[j + 1] >> 4) | (b[j + 2] << 4)) / 4 - 64;
		}
		return o;
	});
	const lies: Lie[] = [];
	const seen = p.put.map((set, k) => {
		const its = under?.lies[k];
		return its ? seenFrom(its.x, its.y, its.turn, points[set]).local : points[set];
	});
	seen.forEach((there, k) => lies.push(lie(there, k ? { lie: lies[k - 1], first: seen[0] } : null)));
	return {
		name: p.name,
		count,
		index: Uint16Array.from(b.subarray(sets * count * 3, sets * count * 3 + triangles * 3)),
		at: p.at,
		lies,
		slopes: slopesOf(p.at, lies),
		// the resting picture covers the middle of the canvas, every other drawing the whole of it
		skins: p.skins.map(({ from, tex, cut }) => ({ from, tex, uv: points[cut].map((v) => (tex === 0 ? (v / size - (1 - rest) / 2) / rest : v / size)) })),
		show: p.show,
		on: under,
	};
};

const cache = new Map<PackedSymbol, FlowSymbol>();
export const unpackSymbol = (p: PackedSymbol): FlowSymbol => {
	const known = cache.get(p);
	if (known) return known;
	const parts: Part[] = [];
	const make = (i: number): Part => (parts[i] ??= part(p.parts[i], p.size, p.rest, p.parts[i].on === undefined ? undefined : make(p.parts[i].on!)));
	p.parts.forEach((_, i) => make(i));
	const s = { size: p.size, parts, textures: [...new Set(parts.flatMap(({ skins }) => skins.map(({ tex }) => tex)))].sort() };
	cache.set(p, s);
	return s;
};

/** a stretch of an act between two drawings; keys = [60 fps frame, position] */
export type Leg = { readonly from: number; readonly to: number; readonly keys: readonly (readonly [number, number])[] };
export type Track = {
	/** length in 60 fps frames */
	readonly frames: number;
	/** frame at which the highest drawing is reached */
	readonly peak: number;
	readonly legs: readonly Leg[];
};
export type At = { p: number; from: number; to: number };

/** monotone cubic through the keys; flat at both ends and at every turning point */
const slope = (k: Leg['keys'], i: number) => {
	if (i <= 0 || i >= k.length - 1) return 0;
	const h0 = k[i][0] - k[i - 1][0];
	const h1 = k[i + 1][0] - k[i][0];
	return joint(h0, (k[i][1] - k[i - 1][1]) / h0, h1, (k[i + 1][1] - k[i][1]) / h1);
};
/** position of an act `frame` (60 fps frames, fractions allowed) after its start; a leg runs until the next one's first key */
export const trackAt = (t: Track, frame: number): At => {
	let leg = t.legs[0];
	for (const l of t.legs) if (frame >= l.keys[0][0]) leg = l;
	const k = leg.keys;
	const f = Math.min(Math.max(frame, k[0][0]), k[k.length - 1][0]);
	let i = 0;
	while (i < k.length - 2 && f >= k[i + 1][0]) i++;
	const h = k[i + 1][0] - k[i][0];
	const u = (f - k[i][0]) / h;
	const v = 1 - u;
	const p = v * v * (1 + 2 * u) * k[i][1] + u * u * (3 - 2 * u) * k[i + 1][1] + h * u * v * (v * slope(k, i) - u * slope(k, i + 1));
	return { p, from: leg.from, to: leg.to };
};

/** what a piece is made of at a position inside the act: how much of the drawing before it and of the one after it, and of how fast each changes there */
type Mix = { a: Lie; b: Lie; sa: Lie; sb: Lie; wa: number; wb: number; ma: number; mb: number };
const mixAt = ({ at, lies, slopes }: Part, p: number): Mix => {
	const last = at.length - 1;
	let k = 0;
	while (k < last - 1 && p >= at[k + 1]) k++;
	const next = Math.min(k + 1, last);
	const h = last ? at[next] - at[k] : 1;
	const u = last ? Math.min(1, Math.max(0, (p - at[k]) / h)) : 0;
	const v = 1 - u;
	return { a: lies[k], b: lies[next], sa: slopes[k], sb: slopes[next], wa: v * v * (1 + 2 * u), wb: u * u * (3 - 2 * u), ma: h * u * v * v, mb: -h * u * u * v };
};
const blend = ({ a, b, sa, sb, wa, wb, ma, mb }: Mix, key: 'x' | 'y' | 'turn') => wa * a[key] + wb * b[key] + ma * sa[key] + mb * sb[key];

/** where the vertices are at a position inside the act: fills `out` (length count * 2) */
const lieAt = (piece: Part, p: number, out: Float32Array) => {
	const m = mixAt(piece, p);
	let [x, y, turn] = [blend(m, 'x'), blend(m, 'y'), blend(m, 'turn')];
	if (piece.on) {
		const under = mixAt(piece.on, p);
		const its = blend(under, 'turn');
		[x, y, turn] = [blend(under, 'x') + Math.cos(its) * x - Math.sin(its) * y, blend(under, 'y') + Math.sin(its) * x + Math.cos(its) * y, its + turn];
	}
	const { a, b, sa, sb, wa, wb, ma, mb } = m;
	const [c, s] = [Math.cos(turn), Math.sin(turn)];
	for (let i = 0; i < out.length; i += 2) {
		const lx = wa * a.local[i] + wb * b.local[i] + ma * sa.local[i] + mb * sb.local[i];
		const ly = wa * a.local[i + 1] + wb * b.local[i + 1] + ma * sa.local[i + 1] + mb * sb.local[i + 1];
		out[i] = x + c * lx - s * ly;
		out[i + 1] = y + s * lx + c * ly;
	}
};

/** where a piece lies at this position of the act: fills `out` (length count * 2) and says which of its skins it wears; -1 = do not draw it now */
export const place = (piece: Part, { p, from, to }: At, out: Float32Array): number => {
	const inside = Math.min(to, Math.max(from, p));
	if (piece.show && (inside < piece.show[0] || inside >= piece.show[1])) return -1;
	lieAt(piece, inside, out);
	if (p !== inside) {
		// past the end of the leg: as far on as it has come since
		const back = new Float32Array(out.length);
		lieAt(piece, 2 * inside - p, back);
		for (let i = 0; i < out.length; i++) out[i] = 2 * out[i] - back[i];
	}
	let skin = 0;
	while (skin < piece.skins.length - 1 && inside >= piece.skins[skin + 1].from) skin++;
	return skin;
};
