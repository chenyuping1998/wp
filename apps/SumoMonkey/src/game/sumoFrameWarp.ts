/**
 * The drawn moves' warp meshes (2026-11-24, Stone 「一格一格想辦法用程式修到沒破綻」, picked 「做進遊戲」 after
 * design/qa/review_1124c/相撲猴_程式補格對照.mp4). Built by design/sumo_frames/warp_table.py from the very atlases the
 * game loads: for two neighbouring drawings a -> b, a GX x GY grid of displacements over a canvas on which every drawing
 * of the move stands on the same pinned foot (the sprite's anchor sits at canvas (px, py)). CastFrames pushes the
 * drawing on screen along it (sumoFrameTimeline.warpAt) — one drawing at a time, never two blended.
 *
 * A table built from another atlas order (a drawing added or removed since) is ignored, so a stale table can only
 * fall back to the hard swaps, never warp the wrong drawing. design/check_frame_warp.mjs fails the build first.
 *
 * No svelte / pixi imports here: the build gate imports it in node.
 */
import table from './sumoFrameWarp.json';

type Entry = { order: string[]; canvas: number[]; grid: number[]; unit: number; pairs: Record<string, string> };
export type Warp = { data: Int8Array; gx: number; gy: number; cw: number; ch: number; px: number; py: number; unit: number };

const TABLE = table as unknown as Record<string, Entry>;
const cache = new Map<string, Int8Array | null>();

function decode(s: string): Int8Array {
	const bin = atob(s);
	const out = new Int8Array(bin.length);
	for (let i = 0; i < bin.length; i++) out[i] = (bin.charCodeAt(i) << 24) >> 24;
	return out;
}

/** the mesh that takes drawing `a` toward drawing `b` of move `key` (cast_move), or null (no warp: hard swap) */
export function warpFor(key: string, order: readonly string[], a: string | undefined, b: string | undefined): Warp | null {
	if (!a || !b || a === b) return null;
	const e = TABLE[key];
	if (!e || e.order.length !== order.length || e.order.some((n, i) => n !== order[i])) return null;
	const id = `${key}|${a}>${b}`;
	let d = cache.get(id);
	if (d === undefined) {
		const s = e.pairs[`${a}>${b}`];
		d = s ? decode(s) : null;
		cache.set(id, d);
	}
	if (!d) return null;
	return { data: d, gx: e.grid[0], gy: e.grid[1], cw: e.canvas[0], ch: e.canvas[1], px: e.canvas[2], py: e.canvas[3], unit: e.unit };
}

/** displacement (px of the drawing) at the point (lx, ly) relative to the pinned foot; bilinear over the grid */
export function sampleWarp(w: Warp, lx: number, ly: number, out: [number, number]): [number, number] {
	const fx = ((lx + w.px) / (w.cw - 1)) * (w.gx - 1);
	const fy = ((ly + w.py) / (w.ch - 1)) * (w.gy - 1);
	const x0 = Math.max(0, Math.min(w.gx - 2, Math.floor(fx)));
	const y0 = Math.max(0, Math.min(w.gy - 2, Math.floor(fy)));
	const tx = Math.max(0, Math.min(1, fx - x0));
	const ty = Math.max(0, Math.min(1, fy - y0));
	const at = (x: number, y: number, c: number) => w.data[(y * w.gx + x) * 2 + c];
	for (let c = 0; c < 2; c++) {
		const top = at(x0, y0, c) * (1 - tx) + at(x0 + 1, y0, c) * tx;
		const bot = at(x0, y0 + 1, c) * (1 - tx) + at(x0 + 1, y0 + 1, c) * tx;
		out[c] = (top * (1 - ty) + bot * ty) * w.unit;
	}
	return out;
}

/** every pair the table holds for a move, for the build gate */
export function warpPairs(key: string): { order: string[]; pairs: string[] } | null {
	const e = TABLE[key];
	return e ? { order: e.order, pairs: Object.keys(e.pairs) } : null;
}
