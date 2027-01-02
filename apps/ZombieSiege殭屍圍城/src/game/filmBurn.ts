/**
 * The film catches in the gate: a hole burns open in the picture and lets the next one through. After PixelFX
 * transitions/burn-away (MIT, design/CREDITS_FX.md): the same ragged field, ember line, tongues and embers, worked out
 * for the screen the player has, in this game's palette. Coordinates are burn dots, `dot` screen px each.
 */
import type { Graphics as PixiGraphics } from 'pixi.js';

/** white-hot to char, and how far from the burning edge each ends, in dots (palette_zombie.json) */
const LINE = [
	[0xfdfdfd, 0.9], [0xfeef6f, 1.8], [0xfdcb25, 2.6], [0xfc8718, 3.5], [0xca4f09, 4.4], [0xfc2422, 5.2], [0xb31217, 6.2], [0x1c0618, 8.5],
] as const;
/** a tongue's layers: width, height, colour */
const TONGUE = [[1, 1, 0xfc2422], [0.76, 0.86, 0xfc8718], [0.54, 0.66, 0xfdcb25], [0.3, 0.4, 0xfdfdfd]] as const;
const SCORCH = 0x1c0618;
const SPREAD = 100;
const EMBERS = 90;
/** how long the burning edge itself takes to be gone past the last corner, field units */
const PAST = 14;

