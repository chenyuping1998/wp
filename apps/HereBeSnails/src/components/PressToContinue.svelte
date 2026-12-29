<script lang="ts">
	import { TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Rectangle, Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';

	import { getContext } from '../game/context';
	import { canvasLine, gameText, trackingFor } from '../game/i18nText';
	import { CONTOUR, INK_DEEP, VELLUM } from '../game/palette';
	import { isTinyLandscape } from './ui/mummyBarGeometry';

	type Props = {
		/** wording for the hint; defaults to the generic press-to-continue line */
		label?: string;
		onpress: () => void;
		/** false keeps the tap/space handlers but draws no label */
		showLabel?: boolean;
		/**
		 * 'ink' (default): ink with an edge of parchment, over a page. 'light': the other way round, over a dark one.
		 */
		tone?: 'ink' | 'light';
		/** over the table: its middle and its size, canvas px, on a strip of its own that hides what is behind it. Without it: on the
		 *  foot of the screen */
		at?: { x: number; y: number; size: number };
	};

	const props: Props = $props();
	const context = getContext();

	const label = $derived(canvasLine(props.label ?? gameText('pressToContinue')));
	const tone = $derived(props.tone ?? 'ink');

	// Soft breathing pulse so the prompt reads as interactive. On the frame clock:
	// it was a 50 ms interval — 20 steps a second — and visibly stepped.
	let breath = $state(1);
	onMount(() => {
		let raf = 0;
		const tick = (now: number) => {
			breath = 0.5 + 0.5 * Math.sin(now / 480);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	/** on a strip of its own the letters never fade below 4.5 to 1 (at 0.65 it is 7) */
	const pulse = $derived(props.at ? 0.65 + 0.35 * breath : 0.72 + 0.28 * breath);

	// Clear of the screen's foot. Anchored at the very bottom the free-game
	// intro's prompt sat flush on the edge with its lower half cut off.
	const BOTTOM_MARGIN = 22;

	// One line in sixteen languages, and the long ones (Polish 44
	// characters, Turkish, Russian) ran off a 390 px phone. Kept on one line (a second line would land on the big-win
	// amount or the bar) and shrunk only when it does not fit into 92% of the width less 24; the rest keep 28.
	// Pop-out S (400 x 225) draws a unit at a quarter of a pixel: 28 was 7 px there.
	const FONT_SIZE = $derived(isTinyLandscape(context.stateLayoutDerived.canvasSizes()) ? 42 : 28);
	const style = $derived({
		fontFamily: TITLE_FONT,
		fontWeight: TITLE_FONT_WEIGHT,
		letterSpacing: trackingFor(4),
		fill: tone === 'ink' ? CONTOUR : VELLUM,
		stroke: { color: tone === 'ink' ? VELLUM : CONTOUR, width: tone === 'ink' ? 3 : 4 },
	});
	const widthAt = (size: number, spacing = style.letterSpacing, text = label) => CanvasTextMetrics.measureText(text, new TextStyle({ ...style, fontSize: size, letterSpacing: spacing })).width;
	/** on the strip: small letters stand as close, for their size, as large ones do */
	const spaced = (size: number) => trackingFor(Math.min(4, size * 0.13));
	const fit = (size: number, room: number) => {
		const measured = widthAt(size);
		return measured > room && room > 0 ? Math.floor(((size * room) / measured) * 2) / 2 : size;
	};
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	/** px */
	const READABLE = 11;
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const over = $derived.by(() => {
		if (!props.at) return null;
		const { x, y, size } = props.at;
		// both ends of the strip stay on the page
		const room = Math.min(x, canvas.width - x) * 2 - 8;
		const wide = (text: string, px: number) => widthAt(px, spaced(px), text) + px * 1.6;
		const largest = (text: string, from: number) => {
			let px = from;
			while (px > 6 && wide(text, px) > room) px -= 0.5;
			return px;
		};
		const alone = largest(label, size);
		// a long line on a narrow page: two lines, or it would be too small to read
		const words = label.split(' ');
		const two = alone < READABLE && words.length > 1;
		const text = !two ? label : words.slice(1).map((_, i) => `${words.slice(0, i + 1).join(' ')}\n${words.slice(i + 1).join(' ')}`).reduce((best, one) => (wide(one, 10) < wide(best, 10) ? one : best));
		const fontSize = two ? largest(text, Math.min(size, READABLE)) : alone;
		const height = fontSize * (two ? 2.7 : 1.7);
		return { x, y: Math.min(y, canvas.height - height / 2 - 1), text, fontSize, width: wide(text, fontSize), height };
	});
</script>

{#if props.showLabel !== false}
	{#if over}
		<Container x={over.x} y={over.y}>
			<Rectangle anchor={0.5} width={over.width} height={over.height} borderRadius={over.fontSize * 0.85} backgroundColor={INK_DEEP} />
			<Text text={over.text} anchor={0.5} alpha={pulse} style={{ ...style, fontSize: over.fontSize, lineHeight: over.fontSize * 1.12, align: 'center', letterSpacing: spaced(over.fontSize) }} />
		</Container>
	{:else}
		<MainContainer alignVertical="bottom">
			<Text text={label} anchor={{ x: 0.5, y: 1 }} x={main.width * 0.5} y={main.height - BOTTOM_MARGIN} alpha={pulse} style={{ ...style, fontSize: fit(FONT_SIZE, Math.min(main.width, canvas.width / main.scale) * 0.92 - 24) }} />
		</MainContainer>
	{/if}
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
