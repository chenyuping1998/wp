<script lang="ts">
	/**
	 * MG ↔ FG transition, Spray Monkey's own (2026-11-25, user: 過場動畫要做出各款的特色):
	 * the wall gets PAINTED OVER. Five thick spray strokes in the game's paint colours
	 * sweep across the screen one under the other, each from the can's side, with a
	 * soft overspray edge and drips running down from it; together they cover the
	 * screen (→ `onblack`, the caller swaps the scene under the paint). After a beat
	 * the paint opens from the centre in a ragged, sprayed-out hole that grows past
	 * the corners, uncovering the new scene.
	 * The jade-drop version (wildAlchemyScene/transition) is TransitionAnimation.alchemy.svelte.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	type Props = { onblack?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const context = getContext();

	const STROKE_MS = 300;
	const STAGGER_MS = 75;
	const STROKES = 5;
	const COVER_AT = STAGGER_MS * (STROKES - 1) + STROKE_MS;
	const HOLD_MS = 520;
	const OPEN_MS = 720;
	const TOTAL_MS = COVER_AT + HOLD_MS + OPEN_MS;
	const PAINT = [0xff4f8b, 0x2ec4e6, 0xffd23f, 0xff4f8b, 0x2ec4e6];
	const SHADE = [0xd23a6f, 0x1f97b3, 0xe0ac1c, 0xd23a6f, 0x1f97b3];

	let elapsed = $state(0);
	let blackFired = false;
	let completed = false;
	const sizes = $derived(context.stateLayoutDerived.canvasSizes());
	const clamp = (n: number) => Math.max(0, Math.min(1, n));
	const easeOut = (t: number) => 1 - (1 - t) ** 3;
	const hash = (i: number) => {
		const h = Math.sin(i * 12.9898) * 43758.5453;
		return h - Math.floor(h);
	};
	// a wobble along a stroke's edge (fixed per stroke: the paint does not crawl)
	const wob = (i: number, x: number, amp: number) => amp * (Math.sin(x * 0.011 + i * 2.1) * 0.6 + Math.sin(x * 0.037 + i * 5.3) * 0.4);

	const draw = (g: PixiGraphics) => {
		g.clear();
		const W = sizes.width;
		const H = sizes.height;
		const band = H / (STROKES - 0.6);
		const open = clamp((elapsed - COVER_AT - HOLD_MS) / OPEN_MS);
		// the hole that opens the paint: a ragged circle from the centre past the corners
		const holeR = easeOut(open) * Math.hypot(W, H) * 0.62;
		const hole: number[] = [];
		if (holeR > 1) {
			const n = 72;
			for (let k = 0; k < n; k++) {
				const a = (k / n) * Math.PI * 2;
				const r = holeR * (1 + 0.09 * Math.sin(a * 7 + 1.3) + 0.06 * Math.sin(a * 17) + 0.04 * (hash(k) - 0.5));
				hole.push(W / 2 + Math.cos(a) * r, H / 2 + Math.sin(a) * r);
			}
		}
		for (let i = 0; i < STROKES; i++) {
			const t = clamp((elapsed - i * STAGGER_MS) / STROKE_MS);
			if (t <= 0) continue;
			const fromLeft = i % 2 === 0;
			const reach = easeOut(t) * (W + band);
			const y0 = i * band - band * 0.35;
			const y1 = y0 + band * 1.45;
			const pts: number[] = [];
			const steps = 28;
			const xAt = (s: number) => (fromLeft ? -band * 0.5 + s * reach : W + band * 0.5 - s * reach);
			for (let s = 0; s <= steps; s++) pts.push(xAt(s / steps), y0 + wob(i, xAt(s / steps), band * 0.08));
			for (let s = steps; s >= 0; s--) pts.push(xAt(s / steps), y1 + wob(i + 7, xAt(s / steps), band * 0.1));
			// overspray: a wider, faint copy under the stroke
			g.poly(pts.map((v, k) => (k % 2 ? v + (k < pts.length / 2 ? -band * 0.06 : band * 0.06) : v)));
			g.fill({ color: PAINT[i], alpha: 0.35 });
			if (hole.length) g.poly(hole).cut();
			g.poly(pts);
			g.fill({ color: PAINT[i] });
			if (hole.length) g.poly(hole).cut();
			// the shaded lower lip of the stroke
			const lip: number[] = [];
			for (let s = 0; s <= steps; s++) lip.push(xAt(s / steps), y1 - band * 0.16 + wob(i + 7, xAt(s / steps), band * 0.1));
			for (let s = steps; s >= 0; s--) lip.push(xAt(s / steps), y1 + wob(i + 7, xAt(s / steps), band * 0.1));
			g.poly(lip);
			g.fill({ color: SHADE[i] });
			if (hole.length) g.poly(hole).cut();
			// drips: run down from behind the can as the paint settles
			for (let d = 0; d < 7; d++) {
				const xs = (d + 0.5 + (hash(i * 31 + d) - 0.5) * 0.6) / 7;
				const x = fromLeft ? xs * W : W - xs * W;
				const passed = fromLeft ? x < xAt(1) : x > xAt(1);
				if (!passed) continue;
				const age = clamp((elapsed - i * STAGGER_MS - STROKE_MS * xs) / 700);
				const len = band * (0.12 + 0.5 * hash(i * 7 + d)) * easeOut(age);
				const wd = band * (0.035 + 0.03 * hash(d + i));
				const yTop = y1 + wob(i + 7, x, band * 0.1) - wd;
				g.roundRect(x - wd / 2, yTop, wd, len + wd, wd / 2);
				g.fill({ color: SHADE[i] });
				if (hole.length) g.poly(hole).cut();
			}
		}
	};

	onMount(() => {
		context.eventEmitter.broadcast({ type: 'soundNeonZap' });
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			elapsed += now - last;
			last = now;
			if (!blackFired && elapsed >= COVER_AT) {
				blackFired = true;
				props.onblack?.();
			}
			if (elapsed >= TOTAL_MS) {
				if (!completed) {
					completed = true;
					props.oncomplete();
				}
				return;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<Container>
	<Graphics {draw} />
</Container>
