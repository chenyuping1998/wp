<script lang="ts">
	import { TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';
	import { OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Rectangle, Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';

	import { barCover } from '../game/barCover.svelte';
	import { getContext } from '../game/context';
	import { canvasLine, gameText, trackingFor } from '../game/i18nText';
	import { INK_DEEP, PAPER } from '../game/palette';

	type Props = {
		/** wording for the hint; defaults to the generic press-to-continue line */
		label?: string;
		onpress: () => void;
		/** false keeps the tap/space handlers but draws no label */
		showLabel?: boolean;
		/** its middle and its size, canvas px: paper on a dark strip of its own that hides what is behind it. Without it no label is drawn */
		at?: { x: number; y: number; size: number };
	};

	const props: Props = $props();
	const context = getContext();

	const label = $derived(canvasLine(props.label ?? gameText('pressToContinue')));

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

	/** the letters never fade below 4.5 to 1 (at 0.65 it is 7) */
	const pulse = $derived(0.65 + 0.35 * breath);

	const style = $derived({
		fontFamily: TITLE_FONT,
		fontWeight: TITLE_FONT_WEIGHT,
		letterSpacing: trackingFor(4),
		fill: PAPER,
	});
	const widthAt = (size: number, spacing = style.letterSpacing, text = label) => CanvasTextMetrics.measureText(text, new TextStyle({ ...style, fontSize: size, letterSpacing: spacing })).width;
	/** on the strip: small letters stand as close, for their size, as large ones do */
	const spaced = (size: number) => trackingFor(Math.min(4, size * 0.13));
	/** two lines, as even as its words let them be */
	const halved = () => {
		const words = label.split(' ');
		if (words.length < 2) return label;
		return words.slice(1).map((_, i) => `${words.slice(0, i + 1).join(' ')}\n${words.slice(i + 1).join(' ')}`).reduce((best, one) => (widthAt(10, 0, one) < widthAt(10, 0, best) ? one : best));
	};
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	/** px */
	const READABLE = 11.5;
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
		const two = alone < READABLE && label.includes(' ');
		const text = two ? halved() : label;
		const fontSize = two ? largest(text, Math.min(size, READABLE)) : alone;
		const height = fontSize * (two ? 2.7 : 1.7);
		return { x, y: Math.min(y, canvas.height - height / 2 - 1), text, fontSize, width: wide(text, fontSize), height };
	});
	const onBar = $derived(props.showLabel !== false && !!over && over.y > canvas.height * 0.8);
	$effect(() => {
		barCover.on = onBar;
		return () => (barCover.on = false);
	});
</script>

{#if props.showLabel !== false}
	{#if over}
		<Container x={over.x} y={over.y}>
			<Rectangle anchor={0.5} width={over.width} height={over.height} borderRadius={over.fontSize * 0.85} backgroundColor={INK_DEEP} />
			<Text text={over.text} anchor={0.5} alpha={pulse} style={{ ...style, fontSize: over.fontSize, lineHeight: over.fontSize * 1.12, align: 'center', letterSpacing: spaced(over.fontSize) }} />
		</Container>
	{/if}
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
