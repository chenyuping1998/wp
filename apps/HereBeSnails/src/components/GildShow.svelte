<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { easeIn, easeInOut, easeOut, keyframes, overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { featureShow, type GildPhase } from '../game/featureShow.svelte';
	import { centreOf, type Rect } from '../game/marginLayout';
	import { CONTOUR, VERMILION_DEEP } from '../game/palette';
	import { seconds } from '../game/showClock';
	import { GILT } from '../game/showTiming';
	import { sinceChange } from '../game/since.svelte';
	import InkText from './InkText.svelte';
	import LeafBurst from './LeafBurst.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * A gilded page that has won: its raw sum comes up over the board, a sheet of leaf with the multiplier lifts off the plate
	 * in the margin, flies over and slaps down beside it, the two become one amount, and that amount stays to be read. The bar
	 * hears of it when the plate has gone (game/handlers/features.ts multiplyPage).
	 */
	const props: { box: Rect; from: Rect } = $props();
	const context = getContext();
	const art = HUD_ART.title;
	const OUT = 0.24;

	type Sum = NonNullable<typeof featureShow.sum>;
	/** kept while the plate leaves */
	let last = $state<Sum | null>(null);
	$effect(() => {
		if (featureShow.sum) last = { ...featureShow.sum };
	});
	const phase = $derived<GildPhase | 'out'>(featureShow.sum?.phase ?? 'out');
	const lasts = $derived(phase === 'out' ? OUT : seconds(GILT[phase]));
	const since = sinceChange(
		() => phase,
		() => Math.max(3, lasts),
	);
	/** 0 to 1 over the phase */
	const u = $derived(Math.min(1, since() / lasts));
	const shown = $derived(!!last && (phase !== 'out' || since() < OUT));
	const reached = (other: GildPhase) => ORDER.indexOf(phase) >= ORDER.indexOf(other);
	const ORDER: (GildPhase | 'out')[] = ['raw', 'grow', 'fly', 'slam', 'merge', 'read', 'out'];

	const middle = $derived(centreOf(props.box));
	const field = $derived({ width: props.box.width * art.fieldW * 0.96, height: props.box.height * art.fieldH });
	/** the raw sum takes the left of the field, the multiplier the right */
	const rawW = $derived(field.width * 0.56);
	const timesW = $derived(field.width * 0.4);
	const rawX = $derived((rawW - field.width) / 2);
	const timesX = $derived((field.width - timesW) / 2);
	const source = $derived({ x: centreOf(props.from).x - middle.x, y: centreOf(props.from).y - middle.y });

	const land = overshoot(1.9);
	const plate = $derived(
		phase === 'raw' ? 0.6 + 0.4 * land(Math.min(1, u / 0.5)) : phase === 'slam' ? 1 + 0.1 * Math.sin(Math.PI * u) * (1 - u) : phase === 'out' ? 1 - 0.35 * easeIn(u) : 1,
	);
	const raw = $derived.by(() => {
		if (phase === 'raw') return { x: 0, scale: 1, alpha: 1 };
		if (phase === 'grow') return { x: rawX * easeInOut(u), scale: 1, alpha: 1 };
		if (phase === 'merge') return { x: rawX * (1 - easeIn(Math.min(1, u / 0.4))), scale: 1 - 0.25 * Math.min(1, u / 0.4), alpha: u < 0.4 ? 1 : 0 };
		return { x: rawX, scale: 1, alpha: reached('merge') ? 0 : 1 };
	});
	/** the plate it comes from stands close to the edge of the page: the sheet stays whole on its way */
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const onPage = (at: { x: number; y: number; scale: number }) => {
		const room = { x: (sheetW / 2) * at.scale + sheetH * 0.12, y: (sheetH / 2) * at.scale + sheetH * 0.12 };
		return { x: Math.min(at.x, canvas.width - middle.x - room.x), y: Math.max(at.y, room.y - middle.y), scale: at.scale };
	};
	const sheet = $derived.by(() => {
		if (phase === 'grow') return { ...onPage({ x: source.x, y: source.y - field.height * 0.25 * easeOut(u), scale: 0.5 + 0.9 * land(u) }), rotation: -0.1 * u, alpha: Math.min(1, u * 5) };
		if (phase === 'fly') {
			const v = easeInOut(u);
			const x = source.x + (timesX - source.x) * v;
			const y = (source.y - field.height * 0.25) * (1 - v) - Math.sin(Math.PI * v) * props.box.height * 0.9;
			return { ...onPage({ x, y, scale: 1.4 + 0.35 * Math.sin(Math.PI * v) - 0.4 * v }), rotation: -0.1 + 0.25 * Math.sin(Math.PI * 2 * v), alpha: 1 };
		}
		if (phase === 'slam') return { x: timesX, y: 0, scale: keyframes(u, [[0, 0.86], [0.45, 1.12], [1, 1]]), rotation: 0.06, alpha: 1 };
		if (phase === 'merge') return { x: timesX * (1 - easeIn(Math.min(1, u / 0.4))), y: 0, scale: 1 - 0.25 * Math.min(1, u / 0.4), rotation: 0.06 * (1 - u), alpha: u < 0.4 ? 1 : 0 };
		return null;
	});
	const sheetH = $derived(field.height * 1.06);
	/** a sheet for ×6 is square, one for ×24,576 as wide as its number; the picture has its corners in its outer 64 px, its words over the turned-up one */
	const times = $derived(`×${(last?.mult ?? 1).toLocaleString('en-US')}`);
	const timesFont = $derived(field.height * 0.72);
	const sheetW = $derived(Math.max(sheetH, Math.min(timesW * 0.86, times.length * timesFont * 0.52) + sheetH * 0.28));
	const SHEET = { size: 200, corner: 64, wordsY: -10 / 200 };
	const product = $derived(phase === 'merge' ? (u < 0.36 ? 0 : keyframes((u - 0.36) / 0.64, [[0, 0.55], [0.6, 1.16], [1, 1]])) : 1 + 0.02 * Math.sin(Math.min(9, since()) * 9));

	/** seconds since the slap */
	const burst = $derived(phase === 'slam' ? since() : phase === 'merge' ? since() + seconds(GILT.slam) : Infinity);
	const heavy = $derived(!last?.amount || last.amount >= 25 * BOOK_AMOUNT_MULTIPLIER);
	const amountOf = (cents: number) => bookEventAmountToCurrencyString(cents);
</script>

<Container x={middle.x} y={middle.y}>
	{#if shown && last}
		<!-- from under the plate: nothing flies over an amount -->
		<Container x={timesX}>
			<LeafBurst since={burst} seconds={0.65} count={heavy ? 26 : 12} reach={{ x: props.box.height * (heavy ? 2.2 : 1.5), y: props.box.height * (heavy ? 1.7 : 1.1) }} size={field.height * 0.42} />
		</Container>
		<Container y={phase === 'out' ? props.box.height * 0.8 * easeIn(u) : 0} scale={plate} alpha={phase === 'out' ? 1 - u ** 2 : Math.min(1, phase === 'raw' ? u * 6 : 1)}>
			<Sprite key={art.key} anchor={0.5} width={props.box.width} height={props.box.height} />
			<Container x={raw.x} y={props.box.height * (art.fieldCy - 0.5)} scale={raw.scale} alpha={raw.alpha}>
				<InkText text={amountOf(last.raw)} fontSize={field.height * 0.78} maxWidth={phase === 'raw' ? field.width : rawW} fill={CONTOUR} />
			</Container>
			<Container y={props.box.height * (art.fieldCy - 0.5)}>
				{#if phase === 'read' || phase === 'out' || (phase === 'merge' && product > 0)}
					<Container scale={product}>
						<InkText text={amountOf(last.amount)} fontSize={field.height * 0.92} maxWidth={field.width} fill={VERMILION_DEEP} edgeWidth={0.1} />
					</Container>
				{/if}
			</Container>
		</Container>
		<Container>
			{#if sheet && sheet.alpha > 0}
				<Container x={sheet.x} y={sheet.y} scale={sheet.scale} rotation={sheet.rotation} alpha={sheet.alpha}>
					<NineSlice key="maGiltSheet" x={-sheetW / 2} y={-sheetH / 2} width={sheetW} height={sheetH} slice={SHEET.corner} k={sheetH / SHEET.size} />
					<InkText y={sheetH * SHEET.wordsY} text={times} fontSize={timesFont} maxWidth={timesW * 0.86} fill={VERMILION_DEEP} edgeWidth={0.16} />
				</Container>
			{/if}
		</Container>
	{/if}
</Container>
