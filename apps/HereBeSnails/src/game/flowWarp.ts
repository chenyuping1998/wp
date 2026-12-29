/**
 * Flow warp for the drawn symbol acts of Here Be Snails: one drawing bent toward the next, never two on screen.
 *
 * The CURRENT drawing is bent toward its neighbour before a swap, the next one relaxes out of the bent state after it; no
 * cross-fade. Four things to know, all of them in this file:
 *
 *  1. MESH: not a regular grid but a triangle net cut along the outline of what moves (a blade, a leaf, a drop). What must
 *     stand still (hilt, pot, lantern, W and label) is a separate fixed net, `under` / `over`, always taken from the same
 *     drawing, so it cannot shake: its vertices have no displacement at all. A piece with `move` (the rocking bucket) travels as a whole.
 *  2. PATH: a vertex does not travel on a straight line but on a curve through three points: the drawing as drawn (s = 0),
 *     a quarter of the way (s = 0.5) and the moment of the swap (s = 1):
 *         offset(s) = M * s + 4 * C * s * (1 - s)          for s >= 0
 *         offset(s) = (M + 4 * C) * s                      for s < 0   (leaning away: anticipation, overshoot)
 *     A blade that swings through 150 degrees keeps its length; on straight lines it would shrink half way.
 *  3. TIME: an act is one number that changes over time, the POSITION p: p = 3 is drawing 3 as drawn, p = 3.5 the swap from
 *     3 to 4. The drawing on show is the nearest whole number, s = 2 * |p - nearest|. A track (actTimeline.ts) gives p as keys
 *     [frame, p] joined by a monotone cubic (no kinks, never past a key), so speed, holds, anticipation and overshoot are all in the keys.
 *     p may also run backwards (superTurbo of h1, m2 and both wilds goes from the still at the far end down to the peak: the shorter way).
 *  4. GROWTH: the two wilds have no whole drawings to swap (`draw` and `pairs` are empty). Frame, ground, W and label are one fixed
 *     picture (texture 8); every stem, leaf, bud and flower is a part of its own in `under` with `grow`, cut from one sheet (texture 9),
 *     and its points are stored at some positions of the act; between them they run on a cubic. A leaf unrolls or a bud opens by
 *     changing to the next stage of itself, each one at its own moment, while its foot stays on the stem. p = 1 and 4 the still, 2 pulled in, 3 full bloom.
 *
 * Use (Pixi 8), per acting cell, back to front: one Mesh per piece of `sym.under`, one for the drawing on show (none when `sym.draw`
 * is empty: the wilds), one per piece of `sym.over`. Textures: 0 = the still, n = acts/<symbol>_f<n>.webp; load what `frames` lists
 * (the wilds: 8 and 9 only). Coordinates are px of the act canvas (`sym.size`), origin top left; scale the container by
 * cellArt * 1.25 / sym.size (the still is 80 % of the canvas; cellArt = drawn size of the still) and set its pivot to size / 2.
 *     const s = unpackSymbol(FLOW_WARP_SYMBOLS.h1), at = trackAt(ACT_TIMELINE.h1.win, frame), pose = poseAt(at);
 *     if (s.draw.length) bend(s, pose, positions)   // positions: Float32Array of netOf(s, pose.drawing).rest.length, texture netOf(...).tex
 *     for (const piece of s.under) mesh.visible = place(piece, at, piecePositions)   // over: the same; Float32Array of piece.rest.length
 * While no act runs the game draws the plain still, not this rig. How far an act leaves its cell: head of flowWarpSymbols.ts.
 */
export type PackedNet = {
	/** which texture: 0 = the still, 2..9 = acts/<symbol>_f<n> (a drawing may borrow the texture of another one: l1 has no use for its own f6) */
	readonly tex: number;
	/** vertices, triangles */
	readonly n: readonly [number, number];
	/**
	 * base64. Points: 12 bits each for x and y (3 bytes a vertex), quarter px of the act canvas, 64 px added; for a fixed piece that is
	 * drawn elsewhere than it was cut, the points it was cut from as well. Then one byte per triangle corner: how far back from the
	 * first vertex not used so far (0 = that new vertex).
	 */
	readonly d: string;
	readonly from?: boolean;
	/** only for pieces of `under` / `over`: on show while from <= position < to (left out = always) */
	readonly show?: readonly [number, number];
	/**
	 * only for pieces of `under` / `over` that GROW (the vines of the two wilds, see 4 above). parts: [first vertex, how many, on show from, to, positions of
	 * the act at which this part is stored, or the number of the part it moves with]; d: base64, the points of every part at each of its
	 * positions, 12 bits as above. The points in the `d` of the net itself are then the ones it was cut from.
	 */
	readonly grow?: { readonly parts: readonly (readonly [number, number, number, number, readonly number[] | number])[]; readonly d: string };
	/** only for pieces of `under` / `over` that travel as a whole (the bucket that rocks): a, b, c, d, x, y per drawing: X = a x + b y + x0, Y = c x + d y + y0 */
	readonly move?: readonly (readonly number[])[];
};
/** displacement of one drawing toward one neighbour: scales of M and C (above 0 = int8 times that scale, 0 = 12 bit points as above with 512 px added, -1 = all zero and not stored) */
export type PackedSide = readonly [number, number];
export type PackedPair = { readonly fwd: PackedSide; readonly back: PackedSide; readonly d: string };
export type PackedSymbol = {
	/** side of the act canvas, px */
	readonly size: number;
	/** share of the canvas the still takes */
	readonly rest: number;
	/** textures to load, one entry per drawing between the first and the last one, which are the still (an entry may come twice; the wilds: their plate and their sheet) */
	readonly frames: readonly number[];
	readonly under: readonly PackedNet[];
	readonly over: readonly PackedNet[];
	/** nets of drawing 1, 2, ... (the last drawing uses the net of drawing 1); empty = everything is in `under` */
	readonly draw: readonly PackedNet[];
	/** pairs[i]: drawing i + 1 and drawing i + 2 */
	readonly pairs: readonly PackedPair[];
};

