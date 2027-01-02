<script lang="ts">
	import { BODY_FONT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { BaseSprite, Container, Graphics, Text, Sprite, getContextApp } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { featureTextVars } from '../game/featureRules';
	import { gameTextEn } from '../game/i18nText';
	import { castIdle, castBigDrawingAt, CAST_BIG_FPS } from '../game/castBigTimeline';
	import TransitionAnimation from './TransitionAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * Loot Knight loading page, poster layout (12-12, 「讀取頁 polish 吸引人一點」).
	 * - English throughout, whatever ?lang= says (workspace rule: progress, tips, the continue prompt);
	 * - the knight (left, facing in) and the boss (right) stand on the dungeon floor either side of the logo,
	 *   breathing on their drawn idle (people/<who>_idle, castIdle);
	 * - the progress is a quest: the knight runs (car/car_drive, his drawn run loop) along a stone track towards
	 *   the treasure chest (the KILL symbol); when everything is in, the chest hops and spits gold coins;
	 * - a stepped pixel vignette darkens the edges so the middle reads; every word stands on the slate plate.
	 * Every figure in the lines is read from featureTextVars (the maths config).
	 */
	type Props = { onloaded: () => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	const PARCHMENT = 0xe7d8bc;
	const GOLD = 0xffce73;
	const GOLD_DARK = 0xe6a64b;
	const INK = 0x151321;
	const STONE = 0x535870;

	let loadingType = $state<'start' | 'transition'>('start');
	let now = $state(performance.now());
	const started = performance.now();

	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const W = $derived(layout.width);
	const H = $derived(layout.height);
	const portrait = $derived(H > W);

	// hud/logo.png's own proportions
	const LOGO_W = 124;
	const LOGO_H = 82;
	const logoWidth = $derived(portrait ? W * 0.7 : Math.min(W * 0.34, H * 0.52));
	const logoH = $derived(logoWidth * (LOGO_H / LOGO_W));
	const logoY = $derived(H * (portrait ? 0.2 : 0.27));
	// the logo drops in and settles (whole px, two overshoots)
	const logoDrop = $derived.by(() => {
		const t = (now - started) / 1000;
		if (t > 0.9) return 0;
		const k = Math.max(0, t / 0.9);
		return Math.round(-H * 0.06 * Math.exp(-6 * k) * Math.cos(k * 9));
	});

	const V = featureTextVars('en');
	const TIPS = (['tipLines', 'tipCar', 'tipDuel', 'tipAdd', 'tipScatter', 'tipExtraLap'] as const).map((key) => gameTextEn(key, V));
	const subtitle = `${V.grid} · ${gameTextEn('loadLines', V)}  —  ${gameTextEn('introMaxWin', V)}`.toUpperCase();

	// ── the quest bar ─────────────────────────────────────────────────────────
	const barWidth = $derived(portrait ? W * 0.72 : Math.min(W * 0.4, 520));
	const barY = $derived(portrait ? H * 0.74 : H * 0.79);
	const runnerH = $derived(portrait ? 64 : Math.max(40, Math.min(58, H * 0.075)));

	let animatedProgress = $state(0);
	$effect(() => {
		const target = context.stateApp.loaded ? 100 : 80;
		const interval = setInterval(() => {
			if (animatedProgress < target) animatedProgress = Math.min(animatedProgress + 1, target);
			else clearInterval(interval);
		}, 20);
		return () => clearInterval(interval);
	});
	const done = $derived(context.stateApp.loaded && animatedProgress >= 100);
	let doneAt = 0;
	$effect(() => {
		if (done && !doneAt) doneAt = performance.now();
	});

	const TIP_MS = 3600;
	const tipIndex = $derived(Math.floor((now - started) / TIP_MS) % TIPS.length);
	const tipAlpha = $derived.by(() => {
		const p = ((now - started) % TIP_MS) / TIP_MS;
		if (p < 0.1) return p / 0.1;
		if (p > 0.9) return (1 - p) / 0.1;
		return 1;
	});

	// ── drawings ─────────────────────────────────────────────────────────────
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	const sheet = (key: string): Texture[] => {
		const list = assets[key];
		return Array.isArray(list) ? list : [];
	};
	const idleTex = (key: string, offset: number) => {
		const list = sheet(key);
		if (!list.length) return null;
		const table = castIdle(list.length);
		const len = table.holds.reduce((a, b) => a + b, 0);
		const f = (((now - started) / 1000) * CAST_BIG_FPS + offset) % len;
		return list[(table.sequence[castBigDrawingAt(table.holds, f)] ?? 0) % list.length] ?? null;
	};
	const knight = $derived(idleTex('lkKnightIdle', 0));
	const boss = $derived(idleTex('lkBossIdle', 97));
	const run = $derived.by(() => {
		const list = sheet('hhCarDrive');
		if (!list.length) return null;
		// he stops at the chest once the bar is full: his first (contact) drawing
		if (done) return list[0];
		return list[Math.floor(((now - started) / 1000) * 15) % list.length];
	});
	const chest = $derived((assets.bbKILL as Texture | undefined) ?? null);

	// figures: feet on the floor line, the standing figure (145 art px) figH tall
	const figH = $derived(portrait ? H * 0.2 : H * 0.5);
	const figFeet = $derived(portrait ? H * 0.6 : H * 0.93);
	const figX = $derived(portrait ? W * 0.24 : W * 0.17);
	const art = $derived(figH / 145);

	// chest hop + coins once loaded
	const since = $derived(doneAt ? (now - doneAt) / 1000 : -1);
	const chestHop = $derived(since < 0 ? 0 : Math.round(Math.max(0, Math.sin(Math.min(since, 0.5) * Math.PI * 2)) * runnerH * 0.25));
	const coins = $derived.by(() => {
		if (since < 0 || since > 1.4) return [];
		return Array.from({ length: 10 }, (_, i) => {
			const a = -Math.PI / 2 + (i - 4.5) * 0.24;
			const v = runnerH * (2.2 + (i % 3) * 0.5);
			const t = since;
			return { x: Math.round(Math.cos(a) * v * t), y: Math.round(Math.sin(a) * v * t + runnerH * 5 * t * t), a: Math.max(0, 1 - t / 1.4) };
		});
	});

	// the plate behind the words: subtitle, bar, LOADING n%, the tip
	const subtitleSize = $derived(portrait ? 24 : Math.max(13, Math.min(18, W * 0.013)));
	const tipSize = $derived(portrait ? 22 : Math.max(12, Math.min(16, W * 0.012)));
	const tipWrap = $derived(portrait ? W * 0.8 : barWidth + 120);
	const plate = $derived.by(() => {
		const width = Math.min(W * 0.96, barWidth + (portrait ? 80 : 150));
		const top = barY - runnerH - subtitleSize * 2.6;
		const bottom = barY + 34 + tipSize * 3.2;
		return { x: W / 2 - width / 2, y: top, width, height: bottom - top };
	});
	const PANEL_SLICE = 120;
	const panelK = $derived(Math.min(0.22, plate.height / 607));

	onMount(() => {
		let raf = 0;
		const tick = (t: number) => {
			now = t;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<FadeContainer show={loadingType === 'start'}>
	<MainContainer>
		<!-- stepped pixel vignette: four bands of ink round the edges -->
		<Graphics
			draw={(g) => {
				g.clear();
				const bands = [0.34, 0.22, 0.13, 0.07];
				for (let i = 0; i < bands.length; i++) {
					const e = (i + 1) * Math.round(Math.min(W, H) * 0.035);
					g.rect(-W, -H, W * 3, H + e).rect(-W, H - e, W * 3, H * 2);
					g.rect(-W, 0, W + e, H).rect(W - e, 0, W * 2, H);
					g.fill({ color: INK, alpha: bands[i] * 0.55 });
				}
			}}
		/>

		<!-- the boss and the knight either side of the logo, facing each other -->
		<Container>
			{#if boss}
				<BaseSprite texture={boss} roundPixels x={Math.round(W - figX)} y={Math.round(figFeet)} anchor={boss.defaultAnchor ?? { x: 0.5, y: 1 }} scale={{ x: art, y: art }} />
			{/if}
			{#if knight}
				<BaseSprite texture={knight} roundPixels x={Math.round(figX)} y={Math.round(figFeet)} anchor={knight.defaultAnchor ?? { x: 0.5, y: 1 }} scale={{ x: -art, y: art }} />
			{/if}
		</Container>

		<Sprite key="bbLogo" anchor={0.5} x={W * 0.5} y={logoY + logoDrop} width={logoWidth} height={logoH} />

		<NineSlice key="bbPanel" x={plate.x} y={plate.y} width={plate.width} height={plate.height} slice={PANEL_SLICE} k={panelK} />

		<Text
			anchor={0.5}
			x={W * 0.5}
			y={plate.y + 16 + subtitleSize * 0.7}
			text={subtitle}
			style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: subtitleSize, fill: GOLD, letterSpacing: 2, stroke: { color: INK, width: 4 } }}
		/>

		<Container x={W * 0.5} y={barY}>
			<!-- the stone track: ink channel, stone rim, gold trail behind the runner -->
			<Graphics
				draw={(g) => {
					const w = barWidth;
					const h = 12;
					g.clear();
					g.rect(-w / 2 - 3, -h / 2 - 3, w + 6, h + 6).fill({ color: 0x000000, alpha: 0.6 });
					g.rect(-w / 2, -h / 2, w, h).fill({ color: INK }).stroke({ width: 3, color: STONE });
					const fill = (w - 6) * (animatedProgress / 100);
					if (fill > 2) {
						g.rect(-w / 2 + 3, -h / 2 + 3, fill, h - 6).fill({ color: GOLD_DARK });
						g.rect(-w / 2 + 3, -h / 2 + 3, fill, 2).fill({ color: GOLD });
						// pixel studs every 24 px along the trail
						for (let x = 12; x < fill - 4; x += 24) g.rect(-w / 2 + 3 + x, -1, 3, 3).fill({ color: 0xfff0d2 });
					}
				}}
			/>
			<!-- the chest at the end of the track -->
			<Container>
				{#if chest}
					<Sprite key="bbKILL" anchor={{ x: 0.5, y: 1 }} x={Math.round(barWidth / 2 + runnerH * 0.2)} y={-4 - chestHop} width={runnerH * 1.15} height={runnerH * 1.15} />
				{/if}
			</Container>
			<Container>
				{#each coins as c, i (i)}
					<Graphics
						x={Math.round(barWidth / 2 + runnerH * 0.2 + c.x)}
						y={Math.round(-runnerH * 0.7 + c.y)}
						alpha={c.a}
						draw={(g) => {
							g.clear();
							g.rect(-3, -3, 6, 6).fill({ color: GOLD_DARK });
							g.rect(-3, -3, 3, 3).fill({ color: 0xfff0d2 });
						}}
					/>
				{/each}
			</Container>
			<!-- the knight running along it -->
			<Container>
				{#if run}
					<BaseSprite
						texture={run}
						roundPixels
						x={Math.round(-barWidth / 2 + (barWidth - runnerH * 0.6) * (animatedProgress / 100))}
						y={-5}
						anchor={run.defaultAnchor ?? { x: 0.5, y: 1 }}
						scale={{ x: -runnerH / 290, y: runnerH / 290 }}
					/>
				{/if}
			</Container>

			{#if !context.stateApp.loaded}
				<Text
					anchor={0.5}
					y={26}
					text={gameTextEn('loadProgress', { pct: Math.round(animatedProgress) }).toUpperCase()}
					style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 14, fill: PARCHMENT, letterSpacing: 2 }}
				/>
			{/if}

			<Text
				anchor={{ x: 0.5, y: 0 }}
				y={context.stateApp.loaded ? 18 : 44}
				alpha={tipAlpha}
				text={TIPS[tipIndex]}
				style={{
					fontFamily: BODY_FONT,
					fontSize: tipSize,
					fontWeight: '600',
					fill: PARCHMENT,
					align: 'center',
					wordWrap: true,
					wordWrapWidth: tipWrap,
				}}
			/>
		</Container>
	</MainContainer>
</FadeContainer>

<FadeContainer show={loadingType === 'start' && context.stateApp.loaded}>
	<PressToContinue label={gameTextEn('pressToContinue')} onpress={() => (loadingType = 'transition')} />
</FadeContainer>

<FadeContainer show={loadingType === 'transition'}>
	<TransitionAnimation oncomplete={props.onloaded} />
</FadeContainer>
