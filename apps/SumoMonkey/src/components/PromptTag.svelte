<script lang="ts">
	// "PRESS ANYWHERE TO CONTINUE" on the game's painted wooden tag, in ink (review 2026-11-23, "Low quality
	// assets"): the prompt used to be cream letters with a hairline outline (pixi v8 ignores strokeThickness,
	// so it read hollow) placed at the screen bottom, where it ran straight through the bet bar's own labels.
	// It now hangs under the plaque / card it belongs to, on paper, so it never sits on the bar or on art.
	import { onMount } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';

	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { SYMBOL_SIZE } from '../game/constants';
	import v9Layout from '../game/sumoV9Layout.json';
	import { getContext } from '../game/context';

	type Props = { x?: number; y?: number; width?: number };
	const props: Props = $props();

	const label = gameText('pressToContinue');
	const tag = v9Layout.win_tag;
	const context = getContext();
	// portrait cells are small on screen: a bigger tag keeps the words about 10 px tall on a phone
	const portrait = $derived(context.stateLayoutDerived.mainLayout().width < context.stateLayoutDerived.mainLayout().height);
	const tw = $derived(props.width ?? SYMBOL_SIZE * (portrait ? 4.8 : 3.3));
	const th = $derived((tw * tag.size[1]) / tag.size[0]);
	const wellW = $derived(((tag.well[2] - tag.well[0]) / tag.size[0]) * tw);
	const wellCx = $derived(((tag.well[0] + tag.well[2]) / 2 / tag.size[0] - 0.5) * tw);
	const wellCy = $derived(((tag.well[1] + tag.well[3]) / 2 / tag.size[1] - 0.5) * th);
	const fontSize = $derived(th * 0.36);
	// measured in the game face and scaled down to fit the well (long locales); the left of the well is the
	// knot hole, so the text keeps clear of it
	const style = $derived({ fontFamily: GAME_FONT, fontSize, fontWeight: GAME_FONT_WEIGHT, letterSpacing: 1, fill: 0x282828 });
	const textW = $derived(CanvasTextMetrics.measureText(label, new TextStyle(style)).width);
	const fit = $derived(Math.min(1, (wellW * 0.82) / Math.max(1, textW)));

	let t = $state(0);
	onMount(() => everyFrame(() => (t = performance.now())));
	const pulse = $derived(0.82 + 0.18 * (0.5 + 0.5 * Math.sin(t / 480)));
	const sway = $derived(0.02 * Math.sin(t / 900));
</script>

<Container x={props.x ?? 0} y={props.y ?? 0} rotation={sway}>
	<Sprite key="v9WinTag" anchor={0.5} x={SYMBOL_SIZE * 0.04} y={SYMBOL_SIZE * 0.05} width={tw} height={th} tint={0x282828} alpha={0.45} />
	<Sprite key="v9WinTag" anchor={0.5} width={tw} height={th} />
	<Text
		text={label}
		anchor={0.5}
		x={wellCx + wellW * 0.03}
		y={wellCy}
		scale={fit}
		alpha={pulse}
		{style}
	/>
</Container>
