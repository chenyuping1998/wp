<script lang="ts">
	// The salvage panel that holds the free-game intro and the total. It drops in
	// with a short overshoot, the emblem seated on its top rail. The panel art
	// (panel-free.webp, 467 × 213) is nine-sliced to the width it needs.
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { stateBet } from 'state-shared';
	import { getContext } from '../game/context';
	import NineSlice from './NineSlice.svelte';

	type Props = { emblem?: 'emblemBonus' | 'emblemHaul'; children: Snippet<[{ sizes: { width: number; height: number } }]> };
	const props: Props = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const sizes = $derived({ width: Math.min(layout.width * 0.84, 760), height: 300 });
	let phase = $state(0);
	const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
	const back = (t: number) => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2;
	const arrival = $derived(back(clamp01(phase)));

	onMount(() => {
		const start = performance.now();
		const duration = stateBet.isTurbo ? 240 : 440;
		let frame = requestAnimationFrame(function tick(now) {
			phase = clamp01((now - start) / duration);
			if (phase < 1) frame = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(frame);
	});
</script>

<MainContainer>
	<Container x={layout.width / 2} y={layout.height * 0.46} scale={0.86 + 0.14 * arrival} alpha={clamp01(phase * 2.2)}>
		<NineSlice
			key="panelFree"
			x={-sizes.width / 2}
			y={-sizes.height / 2}
			width={sizes.width}
			height={sizes.height}
			slice={{ left: 120, top: 80, right: 120, bottom: 80 }}
			margin={{ x: 18, y: 18 }}
			k={1}
		/>
		<Sprite key={props.emblem ?? 'emblemBonus'} anchor={0.5} y={-sizes.height / 2 - 6} scale={0.62 * arrival} />
		{@render props.children({ sizes })}
	</Container>
</MainContainer>
