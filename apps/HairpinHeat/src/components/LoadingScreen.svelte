<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT, DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { Container, Graphics, Text, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { preloadCast } from '../game/castRig43';
	import { featureTextVars } from '../game/featureRules';
	import { canvasLine, gameText, trackingFor } from '../game/i18nText';
	import { stateUrlDerived } from 'state-shared';
	import TransitionAnimation from './TransitionAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import NineSlice from './NineSlice.svelte';

	type Props = {
		onloaded: () => void;
	};

	const props: Props = $props();
	const context = getContext();
	// dark-brown ink: the words sit straight on the paper plate
	const INK_TEXT = 0x4a2f1c;

	let loadingType = $state<'start' | 'transition'>('start');
	let pulseTick = $state(0);

	const layout = $derived(context.stateLayoutDerived.mainLayout());

	// hud/logo.png's own proportions, so the mark is never stretched
	const LOGO_W = 1368;
	const LOGO_H = 885;
	const logoWidth = $derived(layout.height > layout.width ? layout.width * 0.66 : Math.min(layout.width * 0.3, layout.height * 0.5));
	const barWidth = $derived(layout.height > layout.width ? layout.width * 0.7 : Math.min(layout.width * 0.42, 460));

	// No figure here: the side character stands beside the board
	// (Cast.svelte, a still until rigged); the screen is the street scene
	// (Background.svelte, already moving) and the words sit on a paper plate.
	const portrait = $derived(layout.height > layout.width);
	const logoY = $derived(layout.height * (portrait ? 0.3 : 0.32));
	const barY = $derived(logoY + logoWidth * (LOGO_H / LOGO_W) * 0.5 + layout.height * (portrait ? 0.08 : 0.12));

	// Gameplay tips cycling under the progress bar, in the player's language (i18nText);
	// every figure from featureTextVars, so a math change cannot leave a stale number here.
	const lang = stateUrlDerived.lang();
	const V = featureTextVars(lang);
	const TIPS = (['tipLines', 'tipCar', 'tipDuel', 'tipAdd', 'tipScatter', 'tipExtraLap'] as const)
		.map((key) => gameText(key, V))
		.map(canvasLine);

	// Read the grid and the cap out of the maths config rather than writing them
	// into the string. This line shipped as GoBananas' "5X5, 15 LINES — MAX WIN
	// 10,000X" for the whole build; taking it from config means it cannot state a
	// game other than the one being played.
	const subtitle = canvasLine(`${V.grid} · ${gameText('loadLines', V)} — ${gameText('introMaxWin', V)}`);

	// Every line here (grid, lines, MAX WIN, progress, the tips with their
	// figures) stands on one paper plate, hud/panel.png drawn nine-sliced round
	// the block, never straight on the street scene (self-check 2026-11-14 H4).
	const subtitleSize = $derived(portrait ? 26 : Math.max(13, Math.min(19, layout.width * 0.014)));
	const PAD_Y = $derived(portrait ? 22 : 18);
	// the plate starts just under the logo's ink, clear of it
	const plateTop = $derived(logoY + logoWidth * (LOGO_H / LOGO_W) * 0.5 + 6);
	const subtitleY = $derived(plateTop + PAD_Y + subtitleSize * 0.75);
	const tipSize = $derived(portrait ? 24 : Math.max(13, Math.min(17, layout.width * 0.0125)));
	const tipWrap = $derived(layout.width * (portrait ? 0.82 : 0.42));
	// the tallest tip seen so far (they wrap differently), so the plate does not jump
	let tipHeight = $state(0);
	// The tip hangs from a fixed top under the bar (and under the LOADING n% line while that
	// is up). It used to be centred on that line, so a tip that wraps to three lines (the
	// 1123E STRAIGHT DASH tip in de at 390x844) grew upward across the progress bar.
	const tipY = $derived(context.stateApp.loaded ? 16 : 46);
	let subtitleWidth = $state(0);
	const plate = $derived.by(() => {
		const padX = portrait ? 36 : 30;
		const width = Math.min(layout.width * 0.96, Math.max(barWidth, tipWrap, subtitleWidth) + padX * 2);
		const top = plateTop;
		const tipTop = barY + tipY;
		const bottom = Math.max(barY + 44, tipTop + Math.max(tipHeight, tipSize * 2.6)) + PAD_Y;
		return { x: layout.width * 0.5 - width / 2, y: top, width, height: bottom - top };
	});
	// panel.png 1318x607: frame corners within 120 texture px; drawn at a scale
	// that keeps the rods about 14 px thick here
	const PANEL_SLICE = 120;
	const panelK = $derived(Math.min(0.24, plate.height / 607));

	const TIP_MS = 3400;
	// pulseTick already advances every 32ms for the title pulse — reuse it as the
	// tip clock rather than starting a second timer
	const tipElapsed = $derived(pulseTick * 32);
	const tipIndex = $derived(Math.floor(tipElapsed / TIP_MS) % TIPS.length);
	// fade in over the first 12% of a tip's turn and out over the last 12%, so
	// lines cross-dissolve instead of snapping
	const tipAlpha = $derived.by(() => {
		const p = (tipElapsed % TIP_MS) / TIP_MS;
		if (p < 0.12) return p / 0.12;
		if (p > 0.88) return (1 - p) / 0.12;
		return 1;
	});

	// Animate progress bar smoothly
	let animatedProgress = $state(0);
	$effect(() => {
		const target = context.stateApp.loaded ? 100 : 80;
		const interval = setInterval(() => {
			if (animatedProgress < target) {
				animatedProgress = Math.min(animatedProgress + 2, target);
			} else {
				clearInterval(interval);
			}
		}, 25);
		return () => clearInterval(interval);
	});

	onMount(() => {
		// the side figures load now, not when the board appears (castRig43 preloadCast)
		preloadCast();
		const id = setInterval(() => {
			pulseTick += 1;
		}, 32);
		return () => clearInterval(id);
	});
</script>

<!--
	The loading screen: the logo, the grid / lines / max-win line read from the
	maths config, a progress bar and cycling tips, on the base game's
	town street (drawn by Background.svelte underneath, already moving). The
	shared studio loader that precedes it is untouched.
-->
<FadeContainer show={loadingType === 'start'}>
	<MainContainer>
		<!-- the logo art (hud/logo.png) -->
		<Sprite key="bbLogo" anchor={0.5} x={layout.width * 0.5} y={logoY} width={logoWidth} height={logoWidth * (LOGO_H / LOGO_W)} />

		<NineSlice key="bbPanel" x={plate.x} y={plate.y} width={plate.width} height={plate.height} slice={PANEL_SLICE} k={panelK} />

		<Text
			anchor={0.5}
			x={layout.width * 0.5}
			y={subtitleY}
			text={subtitle}
			onresize={({ width }) => (subtitleWidth = width)}
			style={{
				fontFamily: BODY_FONT,
				fontSize: subtitleSize,
				fontWeight: '600',
				fill: INK_TEXT,
				letterSpacing: trackingFor(3),
			}}
		/>

		<Container x={layout.width * 0.5} y={barY}>
			<!--
				The bar in the plates' own inks: an ink channel with an old-gold
				fill and a paler head. Drawn rather than tinted from art so it is
				correct at any width.
			-->
			<Graphics
				draw={(g) => {
					const w = barWidth;
					const h = 10;
					g.clear();
					g.roundRect(-w / 2, -h / 2, w, h, h / 2);
					g.fill({ color: 0x3b2a1e, alpha: 0.95 });
					g.stroke({ width: 2, color: 0x2a1d14, alpha: 0.9 });
					const fill = (w - 6) * (animatedProgress / 100);
					if (fill > 2) {
						g.roundRect(-w / 2 + 3, -h / 2 + 3, fill, h - 6, (h - 6) / 2);
						g.fill({ color: 0xd19b3e, alpha: 0.95 });
						// the leading 40% is paler, so the bar has a direction
						const head = Math.min(fill, fill * 0.4);
						g.roundRect(-w / 2 + 3 + fill - head, -h / 2 + 3, head, h - 6, (h - 6) / 2);
						g.fill({ color: 0xf0d58a, alpha: 0.9 });
					}
				}}
			/>

			{#if !context.stateApp.loaded}
				<Text
					anchor={0.5}
					y={30}
					text={canvasLine(gameText('loadProgress', { pct: Math.round(animatedProgress) }))}
					style={{
						fontFamily: BODY_FONT,
						fontSize: 14,
						fontWeight: '600',
						fill: INK_TEXT,
						letterSpacing: trackingFor(2),
					}}
				/>
			{/if}

			<Text
				anchor={{ x: 0.5, y: 0 }}
				y={tipY}
				alpha={tipAlpha}
				text={TIPS[tipIndex]}
				onresize={({ height }) => (tipHeight = Math.max(tipHeight, height))}
				style={{
					fontFamily: BODY_FONT,
					fontSize: tipSize,
					fontWeight: '600',
					fill: INK_TEXT,
					letterSpacing: trackingFor(2),
					align: 'center',
					wordWrap: true,
					wordWrapWidth: tipWrap,
				}}
			/>
		</Container>
	</MainContainer>
</FadeContainer>

<!-- press to continue -->
<FadeContainer show={loadingType === 'start' && context.stateApp.loaded}>
	<PressToContinue onpress={() => (loadingType = 'transition')} />
</FadeContainer>

<!-- transition between the loading screen and the game -->
<FadeContainer show={loadingType === 'transition'}>
	<TransitionAnimation oncomplete={props.onloaded} />
</FadeContainer>
