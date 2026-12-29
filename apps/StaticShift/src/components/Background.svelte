<script lang="ts">
	import { BaseSprite, Rectangle } from 'pixi-svelte';
	import * as PIXI from 'pixi.js';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import layout from '../game/sceneLayout';
	import { FRAME } from '../game/stageLayout';
	import SceneLife from './SceneLife.svelte';

	const context = getContext();
	const showBaseBackground = $derived(context.stateGame.gameType === 'basegame');
	const showFeatureBackground = $derived(context.stateGame.gameType === 'freegame');

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	// A tall screen gets the scene's portrait plate when it has one; without one
	// it shows the landscape plate's middle (cover fit), as it always did.
	const orient = $derived<'land' | 'port'>(canvas.width >= canvas.height ? 'land' : 'port');
	type Plates = Record<'mg' | 'fg', { land: string; port?: string }>;
	const PLATES = (layout as unknown as { plates: Plates }).plates;

	// Review 2026-11-13: "The background is too static." OVERSCAN was 1.00, so the
	// drift below moved nothing. A 3% overscan lets the plate breathe a little; the
	// drift is a share of that margin only, never of the crop (a tall screen crops
	// most of the plate's width away and must not pan across it).
	const OVERSCAN = 1.03;
	let clock = $state(0);
	const fit = (scene: 'mg' | 'fg') => {
		const port = orient === 'port' ? PLATES[scene].port : undefined;
		const key = port ?? PLATES[scene].land;
		const pw = port ? 1080 : 1920;
		const ph = port ? 1920 : 1080;
		const scale = Math.max(canvas.width / pw, canvas.height / ph) * OVERSCAN;
		const slackX = pw * scale - canvas.width;
		const slackY = ph * scale - canvas.height;
		const driftX = Math.min(slackX * 0.35, pw * scale * (OVERSCAN - 1) * 0.35);
		const driftY = Math.min(slackY * 0.35, ph * scale * (OVERSCAN - 1) * 0.35);
		return {
			plateKey: key,
			plateW: pw,
			plateH: ph,
			scale,
			cropL: (slackX * 0.5) / scale,
			cropR: (slackX * 0.5) / scale,
			x: -slackX * 0.5 + Math.sin(clock * 0.05) * driftX,
			y: -slackY * 0.5 + Math.sin(clock * 0.037 + 1.1) * driftY,
		};
	};
	// The board frame's top edge in canvas px (the board lives in MainContainer's
	// units), for the plate layers that must stay above it (sceneLayout aboveBoard).
	const boardTop = $derived.by(() => {
		const m = context.stateLayoutDerived.mainLayout();
		const b = context.stateGameDerived.boardLayout();
		// mainLayout is centred on the canvas with anchor 0.5 (utils-layout)
		return m.y + (b.y - FRAME.top * b.scale - m.anchor * m.height) * m.scale;
	});
	const mg = $derived({ ...fit('mg'), boardTop });
	const fg = $derived({ ...fit('fg'), boardTop });

	// 2026-12-09 (Stone 「面板＋背景都改」, Sumo Monkey's quiet plates; house-rules B7): the studio steps back toward
	// its paper. About a quarter of the way over the board's side, easing up to ~45% across the third the cast stands
	// in (right on a wide screen, the top upright); one smooth ramp, no edge, no panel behind anyone. The colour is
	// taken out in Game.svelte (the background's filter list).
	const PAPER_RGB = '229,226,214';
	const makeWash = (vertical: boolean) => {
		const c = document.createElement('canvas');
		c.width = vertical ? 1 : 256;
		c.height = vertical ? 256 : 1;
		const g = c.getContext('2d')!;
		const grad = vertical ? g.createLinearGradient(0, 256, 0, 0) : g.createLinearGradient(0, 0, 256, 0);
		for (const [at, a] of [
			[0, 0.24],
			[0.45, 0.26],
			[0.66, 0.42],
			[1, 0.46],
		] as const)
			grad.addColorStop(at, `rgba(${PAPER_RGB},${a})`);
		g.fillStyle = grad;
		g.fillRect(0, 0, c.width, c.height);
		return PIXI.Texture.from(c);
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
<Rectangle {...canvas} backgroundColor={0xe5e2d6} zIndex={-3} />

<FadeContainer show={showBaseBackground} duration={SECOND} zIndex={-2}>
	<SceneLife scene="mg" {orient} {...mg} active={showBaseBackground} />
	<BaseSprite texture={orient === 'port' ? washTall : washWide} {...canvas} />
</FadeContainer>

<FadeContainer show={showFeatureBackground} duration={SECOND} zIndex={-1}>
	<SceneLife scene="fg" {orient} {...fg} active={showFeatureBackground} />
	<BaseSprite texture={orient === 'port' ? washTall : washWide} {...canvas} />
</FadeContainer>
