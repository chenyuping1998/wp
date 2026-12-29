<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { easeOut } from '../game/animate';
	import { HUD_ART, PANEL_SLICE, type Plate } from '../game/artMetrics';
	import type { CastCue } from '../game/castActs';
	import { getContext } from '../game/context';
	import { fullPage, PAPER_FRAME, sheetsOn, type SheetPlan } from '../game/fullPage';
	import { INK_DEEP } from '../game/palette';
	import Figure from './Figure.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * The sheet a feature opens and closes with, the scribe beside it. What is written on a sheet is laid out in the picture's
	 * own px round the middle of its empty field; `k` is how large one of them is on the screen. `below`: more to read, on a
	 * second sheet where the window is high rather than wide (game/fullPage.ts sheetsOn).
	 */
	type Field = { t: number; width: number; height: number; k: number };
	type Props = {
		art: Plate;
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
	const place = $derived(fullPage(canvas));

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
	const rise = $derived(1 - easeOut(Math.min(1, Math.max(0, t - 0.3) / 0.5)));
	const sway = $derived(Math.sin(t * 1.7) * 4 * sheets.k);
	const late = $derived(1 - easeOut(Math.min(1, Math.max(0, t - 0.55) / 0.45)));
</script>

<Rectangle {...canvas} backgroundColor={INK_DEEP} alpha={0.45} />
<Container>{@render props.behind?.()}</Container>
<Container>
	{#if !props.plan?.beside}
		<Container x={place.lead.x - rise * canvas.width * 0.4} y={place.lead.y}>
			<Figure who="scribe" height={place.lead.height} cue={props.cue} />
		</Container>
	{/if}
</Container>
<Container>
	{#if sheets.second && second && sheets.paper && props.below}
		<Container x={sheets.second.x} y={sheets.second.y + sway * 0.5 - late * sheets.second.height * 0.7} scale={sheets.k} alpha={1 - late}>
			<NineSlice key={HUD_ART.panel.key} x={-second.width / 2} y={-second.height / 2} width={second.width} height={second.height} slice={PANEL_SLICE.slice} k={PAPER_FRAME} />
			{@render props.below({ t, ...sheets.paper, k: sheets.k })}
		</Container>
	{/if}
</Container>
<Container x={sheets.first.x} y={sheets.first.y + sway} rotation={0.006 * Math.sin(t * 1.15)} scale={sheets.k}>
	<Sprite key={props.art.key} anchor={0.5} width={props.art.w} height={props.art.h} />
	<Container y={fieldY}>
		{@render props.children({ t, ...sheets.field, k: sheets.k, alone: !sheets.second })}
	</Container>
</Container>
