<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { BOARD_ART_DOT as U, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { frameActAt } from '../game/symbolFrameAct';

	/**
	 * A symbol's picture: the flat art, or the drawing of the moment while one of its acts runs
	 * (game/symbolFrameAct.ts). Always drawn 1 art px = BOARD_ART_DOT, never scaled or rotated here:
	 * turns and squash are in the drawings, the travel is theirs too (dx, dy). The shadow stays near the card as the object leaves it.
	 * Objects (the 42 px art) drop a hard one-dot shadow on their card; the tiles (W, survivors, zombies) fill their cell and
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
	const act = $derived(frameActAt(props.actName ?? props.symbolName ?? '', props.actT ?? (props.mode === 'win' ? (props.t ?? 0) : -1)));
	const placed = $derived(
		act
			? { key: act.key, w: act.w * U, h: act.h * U, anchor: { x: act.ax / act.w, y: act.ay / act.h }, x: act.dx * U, y: act.dy * U, up: act.lift * U }
			: { key: props.symbolInfo.assetKey as string, w: width, h: height, anchor: { x: 0.5, y: 0.5 }, x: 0, y: 0, up: 0 },
	);
	const picture = $derived(
		props.shiftX || props.shiftY ? { ...placed, x: placed.x + (props.shiftX ?? 0) * U, y: placed.y + (props.shiftY ?? 0) * U } : placed,
	);
	const shadowed = $derived(!overlay && /^([HL]\d|S)$/.test(props.symbolName ?? ''));
	/** 0 on the card, 1 a cell's half-height off it */
	const lift = $derived(Math.max(0, Math.min(1, (picture.up - picture.y) / (22 * U))));
</script>

{#if shadowed}
	<Sprite
		anchor={picture.anchor}
		key={picture.key}
		x={picture.x + U * (1 + Math.round(lift * 3))}
		y={picture.y * 0.45 + picture.up * 0.55 + U * 2}
		width={picture.w}
		height={picture.h}
		tint={0x000000}
		alpha={0.45 - 0.2 * lift}
	/>
{/if}
<Sprite
	anchor={picture.anchor}
	key={picture.key}
	x={picture.x}
	y={picture.y}
	width={picture.w}
	height={picture.h}
	tint={overlay ? props.overlayTint : undefined}
	alpha={overlay ? props.overlayAlpha : 1}
	blendMode={overlay ? 'add' : undefined}
/>
