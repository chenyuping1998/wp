<script lang="ts">
	import { onMount } from 'svelte';
	import type { Texture } from 'pixi.js';
	import { BaseSprite, Container, Graphics, Sprite, getContextApp } from 'pixi-svelte';
	import { stateReplay } from 'state-shared';

	import { getContext } from '../game/context';
	import { clamp01 } from '../game/featureStage';
	import MineFx from './MineFx.svelte';

	const context = getContext();
	const app = getContextApp();
	const props: { oncomplete: () => void } = $props();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const atlas = $derived(app.stateApp.loadedAssets?.mrJourneyDrive as Texture[] | undefined);
	const END = 1.08;
	let t = $state(0);
	let skip = $state(false);
	let finished = false;

	onMount(() => {
		context.stateGame.castReaction = { kind: 'enter', seq: context.stateGame.castReaction.seq + 1 };
		if (stateReplay.waiting) {
			skip = true;
			return;
		}
		const start = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			t = (now - start) / 1000;
			if (t < END && !skip) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	$effect(() => {
		if (context.stateGame.sceneCovered || context.stateGame.board.some((reel) => reel.reelState.motion === 'spinning')) {
			skip = true;
		}
	});
	$effect(() => {
		if (!finished && (skip || t >= END)) {
			finished = true;
			props.oncomplete();
		}
	});

	const travel = $derived(clamp01(t / 0.91));
	const x = $derived(Math.round(canvas.width * (-0.16 + 1.35 * travel)));
	const floor = $derived(Math.round(canvas.height * 0.852));
	const cartWidth = $derived(Math.min(canvas.width * 0.26, canvas.height * 0.235));
	const frame = $derived(atlas?.length ? atlas[Math.floor(t * 27) % atlas.length] : undefined);
	const logoWidth = $derived(Math.min(canvas.width * 0.70, canvas.height * 0.84));
	const veil = $derived(0.72 * (1 - clamp01((t - 0.13) / 0.76)));
	const title = $derived(clamp01(t / 0.15) * (1 - clamp01((t - 0.52) / 0.43)));
</script>

{#if !skip && t < END}
	<Container label="mine-game-opening" zIndex={65}>
		<Graphics draw={(g) => {
			g.clear();
			const { width, height } = canvas;
			const left = Math.max(0, Math.min(width, x));
			// Discrete columns clear behind the headlamp as it crosses.
			const step = Math.max(8, Math.round(width / 43));
			for (let col = 0; col < width; col += step) {
				const unlit = clamp01((col - left + step * 4) / (step * 8));
				const alpha = veil * (0.20 + 0.80 * unlit);
				g.rect(col, 0, step, height).fill({ color: 0x151321, alpha });
			}
			if (frame) {
				const lampY = floor - Math.round(cartWidth * 0.745);
				const lampX = x + Math.round(cartWidth * 0.357);
				g.moveTo(lampX, lampY).lineTo(lampX + width * 0.32, lampY - height * 0.13)
					.lineTo(lampX + width * 0.39, lampY + height * 0.035).closePath()
					.fill({ color: 0xf9bd1d, alpha: veil * 0.31 });
			}
		}} />
		<Sprite key="mrLogo" label="mine-opening-logo" anchor={0.5}
			x={canvas.width / 2} y={canvas.height * 0.39 - (1 - title) * 15}
			width={logoWidth} height={logoWidth * 68 / 380} alpha={title} roundPixels />
		<MineFx effect="mrOreDust" x={x - cartWidth * 0.47} y={floor}
			width={cartWidth * 0.84} progress={t / 0.8} alpha={0.72} />
		{#if frame}
			<BaseSprite texture={frame} label="mine-opening-cart" {x} y={floor}
				anchor={{ x: 0.5, y: 1 }} scale={cartWidth / frame.width} roundPixels />
		{/if}
	</Container>
{/if}
