/**
 * The cooks' hand-drawn moves' in-between warps (2026-12-29), ported from Static Shift (12-28), Sumo Monkey's method
 * (approved 12-03). Until now a drawing stood dead still for its hold and was cut to the next one: motion_life.py counted
 * 10 jumps on a 25.8x win. Now a drawing is pushed along a coarse mesh toward the next one over its last 50 ms, and the
 * next one starts pulled back toward it: one drawing on screen at a time, never two blended. The meshes:
 * design/人物逐格_20261209/warp_table.py, from the very pictures the game loads.
 * Times here are seconds (Static's are frames).
 */
type Entry = { art: Record<string, string>; canvas: number[]; grid: number[]; unit: number; pairs: Record<string, string>; dropped: string[] };
/** who (cook / pepper) -> sheet (bigwin / trigger / levelup) */
export type CastWarps = Record<string, Record<string, Entry>>;
export type Warp = { data: Int8Array; gx: number; gy: number; cw: number; ch: number; px: number; py: number; unit: number };

const decoded = new WeakMap<Entry, Map<string, Int8Array | null>>();

const KEY = /^ppCastDrawn_(cook|pepper)_(bigwin|trigger|levelup)_(.+)$/;
type Drawing = { name: string; key: string };

/** the mesh that takes drawing `from` toward drawing `to`, or null (that pair cuts) */
export function warpFor(warps: CastWarps | null, from: Drawing, to: Drawing): Warp | null {
	// the rest drawing belongs to every sheet: the other one says which
	const id_ = KEY.exec(from.key) ?? KEY.exec(to.key);
	const e = id_ ? warps?.[id_[1]]?.[id_[2]] : undefined;
	const [a, b] = [from.name, to.name];
	if (!e || a === b) return null;
	let cache = decoded.get(e);
	if (!cache) decoded.set(e, (cache = new Map()));
	const id = `${a}>${b}`;
	let data = cache.get(id);
	if (data === undefined) {
		const s = e.pairs[id];
		data = s ? Int8Array.from(atob(s), (c) => (c.charCodeAt(0) << 24) >> 24) : null;
		cache.set(id, data);
	}
	return data ? { data, gx: e.grid[0], gy: e.grid[1], cw: e.canvas[0], ch: e.canvas[1], px: e.canvas[2], py: e.canvas[3], unit: e.unit } : null;
}

/** displacement (px of the drawing) at (lx, ly) from the pinned point between the feet; bilinear over the grid */
export function sampleWarp(w: Warp, lx: number, ly: number, out: [number, number]): [number, number] {
	const fx = ((lx + w.px) / (w.cw - 1)) * (w.gx - 1);
	const fy = ((ly + w.py) / (w.ch - 1)) * (w.gy - 1);
	const x0 = Math.max(0, Math.min(w.gx - 2, Math.floor(fx)));
	const y0 = Math.max(0, Math.min(w.gy - 2, Math.floor(fy)));
	const tx = Math.max(0, Math.min(1, fx - x0));
	const ty = Math.max(0, Math.min(1, fy - y0));
	const k = (y0 * w.gx + x0) * 2;
	const row = w.gx * 2;
	for (let c = 0; c < 2; c++) {
		const top = w.data[k + c] * (1 - tx) + w.data[k + 2 + c] * tx;
		const low = w.data[k + row + c] * (1 - tx) + w.data[k + row + 2 + c] * tx;
		out[c] = (top * (1 - ty) + low * ty) * w.unit;
	}
	return out;
}

/** seconds at each end of a drawing's hold that move (3 frames at 60 fps) */
export const WARP_EDGE = 0.05;

/**
 * Where a drawing stands `at` seconds into its `hold`: pulled back toward the one before (-1), on its own (0), or pushed
 * toward the next (1), and how far along the mesh (0..1). null = no neighbour on that side
 * (the rig itself, which stands on the very picture the first and last drawings are).
 */
export function warpAt(at: number, hold: number, before: number | null, after: number | null): { toward: -1 | 0 | 1; amount: number } {
	const mine = Math.min(WARP_EDGE, hold / 2);
	if (before !== null && at < mine) {
		const theirs = Math.min(WARP_EDGE, before / 2);
		return { toward: -1, amount: 1 - (theirs + at) / (theirs + mine) };
	}
	if (after !== null && at > hold - mine) {
		const theirs = Math.min(WARP_EDGE, after / 2);
		return { toward: 1, amount: Math.min(1, (at - (hold - mine)) / (mine + theirs)) };
	}
	return { toward: 0, amount: 0 };
}

/** a drawing held 0.1 s or more breathes about the feet, so a pose never freezes next to the 60 fps scene */
export function holdBreath(at: number, hold: number): [number, number] {
	if (hold < 0.1) return [1, 1];
	const s = Math.sin(Math.PI * Math.min(1, Math.max(0, at / hold)));
	return [1 - 0.004 * s, 1 + 0.009 * s];
}
