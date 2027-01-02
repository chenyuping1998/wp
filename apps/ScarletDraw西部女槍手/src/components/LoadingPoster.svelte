<script lang="ts">
	/**
	 * The loading screen's poster: the street at sundown (its own picture for a tall screen), the two gunslingers back to
	 * back in front of it, dust drifting low across the road. They rise into place once and then only breathe.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	const props: { showHero?: boolean; reducedMotion?: boolean; heroAspect: number } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.width / layout.height < 1.2);
	// the poster fills the whole canvas, not just the main box (wider and taller screens leave bands beside it)
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const visW = $derived(canvas.width / layout.scale), visH = $derived(canvas.height / layout.scale);
	const art = $derived(visW / visH < 1 ? { key: 'sdLoadingTall', w: 941, h: 1672 } : { key: 'loadingPosterBg', w: 1920, h: 1080 });
	const cover = $derived(Math.max(visW / art.w, visH / art.h));

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	const enter = $derived(props.reducedMotion ? 1 : Math.min(1, t / 0.7));
	const ease = $derived(1 - (1 - enter) ** 3);
	const breathe = $derived(props.reducedMotion ? 0 : Math.sin(t * 1.6) * 0.006);
	const heroH = $derived(portrait ? layout.height * 0.54 : layout.height * 0.76);
	// left of centre on a wide screen, so the cartridge belt has the right-hand side to itself
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.36);
	const heroY = $derived(portrait ? layout.height * 0.77 : layout.height * 1.0);
	let heroAlpha = $state(1);
	$effect(() => {
		const target = props.showHero === false ? 0 : 1;
		const id = setInterval(() => {
			heroAlpha += Math.sign(target - heroAlpha) * Math.min(0.08, Math.abs(target - heroAlpha));
			if (heroAlpha === target) clearInterval(id);
		}, 16);
		return () => clearInterval(id);
	});
	function drawShade(g: PixiGraphics) {
		g.clear();
		const fw = heroH * props.heroAspect * 0.5, fy = heroY - heroH * 0.014;
		for (let k = 6; k >= 1; k--) g.ellipse(heroX + heroH * 0.03, fy, fw * (0.4 + k * 0.13), heroH * 0.016 * (0.6 + k * 0.25)).fill({ color: 0x1c0804, alpha: 0.09 * ease * heroAlpha });
	}
	const drift = (n: number) => { const u = ((props.reducedMotion ? 0.4 : t / (17 + n * 5)) + n * 0.47) % 1; return { x: layout.width / 2 + (u - 0.5) * visW * 1.5, a: Math.sin(Math.PI * u) }; };
</script>

<MainContainer>
	<Sprite key={art.key} anchor={0.5} x={layout.width * 0.5} y={layout.height * 0.5} width={art.w * cover} height={art.h * cover} />
	<Sprite key="sdDust" anchor={0.5} x={drift(0).x} y={layout.height * 0.5 + visH * 0.3} width={visW * 0.7} height={visH * 0.2} tint={0xffb070} alpha={0.28 * drift(0).a} />
	<Graphics draw={drawShade} />
	<Container x={heroX} y={heroY + (1 - ease) * heroH * 0.1} alpha={ease * heroAlpha}>
		<Sprite key="loadingPosterHero" anchor={{ x: 0.5, y: 1 }} width={heroH * props.heroAspect * (1 - breathe * 0.5)} height={heroH * (1 + breathe)} />
	</Container>
	<Sprite key="sdDust" anchor={0.5} x={drift(1).x} y={layout.height * 0.5 + visH * 0.44} width={visW * 0.85} height={visH * 0.22} tint={0xffa864} alpha={0.34 * drift(1).a} />
</MainContainer>
