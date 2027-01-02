<script lang="ts">
	import { getContext } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { BOARD_ART_DOT, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { RUN_SIZE, runDrawing, type RunLevel } from '../game/reelRun';
	import { ACT_SHADOW_CLIP, type ActShadowClip } from '../game/frameActLive.svelte';
	import { frameActAt, isDrawn, restDrawing, type ActKind } from '../game/symbolFrameAct';

	/**
	 * A symbol's drawing of the moment, with the shadow it throws on its card. The board at rest, a landing, an idle and
	 * a win all draw it here, so nothing changes size or edge when one takes over from another.
	 *
	 * The drawn symbols (symbolFrameAct.ts) are two sprites of one atlas; their outline is part of the drawings
	 * (design/cels/pack_symbol_frames.py). The WILD lettering and the knight get theirs from a tinted copy, as CarRun
	 * draws them: the knight's takeover must not show.
	 */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** board symbol name (H4, S, ...) */
		symbolName?: string;
		/** ms into a drawn act; left out or below 0: the resting drawing */
		actT?: number;
		actKind?: ActKind;
		/** above 0: on a strip at speed, the drawing of it falling (game/reelRun.ts) */
		run?: RunLevel;
		/** draw an additive copy in this tint instead (the flash of a hit) */
		overlayTint?: number;
		overlayAlpha?: number;
	};
	const props: Props = $props();

	const name = $derived(props.symbolName ?? '');
	const drawn = $derived(isDrawn(name));
	const running = $derived((props.run ?? 0) > 0);
	const drawing = $derived(
		(props.actKind && frameActAt(name, props.actT ?? -1, props.actKind)) ??
			(drawn ? restDrawing(name) : { key: props.symbolInfo.assetKey, canvas: 1 }),
	);
	const key = $derived(running ? runDrawing(name, props.run!) : drawing.key);
	const width = $derived(running ? RUN_SIZE.width : SYMBOL_SIZE * props.symbolInfo.sizeRatios.width * drawing.canvas);
	const height = $derived(running ? RUN_SIZE.height : SYMBOL_SIZE * props.symbolInfo.sizeRatios.height * drawing.canvas);

	const EDGE = { color: 0x12071f, scale: 1.05 };
	/** a dot to the right and two down, on the grid like everything else */
	const SHADOW = { x: BOARD_ART_DOT, y: 2 * BOARD_ART_DOT, alpha: 0.5 };
	// set by ReelSymbol only while the cell is lifted out of the masked layer: the board window, so the shadow does not
	// fall on the frame under the bottom row (frameActLive.svelte.ts)
	const shadowClip = getContext<ActShadowClip | undefined>(ACT_SHADOW_CLIP);
</script>

{#if (props.overlayAlpha ?? 0) > 0.01}
	<Sprite anchor={0.5} key={drawing.key} {width} {height} tint={props.overlayTint} alpha={props.overlayAlpha} blendMode="add" />
{:else}
	<Container mask={shadowClip?.g ?? null} visible={!running}>
		<Sprite
			anchor={0.5}
			key={drawing.key}
			x={SHADOW.x}
			y={SHADOW.y}
			{width}
			{height}
			tint={0x000000}
			alpha={SHADOW.alpha}
		/>
		<!-- in here, so that it stays under the drawing when this cell goes from a drawn symbol to one of these two -->
		{#if !drawn}
			<Sprite anchor={0.5} key={drawing.key} width={width * EDGE.scale} height={height * EDGE.scale} tint={EDGE.color} />
		{/if}
	</Container>
	<Sprite anchor={0.5} {key} {width} {height} />
{/if}
