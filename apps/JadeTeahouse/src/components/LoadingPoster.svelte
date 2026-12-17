<script lang="ts">
	/**
	 * The loading screen's poster (2026-11-22, the vampire's loading page as the model —
	 * FangFrenzy LoadingPoster; Jade 2026-11-23). The backdrop does the work instead of a
	 * pale wash: the teahouse hall, its hanging lanterns glowing and breathing (soft light
	 * only, like Fang's lantern), a veil that leaves the middle clear and lets the corners
	 * fall into warm ink (game/loadingVeil.ts), and the Tea Master standing to one side
	 * (his idle pose rendered off the shipped rig, sprites/jadeLoading/poster_hero.webp),
	 * rising in and breathing, gone once loaded.
	 */
	import { onMount } from 'svelte';
	import { BaseSprite, Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { loadingVeil } from '../game/loadingVeil';

	const props: { showHero?: boolean; reducedMotion?: boolean; heroAspect: number } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.width / layout.height < 1.2);
	// the poster fills the whole CANVAS, not just the 16:9 main box (Fang, 2026-11-15)
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const visW = $derived(canvas.width / layout.scale), visH = $derived(canvas.height / layout.scale);
	const visL = $derived(layout.width / 2 - visW / 2), visT = $derived(layout.height / 2 - visH / 2);
	const cover = $derived(Math.max(visW / 1920, visH / 1080));
	const bgLeft = $derived(layout.width / 2 - 960 * cover), bgTop = $derived(layout.height / 2 - 540 * cover);

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	// rises into place, then breathes; no constant bobbing (motion restraint)
	const enter = $derived(props.reducedMotion ? 1 : Math.min(1, t / 0.7));
	const ease = $derived(1 - (1 - enter) ** 3);
	const breathe = $derived(props.reducedMotion ? 0 : Math.sin(t * 1.6) * 0.008);
	const heroH = $derived(portrait ? layout.height * 0.5 : layout.height * 0.84);
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.77);
	const heroY = $derived(portrait ? layout.height * 0.78 : layout.height * 1.0);
	// the hall's lanterns, in poster pixels (1920x1080, drawn cover-fit): each a warm
	// halo breathing on its own slow clock
	const at = (px: number, py: number) => [bgLeft + px * cover, bgTop + py * cover] as const;
	const sec = $derived(props.reducedMotion ? 0 : t);
	const LANTERNS = [[473, 52, 58], [581, 150, 44], [1431, 52, 58], [1337, 150, 44]] as const;
	function drawLight(g: PixiGraphics) {
		g.clear();
		LANTERNS.forEach(([px, py, r], i) => {
			const [x, y] = at(px, py);
			const breath = 0.7 + 0.3 * Math.sin(sec * (0.9 + 0.17 * i) + i * 1.7);
			for (let k = 6; k >= 1; k--) g.circle(x, y, r * cover * (0.8 + k * 0.32)).fill({ color: 0xffb35c, alpha: 0.03 * breath });
		});
	}
	let heroAlpha = $state(1);
	$effect(() => {
		const target = props.showHero === false ? 0 : 1;
		const id = setInterval(() => {
			heroAlpha += Math.sign(target - heroAlpha) * Math.min(0.08, Math.abs(target - heroAlpha));
			if (heroAlpha === target) clearInterval(id);
		}, 16);
		return () => clearInterval(id);
	});
</script>

<MainContainer>
	<Sprite key="gbBgBase" anchor={0.5} x={layout.width * 0.5} y={layout.height * 0.5} width={1920 * cover} height={1080 * cover} />
	<BaseSprite texture={loadingVeil({ deep: '#2a1a0c', band: '#20140a', k: 0.6 }, visW / Math.max(1, visH))} x={visL} y={visT} width={visW} height={visH} />
	<Graphics draw={drawLight} />
	<Container x={heroX} y={heroY + (1 - ease) * heroH * 0.12} alpha={ease * heroAlpha}>
		<Sprite key="loadingPosterHero" anchor={{ x: 0.5, y: 1 }} width={heroH * props.heroAspect * (1 - breathe * 0.5)} height={heroH * (1 + breathe)} />
	</Container>
</MainContainer>
