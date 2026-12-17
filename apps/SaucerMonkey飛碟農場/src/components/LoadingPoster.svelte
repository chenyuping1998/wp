<script lang="ts">
	/**
	 * The loading screen's poster (2026-11-22, the vampire's loading page as the model —
	 * FangFrenzy LoadingPoster). The backdrop does the work instead of a pale wash: the
	 * game's own moonlit farm, the moon's halo breathing and the far saucer's beacon
	 * blinking (soft light only, like Fang's moon and lantern), a veil that leaves the
	 * middle clear and lets the corners fall into the night (game/loadingVeil.ts), and the
	 * captain standing to one side, rising in and breathing, gone once loaded.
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
	// right of the loader (his remote clears it) with the moon (poster px 1620, 120) above his aerial
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.75);
	const heroY = $derived(portrait ? layout.height * 0.78 : layout.height * 1.0);
	// the poster's own light, in poster pixels (1920x1080, drawn cover-fit)
	const at = (px: number, py: number) => [bgLeft + px * cover, bgTop + py * cover] as const;
	const sec = $derived(props.reducedMotion ? 0 : t);
	function drawLight(g: PixiGraphics) {
		g.clear();
		// the moon's halo: a slow breath, a cloud's worth of dimming now and then
		const [mx, my] = at(1620, 120), mr = 118 * cover;
		const breath = 0.75 + 0.25 * Math.sin(sec * 0.7) - 0.15 * Math.max(0, Math.sin(sec * 0.23)) ** 6;
		for (let k = 7; k >= 1; k--) g.circle(mx, my, mr * (1.02 + k * 0.08)).fill({ color: 0xdfe8ff, alpha: 0.02 * breath });
		// the far saucer's beacon: a soft blink, twice, then a rest
		const [sx, sy] = at(444, 80);
		const ph = (sec % 2.8) / 2.8, blink = Math.max(0, Math.sin(ph * Math.PI * 4)) * (ph < 0.5 ? 1 : 0);
		for (let k = 4; k >= 1; k--) g.circle(sx, sy + 6 * cover, (5 + k * 6) * cover).fill({ color: 0x9cff8a, alpha: 0.05 * blink });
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
	<Graphics draw={drawLight} />
	<BaseSprite texture={loadingVeil({ deep: '#0b1022', band: '#070b18', k: 0.85 }, visW / Math.max(1, visH))} x={visL} y={visT} width={visW} height={visH} />
	<Container x={heroX} y={heroY + (1 - ease) * heroH * 0.12} alpha={ease * heroAlpha}>
		<Sprite key="loadingPosterHero" anchor={{ x: 0.5, y: 1 }} width={heroH * props.heroAspect * (1 - breathe * 0.5)} height={heroH * (1 + breathe)} />
	</Container>
</MainContainer>
