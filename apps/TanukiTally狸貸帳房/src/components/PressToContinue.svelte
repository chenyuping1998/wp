<script lang="ts">
	import PaintedPlate from './PaintedPlate.svelte';
	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';

	type Props = {
		onpress: () => void;
		position?: 'bottom' | 'betweenBoardAndBottom';
		// false: still skippable, but no prompt — for beats that move on by
		// themselves, where "press to continue" would be a false instruction
		showLabel?: boolean;
		// a fixed label (the loading page is English in every language, house rule)
		label?: string;
	};

	const props: Props = $props();
	const context = getContext();

	const label = $derived(props.label ?? gameText('pressToContinue'));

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
	const tagW = $derived(Math.min(context.stateLayoutDerived.mainLayout().width * 0.92, label.length * 23 + 60));
</script>

{#if props.showLabel !== false}
<MainContainer alignVertical="bottom">
	<!-- an ink tag behind the prompt (review 2026-11-18): with the big-win scrim
	     now on the board only, pale type ran straight across the cream bar.
	     The stroke is v8's object form; the old strokeThickness drew nothing. -->
	<!-- the painted hanging sign behind the prompt (12-03: was a code-drawn ink tag) -->
	<PaintedPlate key="ttUiPromptTag" x={context.stateLayoutDerived.mainLayout().width * 0.5 - (tagW + 40) / 2} y={yPosition - 89} width={tagW + 40} height={112} border={0.3} alpha={0.85 + 0.15 * pulse} />
	<Text
		text={label}
		anchor={{ x: 0.5, y: 1 }}
		x={context.stateLayoutDerived.mainLayout().width * 0.5}
		y={yPosition}
		alpha={pulse}
		style={{
			fontFamily: GAME_FONT,
			fontSize: 28,
			fontWeight: GAME_FONT_WEIGHT,
			letterSpacing: 4,
			fill: 0x1c1a18,
			stroke: { color: 0xf2e6c8, width: 3, join: 'round' },
			dropShadow: false,
		}}
	/>
</MainContainer>
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<!-- Enter too: Stake asked Deadwood Express (2026-10-04) for click-anywhere /
     Enter on every press-to-continue screen, after an intro that could not be
     passed in a small pop-out window -->
<OnHotkey hotkey="Enter" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