type Part = { first: number; count: number; show: readonly [number, number]; at: readonly number[]; xy: Float32Array };
export type Net = {
	tex: number;
	/** x, y per vertex on the act canvas, as drawn */
	rest: Float32Array;
	/** 0..1 */
	uv: Float32Array;
	index: Uint16Array;
	show?: readonly [number, number];
	move?: readonly (readonly number[])[];
	grow?: readonly Part[];
};
export type Side = { m: Float32Array; c: Float32Array };
export type FlowSymbol = { size: number; last: number; under: Net[]; over: Net[]; draw: Net[]; pairs: { fwd: Side; back: Side }[] };

const bytes = (b64: string) => {
	const bin = atob(b64);
	const out = new Uint8Array(bin.length);
	for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
	return out;
};
const reader = (b64: string) => {
	const v = new DataView(bytes(b64).buffer);
	let at = 0;
	return {
		points: (n: number, add: number) => {
			const o = new Float32Array(n);
			for (let i = 0; i < n; i += 2, at += 3) {
				const [a, b, c] = [v.getUint8(at), v.getUint8(at + 1), v.getUint8(at + 2)];
				o[i] = (a | ((b & 15) << 8)) / 4 - add;
				o[i + 1] = ((b >> 4) | (c << 4)) / 4 - add;
			}
			return o;
		},
		i8: (n: number, k: number) => {
			const o = new Float32Array(n);
			for (let i = 0; i < n; i++) o[i] = v.getInt8(at++) * k;
			return o;
		},
		index: (n: number) => {
			const o = new Uint16Array(n);
			for (let i = 0, next = 0; i < n; i++) {
				const back = v.getUint8(at++);
				o[i] = back ? next - back : next++;
			}
			return o;
		},
	};
};

const net = (p: PackedNet, size: number, rest: number): Net => {
	const r = reader(p.d);
	const at = r.points(p.n[0] * 2, 64);
	const from = p.from ? r.points(p.n[0] * 2, 64) : at;
	const index = r.index(p.n[1] * 3);
	const uv = new Float32Array(at.length);
	// the still covers the middle `rest` of the canvas, every other drawing the whole of it
	for (let i = 0; i < uv.length; i++) uv[i] = p.tex === 0 ? (from[i] / size - (1 - rest) / 2) / rest : from[i] / size;
	const g = p.grow && reader(p.grow.d);
	const grow: Part[] | undefined = p.grow && [];
	for (const [first, count, a, b, when] of p.grow?.parts ?? [])
		grow!.push(typeof when === 'number' ? { ...grow![when], first, count, show: [a, b] } : { first, count, show: [a, b], at: when, xy: g!.points(count * when.length * 2, 64) });
	return { tex: p.tex, rest: grow ? new Float32Array(at.length) : at, uv, index, show: p.show, move: p.move, grow };
};

