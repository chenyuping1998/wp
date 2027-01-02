<script lang="ts">
	// The prize printed on a bounty poster, in the player's money, in the banner of the poster art. Used by the reels
	// (PosterSymbol) and by ShowdownLayer for the posters it draws in the air, so a value never changes look.
	import { Text } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { posterArt } from '../game/utils';

	const props: { value: number; size: number; x?: number; y?: number; alpha?: number } = $props();
	// where each sheet leaves room for the number (fractions of the art from its middle): the gold one has a wax seal
	// at the right of its banner
	const BAND = {
		gbB1: { x: 0, y: 0.222, w: 0.64, h: 0.14 },
		gbB2: { x: 0, y: 0.215, w: 0.76, h: 0.16 },
		gbB3: { x: -0.125, y: 0.245, w: 0.57, h: 0.15 },
	} as const;
	const band = $derived(BAND[posterArt(props.value) as keyof typeof BAND]);
	const text = $derived(bookEventAmountToCurrencyString(props.value));
	const fontSize = $derived(Math.min(props.size * band.h * 1.32, (props.size * band.w) / (text.length * 0.56)));
</script>

<Text
	{text}
	anchor={0.5}
	x={(props.x ?? 0) + props.size * band.x}
	y={(props.y ?? 0) + props.size * band.y}
	alpha={props.alpha ?? 1}
	style={{
		fontFamily: GAME_FONT,
		fontWeight: GAME_FONT_WEIGHT,
		fontSize,
		fill: 0x3a170c,
		stroke: { color: 0xfff0cd, width: props.size * 0.026 },
	}}
/>
