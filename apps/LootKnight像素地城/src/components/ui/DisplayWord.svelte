<script lang="ts">
	/**
	 * A line of the display face in a menu (game/displayText.ts): a canvas with a pixel to the dot, shown at `dot` css
	 * pixels each. Where the face has not got a letter the words are set in the 5x7 face at the same height.
	 */
	import { displaySize, drawDisplay, DISPLAY_CAPS, type Metal } from '../../game/displayText';
	import { DISPLAY_RAMPS } from '../../game/displayGlyphs';

	type Props = {
		text: string;
		size?: number;
		metal?: Metal;
		/** css pixels to a dot */
		dot?: number;
		/** css pixels it may be wide: it comes down a size, then half a dot at a time, to stay within */
		maxWidth?: number;
	};
	const props: Props = $props();

	let canvas = $state<HTMLCanvasElement>();
	let box = $state<{ width: number; height: number }>();
	const wanted = $derived(props.dot ?? 2);
	const size = $derived(displaySize(props.text, (props.maxWidth ?? Infinity) / wanted, props.size ?? 1));
	const dot = $derived(box && props.maxWidth && box.width * wanted > props.maxWidth ? Math.max(1, Math.floor((props.maxWidth / box.width) * 2) / 2) : wanted);
	$effect(() => {
		if (canvas) box = drawDisplay(canvas, props.text, { size, metal: props.metal ?? 'gold' });
	});
	const colour = $derived(`#${DISPLAY_RAMPS[props.metal ?? 'gold'][4].toString(16).padStart(6, '0')}`);
</script>

<span class="word" role="img" aria-label={props.text}>
	<canvas bind:this={canvas} style:display={box ? 'block' : 'none'} style:width={`${(box?.width ?? 0) * dot}px`} style:height={`${(box?.height ?? 0) * dot}px`} aria-hidden="true"></canvas>
	{#if !box}<b style:font-size={`${(DISPLAY_CAPS / 7) * 10 * size * wanted * 0.8}px`} style:color={colour}>{props.text}</b>{/if}
</span>

<style>
	.word {
		display: inline-block;
		line-height: 0;
		vertical-align: middle;
		max-width: 100%;
	}
	canvas {
		image-rendering: pixelated;
	}
	b {
		font-family: var(--hm-title-font);
		font-weight: 700;
		line-height: 1.1;
		text-shadow: 2px 2px 0 var(--capo-ink-deep);
	}
</style>
