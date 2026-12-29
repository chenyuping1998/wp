<script lang="ts">
	import { Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { isFullTier, tierIntensity, pulseRateMs, beamAt } from '../game/anticipationFocus';
	import BoardContainer from './BoardContainer.svelte';
	import NineSlice from './NineSlice.svelte';

	/** The reel that may bring the next catalogue: a frame of light round it for as long as it turns. */
	const props: { reel: Reel; magnitude: number } = $props();
	const ART = { slice: 60, margin: 12, k: 0.24 };

	const full = $derived(isFullTier(props.magnitude));
	const strength = $derived(tierIntensity(props.magnitude));
	const x = $derived(getSymbolX(props.reel.reelIndex));
	let pulse = $state(0);
	let elapsed = $state(0);
	const beam = $derived(beamAt(elapsed, props.magnitude));

	onMount(() => {
		const rate = pulseRateMs(props.reel.reelIndex, props.magnitude);
		const started = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			elapsed = Math.max(0, now - started);
			pulse = 0.5 + 0.5 * Math.sin(elapsed / rate);
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});

	const frame = $derived({ x: x - SYMBOL_SIZE / 2 + 2, y: 2, width: SYMBOL_SIZE - 4, height: BOARD_SIZES.height - 4, ...ART });
</script>

<BoardContainer>
	<Sprite key="fxGlow" anchor={0.5} {x} y={BOARD_SIZES.height / 2} width={SYMBOL_SIZE * 1.05} height={BOARD_SIZES.height * 1.02} tint={0xffd978} blendMode="add" alpha={(0.1 + 0.12 * pulse) * strength} />
	<NineSlice key="swReelTease" {...frame} alpha={Math.min(1, 0.65 + 0.35 * pulse)} />
	<NineSlice key="swReelTease" {...frame} blendMode="add" alpha={(full ? 0.25 + 0.5 * pulse : 0.1 + 0.25 * pulse) * strength} />
	{#if beam.alpha > 0.01}
		<Sprite key="fxGlow" anchor={0.5} {x} y={beam.y * BOARD_SIZES.height} width={SYMBOL_SIZE * 0.92} height={SYMBOL_SIZE * beam.height * 3} tint={0xfff3cf} blendMode="add" alpha={beam.alpha} />
	{/if}
</BoardContainer>
