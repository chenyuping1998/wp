<script lang="ts">
	/**
	 * The loading screen's poster (2026-11-15, user: the grey layer over the loading screen "有點醜").
	 * The cover art does the work instead of a flat 60 % slate: the cover background with its vignette baked in
	 * (edges, a band at the foot for the loader, a little at the head for the title — the middle stays clear,
	 * see tools note in design/), and the cover character standing to one side, breathing.
	 * Same file in MummyMayhem / VoltMonster / FangFrenzy; only the sprite keys differ (assets.ts: loadingPosterBg,
	 * loadingPosterHero).
	 */
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	const props: { showHero?: boolean; reducedMotion?: boolean; heroAspect: number } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.width / layout.height < 1.2);
	// The poster fills the whole CANVAS, not just the 16:9 main box: on a wider (or taller) screen the box leaves
	// bands at the sides where the game's own background showed through (user, 2026-11-15: 前層跟後層差異太大).
	// The visible canvas in main-layout units, centred on the box:
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const visW = $derived(canvas.width / layout.scale), visH = $derived(canvas.height / layout.scale);
	// VALKISS has its own plate for each orientation: 16:9 and 9:16
	const art = $derived(portrait ? { key: 'loadingPosterBgTall', w: 1080, h: 1920 } : { key: 'loadingPosterBg', w: 1920, h: 1080 });
	const cover = $derived(Math.max(visW / art.w, visH / art.h));

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	// enters by rising into place, then breathes; no constant bobbing (motion restraint)
	const enter = $derived(props.reducedMotion ? 1 : Math.min(1, t / 0.7));
	const ease = $derived(1 - (1 - enter) ** 3);
	const breathe = $derived(props.reducedMotion ? 0 : Math.sin(t * 1.6) * 0.008);
	const heroH = $derived(portrait ? layout.height * 0.5 : layout.height * 0.74);
	// 12-20 Midnight Bloom: the two hostesses stand together in the middle of the greenhouse, under the logo
	// 12-20: a little left of centre on landscape, so the loading gauge has the right-hand window to itself
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.42);
	const heroY = $derived(portrait ? layout.height * 0.76 : layout.height * 1.0);
	let heroAlpha = $state(1);
	$effect(() => {
		const target = props.showHero === false ? 0 : 1;
		const id = setInterval(() => {
			heroAlpha += Math.sign(target - heroAlpha) * Math.min(0.08, Math.abs(target - heroAlpha));
			if (heroAlpha === target) clearInterval(id);
		}, 16);
		return () => clearInterval(id);
	});
	// daybreak behind the valkyries: a fan of rays from low between them, fading up once and then steady
	function drawLight(g: PixiGraphics) {
		g.clear();
		const R = 1500 * cover, y = heroY - heroH * .3;
		for (let n = -4; n <= 4; n++) {
			const a = -Math.PI / 2 + n * .33, w = .055 + .02 * ((n + 4) % 3);
			for (const m of [1, .55]) g.poly([heroX, y, heroX + Math.cos(a - w * m) * R, y + Math.sin(a - w * m) * R, heroX + Math.cos(a + w * m) * R, y + Math.sin(a + w * m) * R])
				.fill({ color: 0xffd08a, alpha: .035 * ease });
		}
		const fy = heroY - heroH * 0.012, fw = heroH * props.heroAspect * 0.62;
		for (let k = 5; k >= 1; k--) g.ellipse(heroX, fy, fw * (0.5 + k * 0.1), heroH * 0.018 * (0.6 + k * 0.2)).fill({ color: 0x000000, alpha: 0.1 * ease * heroAlpha });
	}
</script>

<MainContainer>
	<Sprite
		key={art.key}
		anchor={0.5}
		x={layout.width * 0.5}
		y={layout.height * 0.5}
		width={art.w * cover}
		height={art.h * cover}
	/>
	<Graphics draw={drawLight} />
	<Container x={heroX} y={heroY + (1 - ease) * heroH * 0.12} alpha={ease * heroAlpha}>
		<Sprite
			key="loadingPosterHero"
			anchor={{ x: 0.5, y: 1 }}
			width={heroH * props.heroAspect * (1 - breathe * 0.5)}
			height={heroH * (1 + breathe)}
		/>
	</Container>
</MainContainer>
