<script lang="ts">
	import type { TextStyleFontWeight } from 'pixi.js';
	import { BitmapText, Container, getContextApp, Rectangle, Text } from 'pixi-svelte';

	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { trackingFor } from '../game/i18nText';
	import { figureFont, holdFont } from '../game/inkFigures';
	import { CONTOUR, PAPER } from '../game/palette';

	/**
	 * Every figure and short label on the page: flat ink with a thin edge of paper (house rule E2: never ink letters under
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
		/** px between two letters */
		tracking?: number;
		fill?: number;
		/** the edge; wider where the text stands on a picture; 0: none, for what is printed on a sheet */
		edge?: number;
		edgeWidth?: number;
		fontFamily?: string;
		fontWeight?: TextStyleFontWeight;
		/** on a slip of paper, for a figure that stands where the board is still full of pictures; or how high that is, times the size */
		slip?: boolean | number;
		/** a figure that changes while it is looked at: set from glyphs that are drawn already (game/inkFigures.ts) */
		rolls?: boolean;
	};
	const props: Props = $props();
	const app = getContextApp();

	let measured = $state(0);
	const family = $derived(props.fontFamily ?? GAME_FONT);
	const weight = $derived(props.fontWeight ?? GAME_FONT_WEIGHT);
	const fill = $derived(props.fill ?? CONTOUR);
	const edge = $derived(props.edge ?? PAPER);
	const size = $derived(props.rolls ? Math.max(1, Math.round(props.fontSize)) : props.fontSize);
	const edgeWidth = $derived(props.edgeWidth === 0 ? 0 : Math.max(1, size * (props.edgeWidth ?? 0.06)));
	const font = $derived(props.rolls ? figureFont({ family, weight, size, fill, edge: edgeWidth ? edge : null, edgeWidth, resolution: app.stateApp.pixiApplication?.renderer?.resolution ?? 1 }) : null);
	$effect(() => (font ? holdFont(font) : undefined));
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
				backgroundColor={PAPER}
				borderColor={CONTOUR}
				borderWidth={Math.max(1, props.fontSize * 0.07)}
			/>
		{/if}
	</Container>
	{#if font}
		<BitmapText
			anchor={props.anchor ?? 0.5}
			text={String(props.text)}
			onresize={(sizes) => (measured = sizes.width)}
			style={{ fontFamily: font, fontSize: size, align: 'center', letterSpacing: trackingFor(props.tracking ?? 1) }}
		/>
	{:else}
		<Text
			anchor={props.anchor ?? 0.5}
			text={String(props.text)}
			onresize={(sizes) => (measured = sizes.width)}
			style={{ fontFamily: family, fontSize: size, fontWeight: weight, align: 'center', letterSpacing: trackingFor(props.tracking ?? 1), fill, ...(edgeWidth ? { stroke: { color: edge, width: edgeWidth, join: 'round' } } : {}) }}
		/>
	{/if}
</Container>