const cache = new Map<PackedSymbol, FlowSymbol>();
export const unpackSymbol = (p: PackedSymbol): FlowSymbol => {
	let s = cache.get(p);
	if (s) return s;
	const nets = (a: readonly PackedNet[]) => a.map((n) => net(n, p.size, p.rest));
	const draw = nets(p.draw);
	const pairs = p.pairs.map((q, i) => {
		const r = reader(q.d);
		const side = (k: PackedSide, n: number): Side => {
			const part = (scale: number) => (scale < 0 ? new Float32Array(n) : scale ? r.i8(n, scale) : r.points(n, 512));
			const m = part(k[0]);
			return { m, c: part(k[1]) };
		};
		const fwd = side(q.fwd, draw[i].rest.length);
		return { fwd, back: side(q.back, draw[(i + 1) % draw.length].rest.length) };
	});
	s = { size: p.size, last: p.frames.length + 2, under: nets(p.under), over: nets(p.over), draw, pairs };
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

/** monotone cubic through the keys (Fritsch-Butland slopes; flat at both ends and at every turning point) */
const slope = (k: Leg['keys'], i: number) => {
	if (i <= 0 || i >= k.length - 1) return 0;
	const h0 = k[i][0] - k[i - 1][0];
	const h1 = k[i + 1][0] - k[i][0];
	const d0 = (k[i][1] - k[i - 1][1]) / h0;
	const d1 = (k[i + 1][1] - k[i][1]) / h1;
	if (d0 * d1 <= 0) return 0;
	return (3 * (h0 + h1)) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1);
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

export type Pose = {
	/** the drawing on show, 1..last */
	drawing: number;
	/** index into `pairs`, and which side of it */
	pair: number;
	side: 'fwd' | 'back';
	/** 0 = as drawn, 1 = the moment of the swap, below 0 = leaning away from that neighbour */
	s: number;
};
export const poseAt = ({ p, from, to }: At): Pose => {
	const drawing = Math.min(to, Math.max(from, Math.floor(p + 0.5)));
	const off = p - drawing;
	const ahead = drawing === to ? false : drawing === from ? true : off >= 0;
	return { drawing, pair: ahead ? drawing - 1 : drawing - 2, side: ahead ? 'fwd' : 'back', s: ahead ? off * 2 : -off * 2 };
};

/** a piece that grows: every part on a cubic through its stored positions (slope = weighted mean of both neighbours); a part that is not on show shrinks to a point */
const growAt = (piece: Net, p: number, out: Float32Array) => {
	for (const { first, count, show, at, xy } of piece.grow!) {
		const [from, n] = [first * 2, count * 2];
		if (p < show[0] || p >= show[1]) {
			out.fill(0, from, from + n);
			continue;
		}
		const last = at.length - 1;
		if (!last) {
			out.set(xy, from);
			continue;
		}
		const q = Math.min(Math.max(p, at[0]), at[last]);
		let i = 0;
		while (i < last - 1 && q >= at[i + 1]) i++;
		const h = at[i + 1] - at[i];
		const u = (q - at[i]) / h;
		const v = 1 - u;
		// weights of the four stored positions i - 1 .. i + 2
		const w = [0, v * v * (1 + 2 * u), u * u * (3 - 2 * u), 0];
		const tilt = (j: number, k: number) => {
			const add = (a: number, share: number) => {
				const s = (k * share) / (at[a + 1] - at[a]);
				w[a - i + 1] -= s;
				w[a - i + 2] += s;
			};
			if (j === 0) return add(0, 1);
			if (j === last) return add(last - 1, 1);
			const [h0, h1] = [at[j] - at[j - 1], at[j + 1] - at[j]];
			add(j - 1, h1 / (h0 + h1));
			add(j, h0 / (h0 + h1));
		};
		tilt(i, h * u * v * v);
		tilt(i + 1, -h * u * u * v);
		for (let k = 0; k < n; k++) {
			let x = 0;
			for (let j = 0; j < 4; j++) if (w[j]) x += w[j] * xy[(i + j - 1) * n + k];
			out[from + k] = x;
		}
	}
};

/** where a piece of `under` / `over` is at this position of the act: fills `out` (length rest.length); false = do not draw it now */
export const place = (piece: Net, { p, from, to }: At, out: Float32Array): boolean => {
	if (piece.show && (p < piece.show[0] || p >= piece.show[1])) return false;
	if (piece.grow) growAt(piece, p, out);
	else if (!piece.move) out.set(piece.rest);
	else {
		const i = Math.min(to - 1, Math.max(from, Math.floor(p)));
		const [a, b] = [piece.move[i - 1], piece.move[i]];
		const k = a.map((v, j) => v + (b[j] - v) * (p - i));
		for (let j = 0; j < out.length; j += 2) {
			const [x, y] = [piece.rest[j], piece.rest[j + 1]];
			out[j] = k[0] * x + k[1] * y + k[4];
			out[j + 1] = k[2] * x + k[3] * y + k[5];
		}
	}
	return true;
};

/** the net of the drawing on show */
export const netOf = (s: FlowSymbol, drawing: number) => s.draw[(drawing - 1) % s.draw.length];
/** vertex positions of the drawing on show, bent: fills `out` (length netOf(...).rest.length), px of the act canvas */
export const bend = (sym: FlowSymbol, pose: Pose, out: Float32Array): Float32Array => {
	const { rest } = netOf(sym, pose.drawing);
	const { m, c } = sym.pairs[pose.pair][pose.side];
	const s = pose.s;
	const a = s;
	const b = s >= 0 ? 4 * s * (1 - s) : 4 * s;
	for (let i = 0; i < rest.length; i++) out[i] = rest[i] + m[i] * a + c[i] * b;
	return out;
};
