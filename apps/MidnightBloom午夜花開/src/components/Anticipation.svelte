<script lang="ts">
	import { BaseSprite, Graphics, Sprite, getContextApp } from 'pixi-svelte';
	import { Rectangle, Texture } from 'pixi.js';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import { beamAt, pulseRateMs, tierIntensity, tierOf } from '../game/anticipationFocus';

	type Props = {
		reel: Reel;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();
	const pixiApp = getContextApp();
	const teaseFrames = $derived.by(() => {
		const sheet = pixiApp.stateApp.loadedAssets?.fxTease as Texture | undefined;
		if (!sheet) return [] as Texture[];
		return Array.from({ length: 24 }, (_, i) => new Texture({ source: sheet.source, frame: new Rectangle((i % 6) * 135, Math.floor(i / 6) * 486, 135, 486) }));
	});

	let pulse = $state(0);
	let beamT = $state(0);
	// how hard this tease leans in: harder once the fourth Scatter is down
	const tier = $derived(tierOf(context.stateGame.scatterCounter));
	const intensity = $derived(tierIntensity(tier));
	const beam = $derived(beamAt(beamT, tier));
	let finished = $state(false);
	let moved = false;

	// Drawn entirely here rather than through the old `anticipation` spine: that
	// asset is template art from a mining game (rocks, dust, sparks) whose
	// artwork sat off-centre — it was the bright block that showed up at the top
	// left — and it was only ~1.6 cells tall, so it never framed the reel.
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
			pulse = 0.5 + 0.5 * Math.sin(now / pulseRateMs(props.reel.reelIndex, tier) + phase);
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

<BoardContainer>
	<!-- a soft wash over the teasing column (no hard frame strokes) and the column effect rendered in Blender:
	     moonlit mist curling up the column (Fang render recoloured lilac, design/build_bloom_fx_recolor.py) -->
	<Graphics
		draw={(g) => {
			g.clear();
			g.roundRect(LEFT + 3, 3, SYMBOL_SIZE - 6, BOARD_SIZES.height - 6, 12).fill({ color: 0x8e74d8, alpha: (0.07 + 0.08 * pulse) * intensity });
		}}
	/>
	{#if teaseFrames.length}
		<BaseSprite texture={teaseFrames[Math.floor(beamT / (1000 / (20 + tier * 5))) % 24]} anchor={0.5} {x} y={BOARD_SIZES.height / 2} width={SYMBOL_SIZE * 1.5} height={SYMBOL_SIZE * 1.5 * 486 / 135} blendMode="add" alpha={Math.min(1, (0.7 + 0.3 * pulse) * intensity)} />
	{/if}

	<!-- the shaft of light travelling down the column, so it reads as lit from
	     somewhere rather than as a static wash (game/anticipationFocus.ts) -->
	<Sprite
		key="fxGlow"
		anchor={0.5}
		{x}
		y={beam.y * BOARD_SIZES.height}
		width={SYMBOL_SIZE * 1.05}
		height={beam.height * BOARD_SIZES.height}
		tint={0xb8a4ff}
		blendMode="add"
		alpha={beam.alpha * intensity}
	/>

	<!-- additive glow hugging each rail, so the tease has depth over the art -->
	{#each [0, BOARD_SIZES.height] as railY (railY)}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			{x}
			y={railY}
			width={SYMBOL_SIZE * 1.35}
			height={SYMBOL_SIZE * 0.7}
			tint={0xb8a4ff}
			blendMode="add"
			alpha={0.22 + 0.3 * pulse}
		/>
	{/each}
</BoardContainer>
