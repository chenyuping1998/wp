<script lang="ts">
	import PaintedPlate from './PaintedPlate.svelte';
	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT, GAME_FONT_WEIGHT, spacingFor } from '../game/fonts';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Text } from 'pixi-svelte';
	import { stateUrlDerived } from 'state-shared';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';

	type Props = {
		onpress: () => void;
		position?: 'bottom' | 'betweenBoardAndBottom';
		// false: still skippable, but no prompt — for beats that move on by
		// themselves, where "press to continue" would be a false instruction
		showLabel?: boolean;
	};

	const props: Props = $props();
	const context = getContext();

	const label = gameText('pressToContinue');

	// soft breathing pulse so the prompt reads as interactive
	let pulse = $state(1);
	onMount(() => {
		const id = everyFrame(() => {
			pulse = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(Date.now() / 480));
		});
		return () => id();
	});

	const yPosition = $derived.by(() => {
		if (props.position !== 'betweenBoardAndBottom') {
			// Off the very edge: anchored flush on it, the stroke and the letters'
			// feet were cut by the bottom of the screen.
			return context.stateLayoutDerived.mainLayout().height - 22;
		}
		const board = context.stateGameDerived.boardLayout();
		const main = context.stateLayoutDerived.mainLayout();
		return (board.y + board.height * 0.5 + main.height) * 0.5;
	});
	// The sign is sized to the measured words, not a guess per letter (12-06: Japanese ran under both ends of its frame,
	// Russian ran past both screen edges on a phone); a long language shrinks the words to the widest sign, never past it.
	let labelW = $state(1);
	const maxTag = $derived(context.stateLayoutDerived.mainLayout().width * 0.92);
	const textScale = $derived(Math.min(1, (maxTag - 90) / Math.max(1, labelW)));
	const tagW = $derived(Math.min(maxTag, labelW * textScale + 90));
</script>

{#if props.showLabel !== false}
<MainContainer alignVertical="bottom">
	<!-- an ink tag behind the prompt (review 2026-11-18): with the big-win scrim
	     now on the board only, pale type ran straight across the cream bar.
	     The stroke is v8's object form; the old strokeThickness drew nothing. -->
	<!-- the painted hanging sign behind the prompt (12-03: was a code-drawn ink tag) -->
	<PaintedPlate key="ypUiPromptTag" x={context.stateLayoutDerived.mainLayout().width * 0.5 - (tagW + 40) / 2} y={yPosition - 89} width={tagW + 40} height={112} border={0.3} alpha={0.85 + 0.15 * pulse} />
	<Container x={context.stateLayoutDerived.mainLayout().width * 0.5} y={yPosition - 28 * (1 - textScale) * 0.5} scale={textScale}>
	<Text
		text={label}
		anchor={{ x: 0.5, y: 1 }}
		alpha={pulse}
		onresize={({ width }) => (labelW = Math.max(1, width))}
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
