<script lang="ts">
	import { Rectangle } from 'pixi-svelte';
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
</FadeContainer>

<FadeContainer show={showFeatureBackground} duration={SECOND} zIndex={-1}>
	<SceneLife scene="fg" {orient} {...fg} active={showFeatureBackground} />
</FadeContainer>
