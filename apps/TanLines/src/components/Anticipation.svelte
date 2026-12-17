<script lang="ts">
	import { Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import NineSlice from './NineSlice.svelte';

	// the merge frame's nine-slice (WideReels BLOCK_ART / BLOCK_K): corner 60, 4 px keying margin, band 39 → 7 units
	const TEASE_ART = { slice: 60, margin: 4, k: 7 / 39 };
	import { isFullTier, tierIntensity, pulseRateMs, beamAt } from '../game/anticipationFocus';

	type Props = {
		reel: Reel;
		// Gated anticipation magnitude for this spin (see stateGame.anticipation).
		// 1 = two scatters on the board, so the reel *could* still trigger.
		// 2+ = three or more are already down, so this reel is spinning for a
		// bigger tier and the trigger is banked. Defaults to the full tier if a
		// caller omits it, so a missing value never silently downgrades a real
		// three-scatter tease.
		magnitude?: number;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();

	// Two tiers, not a continuous ramp: the whole point is that a player can tell
	// the two states apart at a glance. The low tier is a dimmer magenta column
	// with no chevrons and no rail flare; the full tier adds the white core, the
	// cyan chevrons converging on the reel, and the rail glow.
	//
	// The numbers live in game/anticipationFocus.ts so that
	// design/check_anticipation.mjs can assert the escalation this file's
	// comments claim — brighter, faster and closer at the higher tier, and more
	// urgent at each reel to the right.
	const fullTier = $derived(isFullTier(props.magnitude));
	const intensity = $derived(tierIntensity(props.magnitude));

	let pulse = $state(0);
	// ms since the tease started, driving the travelling beam
	let elapsed = $state(0);
	const beam = $derived(beamAt(elapsed, props.magnitude));
	let finished = $state(false);

	// Drawn entirely here rather than through the old `anticipation` spine: that
	// asset is template art from a mining game (rocks, dust, sparks) whose
	// artwork sat off-centre — it was the bright block that showed up at the top
	// left — and it was only ~1.6 cells tall, so it never framed the reel.
	const x = $derived(getSymbolX(props.reel.reelIndex));
	const LEFT = $derived(x - SYMBOL_SIZE / 2);

	onMount(() => {
		// offset per reel: when several reels tease at once, a shared phase makes
		// them strobe as one block instead of shimmering along the board. The
		// phase alone does the de-syncing, so the period is free to carry tension.
		//
		// `rate` is the sine period in ms, so SMALLER is faster. It used to be
		// `145 + reelIndex * 11`, which made every reel pulse slower than the one
		// before it — tension falling away as the payoff approached. Now it drops
		// per reel, and the low tier (two scatters, not yet a trigger) runs slower
		// still so the full tier is audibly and visibly the more urgent one.
		const phase = props.reel.reelIndex * 0.9;
		const rate = pulseRateMs(props.reel.reelIndex, props.magnitude);

		// requestAnimationFrame, not the 24ms interval this used to run on. The
		// beam travels the whole board in under a second and a 41fps sampler puts
		// a visible stagger on a shaft of light moving in a straight line — the
		// same reason the win and landing motions were moved off setInterval.
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			elapsed = now - started;
			pulse = 0.5 + 0.5 * Math.sin(now / rate + phase);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);

		return () => cancelAnimationFrame(raf);
	});

	$effect(() => {
		// Stop immediately when reel stops to avoid the heavy "falling/landing" outro feel.
		if (!finished && props.reel.reelState.motion === 'stopped') {
			finished = true;
			props.oncomplete();
		}
	});
</script>

<BoardContainer>
	<!--
		The teasing column, framed by painted art (Tan Lines 12-17, house rule A21: no code-drawn plates or strokes).
		The sunflower merge frame (tanLinesHud/block_frame_merge.png, the same nine-slice WideReels uses) stands round
		the column; an additive copy of it pulses over it so it reads as lit, and a soft warm glow fills the column.
		Full tier (trigger already banked): the lit copy runs hotter and two volleyballs bob over the rails, converging
		on the reel. The pulse rate, intensity and beam numbers stay in game/anticipationFocus.ts (check_anticipation.mjs).
	-->
	<Sprite
		key="fxGlow"
		anchor={0.5}
		{x}
		y={BOARD_SIZES.height / 2}
		width={SYMBOL_SIZE * 1.05}
		height={BOARD_SIZES.height * 1.02}
		tint={0xf6c445}
		blendMode="add"
		alpha={(0.1 + 0.12 * pulse) * intensity}
	/>
	<NineSlice
		key="waBlockFrameMerge"
		x={LEFT + 2}
		y={2}
		width={SYMBOL_SIZE - 4}
		height={BOARD_SIZES.height - 4}
		slice={TEASE_ART.slice}
		margin={TEASE_ART.margin}
		k={TEASE_ART.k}
		alpha={Math.min(1, (0.6 + 0.4 * pulse) * intensity)}
	/>
	<NineSlice
		key="waBlockFrameMerge"
		x={LEFT + 2}
		y={2}
		width={SYMBOL_SIZE - 4}
		height={BOARD_SIZES.height - 4}
		slice={TEASE_ART.slice}
		margin={TEASE_ART.margin}
		k={TEASE_ART.k}
		blendMode="add"
		alpha={(fullTier ? 0.2 + 0.5 * pulse : 0.08 + 0.25 * pulse) * intensity}
	/>
	{#if fullTier}
		{#each [-1, 1] as side (side)}
			{@const off = SYMBOL_SIZE * (0.2 + 0.06 * pulse)}
			<Sprite
				key="waOrb"
				anchor={0.5}
				{x}
				y={side < 0 ? -off : BOARD_SIZES.height + off}
				width={SYMBOL_SIZE * 0.3}
				height={SYMBOL_SIZE * 0.3}
				rotation={side * pulse * 0.6}
				alpha={0.6 + 0.4 * pulse}
			/>
		{/each}
	{/if}

	<!--
		Travelling beam.

		This is the piece the tease was missing: the column was lit, but it was lit
		STATICALLY, so it announced "something is happening here" without ever
		looking like light. A shaft that runs down the reel and repeats gives the
		column a direction and a rhythm the eye follows, and it is the cheapest
		version of what competitors do with a full light rig.
	-->
	{#if beam.alpha > 0.01}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			{x}
			y={beam.y * BOARD_SIZES.height}
			width={SYMBOL_SIZE * 0.92}
			height={SYMBOL_SIZE * beam.height * 3}
			tint={fullTier ? 0xffffff : 0xffdf9e}
			blendMode="add"
			alpha={beam.alpha}
		/>
	{/if}

	<!-- additive glow hugging each rail, so the tease has depth over the art -->
	{#each [0, BOARD_SIZES.height] as railY (railY)}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			{x}
			y={railY}
			width={SYMBOL_SIZE * (fullTier ? 1.35 : 1.05)}
			height={SYMBOL_SIZE * (fullTier ? 0.7 : 0.5)}
			tint={0xf6c445}
			blendMode="add"
			alpha={(0.22 + 0.3 * pulse) * intensity}
		/>
	{/each}
</BoardContainer>
