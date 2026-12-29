<script lang="ts">
	import { BaseSprite, Rectangle, Sprite } from 'pixi-svelte';
	import * as PIXI from 'pixi.js';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import BackgroundFx from './BackgroundFx.svelte';

	const context = getContext();
	const showBaseBackground = $derived(context.stateGame.gameType === 'basegame');
	const showFeatureBackground = $derived(context.stateGame.gameType === 'freegame');

	let clock = $state(0);

	// Slow drift over a small overscan so the flat poster plate is not dead still.
	// COVER, not stretch: the plates are 16:9 and keep their aspect on every
	// layout, cropped about the centre; the drift only uses the overscan margin.
	//
	// No motes, no light shafts: a screenprint poster has neither, and anything
	// glowing on it reads as a different medium (ART_BRIEF.md §0).
	const OVERSCAN = 1.06;
	// Tall screens get their own 1080x1920 plates (review 2026-11-18): the 16:9
	// plate cropped to a phone was a 2.4x blow-up of a plain purple wall.
	const portrait = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		return width / height < 0.8;
	});
	const PLATE = $derived(portrait ? [1080, 1920] : [1920, 1080]);
	const parallax = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const cover = Math.max(width / PLATE[0], height / PLATE[1]);
		const w = PLATE[0] * cover * OVERSCAN;
		const h = PLATE[1] * cover * OVERSCAN;
		const driftX = (width * (OVERSCAN - 1)) / 2;
		const driftY = (height * (OVERSCAN - 1)) / 2;
		return {
			width: w,
			height: h,
			x: (width - w) / 2 + Math.sin(clock * 0.06) * driftX,
			y: (height - h) / 2 + Math.sin(clock * 0.041 + 1.1) * driftY,
		};
	});

	// 2026-12-09 (Stone 「面板＋背景都改」, Sumo Monkey's quiet plates; house-rules B7): the room steps back toward
	// its lavender paper instead of under a dark wash (12-04's 0x555472 / 0x3b4a40 sheets made the scene muddier and
	// the cast's dark ink sank into it). About a quarter of the way to paper over the board's side, easing up to
	// ~45% across the third the cast stands in (right on a wide screen, the top upright); one smooth ramp, no edge,
	// no panel behind anyone. The colour is taken out in Game.svelte (the background's filter list).
	const PAPER = '228,223,238';
	const makeWash = (vertical: boolean) => {
		const canvas = document.createElement('canvas');
		canvas.width = vertical ? 1 : 256;
		canvas.height = vertical ? 256 : 1;
		const g = canvas.getContext('2d')!;
		const grad = vertical ? g.createLinearGradient(0, 256, 0, 0) : g.createLinearGradient(0, 0, 256, 0);
		for (const [at, a] of [
			[0, 0.24],
			[0.45, 0.26],
			[0.66, 0.42],
			[1, 0.46],
		] as const)
			grad.addColorStop(at, `rgba(${PAPER},${a})`);
		g.fillStyle = grad;
		g.fillRect(0, 0, canvas.width, canvas.height);
		return PIXI.Texture.from(canvas);
	};
	const washWide = makeWash(false);
	const washTall = makeWash(true);

	// requestAnimationFrame, not setInterval: the review checker flags interval
	// animation, and rAF stops with the tab instead of piling up.
	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			clock += Math.min(now - last, 100) / 1000;
			last = now;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<!-- paper colour under everything, so a crop edge is never black -->
<Rectangle {...context.stateLayoutDerived.canvasSizes()} backgroundColor={0xd8d2ed} zIndex={-3} />

<FadeContainer show={showBaseBackground} duration={SECOND} zIndex={-2}>
	<Sprite key={portrait ? 'gbBgBasePortrait' : 'gbBgBase'} {...parallax} />
	{#key portrait}<BackgroundFx mode="base" {portrait} x={parallax.x} y={parallax.y} scale={parallax.width / PLATE[0]} />{/key}
	<BaseSprite texture={portrait ? washTall : washWide} {...context.stateLayoutDerived.canvasSizes()} />
</FadeContainer>

<FadeContainer show={showFeatureBackground} duration={SECOND} zIndex={-1}>
	<Sprite key={portrait ? 'gbBgFeaturePortrait' : 'gbBgFeature'} {...parallax} />
	{#key portrait}<BackgroundFx mode="feature" {portrait} x={parallax.x} y={parallax.y} scale={parallax.width / PLATE[0]} />{/key}
	<BaseSprite texture={portrait ? washTall : washWide} {...context.stateLayoutDerived.canvasSizes()} />
</FadeContainer>
