<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { everyFrame } from '../game/frameLoop';

	// THE WIN FRAME (review 2026-11-19, 5.3/9 "symbol win animations could be
	// improved"). Filmed at 110 ms a frame, a winning tile carried two 2 px
	// hairlines that vanished against the paper board. This is the same order
	// ring Pickle Panic passed its re-review with, in this game's three inks:
	// a fat ink outline, a salmon band and an ivory inner line, corner ticks
	// like a gyoji's brush mark, two ivory beads chasing round the band. It
	// snaps on slightly large, settles onto the tile, then breathes. Mounted
	// inside SymbolWinAnim's moving container, so it rides with the win move.
	type Props = { width: number; height: number };
	const props: Props = $props();

	const INK = 0x282828;
	const SALMON = 0xc47d60;
	const IVORY = 0xefeadc;

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		return everyFrame(() => {
			t = (performance.now() - start) / 1000;
		});
	});

	// Snaps on from 1.1 (not Pickle's 1.22): the ring sits on the cell, and two
	// lit neighbours must never cross rings, even on the snap.
	const scale = $derived(
		t < 0.16 ? 1.1 - 0.12 * (t / 0.16) : t < 0.3 ? 0.98 + 0.03 * ((t - 0.16) / 0.14) : 1.01 + 0.008 * Math.sin((t - 0.3) * 6),
	);
	const alpha = $derived(Math.min(1, t / 0.08));
	const unit = $derived(Math.min(props.width, props.height));

	const draw = (g: PixiGraphics) => {
		g.clear();
		const sx = props.width / 2;
		const sy = props.height / 2;
		const u = unit;
		const r = u * 0.09;
		g.roundRect(-sx, -sy, sx * 2, sy * 2, r).stroke({ color: INK, width: u * 0.1, alignment: 0.5 });
		g.roundRect(-sx, -sy, sx * 2, sy * 2, r).stroke({ color: SALMON, width: u * 0.058, alignment: 0.5 });
		g.roundRect(-sx + u * 0.034, -sy + u * 0.034, sx * 2 - u * 0.068, sy * 2 - u * 0.068, r * 0.7).stroke({ color: IVORY, width: u * 0.012, alignment: 0.5, alpha: 0.95 });
		const L = u * 0.2;
		const ox = sx + u * 0.055;
		const oy = sy + u * 0.055;
		for (const [kx, ky] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
			g.moveTo(kx * ox, ky * (oy - L)).lineTo(kx * ox, ky * oy).lineTo(kx * (ox - L), ky * oy);
		}
		g.stroke({ color: INK, width: u * 0.05, cap: 'round', join: 'round' });
	};

	const perimeterPoint = (p: number) => {
		const sx = props.width / 2;
		const sy = props.height / 2;
		const per = 4 * (sx + sy);
		let d = (((p % 1) + 1) % 1) * per;
		if (d < sx * 2) return { x: -sx + d, y: -sy };
		d -= sx * 2;
		if (d < sy * 2) return { x: sx, y: -sy + d };
		d -= sy * 2;
		if (d < sx * 2) return { x: sx - d, y: sy };
		d -= sx * 2;
		return { x: -sx, y: sy - d };
	};
	const drawBeads = (g: PixiGraphics) => {
		g.clear();
		if (t <= 0.18) return;
		const R = unit * 0.055;
		for (const k of [0, 0.5]) {
			const p0 = (t - 0.18) * 0.42 + k;
			for (let tail = 3; tail >= 0; tail--) {
				const p = perimeterPoint(p0 - tail * 0.012);
				g.circle(p.x, p.y, R * (1 - tail * 0.2)).fill({ color: tail ? SALMON : IVORY, alpha: tail ? 0.6 - tail * 0.12 : 1 });
			}
			const p = perimeterPoint(p0);
			g.circle(p.x, p.y, R).stroke({ color: INK, width: unit * 0.016 });
		}
	};
</script>

<Container {scale} {alpha}>
	<Graphics {draw} />
	<Graphics draw={drawBeads} />
</Container>
