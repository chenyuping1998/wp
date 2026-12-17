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
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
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
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.78);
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
	// ── motion on the poster (2026-11-15, user: 讀取頁也加上背景動態). Everything is placed in poster pixels
	// (1920x1080, drawn cover-fit) on the painting's own light sources, mostly at the sides (the middle carries the
	// title and the loader). Soft light only, no sparkles.
	const bgLeft = $derived(layout.width / 2 - 960 * cover), bgTop = $derived(layout.height / 2 - 540 * cover);
	const at = (px: number, py: number) => [bgLeft + px * cover, bgTop + py * cover] as const;
	const sec = $derived(props.reducedMotion ? 0 : t);
	function flame(g: PixiGraphics, px: number, py: number, size: number, seed: number) {
		const [x, y] = at(px, py);
		const tt = sec * (3.1 + seed * 0.21) + seed * 2.1, flick = 1 + 0.13 * Math.sin(tt * 2.3) + 0.08 * Math.sin(tt * 4.9);
		for (let k = 6; k >= 1; k--) g.ellipse(x, y - size * 0.4 * cover, (size * 0.7 + k * size * 0.55) * cover, (size * 0.9 + k * size * 0.6) * cover).fill({ color: 0xffa64a, alpha: 0.022 * flick });
		const fh = size * 1.6 * cover * flick, fw = size * 0.45 * cover, lean = Math.sin(tt) * fw * 0.5;
		g.moveTo(x, y);
		g.bezierCurveTo(x - fw * 1.4, y - fh * 0.2, x - fw + lean, y - fh * 0.6, x + lean, y - fh);
		g.bezierCurveTo(x + fw + lean, y - fh * 0.5, x + fw * 1.2, y - fh * 0.15, x, y);
		g.fill({ color: 0xff9f43, alpha: 0.9 });
		g.ellipse(x, y - fh * 0.26, fw * 0.5, fh * 0.28).fill({ color: 0xfff1cc, alpha: 0.95 });
	}
	function drawLight(g: PixiGraphics) {
		g.clear();
		// the shaft of daylight from the roof, breathing as if cloud passes; dust drifting slowly down it
		const breath = 0.7 + 0.3 * Math.sin(sec * 0.55) - 0.2 * Math.max(0, Math.sin(sec * 0.19)) ** 8;
		const [ax, ay] = at(470, 175), [bx, by] = at(615, 160), [cx, cy] = at(860, 520), [dx, dy] = at(690, 570);
		for (let k = 0; k < 4; k++) {
			const s = 1 + k * 0.08;
			const mx = (ax + bx + cx + dx) / 4, my = (ay + by + cy + dy) / 4;
			const P = (x: number, y: number) => [mx + (x - mx) * s, my + (y - my) * s] as const;
			const [a1, a2] = P(ax, ay), [b1, b2] = P(bx, by), [c1, c2] = P(cx, cy), [d1, d2] = P(dx, dy);
			g.poly([a1, a2, b1, b2, c1, c2, d1, d2]).fill({ color: 0xffd98a, alpha: 0.03 * breath });
		}
		for (let i = 0; i < 16; i++) {
			const u = ((sec * 0.025 + i * 0.137) % 1), side = ((i * 0.618) % 1);
			const px = 470 + (690 - 470) * u + (145 - 25 * u) * side + 10 * Math.sin(sec * 0.6 + i);
			const py = 170 + (570 - 170) * u - 15 * side;
			const [x, y] = at(px, py);
			g.circle(x, y, (1.6 + (i % 3) * 0.7) * cover).fill({ color: 0xfff0c8, alpha: 0.35 * Math.sin(Math.PI * u) * breath });
		}
		// the torches and the brazier on the right (the small ones behind the loader stay still)
		flame(g, 92, 148, 22, 0);
		flame(g, 1842, 290, 22, 1);
		flame(g, 1665, 640, 26, 2);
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
</MainContainer>
