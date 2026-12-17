<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT, DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { Container, Graphics, Text, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { featureTextVars } from '../game/featureRules';
	import { gameTextEn as gameText } from '../game/i18nText';
	// the loading screen is English in every language (wp/AGENTS.md 讀取頁): no RTL isolate, Latin tracking
	const canvasLine = (text: string) => text;
	const trackingFor = (spacing: number) => spacing;
	import TransitionAnimation from './TransitionAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import NineSlice from './NineSlice.svelte';

	type Props = {
		onloaded: () => void;
	};

	const props: Props = $props();
	const context = getContext();
	// dark-brown ink: the words sit straight on the paper plate
	// parchment on the slate plate (hud/panel.png); the old sepia ink vanished on it
	const INK_TEXT = 0xe7d8bc;

	let loadingType = $state<'start' | 'transition'>('start');
	let pulseTick = $state(0);

	const layout = $derived(context.stateLayoutDerived.mainLayout());

	// hud/logo.png's own proportions, so the mark is never stretched
	const LOGO_W = 1368;
	const LOGO_H = 885;
	const logoWidth = $derived(layout.height > layout.width ? layout.width * 0.66 : Math.min(layout.width * 0.3, layout.height * 0.5));
	const barWidth = $derived(layout.height > layout.width ? layout.width * 0.7 : Math.min(layout.width * 0.42, 460));

	// Hero Squad 12-11 poster (讀取頁海報式): a stepped vignette over the camp scene and the three heroes in their
	// pick poses. Landscape: the knight left of the plate, the archer and the mage right of it, feet on the ground
	// line; portrait: the three in a row under the plate. The posters are 4x copies (296/372/360 x 580 px).
	const POSTER = {
		knight: { key: 'hsKnightPoster', w: 296, h: 580 },
		mage: { key: 'hsMagePoster', w: 372, h: 580 },
		archer: { key: 'hsArcherPoster', w: 360, h: 580 },
	} as const;
	const heroes = $derived.by(() => {
		const W = layout.width;
		const H = layout.height;
		if (portrait) {
			const h = Math.min(H * 0.2, W * 0.32);
			return [
				{ ...POSTER.knight, x: W * 0.22, y: H * 0.985, h },
				{ ...POSTER.mage, x: W * 0.5, y: H * 0.985, h: h * 1.04 },
				{ ...POSTER.archer, x: W * 0.78, y: H * 0.985, h },
			];
		}
		const h = Math.min(H * 0.56, W * 0.3);
		return [
			{ ...POSTER.knight, x: W * 0.16, y: H * 0.97, h },
			{ ...POSTER.archer, x: W * 0.8, y: H * 0.97, h: h * 0.94 },
			{ ...POSTER.mage, x: W * 0.9, y: H * 0.985, h: h * 1.02 },
		];
	});
	/** the vignette in 6 hard steps (pixel art: no smooth gradient), darker at the edges */
	const VIGNETTE_STEPS = [0.34, 0.24, 0.16, 0.1, 0.06, 0.03];

	// No figure here: the side character stands beside the board
	// (Cast.svelte, a still until rigged); the screen is the street scene
	// (Background.svelte, already moving) and the words sit on a paper plate.
	const portrait = $derived(layout.height > layout.width);
	const logoY = $derived(layout.height * (portrait ? 0.3 : 0.32));
	const barY = $derived(logoY + logoWidth * (LOGO_H / LOGO_W) * 0.5 + layout.height * (portrait ? 0.08 : 0.12));

	// Gameplay tips cycling under the progress bar, in the player's language (i18nText);
	// every figure from featureTextVars, so a math change cannot leave a stale number here.
	const V = featureTextVars('en');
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
	const panelK = $derived(Math.min(0.24, plate.height / 605));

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
		<Graphics
			draw={(g) => {
				g.clear();
				const W = layout.width;
				const H = layout.height;
				VIGNETTE_STEPS.forEach((alpha, i) => {
					const inset = (i / VIGNETTE_STEPS.length) * Math.min(W, H) * 0.22;
					const band = (Math.min(W, H) * 0.22) / VIGNETTE_STEPS.length;
					g.rect(inset, inset, W - inset * 2, band).fill({ color: 0x0b0a14, alpha });
					g.rect(inset, H - inset - band, W - inset * 2, band).fill({ color: 0x0b0a14, alpha });
					g.rect(inset, inset + band, band, H - (inset + band) * 2).fill({ color: 0x0b0a14, alpha });
					g.rect(W - inset - band, inset + band, band, H - (inset + band) * 2).fill({ color: 0x0b0a14, alpha });
				});
			}}
		/>
		{#each heroes as hero (hero.key)}
			<Sprite key={hero.key} anchor={{ x: 0.5, y: 1 }} x={Math.round(hero.x)} y={Math.round(hero.y)} height={hero.h} width={(hero.h * hero.w) / 580} />
		{/each}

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
					g.rect(-w / 2, -h / 2, w, h);
					g.fill({ color: 0x151321 });
					g.stroke({ width: 3, color: 0x535870 });
					const fill = (w - 6) * (animatedProgress / 100);
					if (fill > 2) {
						g.rect(-w / 2 + 3, -h / 2 + 3, fill, h - 6);
						g.fill({ color: 0xe6a64b });
						// the leading 40% is paler, so the bar has a direction
						const head = Math.min(fill, fill * 0.4);
						g.rect(-w / 2 + 3 + fill - head, -h / 2 + 3, head, h - 6);
						g.fill({ color: 0xffce73 });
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
	<PressToContinue label={gameText('pressToContinue')} onpress={() => (loadingType = 'transition')} />
</FadeContainer>

<!-- transition between the loading screen and the game -->
<FadeContainer show={loadingType === 'transition'}>
	<TransitionAnimation oncomplete={props.onloaded} />
</FadeContainer>
