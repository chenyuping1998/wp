import type { Graphics } from 'pixi.js';
import type { HeroId } from './featureRules';

export type Point = { x: number; y: number };
export const cap = (u: number) => Math.min(1, Math.max(0, u));
const WHITE = 0xfdfdfd,
	INK = 0x0f0212,
	GOLD = 0xfedd23;
const palette = {
	hacker: [0x9a32b6, 0x01a4f3, 0x49e7fb, WHITE],
	locksmith: [0x983e1c, 0xfdab05, GOLD, 0xfee9a6],
	demolition: [0xa10513, 0xfd7c13, 0xfedd23, 0xfee9a6],
};

/** Draw in art dots. One graphics object per effect layer, no per-particle sprites. */
export function pixelPen(g: Graphics, dot: number) {
	return (x: number, y: number, w: number, h: number, color: number, alpha = 1) => {
		g.rect(Math.round(x) * dot, Math.round(y) * dot, w * dot, h * dot).fill({ color, alpha });
	};
}
type Pen = ReturnType<typeof pixelPen>;

/** A sight closes on the cell as the tool winds up. Keep the price strip clear. */
export function sight(box: Pen, hero: HeroId, target: Point, u: number, primary: boolean) {
	if (u <= 0 || u >= 1) return;
	const colors = palette[hero];
	const travel = Math.round(5 * (1 - u) ** 3);
	const len = (primary ? 9 : 5) + Math.round(3 * u);
	const color = u > 0.76 ? colors[3] : colors[2];
	const alpha = cap(u * 3) * (primary ? 1 : 0.8);
	for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
		const x = target.x + sx * (25 + travel);
		const y = target.y + sy * (17 + travel);
		const edge = x - (sx > 0 ? len - 1 : 0);
		box(edge, y - 1, len, 3, INK, alpha);
		box(x - 1, sy > 0 ? y - 5 : y, 3, 6, INK, alpha);
		box(edge, y, len, 1, color, alpha);
		box(x, sy > 0 ? y - 5 : y, 1, 6, color, alpha);
		if (primary) box(x - sx * 3 - 1, y - sy * 3 - 1, 3, 3, colors[1], alpha);
	}
}

export function flightPoint(from: Point, to: Point, arc: number, u: number) {
	return {
		x: from.x + (to.x - from.x) * u,
		y: from.y + (to.y - from.y) * u - Math.sin(u * Math.PI) * arc,
	};
}

/** A folded bundle flips edge-on, then opens before the total appears. */
export function banknote(box: Pen, from: Point, to: Point, u: number, seed: number) {
	if (u < 0 || u >= 1) return;
	const t = u * u * (2 - u);
	const p = flightPoint(from, to, 10 + (seed % 3) * 4, t);
	const half = [2,4,6,6,5,3,1,2,4,5,4,2][Math.floor(u * 12)];
	const h = half < 3 ? 2 : 3;
	const x = p.x, y = p.y;
	const tail = flightPoint(from, to, 10 + (seed % 3) * 4, Math.max(0, t - 0.12));
	box(tail.x - 2, tail.y, 4, 1, 0x78dc90);
	box(x - half - 1, y - h - 1, 2 * half + 3, h * 2 + 3, INK);
	box(x - half, y - h, 2 * half + 1, 2 * h + 1, 0x1b7b8c);
	box(x - half, y - h, 2 * half + 1, 1, 0xfee9a6);
	if (half >= 3) {
		box(x - half + 1, y - h + 1, half * 2 - 1, h * 2 - 1, 0x78dc90);
		box(x - 1, y - 2, 3, 5, 0x013c46);
		box(x, y - 1, 1, 2, WHITE);
	}
}

export function impact(box: Pen, hero: HeroId, to: Point, u: number, seed = 0) {
	if (u < 0 || u >= 1) return;
	const colors = palette[hero];
	const { x, y } = to;
	for (let i = 0; i < 16; i++) {
		const a = i * 2.4 + seed;
		const d = 4 + (1 - (1 - u) ** 3) * (16 + ((i * 17) % 19));
		const dx = Math.cos(a),
			dy = Math.sin(a);
		const px = x + dx * d,
			py = y + dy * d * 0.76 + (hero === 'demolition' ? 15 * u * u : 4 * u * u);
		const r = u < 0.45 ? 3 : u < 0.72 ? 2 : 1;
		if (hero === 'hacker') {
			box(px, py, r + (i % 3) * 2, 1, colors[1 + (i % 3)]);
			box(px - 2, py + 2, 1, 1, colors[2]);
		} else {
			box(px, py, r, r, colors[1 + (i % 3)]);
			if (i % 3 === 0 && u < 0.48) box(px - dx * 4, py - dy * 3, r, r, colors[1]);
		}
	}
	const q = Math.round(18 + 12 * cap(u * 3));
	if (hero === 'hacker' && u < 0.65) {
		for (const a of [-1, 1])
			for (const b of [-1, 1]) {
				box(x + a * q - (a > 0 ? 6 : 0), y + b * (q - 8), 7, 2, colors[2]);
				box(x + a * q, y + b * (q - 8) - (b > 0 ? 5 : 0), 2, 7, colors[2]);
			}
	} else if (hero === 'locksmith' && u < 0.65) {
		for (let j = 0; j < 8; j++) {
			const a = (j * Math.PI) / 4 + u * 2;
			box(x + Math.cos(a) * q - 1, y + Math.sin(a) * (q - 7) - 1, 3, 3, colors[(j % 2) + 2]);
		}
	} else if (hero === 'demolition' && u < 0.4) {
		for (const side of [-1, 1]) box(x + side * q - 5, y - 1, 10, 3, colors[1]);
	}
}
