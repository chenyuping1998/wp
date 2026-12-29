/**
 * Flow warp: one drawing bent toward the next (12-24, Stone 「動作要很順看不出來是逐格的那種 但不能很卡」).
 *
 * A drawn act is a handful of drawings shown one after another, and between two of them the picture jumps. A fade from
 * one into the next puts both on screen (a second arm, two mouths, two balls: tried four times 12-20/21 and withdrawn).
 * Here the ONE drawing on show is moved instead: an optical-flow grid made offline
 * (new-games/tan-lines/art/2026-12-24-flow-warp/tools/flow_mesh.py) says how each part of drawing A travels to where it
 * is in drawing B. Ahead of a swap A bends along that grid; after it B starts bent back toward A and relaxes into itself.
 * One texture at every frame, no new textures, and a part the flow could not follow (an arm that travels far) simply
 * does not move, so it swaps as before.
 */
export type WarpGrid = {
	cols: number;
	rows: number;
	/** the texture size the grid was measured on */
	tw: number;
	th: number;
	/** (rows + 1) * (cols + 1) vertices, x then y, in texture px */
	d: Float32Array;
};
export type WarpPair = { fwd: WarpGrid; back: WarpGrid };
/** how the art on show is bent this frame: `amount` of the grid's full move */
export type Warp = { grid: WarpGrid; amount: number };

export type Packed = { readonly fwd: readonly [number, number, number]; readonly back: readonly [number, number, number]; readonly d: string };

const bytes = (b64: string) => {
	const bin = atob(b64);
	const out = new Int8Array(bin.length);
	for (let i = 0; i < bin.length; i++) out[i] = (bin.charCodeAt(i) << 24) >> 24;
	return out;
};

const cache = new Map<Packed, WarpPair>();
/** `from` / `to`: texture sizes of the two drawings */
export const warpPair = (p: Packed, from: readonly [number, number], to: readonly [number, number]): WarpPair => {
	let pair = cache.get(p);
	if (pair) return pair;
	const raw = bytes(p.d);
	const nf = (p.fwd[0] + 1) * (p.fwd[1] + 1) * 2;
	const grid = (g: readonly [number, number, number], size: readonly [number, number], at: number, n: number): WarpGrid => {
		const d = new Float32Array(n);
		for (let i = 0; i < n; i++) d[i] = raw[at + i] * g[2];
		return { cols: g[0], rows: g[1], tw: size[0], th: size[1], d };
	};
	pair = { fwd: grid(p.fwd, from, 0, nf), back: grid(p.back, to, nf, (p.back[0] + 1) * (p.back[1] + 1) * 2) };
	cache.set(p, pair);
	return pair;
};

/** the longest stretch of a drawing's hold (in the clip's own time unit) spent travelling at either end */
const smooth = (u: number) => u * u * (3 - 2 * u);

export type WarpAt = {
	/** the drawing on show */
	index: number;
	/** the swap it is travelling through (between drawing `pair` and `pair + 1`), or -1 when it stands as drawn */
	pair: number;
	side: 'fwd' | 'back';
	amount: number;
};

/**
 * Where a clip is at time `t`: which drawing, and how far it is bent toward its neighbour. `holds` are the drawings'
 * show times; `travel` is how much of a hold, at most, is spent moving at each end (a long hold keeps its still middle:
 * the peak of an act stays a pose). The first and last drawing have one neighbour, so they may travel their whole hold.
 */
export const warpAt = (holds: readonly number[], t: number, travel: number): WarpAt => {
	const n = holds.length;
	const m = (i: number) => (i === 0 || i === n - 1 ? Math.min(holds[i], travel) : Math.min(holds[i] / 2, travel));
	let start = 0;
	let i = 0;
	while (i < n - 1 && t >= start + holds[i]) start += holds[i++];
	const local = t - start;
	const plateau = (k: number) => holds[k] > 2 * travel + 1e-6 || k === 0 || k === n - 1;
	const ease = (u: number, a: number, b: number) => (plateau(a) || plateau(b) ? u + 0.6 * (smooth(u) - u) : u);
	if (i > 0 && local < m(i)) {
		const w = m(i - 1) + m(i);
		const u = Math.min(1, Math.max(0, (local + m(i - 1)) / w));
		return { index: i, pair: i - 1, side: 'back', amount: 1 - ease(u, i - 1, i) };
	}
	if (i < n - 1 && local > holds[i] - m(i)) {
		const w = m(i) + m(i + 1);
		const u = Math.min(1, Math.max(0, (local - (holds[i] - m(i))) / w));
		return { index: i, pair: i, side: 'fwd', amount: ease(u, i, i + 1) };
	}
	return { index: i, pair: -1, side: 'fwd', amount: 0 };
};