const hash = (x: number, y: number, s: number) => {
	let h = (x * 374761393 + y * 668265263 + s * 974711) | 0;
	h = Math.imul(h ^ (h >>> 13), 1274126177);
	return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
const noise = (x: number, y: number, s: number) => {
	const xi = Math.floor(x);
	const yi = Math.floor(y);
	const fx = x - xi;
	const fy = y - yi;
	const u = fx * fx * (3 - 2 * fx);
	const v = fy * fy * (3 - 2 * fy);
	const a = hash(xi, yi, s) * (1 - u) + hash(xi + 1, yi, s) * u;
	const b = hash(xi, yi + 1, s) * (1 - u) + hash(xi + 1, yi + 1, s) * u;
	return (a * (1 - v) + b * v) * 2 - 1;
};

export type Burn = {
	dot: number; w: number; h: number;
	/** when the fire reaches a dot, and how many dots one unit of that is */
	when: Float32Array; steep: Float32Array; lo: number; hi: number;
	/** the edge, its flames and its embers */
	image: ImageData;
	embers: { x: number; y: number; vx: number; vy: number; life: number; big: boolean; born: number }[];
};

/** `x`, `y`: where it starts, 0..1 of the screen */
export const makeBurn = (width: number, height: number, x: number, y: number, seed = 3): Burn => {
	const dot = Math.max(1, Math.round(Math.max(width, height) / 480));
	const w = Math.ceil(width / dot);
	const h = Math.ceil(height / dot);
	const when = new Float32Array(w * h);
	const steep = new Float32Array(w * h);
	const ox = x * w;
	const oy = y * h;
	// two small ones that catch a moment later
	const more = [-1, 1].map((s) => ({ x: ox + s * w * (0.2 + 0.06 * hash(s + 2, 1, seed)), y: oy + h * 0.24 * (hash(s + 2, 2, seed) - 0.5), late: 30 + 12 * hash(s + 2, 3, seed) }));
	let lo = Infinity;
	let hi = -Infinity;
	// the coarse noise is smooth: worked out on every fourth dot and filled in between
	const cw = Math.ceil(w / 4) + 2;
	const coarse = new Float32Array(cw * (Math.ceil(h / 4) + 2));
	for (let j = 0; j * 4 < h + 4; j++) for (let i = 0; i < cw; i++) coarse[j * cw + i] = 15 * noise(i / 10, j / 10, seed) + 7 * noise(i / 4.5, j / 4.5, seed + 1);
	for (let j = 0; j < h; j++)
		for (let i = 0; i < w; i++) {
			let v = Math.hypot((i - ox) / (w / 2), (j - oy) / (h / 2)) * SPREAD;
			for (const m of more) v = Math.min(v, m.late + Math.hypot((i - m.x) / (w / 2), (j - m.y) / (h / 2)) * SPREAD * 1.15);
			const ci = i >> 2;
			const cj = j >> 2;
			const u = (i & 3) / 4;
			const t = (j & 3) / 4;
			const c = cj * cw + ci;
			v += (coarse[c] * (1 - u) + coarse[c + 1] * u) * (1 - t) + (coarse[c + cw] * (1 - u) + coarse[c + cw + 1] * u) * t;
			v += 2.2 * noise(i / 6, j / 6, seed + 2);
			when[j * w + i] = v;
			if (v < lo) lo = v;
			if (v > hi) hi = v;
		}
	for (let j = 0; j < h; j++)
		for (let i = 0; i < w; i++) {
			const at = j * w + i;
			const gx = when[j * w + Math.min(w - 1, i + 2)] - when[j * w + Math.max(0, i - 2)];
			const gy = when[Math.min(h - 1, j + 2) * w + i] - when[Math.max(0, j - 2) * w + i];
			steep[at] = 4 / Math.max(0.8, Math.hypot(gx, gy));
		}
	const embers = Array.from({ length: EMBERS }, (_, i) => {
		const ex = hash(i, 1, seed + 5) * w;
		const ey = hash(i, 2, seed + 5) * h;
		return {
			x: ex, y: ey, vx: (hash(i, 3, seed + 5) - 0.5) * 50, vy: -40 - 70 * hash(i, 4, seed + 5), life: 0.35 + 0.5 * hash(i, 5, seed + 5), big: i % 4 === 0,
			born: when[Math.min(h - 1, Math.floor(ey)) * w + Math.min(w - 1, Math.floor(ex))],
		};
	});
	return { dot, w, h, when, steep, lo, hi, image: new ImageData(w, h), embers };
};

/** how far the fire has come `u` 0..1 into it: quick to open, easing into the corners */
const reach = (b: Burn, u: number) => b.lo - 2 + (b.hi - b.lo + 2 + PAST) * (1 - (1 - Math.min(1, Math.max(0, u))) ** 1.9);

/** the hole as a mask in screen px; `outside`: what is still there instead */
export const cutBurn = (g: PixiGraphics, b: Burn, u: number, outside = false) => {
	const { w, h, dot, when } = b;
	// half the ember line's own width further, so no old picture shows through it
	const k = reach(b, u);
	for (let j = 0; j < h; j++) {
		let from = -1;
		for (let i = 0; i <= w; i++) {
			const open = i < w && (when[j * w + i] < k + 1) !== outside;
			if (open && from < 0) from = i;
			if (!open && from >= 0) {
				g.rect(from * dot, j * dot, (i - from) * dot, dot);
				from = -1;
			}
		}
	}
	g.fill(0xffffff);
};

/** the edge, its flames and embers, into `b.image`; `seconds`: how long the whole burn takes */
export const paintBurn = (b: Burn, u: number, seconds: number) => {
	const { w, h, when, steep } = b;
	const paint = b.image.data;
	paint.fill(0);
	if (u < 0 || u >= 1) return;
	const k = reach(b, u);
	const t = u * seconds;
	const put = (x: number, y: number, color: number) => {
		if (x < 0 || y < 0 || x >= w || y >= h) return;
		const i = (y * w + x) * 4;
		paint[i] = (color >> 16) & 255;
		paint[i + 1] = (color >> 8) & 255;
		paint[i + 2] = color & 255;
		paint[i + 3] = 255;
	};
	const edge: number[] = [];
	for (let at = 0; at < when.length; at++) {
		const e = when[at] - k;
		if (e < 0 || e > 60) continue;
		const s = e * steep[at];
		if (s > 17) continue;
		if (s < 1) edge.push(at);
		const x = at % w;
		const y = (at / w) | 0;
		// it burns hotter in places
		const heat = 0.8 + 0.5 * hash(x >> 3, y >> 3, 7);
		let band = 0;
		while (band < LINE.length && s >= LINE[band][1] * heat) band++;
		if (band < LINE.length) put(x, y, LINE[band][0]);
		// scorched ahead of it, in two steps of dots
		else if (s < 12 ? (x + y) % 2 === 0 : x % 2 === 0 && y % 2 === 0) put(x, y, SCORCH);
	}
	const beat = Math.floor(t * 18);
	for (const at of edge) {
		const x = at % w;
		const y = (at / w) | 0;
		// tall where it burns upwards, and only a few of them
		if (hash(x, y >> 3, 11) > 0.16) continue;
		const up = y > 2 && when[at - 2 * w] > when[at];
		const tall = (up ? 9 : 5) + 9 * hash(x >> 1, beat, 13);
		const lean = (hash(x >> 2, beat, 17) - 0.5) * 5;
		for (const [lw, lh, color] of TONGUE)
			for (let r = 0; r <= tall * lh; r++) {
				const v = r / Math.max(1, tall * lh);
				const half = 2.3 * lw * (1 - v) ** 0.85;
				const cx = x + lean * v * v * lh;
				for (let px = Math.round(cx - half); px <= Math.round(cx + half); px++) put(px, y - r, color);
			}
	}
	for (const q of b.embers) {
		// when the fire got to where it lay
		const passed = 1 - (1 - Math.min(1, Math.max(0, (q.born - b.lo + 2) / (b.hi - b.lo + 2 + PAST)))) ** (1 / 1.9);
		const age = (u - passed) * seconds;
		if (age < 0 || age > q.life) continue;
		const x = Math.round(q.x + q.vx * age);
		const y = Math.round(q.y + q.vy * age);
		const color = age < q.life * 0.35 ? 0xfeef6f : age < q.life * 0.7 ? 0xfc8718 : 0xb31217;
		put(x, y, color);
		if (q.big) {
			put(x + 1, y, color);
			put(x, y + 1, color);
			put(x + 1, y + 1, color);
		}
	}
};
