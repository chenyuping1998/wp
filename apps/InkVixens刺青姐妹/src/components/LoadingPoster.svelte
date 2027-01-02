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
	// 12-20 (day greenhouse, design/build_bloom_loading.py): morning light falls through the glass roof as a few soft
	// shafts from the upper left; they only breathe a little. Wisteria hangs into the two top corners of the canvas
	// and settles after one slow sway (motion restraint).
	const bgLeft = $derived(layout.width / 2 - 960 * cover), bgTop = $derived(layout.height / 2 - 540 * cover);
	const sec = $derived(props.reducedMotion ? 0 : t);
	const SHAFTS: [number, number, number][] = [[0.16, 0.10, 0.9], [0.33, 0.07, 1.0], [0.62, 0.12, 0.7], [0.80, 0.08, 0.8]];
	function drawLight(g: PixiGraphics) {
		g.clear();
		const W = 1920 * cover, H = 1080 * cover;
		SHAFTS.forEach(([fx, fw, k], i) => {
			const a = 0.06 * k * (1 + 0.25 * Math.sin(sec * 0.5 + i * 1.7));
			const x0 = bgLeft + fx * W, w = fw * W, dx = W * 0.22;
			for (let n = 0; n < 4; n++) {
				const grow = w * (0.4 + n * 0.25);
				g.poly([x0 - grow / 2, bgTop, x0 + grow / 2, bgTop, x0 + dx + grow * 0.9, bgTop + H * 0.9, x0 + dx - grow * 0.9, bgTop + H * 0.9])
					.fill({ color: 0xfff6e6, alpha: a / 4 });
			}
		});
		// the hostesses stand on the marble: a soft plum shadow under their feet
		const fy = heroY - heroH * 0.012, fw = heroH * props.heroAspect * 0.62;
		for (let k = 5; k >= 1; k--) g.ellipse(heroX, fy, fw * (0.5 + k * 0.1), heroH * 0.018 * (0.6 + k * 0.2)).fill({ color: 0x4a2a52, alpha: 0.05 * ease * heroAlpha });
	}
	const branchH = $derived(visH * (portrait ? 0.30 : 0.46));
	const sway = (phase: number) => props.reducedMotion ? 0 : Math.sin(t * 0.9 + phase) * 0.03 * Math.exp(-t / 3.2) + Math.sin(t * 0.35 + phase) * 0.006;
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
	<Sprite key="bloomGardenBranch" anchor={{ x: 0.08, y: 0.02 }} x={visL - branchH * 0.04} y={visT - branchH * 0.03}
		width={branchH * 423 / 520} height={branchH} rotation={sway(0)} alpha={enter} />
	<Container x={visL + visW + branchH * 0.04} y={visT - branchH * 0.03} scale={{ x: -1, y: 1 }}>
		<Sprite key="bloomGardenBranch" anchor={{ x: 0.08, y: 0.02 }} width={branchH * 423 / 520} height={branchH} rotation={sway(1.3)} alpha={enter} />
	</Container>
	<Container x={heroX} y={heroY + (1 - ease) * heroH * 0.12} alpha={ease * heroAlpha}>
		<Sprite
			key="loadingPosterHero"
			anchor={{ x: 0.5, y: 1 }}
			width={heroH * props.heroAspect * (1 - breathe * 0.5)}
			height={heroH * (1 + breathe)}
		/>
	</Container>
</MainContainer>
