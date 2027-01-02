<script lang="ts">
	/**
	 * The loader as a piece of the theme instead of a 4 px bar (2026-11-15):
	 *   volt   a lab voltmeter: copper bezel, the charge arc fills, the needle rides it with a little tremor
	 *   mummy  an hourglass: the top bulb drains into the bottom as it loads, a thin stream between
	 *   fang   the blood moon: a dark moon that fills with red from below, its surface rippling
	 * Drawn in code (pixi v8 Graphics), soft light only — no star sparkles or hard rings (see memory:
	 * no-sparkle-particles). Same file in the three games.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BODY_FONT } from '../game/fonts';

	const props: { theme: 'volt' | 'mummy' | 'fang' | 'bloom'; progress: number; label: string; reducedMotion?: boolean; x: number; y: number; scale?: number } = $props();
	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	const p = $derived(Math.max(0, Math.min(1, props.progress / 100)));
	const live = $derived(props.reducedMotion ? 0 : 1);
	const R = 64;

	function soft(g: PixiGraphics, x: number, y: number, r: number, color: number, a: number) {
		for (let k = 6; k >= 1; k--) g.circle(x, y, r * (0.5 + k * 0.16)).fill({ color, alpha: a / 6 });
	}

	function volt(g: PixiGraphics) {
		g.clear();
		const A0 = (210 * Math.PI) / 180, SWEEP = (240 * Math.PI) / 180;
		const ang = (u: number) => A0 - SWEEP * u;
		soft(g, 0, 0, R * 1.25, 0x4ff0c8, 0.1 + 0.08 * p);
		g.circle(0, 0, R + 9).fill({ color: 0x1b2128 }).stroke({ color: 0xc47a3a, width: 5 });
		g.circle(0, 0, R + 2).stroke({ color: 0x7a4a24, width: 2 });
		g.circle(0, 0, R).fill({ color: 0x0d151b });
		for (let k = 0; k <= 10; k++) {
			const a = ang(k / 10), r1 = R - 6, r2 = R - (k % 5 === 0 ? 17 : 11);
			g.moveTo(Math.cos(a) * r1, -Math.sin(a) * r1).lineTo(Math.cos(a) * r2, -Math.sin(a) * r2).stroke({ color: 0xf2e8d0, width: k % 5 === 0 ? 3 : 2, alpha: 0.85 });
		}
		// the charge arc (track, then fill)
		const rr = R - 25;
		const sx = Math.cos(-A0) * rr, sy = Math.sin(-A0) * rr;                         // screen angles: y down
		g.moveTo(sx, sy).arc(0, 0, rr, -A0, -A0 + SWEEP).stroke({ color: 0x1f3a3c, width: 7, cap: 'round' });
		if (p > 0.005) g.moveTo(sx, sy).arc(0, 0, rr, -A0, -A0 + SWEEP * p).stroke({ color: 0x4ff0c8, width: 7, cap: 'round' });
		const tremor = live * (Math.sin(t * 23) * 0.012 + Math.sin(t * 37) * 0.008) * (p < 1 ? 1 : 0.3);
		const na = ang(Math.max(0, Math.min(1, p + tremor)));
		g.moveTo(-Math.cos(na) * 8, Math.sin(na) * 8).lineTo(Math.cos(na) * (R - 14), -Math.sin(na) * (R - 14)).stroke({ color: 0xe0604f, width: 4, cap: 'round' });
		g.circle(0, 0, 8).fill({ color: 0xc47a3a }).stroke({ color: 0x7a4a24, width: 2 });
		// a soft glow riding the tip of the charge (not a sparkle)
		const ta = ang(p), tx = Math.cos(ta) * rr, ty = -Math.sin(ta) * rr;
		soft(g, tx, ty, 9 + 2 * Math.sin(t * 9) * live, 0x9ffff0, 0.55);
	}

	function mummy(g: PixiGraphics) {
		g.clear();
		const w = R * 0.62, h = R * 0.9, neck = 5;
		soft(g, 0, 0, R * 1.2, 0xffc46b, 0.12);
		// glass
		const glass = () => g.moveTo(-w, -h).lineTo(w, -h).lineTo(neck, 0).lineTo(w, h).lineTo(-w, h).lineTo(-neck, 0).closePath();
		glass(); g.fill({ color: 0x1a2a2c, alpha: 0.65 });
		// top sand: a level that sinks toward the neck (area ~ 1 - p)
		const top = Math.max(0, 1 - p);
		if (top > 0.01) {
			const lvl = -h * Math.sqrt(top) * 0.92;
			const half = (yy: number) => neck + (w - neck) * (-yy / h);
			g.moveTo(-half(lvl), lvl).lineTo(half(lvl), lvl).lineTo(neck, -1).lineTo(-neck, -1).closePath().fill({ color: 0xe8b866 });
		}
		// bottom pile: a mound that rises with p
		if (p > 0.01) {
			const ph = h * 0.92 * Math.sqrt(p), base = h - 2;
			const half = (yy: number) => neck + (w - neck) * (yy / h);
			g.moveTo(-half(base) + 2, base).quadraticCurveTo(0, base - ph * 1.25, half(base) - 2, base).closePath().fill({ color: 0xd9a24e });
			g.moveTo(-half(base) + 2, base).lineTo(half(base) - 2, base).stroke({ color: 0xb07a32, width: 2 });
		}
		// the stream
		if (p < 1) {
			const wob = live * Math.sin(t * 14) * 0.6;
			g.moveTo(wob, 0).lineTo(-wob * 0.5, h - 4 - h * 0.9 * Math.sqrt(p) * 0.9).stroke({ color: 0xf3cf86, width: 2.2 });
		}
		glass(); g.stroke({ color: 0xbfe6e0, width: 2, alpha: 0.6 });
		// gold caps and posts
		for (const yy of [-h - 7, h + 7]) g.roundRect(-w - 12, yy - 6, (w + 12) * 2, 12, 4).fill({ color: 0xd9b45a }).stroke({ color: 0x7a5530, width: 2 });
		for (const xx of [-w - 6, w + 6]) g.roundRect(xx - 3, -h - 2, 6, h * 2 + 4, 3).fill({ color: 0xb8893c });
	}

	function fang(g: PixiGraphics) {
		g.clear();
		const r = R * 0.95;
		soft(g, 0, 0, r * 1.35, 0xc8203f, 0.1 + 0.18 * p);
		g.circle(0, 0, r).fill({ color: 0x2a1a33 });
		// the red rises from below; its surface ripples a little (a circle segment built from points)
		if (p > 0.005) {
			const level = r - 2 * r * p;                                   // y of the surface (down is +)
			const pts: number[] = [];
			const N = 40;
			for (let i = 0; i <= N; i++) {
				const x = -r + (2 * r * i) / N;
				const edge = Math.sqrt(Math.max(0, r * r - x * x));
				const wave = live * Math.sin(x * 0.12 + t * 3.2) * 2.2 * (p < 1 ? 1 : 0);
				const y = Math.max(-edge, Math.min(edge, level + wave));
				pts.push(x, y);
			}
			for (let i = N; i >= 0; i--) {
				const x = -r + (2 * r * i) / N;
				pts.push(x, Math.sqrt(Math.max(0, r * r - x * x)));
			}
			g.poly(pts).fill({ color: 0xb3203a });
			g.circle(-r * 0.3, -r * 0.3 + (r - 2 * r * p) * 0.3, r * 0.22).fill({ color: 0xffffff, alpha: 0.05 });
		}
		// craters, very faint, then the silver rim
		g.circle(r * 0.32, -r * 0.18, r * 0.16).fill({ color: 0x000000, alpha: 0.12 });
		g.circle(-r * 0.22, r * 0.34, r * 0.11).fill({ color: 0x000000, alpha: 0.1 });
		g.circle(0, 0, r).stroke({ color: 0xcfe3e8, width: 3, alpha: 0.9 });
	}

	// 12-20 Midnight Bloom (day greenhouse): a morning-glory bud in a gold ring that opens petal by petal as it
	// loads; the open petals breathe a little. Ivory glass behind, plum and blush petals, a gold heart.
	function bloom(g: PixiGraphics) {
		g.clear();
		const r = R * 0.95;
		soft(g, 0, 0, r * 1.4, 0xffffff, 0.35);
		soft(g, 0, 0, r * 1.15, 0xe9b6d6, 0.12 + 0.14 * p);
		g.circle(0, 0, r).fill({ color: 0xfffaf6, alpha: 0.82 });
		const N = 6;
		for (let i = 0; i < N; i++) {
			// each petal opens over its own sixth of the load, from the top, clockwise
			const open = Math.max(0, Math.min(1, p * N - i));
			if (open <= 0) continue;
			const e = 1 - (1 - open) ** 3;
			const a = -Math.PI / 2 + (i * 2 * Math.PI) / N + live * Math.sin(t * 1.4 + i) * 0.03 * e;
			const len = r * (0.32 + 0.52 * e), wid = r * (0.16 + 0.22 * e);
			const cx = Math.cos(a), cy = Math.sin(a), nx = -cy, ny = cx;
			const tip = [cx * len, cy * len];
			const petal = () => g.moveTo(0, 0)
				.bezierCurveTo(cx * len * 0.35 + nx * wid, cy * len * 0.35 + ny * wid, cx * len * 0.85 + nx * wid * 0.9, cy * len * 0.85 + ny * wid * 0.9, tip[0], tip[1])
				.bezierCurveTo(cx * len * 0.85 - nx * wid * 0.9, cy * len * 0.85 - ny * wid * 0.9, cx * len * 0.35 - nx * wid, cy * len * 0.35 - ny * wid, 0, 0);
			petal(); g.fill({ color: i % 2 ? 0xd9a0cf : 0xc883c4, alpha: 0.9 * e + 0.1 });
			petal(); g.stroke({ color: 0x8e4f93, width: 1.5, alpha: 0.5 * e });
			// the pale vein down the middle
			g.moveTo(cx * len * 0.15, cy * len * 0.15).lineTo(cx * len * 0.8, cy * len * 0.8).stroke({ color: 0xfff1f8, width: 1.5, alpha: 0.6 * e });
		}
		g.circle(0, 0, r * 0.16).fill({ color: 0xe8c56a }).stroke({ color: 0xa07a2c, width: 2 });
		g.circle(0, 0, r).stroke({ color: 0xc9a35a, width: 4 });
		g.circle(0, 0, r + 5).stroke({ color: 0xffffff, width: 1.5, alpha: 0.8 });
	}

	const ACCENT = { volt: 0x4ff0c8, mummy: 0xf3cf86, fang: 0xcfe3e8, bloom: 0x5b2f63 } as const;
</script>

<Container x={props.x} y={props.y} scale={props.scale ?? 1}>
	<Graphics draw={(g) => { t; p; (props.theme === 'volt' ? volt : props.theme === 'mummy' ? mummy : props.theme === 'bloom' ? bloom : fang)(g); }} />
	<Text
		anchor={0.5}
		y={R + 30}
		text={`${props.label}  ${Math.round(props.progress)}%`}
		style={{ fontFamily: BODY_FONT, fontSize: 15, fontWeight: '800', letterSpacing: 2.5, fill: ACCENT[props.theme], dropShadow: props.theme === 'bloom' ? { color: 0xffffff, alpha: 0.9, blur: 6, angle: Math.PI / 2, distance: 0 } : { color: 0x000000, alpha: 0.7, blur: 4, angle: Math.PI / 2, distance: 2 } }}
	/>
</Container>
