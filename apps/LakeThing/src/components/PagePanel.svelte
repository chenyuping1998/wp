<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { easeOut } from '../game/animate';
	import { HUD_ART, PANEL_SLICE, type Sheet } from '../game/artMetrics';
	import type { CastCue } from '../game/castActs';
	import { CAST_RIGS } from '../game/castRigs';
	import { walkIn } from '../game/castStride';
	import { getContext } from '../game/context';
	import { besideBoard, PAPER_FRAME, sheetsOn, type SheetPlan } from '../game/fullPage';
	import { CONTOUR, INK_DEEP, PAPER } from '../game/palette';
	import Figure from './Figure.svelte';
	import InkText from './InkText.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * The sheet a feature opens and closes with, the neighbour beside it. What is written on a sheet is laid out in the picture's
	 * own px round the middle of its empty field; `k` is how large one of them is on the screen. `below`: more to read, on a
	 * second sheet where the window is high rather than wide (game/fullPage.ts sheetsOn).
	 */
	/** seconds: she comes in once the page is there, and is in her place */
	const COMES = { at: 0.3, span: 0.5 } as const;
	type Field = { t: number; width: number; height: number; k: number };
	type Props = {
		art: Sheet;
		/** one line, on the sheet's painted band */
		head: string;
		cue: { kind: CastCue; seq: number };
		/** where the sheets stand, if not in the usual way */
		plan?: SheetPlan;
		/** `alone`: there is no second sheet, everything has to be on this one */
		children: Snippet<[Field & { alone: boolean }]>;
		below?: Snippet<[Field]>;
		/** between the page and the sheets, canvas px */
		behind?: Snippet;
	};
	const props: Props = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const place = $derived(besideBoard(canvas, context.stateGameDerived.page().frame.x));
	// the one beside the board begins there when the card has gone (Lead.svelte)
	$effect(() => {
		context.stateGame.leadOnCard = props.plan?.beside ? null : place;
	});

	const sheets = $derived(sheetsOn(canvas, props.art, !!props.below, props.plan));
	const fieldY = $derived(props.art.h * (props.art.fieldCy - 0.5));
	/** the second sheet in the picture's own px */
	const second = $derived(sheets.second && { width: sheets.second.width / sheets.k, height: sheets.second.height / sheets.k });

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			t = Math.max(0, now - start) / 1000;
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	/** px to a unit of her rig */
	const unit = $derived(place.height / (CAST_RIGS.neighbour?.height ?? 1500));
	/** the way in from the left, from right outside the page: she walks it, one foot after the other */
	const walk = $derived(walkIn(t - COMES.at, COMES.span, place.x / unit + (CAST_RIGS.neighbour?.height ?? 1500) * 0.32));
	const sway = $derived(Math.sin(t * 1.7) * 4 * sheets.k);
	const late = $derived(1 - easeOut(Math.min(1, Math.max(0, t - 0.55) / 0.45)));
</script>

<Rectangle {...canvas} backgroundColor={INK_DEEP} alpha={0.45} />
<Container>{@render props.behind?.()}</Container>
<Container>
	{#if !props.plan?.beside}
		<Container x={place.x - (walk?.away ?? 0) * unit} y={place.y - (walk?.up ?? 0) * unit} rotation={walk?.turn ?? 0}>
			<Figure who="neighbour" height={place.height} stride={walk} cue={props.cue} />
		</Container>
	{/if}
</Container>
<Container>
	{#if sheets.second && second && sheets.paper && props.below}
		<Container x={sheets.second.x} y={sheets.second.y + sway * 0.5 - late * sheets.second.height * 0.7} scale={sheets.k} alpha={1 - late}>
			<NineSlice key={HUD_ART.panel.key} x={-second.width / 2} y={-second.height / 2} width={second.width} height={second.height} slice={PANEL_SLICE.slice} k={PAPER_FRAME} />
			<Container y={sheets.paper.y}>
				{@render props.below({ t, ...sheets.paper, k: sheets.k })}
			</Container>
		</Container>
	{/if}
</Container>
<Container x={sheets.first.x} y={sheets.first.y + sway} rotation={0.006 * Math.sin(t * 1.15)} scale={sheets.k}>
	<Sprite key={props.art.key} anchor={0.5} width={props.art.w} height={props.art.h} />
	<InkText text={props.head} y={props.art.h * (props.art.band.cy - 0.5)} fontSize={Math.min(props.art.h * props.art.band.h, Math.max(props.art.h * 0.055, 12.5 / sheets.k))} maxWidth={props.art.w * 0.92} fill={props.art.band.ink ? CONTOUR : PAPER} edgeWidth={0} />
	<Container y={fieldY}>
		{@render props.children({ t, ...sheets.field, k: sheets.k, alone: !sheets.second })}
	</Container>
</Container>
