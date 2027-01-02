<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { BOARD_ART_DOT as U, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { frameActAt } from '../game/symbolFrameAct';

	/**
	 * A symbol's picture: the flat art, or the drawing of the moment while one of its acts runs
	 * (game/symbolFrameAct.ts). Always drawn 1 art px = BOARD_ART_DOT, never scaled or rotated here: turns, squash and travel
	 * are in the drawings. Objects (the 42 px art) drop a hard shadow on their card, which stays there as they leave it; the tiles (W, vaults) fill their cell and
	 * carry their own outline, so they get none.
	 */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** the art's name (constants.ts artNameOf): selects the acts */
		symbolName?: string;
		mode?: 'win' | 'none';
		/** ms into the win */
		t?: number;
		/** ms into `actName`, -1 or omitted for none */
		actT?: number;
		actName?: string;
		/** knocked out of its place by something else, art px: the shadow stays */
		shiftX?: number;
		shiftY?: number;
		/** draw an additive copy in this tint instead (the impact flash) */
		overlayTint?: number;
		overlayAlpha?: number;
	};
	const props: Props = $props();

	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	const overlay = $derived((props.overlayAlpha ?? 0) > 0.01);
	const act = $derived(
		frameActAt(props.actName ?? props.symbolName ?? '', props.actT ?? (props.mode === 'win' ? (props.t ?? 0) : -1)),
	);
	const picture = $derived(
		act
			? { key: act.key, w: act.w * U, h: act.h * U, anchor: { x: act.ax / act.w, y: act.ay / act.h }, up: act.lift }
			: { key: props.symbolInfo.assetKey as string, w: width, h: height, anchor: { x: 0.5, y: 0.5 }, up: 0 },
	);
	const x = $derived((props.shiftX ?? 0) * U);
	const y = $derived((props.shiftY ?? 0) * U);
	/** 0 on the card, 1 well off it */
	const lift = $derived(Math.max(0, Math.min(1, (picture.up - (props.shiftY ?? 0)) / 24)));
	const shadowed = $derived(!overlay && /^[HL]\d$/.test(props.symbolName ?? ''));
</script>

<!-- A tile changing back to loot gains a shadow. Reserve its place below the art. -->
<Container label="loot-shadow">
	{#if shadowed}
		<Sprite
			anchor={picture.anchor}
			key={picture.key}
			x={x + U * (1 + Math.round(lift * 3))}
			y={Math.round(y * 0.45 / U + picture.up * 0.55) * U + U * 2}
			width={picture.w}
			height={picture.h}
			tint={0x000000}
			alpha={0.45 - 0.2 * lift}
		/>
	{/if}
</Container>
<Sprite
	anchor={picture.anchor}
	key={picture.key}
	{x}
	{y}
	width={picture.w}
	height={picture.h}
	tint={overlay ? props.overlayTint : undefined}
	alpha={overlay ? props.overlayAlpha : 1}
	blendMode={overlay ? 'add' : undefined}
/>
