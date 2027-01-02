<script lang="ts">
	// The three loading-screen panels' art: the Second Pass Respin (two Scatters held under stencil film), Sable's line
	// turning cells WILD, Ruby's colour turning a low symbol high. The game's own symbols and ink; one move each, then still.
	import { Graphics, Sprite, Container } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { cutLine, drawNeedle, inkBlot, inkLine } from '../game/inkStroke';
	import { INK_COLOR } from '../game/bloomBoard.svelte';

	const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
	const u = $derived(Math.min(props.width / 1.18, props.height));
	const t = $derived(props.reducedMotion ? 99 : props.elapsed / 1000);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const ease = (v: number) => 1 - (1 - clamp(v)) ** 3;
	const film = $derived(ease((t - 0.9) / 0.6));
	// a bent line through three cells
	const CELLS = [{ x: -0.34, y: 0.17 }, { x: 0, y: 0.17 }, { x: 0, y: -0.17 }];
	const run = $derived(clamp((t - 1.3) / 1.1) * 2);
	const points = $derived(CELLS.map((c) => ({ x: c.x * u, y: c.y * u })));
	const line = $derived(cutLine(points, run * u * 0.34));
	const flood = (i: number) => clamp((t - 1.6 - i * 0.22) / 0.7);

	function drawFilm(g: PixiGraphics) {
		for (const side of [-1, 1]) {
			const w = u * 0.38, h = u * 0.96 * film;
			g.roundRect(side * u * 0.3 - w / 2, -h / 2, w, h, 6).fill({ color: 0x2fb7a6, alpha: 0.2 }).stroke({ color: 0x1f8f86, width: 2, alpha: 0.9 });
		}
	}
	function drawFlood(g: PixiGraphics) {
		[-1, 0, 1].forEach((n, i) => {
			const p = flood(i);
			if (p > 0 && p < 1) inkBlot(g, n * u * 0.34, 0, u * 0.2 * ease(p * 2), i + 2, INK_COLOR.H2, p < 0.5 ? 1 : 2 - p * 2);
		});
	}
</script>

<Container x={props.width / 2} y={props.height / 2}>
	{#if props.index === 0}
		<Graphics draw={drawFilm} alpha={film} />
		{#each [-1, 1] as side (side)}
			<Sprite key="gbS" anchor={0.5} x={side * u * 0.3} width={u * 0.36} height={u * 0.36} />
		{/each}
	{:else if props.index === 1}
		{#each points as p, n (n)}
			<Sprite key={t > 1.3 && run >= n ? 'gbW' : 'gbL2'} anchor={0.5} x={p.x} y={p.y} width={u * 0.32} height={u * 0.32} />
		{/each}
		{#if t > 1.3}
			<Graphics draw={(g) => inkLine(g, line, u * 0.03, 0xc22b45, 1 - clamp((t - 3) / 0.6))} />
			<Graphics x={line[line.length - 1].x} y={line[line.length - 1].y} alpha={1 - clamp((t - 2.5) / 0.4)}
				draw={(g) => drawNeedle(g, u * 0.34, 0xc22b45)} />
		{/if}
	{:else}
		{#each [-1, 0, 1] as n, i (n)}
			<Sprite key={flood(i) >= 0.5 ? 'gbH2' : 'gbL4'} anchor={0.5} x={n * u * 0.34} width={u * 0.33} height={u * 0.33} />
		{/each}
		<Graphics draw={drawFlood} />
	{/if}
</Container>
