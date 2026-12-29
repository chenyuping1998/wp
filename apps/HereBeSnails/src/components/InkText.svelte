<script lang="ts">
	import type { TextStyleFontWeight } from 'pixi.js';
	import { Container, Rectangle, Text } from 'pixi-svelte';

	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { trackingFor } from '../game/i18nText';
	import { CONTOUR, VELLUM } from '../game/palette';

	/**
	 * Every figure and short label on the page: flat ink with a thin edge of parchment (house rule E2: never ink letters under
	 * a thick ink stroke, their counters fill in). Canvas text, so every script renders.
	 */
	type Props = {
		text: string | number;
		fontSize: number;
		x?: number;
		y?: number;
		anchor?: number | { x: number; y: number };
		/** drawn smaller, as a whole, when it would be wider than this */
		maxWidth?: number;
		alpha?: number;
		fill?: number;
		/** the edge; wider where the text stands on a picture */
		edge?: number;
		edgeWidth?: number;
		fontFamily?: string;
		fontWeight?: TextStyleFontWeight;
		/** on a slip of paper, for a figure that stands where the board is still full of pictures; or how high that is, times the size */
		slip?: boolean | number;
	};
	const props: Props = $props();

	let measured = $state(0);
	const fit = $derived(props.maxWidth && measured > props.maxWidth ? props.maxWidth / measured : 1);
</script>

<Container x={props.x ?? 0} y={props.y ?? 0} scale={fit} alpha={props.alpha ?? 1}>
	<Container>
		{#if props.slip && measured}
			<Rectangle
				anchor={0.5}
				width={measured + props.fontSize * 0.42}
				height={props.fontSize * (props.slip === true ? 1.3 : props.slip)}
				borderRadius={props.fontSize * 0.14}
				backgroundColor={VELLUM}
				borderColor={CONTOUR}
				borderWidth={Math.max(1, props.fontSize * 0.07)}
			/>
		{/if}
	</Container>
	<Text
		anchor={props.anchor ?? 0.5}
		text={String(props.text)}
		onresize={(sizes) => (measured = sizes.width)}
		style={{
			fontFamily: props.fontFamily ?? GAME_FONT,
			fontSize: props.fontSize,
			fontWeight: props.fontWeight ?? GAME_FONT_WEIGHT,
			letterSpacing: trackingFor(1),
			fill: props.fill ?? CONTOUR,
			stroke: { color: props.edge ?? VELLUM, width: Math.max(1, props.fontSize * (props.edgeWidth ?? 0.06)), join: 'round' },
		}}
	/>
</Container>
