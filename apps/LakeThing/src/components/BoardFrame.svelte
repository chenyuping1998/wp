<script lang="ts" module>
	export type EmitterEventBoardFrame =
		| { type: 'boardFrameGlowShow' }
		| { type: 'boardFrameGlowHide' }
		| { type: 'boardFrameImpact'; strength?: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Rectangle } from 'pixi-svelte';

	import { FRAME_ART } from '../game/artMetrics';
	import { boardKnock } from '../game/boardKnock.svelte';
	import { getContext } from '../game/context';
	import { INK } from '../game/palette';
	import NineSlice from './NineSlice.svelte';

	/** The painted border round the six reels and, in a feature, the light behind it. */
	const context = getContext();
	/** the picture's transparent margin; how far the light reaches out, share of the frame's width; and how far it goes in under the frame, whose corners are round */
	const HALO = { slice: 156, margin: 96, reach: 0.028, under: 0.5 };

	const page = $derived(context.stateGameDerived.page());
	/** the band is drawn as wide as the layout has it: one scale for both sides, the corners stay whole */
	const k = $derived(page.band.x / FRAME_ART.band.x);

	const under = $derived(page.band.x * HALO.under);

	let pulse = $state(0);
	let glow = $state(0);
	let energy = 0;
	let impactRaf = 0;
	let glowRaf = 0;

	onMount(() => {
		let raf = requestAnimationFrame(function tick(now) {
			pulse = 0.5 + 0.5 * Math.sin(now / 620);
			raf = requestAnimationFrame(tick);
		});
		return () => [raf, impactRaf, glowRaf].forEach(cancelAnimationFrame);
	});

	const IMPACT_MS = 420;
	/** a knock on the page; a weaker one never interrupts a stronger one */
	const knock = (strength: number) => {
		if (strength < energy) return;
		cancelAnimationFrame(impactRaf);
		const start = performance.now();
		const step = (now: number) => {
			const p = Math.max(0, now - start) / IMPACT_MS;
			if (p >= 1) {
				Object.assign(boardKnock, { x: 0, y: 0, flash: 0 });
				energy = 0;
				return;
			}
			energy = strength * (1 - p);
			const amp = 9 * strength * (1 - p) ** 2.2;
			Object.assign(boardKnock, { x: Math.sin(p * 46) * amp * 0.45, y: Math.sin(p * 38 + 1.1) * amp, flash: 0.45 * strength * (1 - p) ** 3 });
			impactRaf = requestAnimationFrame(step);
		};
		impactRaf = requestAnimationFrame(step);
	};
	const ramp = (to: number, ms: number) => {
		cancelAnimationFrame(glowRaf);
		const from = glow;
		const start = performance.now();
		glowRaf = requestAnimationFrame(function step(now) {
			const p = Math.min(1, Math.max(0, now - start) / ms);
			glow = from + (to - from) * (1 - (1 - p) ** 3);
			if (p < 1) glowRaf = requestAnimationFrame(step);
		});
	};

	context.eventEmitter.subscribeOnMount({
		boardFrameGlowShow: () => ramp(1, 520),
		boardFrameGlowHide: () => ramp(0, 420),
		boardFrameImpact: ({ strength }) => knock(strength ?? 1),
	});
</script>

<Container>
	{#if glow > 0.01}
		<NineSlice
			key="lkHalo"
			x={page.frame.x + under}
			y={page.frame.y + under}
			width={page.frame.width - under * 2}
			height={page.frame.height - under * 2}
			slice={HALO.slice}
			margin={HALO.margin}
			k={(HALO.reach * page.frame.width + under) / HALO.margin}
			alpha={glow * (0.7 + 0.3 * pulse)}
		/>
	{/if}
</Container>
<Container>
	<Rectangle {...page.reels} backgroundColor={INK} />
	<NineSlice key="lkBoardFrame" {...page.frame} slice={FRAME_ART.slice} {k} />
	<Container visible={boardKnock.flash > 0.01}>
		<NineSlice key="lkBoardFrame" {...page.frame} slice={FRAME_ART.slice} {k} blendMode="add" alpha={boardKnock.flash} />
	</Container>
</Container>
