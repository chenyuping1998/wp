<script lang="ts">
	import { Graphics, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import Cel from './Cel.svelte';
	import { beamAt, pulseRateMs, tierIntensity, tierOf } from '../game/anticipationFocus';
	import { teaseLeft } from '../game/stage.svelte';
	import { musicBeatMs } from '../game/stateGame.svelte';

	type Props = {
		reel: Reel;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();
	let pulse = $state(0);
	let beamT = $state(0);
	/** how close the stop is, 0..1 */
	let near = $state(0);
	// how hard this tease leans in: harder once the fourth Scatter is down
	const tier = $derived(tierOf(context.stateGame.scatterCounter));
	const intensity = $derived(tierIntensity(tier));
	const beam = $derived(beamAt(beamT, tier));
	let finished = $state(false);
	let moved = false;

	const x = $derived(getSymbolX(props.reel.reelIndex));
	const LEFT = $derived(x - SYMBOL_SIZE / 2);

	onMount(() => {
		// offset per reel: when several reels tease at once, a shared phase makes
		// them strobe as one block instead of shimmering along the board
		const phase = props.reel.reelIndex * 0.9;
		// FASTER towards the right (game/anticipationFocus.ts). This was
		// 145 + reel * 11 — slower to the right, so the tension drained exactly
		// as the payoff approached.
		const started = Date.now();
		const id = setInterval(() => {
			const now = Date.now();
			// with the drums under it (Sound.svelte teaseRun): a beat at a time, twice a beat for the last two, and it only
			// gets brighter; off the music, or once the reel is overdue, the old shimmer
			const beat = musicBeatMs(), left = teaseLeft(props.reel.reelIndex);
			if (beat !== null && left !== null) {
				const b = left / beat, phase = b > 2 ? 1 - (b % 1) : (1 - ((b * 2) % 1)) / 2;
				near = Math.max(0, Math.min(1, 1 - b / 4));
				pulse = Math.exp(-(phase % 1) * 3) * (0.55 + 0.45 * near);
			} else pulse = 0.5 + 0.5 * Math.sin(now / pulseRateMs(props.reel.reelIndex, tier) + phase);
			beamT = now - started;
		}, 24);

		return () => clearInterval(id);
	});

	$effect(() => {
		// Stop immediately when reel stops to avoid the heavy "falling/landing" outro feel.
		const moving = props.reel.reelState.motion !== 'stopped';
		if (moving) moved = true;
		if (!finished && moved && !moving) {
			finished = true;
			props.oncomplete();
		}
	});
</script>

<!-- High noon on the reel that is still turning: the sun stands straight over it, heat climbs the column and the dust it
     tears up keeps boiling at its foot, faster and brighter once the fourth Scatter is down. -->
<BoardContainer>
	<Graphics
		draw={(g) => {
			g.clear();
			g.rect(LEFT + 3, 3, SYMBOL_SIZE - 6, BOARD_SIZES.height - 6).fill({ color: 0xff8a33, alpha: (0.07 + 0.08 * pulse) * intensity });
		}}
	/>
	<Sprite key="bloomGlow" anchor={{ x: 0.5, y: 0.5 }} {x} y={BOARD_SIZES.height * 0.5} width={SYMBOL_SIZE * (1.7 + 0.5 * near * pulse)} height={BOARD_SIZES.height * (1.2 + 0.1 * pulse)}
		tint={0xffa647} blendMode="add" alpha={(0.22 + 0.26 * pulse + 0.1 * near) * intensity} />
	<!-- shimmer running up the column -->
	<Sprite key="bloomGlow" anchor={0.5} {x} y={(1 - beam.y) * BOARD_SIZES.height} width={SYMBOL_SIZE * 1.05} height={beam.height * BOARD_SIZES.height}
		tint={0xffe0a0} blendMode="add" alpha={beam.alpha * intensity} />
	{#each [0, 1, 2] as n (n)}
		{@const u = (beamT / (900 - tier * 170) + n / 3) % 1}
		<Cel key="sdDustLand" t={u} anchor={{ x: 0.5, y: 0.86 }} x={x + (n - 1) * SYMBOL_SIZE * 0.24} y={BOARD_SIZES.height + SYMBOL_SIZE * 0.08}
			width={SYMBOL_SIZE * (1 + 0.25 * tier)} height={SYMBOL_SIZE * (0.6 + 0.22 * tier)} flip={n === 1} alpha={0.8 * intensity} />
	{/each}
</BoardContainer>
