<script lang="ts">
	import { uiTheme } from 'components-ui-pixi';
	import { GAME_FONT, TITLE_FONT, GAME_FONT_WEIGHT, spacingFor } from '../game/fonts';
	import { stateUrlDerived } from 'state-shared';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';

	type Props = {
		onpress: () => void;
		position?: 'bottom' | 'betweenBoardAndBottom';
		/** an explicit line (main units, text bottom); the full-screen big win puts it under its amount */
		y?: number;
		x?: number;
		/** Override the face. The loading screen sets its own; everywhere else
		 * this prompt appears mid-game, where the interface face is correct. */
		fontFamily?: string;
	};

	const props: Props = $props();
	const context = getContext();

	const label = gameText('pressToContinue');

	// soft breathing pulse so the prompt reads as interactive
	let pulse = $state(1);
	onMount(() => {
		const id = setInterval(() => {
			pulse = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(Date.now() / 480));
		}, 50);
		return () => clearInterval(id);
	});

	const yPosition = $derived.by(() => {
		if (props.y !== undefined) return props.y;
		if (props.position !== 'betweenBoardAndBottom') {
			return context.stateLayoutDerived.mainLayout().height;
		}
		const board = context.stateGameDerived.boardLayout();
		const main = context.stateLayoutDerived.mainLayout();
		const mid = (board.y + board.height * 0.5 + main.height) * 0.5;
		// portrait: just under the frame (halfway down it ran into the turbo button on the right; self-check 11-17)
		if (context.stateLayoutDerived.layoutType() === 'portrait') return Math.min(mid, board.y + (board.height * 0.5 + 48) * board.scale + 64);
		// landscape: never on the bet bar (the board stands on it since D7, 11-17; the line sat over BALANCE)
		const barTop = main.height - uiTheme.barHeight * (main.width / context.stateLayoutDerived.mainLayoutStandard().width);
		return Math.min(mid, barTop - 8);
	});
</script>

{#snippet line()}
	<Text
		text={label}
		anchor={{ x: 0.5, y: 1 }}
		x={props.x ?? context.stateLayoutDerived.mainLayout().width * 0.5}
		y={yPosition}
		alpha={pulse}
		style={{
			fontFamily: props.fontFamily ?? TITLE_FONT,
			fontSize: 28,
			fontWeight: GAME_FONT_WEIGHT,
			letterSpacing: spacingFor(stateUrlDerived.lang(), 4),
			fill: 0xf5e3c3,
			stroke: { color: 0x2c1c08, width: 4 },
			dropShadow: { color: 0x000000, blur: 8, distance: 2, angle: Math.PI / 2, alpha: 1 },
		}}
	/>
{/snippet}
<!-- an explicit y is in the centred main area (the big-win scene lays out there) -->
{#if props.y !== undefined}
	<MainContainer>{@render line()}</MainContainer>
{:else}
	<MainContainer alignVertical="bottom">{@render line()}</MainContainer>
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
