<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { clampUnit, type TrailPoint } from '../game/fangPresentation';

	const props: {
		lines: { points: TrailPoint[]; lead: boolean; moving: boolean }[];
		nodes: { key: string; x: number; y: number; hit: number; lead: boolean }[];
		clock: number;
		cell: number;
		reducedMotion: boolean;
		zIndex?: number;
	} = $props();

	const SILVER = 0xe8eef6;
	const LILAC = 0xaaa7d7;
	const ROSE = 0xd35885;
	const MOON = 0xd9e4ff;

	function trace(g: PixiGraphics, points: TrailPoint[]) {
		g.moveTo(points[0].x, points[0].y);
		for (const p of points.slice(1)) g.lineTo(p.x, p.y);
	}

	function draw(g: PixiGraphics) {
		g.clear();
		const s = props.cell / 118;
		for (const { points, lead, moving } of props.lines) {
			if (points.length < 2) continue;
			const halo = lead ? ROSE : LILAC;
			trace(g, points);
			g.stroke({ width: (lead ? 9 : 4) * s, color: halo, alpha: lead ? .24 : .11, cap: 'round', join: 'round' });
			trace(g, points);
			g.stroke({ width: (lead ? 2.1 : 1.35) * s, color: lead ? SILVER : LILAC, alpha: lead ? .95 : .57, cap: 'round', join: 'round' });
			if (!moving || !lead) continue;

			// Paint only the last few pixels of the moving trail at full brightness.
			let remaining = 23 * s;
			let head = points[points.length - 1];
			for (let i = points.length - 2; i >= 0 && remaining > 0; i--) {
				const previous = points[i];
				const distance = Math.hypot(head.x - previous.x, head.y - previous.y);
				if (!distance) continue;
				const t = Math.min(1, remaining / distance);
				const tail = { x: head.x + (previous.x - head.x) * t, y: head.y + (previous.y - head.y) * t };
				g.moveTo(head.x, head.y).lineTo(tail.x, tail.y)
					.stroke({ width: 3.5 * s, color: 0xffe7eb, alpha: .92, cap: 'round' });
				remaining -= distance;
				head = previous;
			}
		}

		if (props.reducedMotion) return;
		for (const node of props.nodes) {
			const age = props.clock - node.hit;
			if (age < 0 || age >= .42) continue;
			const p = age / .42;
			const travel = props.cell * (1 - (1 - p) ** 2);
			const alpha = (1 - p) ** 2;
			// Brief falling embers come from the strike, with an unobstructed symbol face.
			for (const side of [-1, 1]) {
				const x = node.x + side * (props.cell * .07 + travel * .27);
				const y = node.y - travel * .12 + travel * p * .32;
				g.moveTo(x, y).lineTo(x - side * (3 + 5 * alpha) * s, y - 2 * s)
					.stroke({ width: 1.5 * s, color: node.lead ? 0xffbfcc : MOON, alpha: alpha * .85, cap: 'round' });
			}
		}
	}
</script>

<Container zIndex={props.zIndex ?? 1}>
	{#each props.nodes as node (node.key)}
		{@const age = Math.max(0, props.clock - node.hit)}
		{@const rise = 1 - (1 - clampUnit(age / .16)) ** 3}
		{@const pulse = props.reducedMotion ? 0 : (1 - clampUnit(age / .35)) ** 2}
		<Sprite key="fxGlow" anchor={.5} x={node.x} y={node.y}
			width={props.cell * (1.07 + .15 * rise)} height={props.cell * (.68 + .12 * rise)}
			tint={node.lead ? 0xec879f : MOON} blendMode="add"
			alpha={(node.lead ? .35 : .25) + (node.lead ? .29 : .16) * pulse} />
	{/each}
	<Graphics {draw} />
</Container>
