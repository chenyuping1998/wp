<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { verticalFill } from '../game/gradientFill';
	import { Container, Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';
	import { onMount } from 'svelte';

	// House gold numerals/labels (replaces the MM template 'gold' bitmap font):
	// warm gradient face, dark bronze stroke, soft drop shadow. Being a canvas
	// Text it renders every script (CJK/Arabic/Devanagari), unlike the old
	// latin-only bitmap font.
	type Props = {
		text: string | number;
		fontSize: number;
		x?: number;
		y?: number;
		anchor?: number | { x: number; y: number };
		// scale down uniformly if the rendered width exceeds this
		maxWidth?: number;
		maxHeight?: number;
		letterSpacing?: number;
		alpha?: number;
		// override the gold gradient — used to grade high-value hold-and-spin coins
		// into a hotter amber so they read apart from the common ones
		fill?: number | number[];
		stroke?: number;
	};

	const props: Props = $props();

	let fontsReady = $state(false);
	onMount(() => { void document.fonts?.ready.then(() => { fontsReady = true; }); });
	const fitScale = $derived.by(() => {
		void fontsReady;
		if ((!props.maxWidth && !props.maxHeight) || typeof document === 'undefined') return 1;
		const metrics = CanvasTextMetrics.measureText(String(props.text), new TextStyle({
			fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT,
			fontSize: props.fontSize, letterSpacing: props.letterSpacing ?? 1,
		}));
		// Reserve room for all three text passes, including the stroke, shadow and bevel.
		const effects = 2 * Math.max(4, props.fontSize * .15);
		return Math.min(1, (props.maxWidth ?? Infinity) / (metrics.width + effects),
			(props.maxHeight ?? Infinity) / (metrics.height + effects));
	});
</script>

<!--
	Three stacked passes instead of one gradient-filled Text. A single gradient
	fill with a stroke is exactly the "gradient fill" look flagged in review; a
	bevel needs light and shade on opposite sides of the same glyph, which one
	Text node cannot express.

	  1. shadow pass  offset down, dark, no fill gradient — the cast shadow
	  2. body pass    the gold gradient and the outline (the readable layer)
	  3. sheen pass   offset up by a hair, clipped to the top of the glyph by a
	                  short gradient, so the letter looks lit from above

	The font is unchanged; this is purely how it is rendered.
-->
<Container x={props.x ?? 0} y={props.y ?? 0} scale={fitScale} alpha={props.alpha ?? 1}>
	{@const bevel = Math.max(1, props.fontSize * 0.05)}
	{@const base = {
		fontFamily: GAME_FONT,
		fontSize: props.fontSize,
		fontWeight: GAME_FONT_WEIGHT,
		letterSpacing: props.letterSpacing ?? 1,
	}}

	<Text
		anchor={props.anchor ?? 0.5}
		y={bevel}
		text={String(props.text)}
		style={{
			...base,
			fill: props.stroke ?? 0x1f1714,
			stroke: props.stroke ?? 0x1f1714,
			strokeThickness: Math.max(2, props.fontSize * 0.13),
		}}
		alpha={0.85}
	/>

	<Text
		anchor={props.anchor ?? 0.5}
		text={String(props.text)}
		style={{
			...base,
			fill: verticalFill(props.fill ?? [0xf0f2f8, 0xcfe3e8, 0x8c83a3], props.fontSize),
			stroke: props.stroke ?? 0x1f1714,
			strokeThickness: Math.max(2, props.fontSize * 0.1),
			dropShadow: true,
			dropShadowColor: 0x000000,
			dropShadowBlur: Math.max(4, props.fontSize * 0.12),
			dropShadowDistance: Math.max(1.5, props.fontSize * 0.045),
		}}
	/>

	<Text
		anchor={props.anchor ?? 0.5}
		y={-bevel * 0.55}
		text={String(props.text)}
		style={{
			...base,
			fill: verticalFill([0xffffff, 0xfff3bd, 0xfff3bd], props.fontSize),
			stroke: 0x000000,
			strokeThickness: 0,
		}}
		alpha={0.3}
	/>
</Container>
