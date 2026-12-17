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
	// lightning: every ~6.5 s the storm outside the window flashes twice and a bolt forks down; the floor catches it
	function bolt(seed: number) {
		const pts: number[] = []; let x = 250 + (seed % 5) * 55, y = 70;
		const r = (k: number) => { const v = Math.sin(seed * 91.7 + k * 12.9898) * 43758.5453; return v - Math.floor(v); };
		for (let k = 0; y < 470; k++) { pts.push(x, y); x += (r(k) - 0.5) * 70; y += 38 + r(k + 50) * 28; }
		return pts;
	}
	function drawLight(g: PixiGraphics) {
		g.clear();
		const cyc = 6.5, n = Math.floor(sec / cyc), ph = sec - n * cyc;
		const flash = sec <= 0 ? 0 : Math.max(0, 1 - ph / 0.12) + 0.7 * Math.max(0, 1 - Math.abs(ph - 0.28) / 0.1);
		if (flash > 0.01) {
			const [x0, y0] = at(95, 55), [x1, y1] = at(612, 535);
			g.roundRect(x0, y0, x1 - x0, y1 - y0, 60 * cover).fill({ color: 0xd8fbff, alpha: 0.28 * flash });
			const b = bolt(n + 3);
			for (let i = 0; i < b.length; i += 2) { const [x, y] = at(b[i], b[i + 1]); if (i === 0) g.moveTo(x, y); else g.lineTo(x, y); }
			g.stroke({ color: 0xffffff, width: 4 * cover, alpha: Math.min(1, flash) });
			const [fx, fy] = at(380, 830);
			g.ellipse(fx, fy, 420 * cover, 90 * cover).fill({ color: 0xbff6ff, alpha: 0.1 * flash });
		}
		// the glass tube over the reactor: the cyan liquid's glow pulses with a slow heartbeat
		const beat = 0.6 + 0.4 * Math.sin(sec * 2.2) ** 2;
		const [tx, ty] = at(1474, 268);
		for (let k = 5; k >= 1; k--) g.ellipse(tx, ty, (40 + k * 22) * cover, (70 + k * 22) * cover).fill({ color: 0x4ff0c8, alpha: 0.025 * beat });
		// the Tesla coil's rings: a bright band runs round them
		const [rx, ry] = at(1714, 210);
		for (let ring = 0; ring < 3; ring++) {
			const rw = (150 - ring * 10) * cover, rh = (34 - ring * 2) * cover, oy = (ring - 1) * 34 * cover;
			const a = sec * 2.4 + ring * 2.1;
			const hx = rx + Math.cos(a) * rw, hy = ry + oy + Math.sin(a) * rh;
			for (let k = 4; k >= 1; k--) g.ellipse(hx, hy, (12 + k * 9) * cover, (6 + k * 4) * cover).fill({ color: 0x9ffff0, alpha: 0.05 * (0.6 + 0.4 * Math.sin(a)) });
		}
		// bubbles rising in the flasks on the bench (left)
		for (const [fx0, fy0, w] of [[316, 640, 34], [402, 648, 22]] as const) {
			for (let i = 0; i < 4; i++) {
				const u = (sec * 0.45 + i * 0.25 + fx0 * 0.01) % 1;
				const [x, y] = at(fx0 + Math.sin(u * 9 + i) * w * 0.3, fy0 - u * w * 1.2);
				g.circle(x, y, (2 + (i % 2)) * cover).fill({ color: 0xe8ffff, alpha: 0.55 * Math.sin(Math.PI * u) });
			}
		}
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
