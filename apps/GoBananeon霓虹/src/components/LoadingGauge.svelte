<script lang="ts">
	/**
	 * The loader as a piece of the theme instead of a 4 px bar (2026-11-15, after Volt Monster's LoadingGauge):
	 *   neon     a club VU meter: twelve bars light up left to right as it loads, the lit ones pulsing gently on the
	 *            beat, a soft glow under the lit end
	 *   alchemy  a round flask filling with green potion from below, its surface rippling, a few bubbles rising
	 * Drawn in code, soft light only — no star sparkles or hard rings.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BODY_FONT } from '../game/fonts';

	const props: { theme: 'neon' | 'alchemy'; progress: number; label: string; x: number; y: number } = $props();
	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	const p = $derived(Math.max(0, Math.min(1, props.progress / 100)));

	function soft(g: PixiGraphics, x: number, y: number, r: number, color: number, a: number) {
		for (let k = 6; k >= 1; k--) g.circle(x, y, r * (0.5 + k * 0.16)).fill({ color, alpha: a / 6 });
	}

	const NEON = [0x22e6ff, 0x22e6ff, 0x3fd2ff, 0x5cbcff, 0x7aa6ff, 0x9890ff, 0xb57aff, 0xd264ff, 0xee4ef2, 0xff3fd2, 0xff3fae, 0xff3f8a];
	function neon(g: PixiGraphics) {
		g.clear();
		const N = NEON.length, W = 15, GAP = 6, total = N * W + (N - 1) * GAP, x0 = -total / 2;
		const lit = p * N;
		const pulse = 0.5 + 0.5 * Math.sin(t * Math.PI * 2 * (125 / 60) / 2);
		// the housing
		g.roundRect(x0 - 12, -46, total + 24, 64, 10).fill({ color: 0x0b0620, alpha: 0.82 }).stroke({ color: 0x8a5cff, width: 2, alpha: 0.6 });
		if (lit > 0) soft(g, x0 + Math.min(lit, N) * (W + GAP) - GAP, -14, 34, NEON[Math.min(N - 1, Math.floor(lit))], 0.22);
		for (let i = 0; i < N; i++) {
			const h = 14 + i * 2.4, x = x0 + i * (W + GAP), on = Math.max(0, Math.min(1, lit - i));
			g.roundRect(x, 8 - h, W, h, 3).fill({ color: 0x1c1238, alpha: 0.9 });
			if (on > 0) g.roundRect(x, 8 - h, W, h, 3).fill({ color: NEON[i], alpha: on * (0.78 + 0.22 * pulse) });
		}
	}

	function alchemy(g: PixiGraphics) {
		g.clear();
		const R = 40, cy = -16;
		soft(g, 0, cy, R * 1.5, 0x5cff9a, 0.08 + 0.1 * p);
		// the flask: round body, short neck
		g.roundRect(-11, cy - R - 22, 22, 26, 4).fill({ color: 0x0d1d1a, alpha: 0.9 }).stroke({ color: 0xc9924a, width: 3 });
		g.circle(0, cy, R).fill({ color: 0x0b1714, alpha: 0.92 });
		// the potion: fills from the bottom of the bulb, surface rippling
		if (p > 0) {
			const top = cy + R - 2 * R * p;
			const pts: number[] = [];
			for (let k = 0; k <= 24; k++) {
				const a = Math.PI * (k / 24);
				pts.push(Math.cos(a) * -R * 0.96, cy + Math.sin(a) * R * 0.96);
			}
			// clip by drawing the liquid as the bulb's lower cap up to `top`, with a rippled surface
			const surface: number[] = [];
			const half = Math.sqrt(Math.max(0, R * R * 0.92 - (top - cy) ** 2));
			for (let k = 0; k <= 16; k++) {
				const x = -half + (2 * half * k) / 16;
				surface.push(x, top + Math.sin(t * 3 + k * 0.8) * 1.6 * Math.min(1, p * 6));
			}
			const lower: number[] = [];
			const a0 = Math.asin(Math.max(-1, Math.min(1, (top - cy) / (R * 0.96))));
			for (let k = 0; k <= 20; k++) {
				const a = a0 + ((Math.PI - 2 * a0) * k) / 20;
				lower.push(Math.cos(a) * R * 0.96, cy + Math.sin(a) * R * 0.96);
			}
			g.poly([...surface, ...lower]).fill({ color: 0x39d97a, alpha: 0.85 });
			g.poly(surface.concat([half, top + 6, -half, top + 6])).fill({ color: 0x9dffc4, alpha: 0.35 });
			for (let b = 0; b < 4; b++) {
				const u = (t * 0.45 + b * 0.27) % 1, by = cy + R * 0.85 - u * (cy + R * 0.85 - top);
				if (by > top + 3) g.circle(Math.sin(b * 2.1 + t) * R * 0.4, by, 2.2 + b * 0.5).fill({ color: 0xd8ffe8, alpha: 0.5 * (1 - u) });
			}
		}
		g.circle(0, cy, R).stroke({ color: 0xc9924a, width: 3.5 });
		g.circle(-R * 0.35, cy - R * 0.4, R * 0.18).fill({ color: 0xffffff, alpha: 0.16 });
	}
	const ACCENT = { neon: 0xe8d8ff, alchemy: 0xc6f2d5 } as const;
</script>

<Container x={props.x} y={props.y}>
	<Graphics draw={(g) => { t; p; (props.theme === 'neon' ? neon : alchemy)(g); }} />
	<Text
		anchor={0.5}
		y={props.theme === 'neon' ? 40 : 46}
		text={`${props.label}  ${Math.round(props.progress)}%`}
		style={{ fontFamily: BODY_FONT, fontSize: 13, fontWeight: '700', fill: ACCENT[props.theme], letterSpacing: 2.5 }}
	/>
</Container>
