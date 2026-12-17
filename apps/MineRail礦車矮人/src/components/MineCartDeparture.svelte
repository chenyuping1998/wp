<script lang="ts">
	import { onMount } from 'svelte';
	import { BaseSprite, Container, Graphics, Sprite, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics, Texture } from 'pixi.js';
	import { CanvasSizeRectangle } from 'components-layout';
	import { getContext } from '../game/context';
	import { featureTimeScale } from '../game/timeScale';
	import { clamp01 } from '../game/featureStage';
	import MineFx from './MineFx.svelte';

	const props: { oncomplete: () => void } = $props();
	const context = getContext();
	const app = getContextApp();
	const screen = $derived(context.stateLayoutDerived.canvasSizes());
	const unit = $derived(Math.min(screen.width, screen.height * 1.39));
	const ground = $derived(Math.round(screen.height * 0.73));
	const startX = $derived(screen.width * 0.34);
	const pitX = $derived(screen.width * 0.76);
	const pitWidth = $derived(unit * 0.25);
	const rideWidth = $derived(unit * 0.18);
	const leapAt = 0.16;
	const seatAt = 0.67;
	const pullAt = 0.83;
	const end = 1.55;
	let t = $state(0);

	onMount(() => {
		const start = performance.now();
		const rate = featureTimeScale();
		let raf = 0;
		let leapt = false;
		let seated = false;
		let departed = false;
		const tick = (now: number) => {
			t = Math.min(end, (now - start) * rate / 1000);
			if (!leapt && t >= leapAt) {
				leapt = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'cast_jump', volume: 0.52 });
			}
			if (!seated && t >= seatAt) {
				seated = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'cast_land', volume: 0.57 });
			}
			if (!departed && t >= pullAt) {
				departed = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'volley_expand', volume: 0.58 });
			}
			if (t >= end) props.oncomplete();
			else raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const jump = $derived(clamp01((t - leapAt) / (seatAt - leapAt)));
	const journey = $derived(clamp01((t - pullAt) / (end - pullAt - 0.06)));
	const advance = $derived(journey * journey);
	const cartX = $derived(Math.round(startX + advance * (pitX - startX + rideWidth * 0.33)));
	const cartY = $derived(Math.round(ground - advance * pitWidth * 0.19 + Math.sin(journey * 31) * (1 - journey) * 2));
	const cartScale = $derived((1 - 0.54 * advance) * rideWidth / 64);
	const mounted = $derived(t >= seatAt);
	const atlas = $derived(app.stateApp.loadedAssets?.mrJourneyDrive as Texture[] | undefined);
	const driver = $derived(app.stateApp.loadedAssets?.hhCastBigDriver as Texture[] | undefined);
	const jumpDrawings = [2, 3, 5, 7, 8, 9, 11, 12];
	const pose = $derived(driver?.[t < leapAt ? 0 : jumpDrawings[Math.min(jumpDrawings.length - 1, Math.floor(jump * jumpDrawings.length))]]);
	const ride = $derived(mounted && atlas?.length
		? atlas[Math.floor(Math.max(0, t - pullAt) * (18 + journey * 28)) % atlas.length] : undefined);
	const riderX = $derived(Math.round(startX - rideWidth * 0.83 * (1 - jump)));
	const riderY = $derived(Math.round(ground - rideWidth * (0.47 * jump + 0.76 * 4 * jump * (1 - jump))));
	const riderScale = $derived(rideWidth * 0.75 / 145);

	const drawTrack = (g: PixiGraphics) => {
		g.clear();
		const far = pitX - pitWidth * 0.05;
		const start = ground + unit * 0.02;
		const stop = ground - pitWidth * 0.095;
		for (let i = 0; i < 13; i++) {
			const u = i / 13;
			g.rect(far * u, start + (stop - start) * u, unit * (0.03 - 0.011 * u), unit * 0.012)
				.fill(i % 2 === 0 ? 0x643a34 : 0x311a16);
		}
		g.moveTo(0, start).lineTo(far, stop).stroke({ width: unit * 0.009, color: 0x311a16 });
		g.moveTo(0, start - 4).lineTo(far, stop - 3).stroke({ width: Math.max(2, unit * 0.003), color: 0x825e59 });
	};
</script>

<Container label="mine-cart-departure" zIndex={90}>
	<CanvasSizeRectangle backgroundColor={0x151321} backgroundAlpha={0.69} />
	<Sprite key="fxGlow" x={pitX} y={ground - pitWidth * 0.38} anchor={0.5}
		width={pitWidth * 1.65} height={pitWidth * 1.4} tint={0xe8922e} alpha={0.54} blendMode="add" />
	<Sprite key="bbS" label="mine-cart-pit" x={pitX} y={ground - pitWidth * 0.105}
		anchor={{ x: 0.5, y: 0.91 }} width={pitWidth} height={pitWidth} roundPixels />
	<Graphics draw={drawTrack} />
	<Container>
		<Graphics isMask draw={(g) => {
			g.clear().rect(0, 0, pitX + pitWidth * 0.10, screen.height).fill(0xffffff);
		}} />
		<MineFx effect="mrOreDust" progress={(t - pullAt) / 0.49} x={startX} y={ground}
			width={rideWidth * 1.3} alpha={0.84} />
		<MineFx effect="mrOreDust" progress={(t - seatAt) / 0.34} x={startX} y={ground - rideWidth * 0.25}
			width={rideWidth * 0.8} alpha={0.54} />
		{#if !mounted && pose}
			<BaseSprite texture={pose} label="mine-cart-jump" x={riderX} y={riderY}
				anchor={pose.defaultAnchor} scale={{ x: -riderScale, y: riderScale }} roundPixels />
		{/if}
		{#if ride}
			<BaseSprite texture={ride} label="mine-cart-into-pit" x={cartX} y={cartY}
				anchor={{ x: 0.5, y: 1 }} scale={cartScale}
				alpha={1 - clamp01((journey - 0.76) / 0.24)} roundPixels />
		{:else if !mounted}
			<Sprite key="mrJourneyEmpty" label="mine-cart-waiting" x={startX} y={ground}
				anchor={{ x: 0.5, y: 1 }} width={rideWidth} height={rideWidth * 55 / 64} roundPixels />
		{/if}
	</Container>
</Container>
