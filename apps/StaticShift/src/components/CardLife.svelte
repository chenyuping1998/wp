<script lang="ts">
	// 12-06 (diag vs Sumo v50): the free-spin intro and the total card measured 1.42 / 1.79 of grey-level change in the
	// screen centre against Sumo's 10.2 / 15.6, because once the sheet had swung in nothing on the screen moved again.
	// This keeps the cards alive for as long as they stay up, with the hand-drawn 12-06 win art only:
	//   layer="back"  : the sunburst turning slowly behind the sheet (its rays stand out past all four edges) with a
	//                   slow breath in size and strength, plus two broken radio-wave rings going out from it;
	//   layer="front" : four glints twinkling in turn on the sheet's corners, never over the type.
	// It waits for the sheet to land (SIGN_LAND_MS) so the drop still reads on its own.
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { SIGN_LAND_MS } from '../game/meshWin/fsSign';

	type Props = { layer: 'back' | 'front'; strength?: number };
	const props: Props = $props();
	const context = getContext();

	// same sheet size as FreeSpinAnimation
	const SIGN_W = SYMBOL_SIZE * BOARD_DIMENSIONS.x * 0.98;
	const SIGN_H = SIGN_W / (900 / 640);

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		let id = 0;
		const tick = (now: number) => {
			t = now - start;
			id = requestAnimationFrame(tick);
		};
		id = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(id);
	});

	const live = $derived(Math.min(1, Math.max(0, (t - SIGN_LAND_MS) / 450)));
	const k = $derived(props.strength ?? 1);

	const burst = $derived.by(() => {
		const s = t / 1000;
		const size = SIGN_W * (1.42 + 0.06 * Math.sin(s * 1.9)) * (0.6 + 0.4 * live);
		return { size, rotation: s * 0.16, alpha: live * (0.62 + 0.18 * Math.sin(s * 2.6)) * k };
	});

	const drawRings = (g: PixiGraphics) => {
		g.clear();
		if (live <= 0) return;
		const s = t / 1000;
		for (let j = 0; j < 2; j++) {
			const phase = (s * 0.42 + j * 0.5) % 1;
			const rx = SIGN_W * (0.56 + phase * 0.34);
			const ry = SIGN_H * (0.62 + phase * 0.40);
			const a = (1 - phase) * 0.55 * live * k;
			// broken arcs, left and right, like the radio waves on the logo
			for (const side of [0, Math.PI]) {
				const steps = 18;
				for (let i = 0; i <= steps; i++) {
					const ang = side - 0.42 + (0.84 * i) / steps;
					const x = Math.cos(ang) * rx;
					const y = Math.sin(ang) * ry;
					if (i === 0) g.moveTo(x, y);
					else g.lineTo(x, y);
				}
				g.stroke({ width: 5, color: 0xe7aa53, alpha: a });
			}
		}
	};

	// four corners of the sheet, each glint on its own phase
	const CORNERS = [
		{ x: -0.47, y: -0.43, p: 0 },
		{ x: 0.47, y: -0.40, p: 0.25 },
		{ x: 0.46, y: 0.44, p: 0.5 },
		{ x: -0.46, y: 0.42, p: 0.75 },
	];
	const glints = $derived.by(() => {
		if (live <= 0) return [];
		const s = t / 1000;
		return CORNERS.map((c, i) => {
			const ph = (s / 1.6 + c.p) % 1;
			const pop = ph < 0.42 ? Math.sin((ph / 0.42) * Math.PI) : 0;
			return {
				key: i,
				x: c.x * SIGN_W,
				y: c.y * SIGN_H,
				size: SYMBOL_SIZE * (0.55 + 0.35 * pop) * pop,
				rot: s * 1.4 + i,
				alpha: pop * live,
			};
		}).filter((g) => g.alpha > 0.02);
	});
</script>

<MainContainer>
	<Container x={context.stateGameDerived.boardLayout().x} y={context.stateGameDerived.boardLayout().y}>
		{#if props.layer === 'back'}
			{#if burst.alpha > 0.01}
				<Sprite key="ssWinBurst" anchor={0.5} width={burst.size} height={burst.size} rotation={burst.rotation} alpha={burst.alpha} />
			{/if}
			<Graphics draw={drawRings} />
		{:else}
			{#each glints as g (g.key)}
				<Sprite key="ssWinGlint" anchor={0.5} x={g.x} y={g.y} width={g.size} height={g.size} rotation={g.rot} alpha={g.alpha} />
			{/each}
		{/if}
	</Container>
</MainContainer>
