<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';
	import { CanvasSizeRectangle } from 'components-layout';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { easeOut, overshoot } from '../game/animate';
	import { PANEL_SLICE } from '../game/artMetrics';
	import type { CastCue } from '../game/castActs';
	import { getContext } from '../game/context';
	import { hostBehind, hostBeside } from '../game/hostPlacement';
	import Host from './Host.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * The sheet a feature opens and closes with: drops in, then keeps moving a little for as long as it is up. The swan
	 * comes up with it: at its right side, on a tall screen from behind its top edge. Children draw in the sheet's own units,
	 * 860 x 540 round (0, 0).
	 */
	const props: {
		children: Snippet<[{ t: number }]>;
		/** what the swan does; the first one begins when she comes up */
		cue: { kind: CastCue; seq: number };
		/** between the rays and the sheet, in canvas px */
		behind?: Snippet;
	} = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const W = 860;
	const H = 540;
	const tall = $derived(canvas.height > canvas.width);
	const beside = $derived(hostBeside('swan', canvas));
	/** the width the swan leaves for the sheet */
	const free = $derived(tall ? canvas.width : beside.left);
	const k = $derived(Math.min(1.35, (free * 0.95) / W, (canvas.height * 0.72) / H));
	const centre = $derived({ x: free / 2, y: canvas.height * (tall ? 0.56 : 0.47) });
	const above = $derived.by(() => {
		const edge = centre.y - (H / 2) * k + 12 * k;
		return { edge, ...hostBehind('swan', canvas, edge, edge - canvas.height * 0.03) };
	});

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			t = Math.max(0, now - start) / 1000;
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const drop = overshoot(1.4);
	const enter = $derived(drop(Math.min(1, t / 0.55)));
	const UP_AT = 0.4;
	const rise = $derived(1 - easeOut(Math.min(1, Math.max(0, t - UP_AT) / 0.45)));
</script>

{#snippet frame(content: Snippet)}
	<Container
		x={centre.x}
		y={centre.y - (1 - enter) * canvas.height * 0.9 + Math.sin(t * 1.7) * 5 * k}
		rotation={0.012 * Math.sin(t * 1.15) + (1 - Math.min(1, t / 0.55)) * 0.05}
		scale={k}
	>
		{@render content()}
	</Container>
{/snippet}
{#snippet rays()}
	<Sprite key="fxRays" anchor={0.5} width={W * 2.5} height={W * 2.5} rotation={t * 0.1} tint={0xffe3a0} alpha={0.42 + 0.1 * Math.sin(t * 2)} />
{/snippet}
{#snippet sheet()}
	<NineSlice key="swPanel" x={-W / 2} y={-H / 2} width={W} height={H} slice={PANEL_SLICE.slice} k={0.82} />
	{@render props.children({ t })}
{/snippet}

<CanvasSizeRectangle backgroundColor={0x14201c} backgroundAlpha={0.5 * Math.min(1, t / 0.4)} />
<Sprite key="fxVignette" width={canvas.width} height={canvas.height} alpha={0.75} />
{@render frame(rays)}
<!-- what falls, falls behind her and behind the sheet -->
<Container>{@render props.behind?.()}</Container>
<Container>
	{#if t > UP_AT}
		<Container y={tall ? rise * above.shown : 0} x={tall ? 0 : rise * (canvas.width - beside.left)}>
			<Host who="swan" stand={tall ? above : beside} cue={props.cue} />
		</Container>
		{#if tall}
			<!-- what is under the top edge stays behind the sheet, also while she comes up -->
			<Rectangle isMask x={0} y={0} width={canvas.width} height={above.edge + H * 0.3 * k} />
		{/if}
	{/if}
</Container>
{@render frame(sheet)}
