import type { Graphics } from 'pixi.js';
import { cap, pixelPen } from './heistFx';

// A cut stone matching the silhouette on the lobby pediment. Y is measured
// from the door centre in half-widths. The sides expand beyond every corner.
export function facetSpan(y: number) {
	if (y < -0.64 || y > 0.86) return 0;
	return y < -0.18 ? 0.6 + (y + 0.64) * (0.4 / 0.46) : (0.86 - y) / 1.04;
}
export const flareRadius = (u: number, diagonal: number) =>
	5 + 40 * Math.sin(Math.PI / 2 * cap(u / 0.42)) + diagonal * 3.4 * cap(u) ** 4;

export function diamondFlare(g: Graphics, dot: number, x: number, y: number, w: number, h: number, u: number) {
	const box = pixelPen(g, dot);
	const reach = Math.hypot(w, h);
	const r = flareRadius(u, reach);
	const amber = 0xfdab05, gold = 0xfedd23, pearl = 0xfee9a6, white = 0xfff5ce;
	const row = r < 80 ? 1 : 3;
	const start = Math.max(0, Math.ceil(y - 0.64 * r));
	const end = Math.min(h, y + 0.86 * r);
	// Narrow shafts lead the stone. Keep the edges quantised like the door.
	for (let i = 0; i < 16; i++) {
		const angle = i * Math.PI / 8 + (i % 2 ? 0.045 : -0.045);
		const extent = (0.57 + 0.13 * (i % 4)) * (r * 1.2 + 320 * u);
		const dx = Math.cos(angle), dy = Math.sin(angle);
		const spread = Math.ceil((2 + i % 3) * (1 + u * 3));
		const tipX = Math.round(x + dx * extent), tipY = Math.round(y + dy * extent);
		g.poly([x*dot,y*dot, (tipX-dy*spread)*dot,(tipY+dx*spread)*dot,
			(tipX+dx*spread*3)*dot,(tipY+dy*spread*3)*dot, (tipX+dy*spread)*dot,(tipY-dx*spread)*dot])
			.fill({ color: i % 2 ? gold : white, alpha: 0.65 * cap(u*8) });
	}
	const core = cap((u - 0.38) * 2);
	const facet = (left: number, right: number, top: number, color: number) => {
		const a = Math.max(0, Math.round(left));
		const b = Math.min(w, Math.round(right));
		if (b > a) box(a, top, b - a, row, color);
	};
	for (let yy = start; yy < end; yy += row) {
		const v = (yy - y) / r;
		const s = facetSpan(v) * r;
		const crown = v < -0.18;
		const cut = crown ? (v + 0.64) / 0.46 : (0.86 - v) / 1.04;
		const ridge = crown ? r * (0.56 - 0.16 * cut) : s * 0.4;
		const line = 1 + Math.round(0.022 * r);
		facet(x - s, x + s, yy, amber);
		if (s > line) {
			facet(x - s + line, x + s - line, yy, gold);
			facet(x - ridge, x + ridge, yy, crown ? white : pearl);
			const left = crown ? s * (1 - cut) : ridge;
			facet(x - left - line, x - left + line, yy, white);
			facet(x + ridge - line, x + ridge + line, yy, white);
			if (Math.abs(v + 0.18) < 0.025) facet(x - s, x + s, yy, white);
		}
		// The core burns out the internal facets before the board switches.
		if (core > 0) {
			const inner = facetSpan(v / core) * r * core;
			if (inner > 0) facet(x - inner, x + inner, yy, white);
		}
	}
	// Short reflections sweep across the crown like the real sign.
	if (u < 0.65) for (const side of [-1,1]) {
		const tip = x + side * 0.61 * r;
		const top = y - 0.64 * r;
		const size = Math.round(14 * Math.sin(Math.PI * cap((u - (side < 0 ? 0.14 : 0.24)) / 0.35)));
		if (size > 0) {
			box(tip - size, top, 2 * size + 1, 1, 0xfdfdfd);
			box(tip, top - size, 1, 2 * size + 1, 0xfdfdfd);
			box(tip - 1, top - 1, 3, 3, 0xfdfdfd);
		}
	}
}
