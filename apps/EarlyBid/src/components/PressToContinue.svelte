<script lang="ts">
	import { GAME_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';

	import { getContext } from '../game/context';
	import { canvasLine, gameText, trackingFor } from '../game/i18nText';
	import { isTinyLandscape } from './ui/mummyBarGeometry';

	type Props = {
		/** wording for the hint; defaults to the generic press-to-continue line */
		label?: string;
		onpress: () => void;
		position?: 'bottom' | 'betweenBoardAndBottom';
		/** false keeps the tap/space handlers but draws no label */
		showLabel?: boolean;
		/**
		 * 'ink' (default): dark-brown ink with a paper edge, for the parchment
		 * screens (the loading screen). 'light': bone with an ink keyline, for
		 * prompts drawn over the free-game panels' dark scrim.
		 */
		tone?: 'ink' | 'light';
		/** the line is centred in this much of the screen, from its left side (a host stands in the rest) */
		share?: number;
	};

	const props: Props = $props();
	const context = getContext();

	const label = $derived(canvasLine(props.label ?? gameText('pressToContinue')));
	const tone = $derived(props.tone ?? 'ink');
	/** GameClock's ink and paper edge; palette.ts bone for the light tone */
	const INK = 0x1c4236;
	const PAPER_EDGE = 0xfaf1de;
	const BONE = 0xfaf1de;

	// Soft breathing pulse so the prompt reads as interactive. On the frame clock:
	// it was a 50 ms interval — 20 steps a second — and visibly stepped.
	let pulse = $state(1);
	onMount(() => {
		let raf = 0;
		const tick = (now: number) => {
			pulse = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(now / 480));
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	// Clear of the screen's foot. Anchored at the very bottom the free-game
	// intro's prompt sat flush on the edge with its lower half cut off.
	const BOTTOM_MARGIN = 22;

	// self-check: one line in sixteen languages, and the long ones (Polish 44
	// characters, Turkish, Russian) ran off a 390 px phone. Kept on one line (a second line would land on the big-win
	// amount or the bar) and shrunk only when it does not fit into 92% of the width less 24; the rest keep 28.
	// Pop-out S (400 x 225) draws a unit at a quarter of a pixel: 28 was 7 px there.
	const FONT_SIZE = $derived(isTinyLandscape(context.stateLayoutDerived.canvasSizes()) ? 42 : 28);
	const style = $derived({
		fontFamily: TITLE_FONT,
		fontWeight: TITLE_FONT_WEIGHT,
		letterSpacing: trackingFor(4),
		// Same treatment as GameClock.svelte: the game's dark-brown ink with a
		// thin paper-tone edge, so the prompt reads on the parchment loading
		// screen (the old pale bone fill on a dark keyline barely separated
		// from the paper). Over the free-game panels' dark scrim the tone flips.
		fill: tone === 'ink' ? INK : BONE,
		stroke: { color: tone === 'ink' ? PAPER_EDGE : INK, width: tone === 'ink' ? 3 : 4 },
	});
	const share = $derived(props.share ?? 1);
	/** the screen's width in main units */
	const screen = $derived(context.stateLayoutDerived.canvasSizes().width / context.stateLayoutDerived.mainLayout().scale);
	const fontSize = $derived.by(() => {
		const room = Math.min(context.stateLayoutDerived.mainLayout().width, share * screen) * 0.92 - 24;
		const measured = CanvasTextMetrics.measureText(label, new TextStyle({ ...style, fontSize: FONT_SIZE })).width;
		return measured > room && room > 0 ? Math.floor(((FONT_SIZE * room) / measured) * 2) / 2 : FONT_SIZE;
	});

	const yPosition = $derived.by(() => {
		if (props.position !== 'betweenBoardAndBottom') {
			return context.stateLayoutDerived.mainLayout().height - BOTTOM_MARGIN;
		}
		const board = context.stateGameDerived.boardLayout();
		const main = context.stateLayoutDerived.mainLayout();
		return (board.y + board.height * 0.5 + main.height) * 0.5;
	});
</script>

{#if props.showLabel !== false}
<MainContainer alignVertical="bottom">
	<Text
		text={label}
		anchor={{ x: 0.5, y: 1 }}
		x={context.stateLayoutDerived.mainLayout().width * 0.5 - ((1 - share) * screen) / 2}
		y={yPosition}
		alpha={pulse}
		style={{ ...style, fontSize }}
	/>
</MainContainer>
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
