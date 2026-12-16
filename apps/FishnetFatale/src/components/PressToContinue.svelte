<script lang="ts">
	import { uiTheme } from 'components-ui-pixi';
	import { GAME_FONT, TITLE_FONT, GAME_FONT_WEIGHT, spacingFor } from '../game/fonts';
	import { stateUrlDerived } from 'state-shared';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';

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

	// 12-16 self-check: one line in sixteen languages, and Polish ran 25 px off both sides of a 390 px phone (Turkish
	// 8 px, Russian 3 px). Kept on one line (it sits under the big-win amount and above the bar, where a second line
	// would land on them) and shrunk only when it does not fit; every other language keeps 28.
	const FONT_SIZE = 28;
	const style = $derived({
		fontFamily: props.fontFamily ?? TITLE_FONT,
		fontWeight: GAME_FONT_WEIGHT,
		letterSpacing: spacingFor(stateUrlDerived.lang(), 4),
		fill: 0xf5e3c3,
		stroke: { color: 0x2c1c08, width: 4 },
		dropShadow: { color: 0x000000, blur: 8, distance: 2, angle: Math.PI / 2, alpha: 1 },
	});
	const xPosition = $derived(props.x ?? context.stateLayoutDerived.mainLayout().width * 0.5);
	const fontSize = $derived.by(() => {
		const width = context.stateLayoutDerived.mainLayout().width;
		// room either side of the line's centre, less a visible margin (at the full width less 24 the Polish line still ran
		// edge to edge on a 390 px phone, 2 px from each side)
		const room = 2 * Math.min(xPosition, width - xPosition) * 0.92 - 24;
		const measured = CanvasTextMetrics.measureText(label, new TextStyle({ ...style, fontSize: FONT_SIZE })).width;
		return measured > room && room > 0 ? Math.floor((FONT_SIZE * room) / measured * 2) / 2 : FONT_SIZE;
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
		x={xPosition}
		y={yPosition}
		alpha={pulse}
		style={{ ...style, fontSize }}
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
