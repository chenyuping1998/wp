<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { stateBet } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { getContext } from '../game/context';
	import { tumbleTiming } from '../game/animationTimeline';
	import { clamp01, winScale } from '../game/symbolMotion';
	import SymbolArtMesh from './SymbolArtMesh.svelte';

	/**
	 * A winner acting for the whole mark (天使奧丁: gold frame 1.47 s + the symbol's own win
	 * animation 1.43 s, then it turns to light and bursts — TumbleLayer).
	 *
	 * Review 2026-11-12, "Poor animations" x2: this used to be Medusa's petrify reskinned — a
	 * 2-5 % wobble for 0.76 s, then the symbol washed pale under a teal spiral. Now the winner
	 * keeps its colours and acts for the full mark: a pop to 1.22x with a hop, a rock and a
	 * breathe while the amount floats out, two shine sweeps, and a warm glow behind it that
	 * swells with the pop and again as it gathers before the burst.
	 */
	type Props = { x?: number; y?: number; name: string; symbolInfo: ReturnType<typeof getSymbolInfo>; oncomplete?: () => void; petrify?: boolean };
	const props: Props = $props(), context = getContext();
	const timing = tumbleTiming({ chain: context.stateGame.tumbleChain, turbo: stateBet.isTurbo, turboLevel: stateBet.turboLevel });
	// a scatter that pays acts briefly on its own; a tumble winner acts for the whole mark
	const scatter = props.petrify === false;
	const duration = scatter ? 360 : timing.markMs;
	let elapsed = $state(0);
	onMount(() => {
		if (!scatter) props.oncomplete?.(); // ScatterWins owns the shared hold.
		let raf = 0, done = false;
		const start = performance.now();
		const finish = () => { if (!done) { done = true; if (scatter) props.oncomplete?.(); } };
		const tick = (now: number) => { elapsed = Math.min(duration, now - start); if (elapsed < duration) raf = requestAnimationFrame(tick); else finish(); };
		raf = requestAnimationFrame(tick);
		const fallback = setTimeout(finish, duration + 100);
		return () => { done = true; cancelAnimationFrame(raf); clearTimeout(fallback); };
	});
	const action = $derived(clamp01(elapsed / duration));
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	// the glow: in with the pop, a slow breathe, and up again as the symbol gathers
	const glow = $derived(
		scatter ? 0 : clamp01(action / 0.1) * (0.4 + 0.12 * Math.sin(action * Math.PI * 4)) + clamp01((action - 0.8) / 0.2) * 0.25,
	);
</script>

<Container x={props.x} y={props.y}>
	{#if glow > 0}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			width={SYMBOL_SIZE * 1.3 * winScale(action)}
			height={SYMBOL_SIZE * 1.3 * winScale(action)}
			tint={0xffd77a}
			blendMode="add"
			alpha={glow}
		/>
	{/if}
	<SymbolArtMesh name={props.name} assetKey={props.symbolInfo.assetKey} progress={action} {width} {height} />
</Container>
