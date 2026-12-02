<script lang="ts">
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import SumoArenaLife from './SumoArenaLife.svelte';
	import SumoArenaObjects from './SumoArenaObjects.svelte';
	import InkFinish from './InkFinish.svelte';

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
	// Review 2026-11-19: portrait used to crop the 16:9 plate to a sliver of
	// roof; it now has its own 9:16 plates (b9/b10) with the board's place left
	// clear, and the MG and FG plates are different rooms (house rule).
	const portrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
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

	// The generated plates retain their native aspect. Cover the original logical
	// room rather than stretching the portrait drawing to 9:16; the separately
	// animated objects keep their existing logical coordinates and motion.
	const plateArt = $derived.by(() => {
		const [w, h] = portrait ? [916, 1717] : [1672, 941];
		const scale = Math.max(parallax.width / w, parallax.height / h);
		return {
			x: parallax.x + (parallax.width - w * scale) / 2,
			y: parallax.y + (parallax.height - h * scale) / 2,
			width: w * scale,
			height: h * scale,
		};
	});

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
<Rectangle {...context.stateLayoutDerived.canvasSizes()} backgroundColor={0xefeadc} zIndex={-3} />

<FadeContainer show={showBaseBackground} duration={SECOND} zIndex={-2}>
	<Sprite key={portrait ? 'v9BgMgPortrait' : 'v9BgMg'} {...plateArt} alpha={.94} />
	<Container x={parallax.x} y={parallax.y} scale={parallax.width / PLATE[0]} alpha={.9}>
		<InkFinish role="objects"><SumoArenaObjects {portrait} feature={false} /></InkFinish>
	</Container>
</FadeContainer>

<FadeContainer show={showFeatureBackground} duration={SECOND} zIndex={-1}>
	<Sprite key={portrait ? 'v9BgFgPortrait' : 'v9BgFg'} {...plateArt} alpha={.94} />
	<Container x={parallax.x} y={parallax.y} scale={parallax.width / PLATE[0]} alpha={.9}>
		<InkFinish role="objects"><SumoArenaObjects {portrait} feature={true} /></InkFinish>
	</Container>
</FadeContainer>

<SumoArenaLife />
