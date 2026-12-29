<script lang="ts">
	// 12-06 (diag vs Sumo v50): the free-spin intro measured 4.4 of grey-level change in the screen centre against
	// Sumo's 10.2 — once the sign had dropped and settled only its slow breath moved. This keeps the cards alive
	// for as long as they stay up, with Pickle's own hand-drawn fx only:
	//   layer="back"  : a ring of the drawn cream rays (v8Ray, ink-outlined) turning slowly behind the sign, long
	//                   and short in turn, the ring breathing in size;
	//   layer="front" : the drawn mustard star-burst (fxStar) popping on the sign's four corners in turn.
	// It waits for the sign to land (SIGN_LAND_MS) so the drop still reads on its own.
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { SIGN_LAND_MS } from '../game/meshWin/fsSign';

	type Props = { layer: 'back' | 'front'; strength?: number };
	const props: Props = $props();
	const context = getContext();

	// same sign size as FreeSpinAnimation
	const SIGN_W = SYMBOL_SIZE * BOARD_DIMENSIONS.x * 0.98;
	const SIGN_H = SIGN_W / (1000 / 560);
	const RAYS = 18;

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

	const rays = $derived.by(() => {
		if (live <= 0) return [];
		const s = t / 1000;
		const spin = s * 0.14;
		const breath = 1 + 0.07 * Math.sin(s * 1.8);
		return Array.from({ length: RAYS }, (_, i) => {
			const long = i % 2 === 0;
			const len = SIGN_W * (long ? 0.72 : 0.56) * breath * (0.55 + 0.45 * live);
			return {
				key: i,
				rotation: spin + (i / RAYS) * Math.PI * 2,
				w: len * 0.26,
				h: len,
				alpha: live * k * (long ? 0.95 : 0.8),
			};
		});
	});

	const CORNERS = [
		{ x: -0.47, y: -0.40, p: 0 },
		{ x: 0.47, y: -0.38, p: 0.25 },
		{ x: 0.46, y: 0.42, p: 0.5 },
		{ x: -0.46, y: 0.40, p: 0.75 },
	];
	const stars = $derived.by(() => {
		if (live <= 0) return [];
		const s = t / 1000;
		return CORNERS.map((c, i) => {
			const ph = (s / 1.6 + c.p) % 1;
			const pop = ph < 0.4 ? Math.sin((ph / 0.4) * Math.PI) : 0;
			return { key: i, x: c.x * SIGN_W, y: c.y * SIGN_H, size: SYMBOL_SIZE * 0.75 * pop, rot: -0.3 + i * 0.9 + s * 0.6, alpha: pop * live };
		}).filter((g) => g.alpha > 0.02);
	});
</script>

<MainContainer>
	<Container x={context.stateGameDerived.boardLayout().x} y={context.stateGameDerived.boardLayout().y}>
		{#if props.layer === 'back'}
			{#each rays as r (r.key)}
				<!-- the ray's foot is the bottom of its drawing: pin it at the centre, tip outward -->
				<Sprite key="v8Ray" anchor={{ x: 0.5, y: 1 }} width={r.w} height={r.h} rotation={r.rotation} alpha={r.alpha} />
			{/each}
		{:else}
			{#each stars as g (g.key)}
				<Sprite key="fxStar" anchor={0.5} x={g.x} y={g.y} width={g.size} height={g.size} rotation={g.rot} alpha={g.alpha} />
			{/each}
		{/if}
	</Container>
</MainContainer>
