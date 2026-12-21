<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT, DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { Container, Graphics, Text, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { BONE, GOLD, GOLD_LIGHT, HP_GREEN, HP_GREEN_DARK, INK_DEEP, NEON_PINK } from '../game/palette';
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
	// cloth white on the night plate (koArcade/hud/panel.png, design/build_ko_ui.py)
	const INK_TEXT = BONE;

	let loadingType = $state<'start' | 'transition'>('start');
	let pulseTick = $state(0);

	const layout = $derived(context.stateLayoutDerived.mainLayout());

	// hud/logo.png's own proportions, so the mark is never stretched
	const LOGO_W = 200;
	const LOGO_H = 110;
	const logoWidth = $derived(layout.height > layout.width ? layout.width * 0.66 : Math.min(layout.width * 0.3, layout.height * 0.5));
	const barWidth = $derived(layout.height > layout.width ? layout.width * 0.7 : Math.min(layout.width * 0.42, 460));

	// KO Arcade 12-18 poster (美術需求單 §7 讀取頁): the three fighters of 第 0 批 (160x160 art, feet on row 150)
	// stand like a versus screen. Landscape: the drunken master and the wrestler left of the plate facing right,
	// the boxing robot right of it turned to face them; portrait: the three in a row under the plate, the
	// wrestler in the middle. Whole-number scale, so the pixels stay square.
	const FIGHTER = { size: 160, foot: 150 } as const;
	const heroes = $derived.by(() => {
		const W = layout.width;
		const H = layout.height;
		const k = (h: number) => Math.max(1, Math.floor(h / FIGHTER.size));
		if (portrait) {
			const s = k(Math.min(H * 0.24, W * 0.34));
			return [
				{ key: 'koMaster', x: W * 0.2, y: H * 0.985, s, flip: false },
				{ key: 'koWrestler', x: W * 0.5, y: H * 0.985, s, flip: false },
				{ key: 'koRobot', x: W * 0.8, y: H * 0.985, s, flip: true },
			];
		}
		const s = k(Math.min(H * 0.62, W * 0.3));
		return [
			{ key: 'koMaster', x: W * 0.1, y: H * 0.97, s, flip: false },
			{ key: 'koWrestler', x: W * 0.2, y: H * 0.985, s, flip: false },
			{ key: 'koRobot', x: W * 0.86, y: H * 0.97, s, flip: true },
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
					g.rect(inset, inset, W - inset * 2, band).fill({ color: INK_DEEP, alpha });
					g.rect(inset, H - inset - band, W - inset * 2, band).fill({ color: INK_DEEP, alpha });
					g.rect(inset, inset + band, band, H - (inset + band) * 2).fill({ color: INK_DEEP, alpha });
					g.rect(W - inset - band, inset + band, band, H - (inset + band) * 2).fill({ color: INK_DEEP, alpha });
				});
			}}
		/>
		{#each heroes as hero (hero.key)}
			<!-- the sprite's own canvas is 160x160 with the feet on row 150: anchor there, whole-number scale -->
			<Sprite key={hero.key} anchor={{ x: 0.5, y: FIGHTER.foot / FIGHTER.size }} x={Math.round(hero.x)} y={Math.round(hero.y)}
				scale={{ x: hero.flip ? -hero.s : hero.s, y: hero.s }} roundPixels />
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
			<!--
				The progress bar is a fighter's HP bar (美術需求單 §7): a stepped ink frame with a neon-pink rim, a dark
				track, the green life filling it with a darker lower band, and a gold "P1" tag on the left. Drawn on a
				3 px grid so it reads as pixel art at any width.
			-->
			<Graphics
				draw={(g) => {
					const u = 3;
					const w = Math.round(barWidth / u) * u;
					const h = 6 * u;
					const x0 = -w / 2;
					const y0 = -h / 2;
					g.clear();
					// stepped ink outline, neon rim, ink line, track
					g.rect(x0 + u, y0 - u, w - 2 * u, h + 2 * u).fill({ color: INK_DEEP });
					g.rect(x0, y0, w, h).fill({ color: INK_DEEP });
					g.rect(x0 + u, y0, w - 2 * u, h).fill({ color: NEON_PINK });
					g.rect(x0 + u, y0 + u, w - 2 * u, h - 2 * u).fill({ color: INK_DEEP });
					const inner = w - 4 * u;
					const fill = Math.floor((inner * (animatedProgress / 100)) / u) * u;
					if (fill > 0) {
						g.rect(x0 + 2 * u, y0 + 2 * u, fill, h - 4 * u).fill({ color: HP_GREEN });
						g.rect(x0 + 2 * u, y0 + h - 3 * u, fill, u).fill({ color: HP_GREEN_DARK });
						// the head: one gold column, so the bar has a direction
						g.rect(x0 + 2 * u + fill - u, y0 + 2 * u, u, h - 4 * u).fill({ color: GOLD_LIGHT });
					}
					// the P1 tag hanging off the left end
					g.rect(x0 - 9 * u, y0 - u, 8 * u, h + 2 * u).fill({ color: INK_DEEP });
					g.rect(x0 - 8 * u, y0, 6 * u, h).fill({ color: GOLD });
				}}
			/>
			<Text
				anchor={0.5}
				x={-Math.round(barWidth / 3) * 3 / 2 - 15}
				y={0}
				text="P1"
				style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 14, fill: INK_DEEP }}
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
