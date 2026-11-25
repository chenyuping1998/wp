<script lang="ts">
	/**
	 * MG <-> FG transition (SPEC §2.6: a full-screen beat of about 1.2 s with
	 * three bounty posters): the three wanted posters (people/poster_fox,
	 * poster_butcher, poster_boss) sweep up over an ink wash, tilted, staggered.
	 *
	 *   0.00-0.40  the wash rises and the three posters slide in, staggered
	 *   0.40       full cover -> `onblack` (the caller swaps the scene here)
	 *   0.40-0.80  held
	 *   0.80-1.20  the posters fly out upward and the wash clears
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import { featureScaled } from '../game/timeScale';

	type Props = { onblack?: () => void; onclear?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const context = getContext();

	const IN_MS = featureScaled(400);
	const HOLD_MS = featureScaled(400);
	const OUT_MS = featureScaled(400);
	const TOTAL_MS = IN_MS + HOLD_MS + OUT_MS;

	let elapsed = $state(0);
	let blackFired = false;
	let clearFired = false;
	let completed = false;

	const sizes = $derived(context.stateLayoutDerived.canvasSizes());
	const clamp = (n: number) => Math.max(0, Math.min(1, n));
	const ease = (t: number) => t * t * (3 - 2 * t);

	onMount(() => {
		const start = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			elapsed = now - start;
			if (!blackFired && elapsed >= IN_MS) {
				blackFired = true;
				props.onblack?.();
			}
			// the hold is over: the posters start to fly out and the scene shows again
			if (!clearFired && elapsed >= IN_MS + HOLD_MS) {
				clearFired = true;
				props.onclear?.();
			}
			if (elapsed >= TOTAL_MS) {
				if (!completed) {
					completed = true;
					props.oncomplete();
				}
				return;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const POSTERS = [
		{ key: 'bbPosterFox', w: 682, h: 900 },
		{ key: 'bbPosterButcher', w: 664, h: 900 },
		{ key: 'bbPosterBoss', w: 710, h: 900 },
	];

	const wash = (g: PixiGraphics) => {
		g.clear();
		const inT = clamp(elapsed / IN_MS);
		const outT = clamp((elapsed - IN_MS - HOLD_MS) / OUT_MS);
		const cover = elapsed < IN_MS ? ease(inT) : 1 - ease(outT);
		g.rect(0, 0, sizes.width, sizes.height).fill({ color: UI_COLORS.inkDeep, alpha: cover });
	};

	const posters = $derived.by(() => {
		const w = sizes.width;
		const h = sizes.height;
		const cardH = Math.min(h * 0.66, (w * 0.3 * 900) / 690);
		return POSTERS.map((poster, i) => {
			const cardW = (cardH * poster.w) / poster.h;
			const slide = ease(clamp((elapsed - i * featureScaled(60)) / (IN_MS - featureScaled(120))));
			const exit = ease(clamp((elapsed - IN_MS - HOLD_MS - i * featureScaled(50)) / (OUT_MS - featureScaled(100))));
			return {
				...poster,
				x: w / 2 + (i - 1) * cardH * 0.8,
				y: h / 2 + (1 - slide) * h * 0.9 - exit * h * 0.9 + (i === 1 ? -cardH * 0.04 : 0),
				rotation: (i - 1) * 0.07,
				width: cardW,
				height: cardH,
			};
		});
	});
</script>

<Container zIndex={100}>
	<Graphics draw={wash} />
	{#each posters as poster, i (i)}
		<Sprite key={poster.key} anchor={0.5} x={poster.x} y={poster.y} rotation={poster.rotation} width={poster.width} height={poster.height} />
	{/each}
</Container>
