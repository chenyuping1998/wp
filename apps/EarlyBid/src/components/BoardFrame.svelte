<script lang="ts" module>
	export type EmitterEventBoardFrame =
		| { type: 'boardFrameGlowShow' }
		| { type: 'boardFrameGlowHide' }
		| { type: 'boardFrameImpact'; strength?: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { boardKnock } from '../game/boardKnock.svelte';
	import { getContext } from '../game/context';
	import { HOUSING_INK, HOUSING_WINDOW } from '../game/stateGame.svelte';
	import NineSlice from './NineSlice.svelte';

	/** The housing: one frame round the five seats and the reels, its dark lining, and in free spins the light behind it. */
	const context = getContext();

	const ART = { margin: 4, band: 61, slice: 128 };
	const HALO = { slice: 156, margin: 96, reach: 0.085 };
	const HALO_TINT = { mg: 0xe0a52e, fg: 0xffb347, sale: 0xfff0c9 } as const;

	const layout = $derived(context.stateGameDerived.boardLayout());
	const box = $derived.by(() => {
		const w = layout.width * layout.scale;
		const h = layout.height * layout.scale;
		const at = (share: number) => ({ x: layout.x - (w * share) / 2, y: layout.y - (h * share) / 2, width: w * share, height: h * share });
		return { ink: at(HOUSING_INK), window: at(HOUSING_WINDOW + 0.01), k: (((HOUSING_INK - HOUSING_WINDOW) / 2) * Math.min(w, h)) / ART.band };
	});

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
		return () => {
			[raf, impactRaf, glowRaf].forEach(cancelAnimationFrame);
			Object.assign(boardKnock, { x: 0, y: 0, flash: 0 });
		};
	});

	const IMPACT_MS = 420;
	/** a knock on the wood, felt by the whole table; a weaker one never interrupts a stronger one */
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
			Object.assign(boardKnock, { x: Math.sin(p * 46) * amp * 0.45, y: Math.sin(p * 38 + 1.1) * amp, flash: Math.min(0.5, 0.45 * strength) * (1 - p) ** 3 });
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
			key="swBoardHalo"
			{...box.ink}
			slice={HALO.slice}
			margin={HALO.margin}
			k={(HALO.reach * box.ink.width) / HALO.margin}
			tint={HALO_TINT[context.stateGame.scene]}
			alpha={glow * (0.7 + 0.2 * pulse)}
		/>
	{/if}
</Container>
<Container x={boardKnock.x} y={boardKnock.y}>
	<Sprite key="swBoardBacking" {...box.window} />
	<NineSlice key="swBoardFrame" {...box.ink} slice={ART.slice} margin={ART.margin} k={box.k} />
	{#if boardKnock.flash > 0.01}
		<NineSlice key="swBoardFrame" {...box.ink} slice={ART.slice} margin={ART.margin} k={box.k} blendMode="add" alpha={boardKnock.flash} />
	{/if}
</Container>
