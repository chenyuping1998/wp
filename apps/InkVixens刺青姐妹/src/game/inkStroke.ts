import type { Graphics } from 'pixi.js';

/** The game's own ink, drawn rather than sampled: blots, the needle and a line that is still wet. */
export type Pt = { x: number; y: number };
export const INK = 0x120d16;
export const BONE = 0xf4e6d2;

const noise = (n: number) => {
	const v = Math.sin(n * 127.1) * 43758.5453;
	return v - Math.floor(v);
};

/** an uneven blot: round lobes, never a circle and never a star */
export function inkBlot(g: Graphics, x: number, y: number, radius: number, seed: number, color: number, alpha: number) {
	if (radius <= 0.5 || alpha <= 0) return;
	const n = 11;
	const points = Array.from({ length: n }, (_, i) => {
		const a = (i / n) * Math.PI * 2 + seed;
		const k = radius * (0.84 + 0.3 * noise(seed * 7.3 + i));
		return { x: x + Math.cos(a) * k, y: y + Math.sin(a) * k };
	});
	const mid = (a: Pt, b: Pt) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
	const first = mid(points[n - 1], points[0]);
	g.moveTo(first.x, first.y);
	points.forEach((p, i) => {
		const m = mid(p, points[(i + 1) % n]);
		g.quadraticCurveTo(p.x, p.y, m.x, m.y);
	});
	g.closePath().fill({ color, alpha });
}

/** the inked line: skin-tone halo, black ink, a thin core of colour. `bleed` 0..1 lets the ink spread and dry */
export function inkLine(g: Graphics, points: Pt[], width: number, color: number, alpha = 1, bleed = 0) {
	if (points.length < 2 || alpha <= 0) return;
	const trace = () => {
		g.moveTo(points[0].x, points[0].y);
		for (const p of points.slice(1)) g.lineTo(p.x, p.y);
	};
	const round = { cap: 'round', join: 'round' } as const;
	trace();
	g.stroke({ ...round, color: BONE, width: width * (2 + bleed * 1.2), alpha: alpha * 0.42 * (1 - bleed * 0.5) });
	trace();
	g.stroke({ ...round, color: INK, width: width * (1.2 + bleed * 0.6), alpha });
	trace();
	g.stroke({ ...round, color, width: width * 0.46, alpha });
}

/** the working end of the machine: tip at (0, 0), body up and to the right */
export function drawNeedle(g: Graphics, size: number, accent: number) {
	g.moveTo(0, 0).lineTo(size * 0.2, -size * 0.34).lineTo(size * 0.27, -size * 0.3).closePath().fill({ color: 0xe9eef2 });
	g.poly([size * 0.16, -size * 0.36, size * 0.3, -size * 0.27, size * 0.62, -size * 0.8, size * 0.44, -size * 0.91]).fill({ color: 0x2a2f36 });
	g.poly([size * 0.21, -size * 0.42, size * 0.25, -size * 0.395, size * 0.5, -size * 0.85, size * 0.46, -size * 0.87]).fill({ color: 0x8c97a3 });
	g.poly([size * 0.33, -size * 0.62, size * 0.48, -size * 0.53, size * 0.52, -size * 0.6, size * 0.37, -size * 0.69]).fill({ color: accent });
}

/** the part of a polyline up to `length` px along it, and its end point */
export function cutLine(points: Pt[], length: number): Pt[] {
	const out = [points[0]];
	let left = length;
	for (let i = 1; i < points.length; i++) {
		const a = points[i - 1], b = points[i];
		const d = Math.hypot(b.x - a.x, b.y - a.y);
		if (left < d) {
			if (left > 0) out.push({ x: a.x + ((b.x - a.x) * left) / d, y: a.y + ((b.y - a.y) * left) / d });
			return out;
		}
		out.push(b);
		left -= d;
	}
	return out;
}
