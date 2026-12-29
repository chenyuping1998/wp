<script lang="ts">
	import PaintedPlate from './PaintedPlate.svelte';
	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT, GAME_FONT_WEIGHT, spacingFor } from '../game/fonts';
	import { stateUrlDerived } from 'state-shared';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';
	import { drawnCycle } from '../game/drawnTime';

	type Props = {
		onpress: () => void;
		position?: 'bottom' | 'betweenBoardAndBottom';
		// false: still skippable, but no prompt — for beats that move on by
		// themselves, where "press to continue" would be a false instruction
		showLabel?: boolean;
		/** a second, smaller line on the sign above the prompt (the opening card's "50 LINES / MAX WIN 15,000×") */
		info?: string;
		/** the sign's height and its gap to the bottom edge of the layout: the whole sign stays on screen */
		height?: number;
		gap?: number;
	};

	const props: Props = $props();
	const context = getContext();

	const label = gameText('pressToContinue');

	// the prompt blinks so it reads as interactive: 12-14 two held states (lit for three quarters of a second, dim
	// for a quarter) instead of a sine on its transparency; the sign itself no longer breathes
	let pulse = $state(1);
	onMount(() => {
		const id = everyFrame(() => {
			pulse = drawnCycle([1, 1, 1, 0.55], Date.now() / 1000, 6); // 12-16: eased between the two states
		});
		return () => id();
	});

	// The sign sits wholly inside the layout (12-06: its foot used to end 1 px past the bottom edge, so on Stake's short
	// in-page frame the lower rim and the letters' feet were cut - Stone's screenshot). Its top 1/3 is the chains.
	const signH = $derived(props.height ?? (props.info ? 150 : 112));
	const signBottom = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		if (props.position !== 'betweenBoardAndBottom') return main.height - (props.gap ?? 14);
		const board = context.stateGameDerived.boardLayout();
		return (board.y + board.height * 0.5 + main.height) * 0.5 + signH * 0.3;
	});
	const signTop = $derived(signBottom - signH);
	/** the paper between the chains (top 165 px of the texture at 0.3) and the lower timber (66 px at 0.3) */
	const paperTop = $derived(signTop + 50);
	const paperBottom = $derived(signBottom - 20);
	const labelY = $derived(props.info ? paperBottom - 24 : (paperTop + paperBottom) / 2);
	const infoY = $derived(labelY - 32);
	let labelW = $state(1);
	let infoW = $state(1);
	// long languages (ru 12-06: the prompt ran past both screen edges on a phone) shrink the words to the sign, never past it
	const maxTag = $derived(context.stateLayoutDerived.mainLayout().width * 0.92);
	const textScale = $derived(Math.min(1, (maxTag - 110) / Math.max(1, labelW, infoW)));
	const tagW = $derived(Math.min(maxTag, Math.max(labelW, infoW) * textScale + 120));
</script>

{#if props.showLabel !== false}
<MainContainer alignVertical="bottom">
	<!-- an ink tag behind the prompt (review 2026-11-18): with the big-win scrim
	     now on the board only, pale type ran straight across the cream bar.
	     The stroke is v8's object form; the old strokeThickness drew nothing. -->
	<!-- the painted hanging sign behind the prompt (12-03: was a code-drawn ink tag) -->
	<PaintedPlate key="ttUiPromptTag" x={context.stateLayoutDerived.mainLayout().width * 0.5 - tagW / 2} y={signTop} width={tagW} height={signH} border={0.3} />
	{#if props.info}
		<Container x={context.stateLayoutDerived.mainLayout().width * 0.5} y={infoY} scale={textScale}>
		<Text
			text={props.info}
			anchor={0.5}
			onresize={({ width }) => (infoW = width)}
			style={{ fontFamily: GAME_FONT, fontSize: 20, fontWeight: GAME_FONT_WEIGHT, letterSpacing: spacingFor(stateUrlDerived.lang(), 3), fill: 0x8f3324 }}
		/>
		</Container>
	{/if}
	<Container x={context.stateLayoutDerived.mainLayout().width * 0.5} y={labelY} scale={textScale}>
	<Text
		text={label}
		anchor={0.5}
		alpha={pulse}
		onresize={({ width }) => (labelW = width)}
		style={{
			fontFamily: GAME_FONT,
			fontSize: 28,
			fontWeight: GAME_FONT_WEIGHT,
			letterSpacing: spacingFor(stateUrlDerived.lang(), 4),
			fill: 0x1c1a18,
			stroke: { color: 0xf2e6c8, width: 3, join: 'round' },
			dropShadow: false,
		}}
	/>
	</Container>
</MainContainer>
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<!-- Enter too: Stake asked Deadwood Express (2026-10-04) for click-anywhere /
     Enter on every press-to-continue screen, after an intro that could not be
     passed in a small pop-out window -->
<OnHotkey hotkey="Enter" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
