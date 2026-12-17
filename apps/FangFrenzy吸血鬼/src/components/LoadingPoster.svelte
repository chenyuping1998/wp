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
	import FangCurtain from './FangCurtain.svelte';

	const props: { showHero?: boolean; reducedMotion?: boolean; heroAspect: number } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.width / layout.height < 1.2);
	// The poster fills the whole CANVAS, not just the 16:9 main box: on a wider (or taller) screen the box leaves
	// bands at the sides where the game's own background showed through (user, 2026-11-15: 前層跟後層差異太大).
	// The visible canvas in main-layout units, centred on the box:
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const visW = $derived(canvas.width / layout.scale), visH = $derived(canvas.height / layout.scale);
	const visL = $derived(layout.width / 2 - visW / 2), visT = $derived(layout.height / 2 - visH / 2);
	const cover = $derived(Math.max(visW / 1920, visH / 1080));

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
	const heroH = $derived(portrait ? layout.height * 0.5 : layout.height * 0.86);
	// Fang: a little in from the right so the wall lantern (poster px 1692, 285) is not behind the Count
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.7);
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
	// ── Fang's own motion on the poster (2026-11-15, user: 窗簾和燭火疊到新背景上): the old castle backdrop's
	// velvet curtains framing both sides, the wall lantern's flame, and the blood moon's halo breathing. All in
	// poster pixels (1920x1080, drawn cover-fit), soft light only.
	const bgLeft = $derived(layout.width / 2 - 960 * cover), bgTop = $derived(layout.height / 2 - 540 * cover);
	const at = (px: number, py: number) => [bgLeft + px * cover, bgTop + py * cover] as const;
	const sec = $derived(props.reducedMotion ? 0 : t);
	function drawLight(g: PixiGraphics) {
		g.clear();
		// the moon's halo: slow breathing, a cloud's worth of dimming now and then
		const [mx, my] = at(300, 122), mr = 215 * cover;
		const breath = 0.75 + 0.25 * Math.sin(sec * 0.7) - 0.15 * Math.max(0, Math.sin(sec * 0.23)) ** 6;
		for (let k = 7; k >= 1; k--) g.circle(mx, my, mr * (1.02 + k * 0.07)).fill({ color: 0xff4a5a, alpha: 0.018 * breath });
		// the lantern: a warm pool on the pillar, then the flame itself
		const [lx, ly] = at(1692, 292);
		const tt = sec * 3.3, flick = 1 + 0.12 * Math.sin(tt * 2.3) + 0.07 * Math.sin(tt * 4.9);
		for (let k = 6; k >= 1; k--) g.ellipse(lx, ly - 4 * cover, (26 + k * 22) * cover, (30 + k * 26) * cover).fill({ color: 0xffa64a, alpha: 0.02 * flick });
		const fh = 34 * cover * flick, fw = 9 * cover, lean = Math.sin(tt) * fw * 0.45;
		g.moveTo(lx, ly);
		g.bezierCurveTo(lx - fw * 1.4, ly - fh * 0.2, lx - fw + lean, ly - fh * 0.6, lx + lean, ly - fh);
		g.bezierCurveTo(lx + fw + lean, ly - fh * 0.5, lx + fw * 1.2, ly - fh * 0.15, lx, ly);
		g.fill({ color: 0xff9f43, alpha: 0.95 });
		g.ellipse(lx, ly - fh * 0.26, fw * 0.48, fh * 0.28).fill({ color: 0xfff1cc });
	}
</script>

<MainContainer>
	<Sprite
		key="loadingPosterBg"
		anchor={0.5}
		x={layout.width * 0.5}
		y={layout.height * 0.5}
		width={1920 * cover}
		height={1080 * cover}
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
	<!-- the curtains frame the scene in front of everything (layout space, not the poster: they hug the screen edges) -->
	<FangCurtain x={visL - visW * 0.015} y={visT - visH * 0.02} width={visW * 0.1} height={visH * 1.04} seconds={sec} side={1} />
	<FangCurtain x={visL + visW * 0.915} y={visT - visH * 0.02} width={visW * 0.1} height={visH * 1.04} seconds={sec} side={-1} />
</MainContainer>
