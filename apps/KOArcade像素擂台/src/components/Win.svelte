<script lang="ts" module>
	export type EmitterEventWin =
		| { type: 'boardNumber'; amount: number; to: number; hold: boolean }
		| { type: 'bigWinShow'; amount: number }
		| { type: 'wincapShow'; amount: number };
</script>

<script lang="ts">
	import { BaseSprite, Container, Graphics, Sprite, Text, getContextApp } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';

	import GoldText from './GoldText.svelte';
	import WinCoins from './WinCoins.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinFigure from './WinFigure.svelte';
	import CardCast from './CardCast.svelte';
	import { heroPick } from '../game/heroPick.svelte';
	import { pushAt } from '../game/winFigureMotion';
	import Petals from './Petals.svelte';
	import FxBurst from './FxBurst.svelte';
	import { onMount } from 'svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { REF_TIMING } from '../game/refTiming';
	import { BIG_WIN_LEVELS } from '../game/constants';
	import { UI_COLORS } from '../game/palette';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';

	/**
	 * Win presentation tiers (SPEC §2.7), amounts in book units (100 = 1x):
	 *
	 *   boardNumber  10x-25x: the number counts up in the middle of the board,
	 *                ease-out, at most 1.5 s, holds 0.7 s. For >= 25x it counts
	 *                only to 25x and hands over to the big-win screen.
	 *   bigWinShow   one level per boundary: BIG (to 50x), SUPER (to 100x), MEGA
	 *                (to the total); each level 3.0 s, the number stops exactly
	 *                on the boundary before the next level; 1.0 s hold, 0.25 s
	 *                close. A tap skips to the final amount.
	 *   wincapShow   MAX WIN banner at 20,000x; the round closes after it.
	 *
	 * Each level is its own screen (SPEC §3.1): BIG = the driver, SUPER = the
	 * rival, MEGA = the driver again (1126J: their Spine rigs, CardCast, each playing win_big on its
	 * level's arrival; the 1123C stills on WinFigure only as the fallback), on win_big/super/mega_bg with the hanging
	 * wooden title plate; MAX WIN keeps the MEGA screen. The amount sits on the
	 * paper panel (hud/panel.png), never on the art; the koban shower is
	 * WinCoins. Turbo: REF_TIMING turbo values.
	 */
	const context = getContext();

	const LEVEL_TEXT = ['BIG WIN', 'SUPER WIN', 'MEGA WIN'];
	// Hero Squad: each level stands in one of the game's own scenes (camp, crystal cave, dragon's lair)
	// 12-19 KO 第 4 批 big-win stages (scene/bigwin_bg_*, 512x300): the spotlit ring for BIG / SUPER, the arena
	// in confetti for MEGA; MAX (the cap) gets the golden championship arena (scene.bg below)
	const LEVEL_BG = ['koBigWinBg1', 'koBigWinBg1', 'koBigWinBg2'];
	const BG_ART = { w: 512, h: 300 };
	// who stands on each level's screen (MAX keeps MEGA's). 1126J: the rig (CardCast) where the still stood;
	// LEVEL_PERSON / LEVEL_KIND are the fallback's still (people/driver.png, rival.png) and WinFigure's
	// motion recipe (inherited names) — what a level shows while that figure's rig is not exported
	const LEVEL_WHO = ['driver', 'rival', 'driver'] as const;
	// 1126L: a big win inside GREEN FLAG / TITLE CHASE is the rival's on every level (she is the free
	// games' figure); the base game keeps LEVEL_WHO
	const LEVEL_PERSON = ['hhDriver', 'hhRival', 'hhDriver'];
	const LEVEL_KIND = ['fox', 'butcher', 'boss'] as const;
	/** native sizes (manifest_1123.json) for aspect ratios */
	const PERSON_SIZE: Record<string, [number, number]> = { hhDriver: [405, 1024], hhRival: [402, 1024] };
	const TITLE_PLATE = { w: 910, h: 280 };

	let boardShow = $state(false);
	let boardValue = $state(0);
	let bigShow = $state(false);
	let bigValue = $state(0);
	let bigLevel = $state(0);
	let levelPunch = $state(0);
	let capShow = $state(false);
	let capValue = $state(0);
	let skip = false;

	const turbo = () => stateBet.isTurbo;
	const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));
	/** `skippable` false: a tap does not jump it to its end (a level's arrival punch, the close) */
	const animate = (ms: number, step: (p: number) => void, skippable = true) =>
		new Promise<void>((resolve) => {
			const start = performance.now();
			const frame = (now: number) => {
				const p = skip && skippable ? 1 : Math.min(1, (now - start) / Math.max(1, ms));
				step(p);
				if (p < 1) requestAnimationFrame(frame);
				else resolve();
			};
			requestAnimationFrame(frame);
		});
	const easeOut = (p: number) => 1 - (1 - p) ** 3;

	/** board centre in MainContainer units */
	const centre = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		return { x: b.x, y: b.y, w: b.width * b.scale, h: b.height * b.scale };
	});

	context.eventEmitter.subscribeOnMount({
		boardNumber: async ({ to, hold }) => {
			skip = false;
			boardShow = true;
			boardAt = clock;
			boardValue = 0;
			const count = (turbo() ? REF_TIMING.boardNumber.turboCount : REF_TIMING.boardNumber.count) * 1000;
			await animate(count, (p) => (boardValue = to * easeOut(p)));
			boardValue = to;
			if (hold) await wait((turbo() ? REF_TIMING.boardNumber.turboHold : REF_TIMING.boardNumber.hold) * 1000);
			boardShow = false;
		},
		bigWinShow: async ({ amount }) => {
			skip = false;
			bigShow = true;
			bigValue = BIG_WIN_LEVELS[0] * 100;
			const levelMs = (turbo() ? REF_TIMING.bigWin.turboLevel : REF_TIMING.bigWin.level) * 1000;
			// boundaries: 25x -> 50x -> 100x -> total; one level per stretch
			const bounds = [...BIG_WIN_LEVELS.map((x) => x * 100), Infinity];
			// the level the total ends on (BIG 0, SUPER 1, MEGA 2)
			let last = 0;
			while (last < 2 && amount > bounds[last + 1]) last++;
			const arrive = (level: number) => {
				bigLevel = level;
				levelAt = clock;
				burstKey += 1;
				animate(380, (p) => (levelPunch = p), false);
				context.eventEmitter.broadcast({ type: 'soundOnce', name: level === 0 ? 'sfx_winlevel_big' : level === 1 ? 'sfx_winlevel_superwin' : 'sfx_winlevel_mega' });
			};
			// 1126K: a tap (skip) jumps straight to the last level — that level's card and sting only. It used
			// to run the remaining levels one frame each: SUPER flashed for a frame and the SUPER and MEGA
			// stings started 31 ms apart.
			let skipped = false;
			for (let level = 0; ; level++) {
				arrive(level);
				const from = bounds[level];
				const to = Math.min(amount, bounds[level + 1]);
				await animate(levelMs, (p) => (bigValue = from + (to - from) * p));
				bigValue = to;
				if (level >= last) break;
				if (skip) {
					arrive(last);
					skipped = true;
					break;
				}
			}
			bigValue = amount;
			// after a skip the last card still lands (its punch runs 380 ms) before the 0.25 s close
			await wait(skip ? (skipped ? 450 : 300) : (turbo() ? REF_TIMING.bigWin.turboHold : REF_TIMING.bigWin.hold) * 1000);
			await animate(REF_TIMING.bigWin.close * 1000, (p) => (levelPunch = 1 + p), false);
			bigShow = false;
			levelPunch = 0;
		},
		wincapShow: async ({ amount }) => {
			skip = false;
			capShow = true;
			capValue = amount;
			levelAt = clock;
			burstKey += 1;
			animate(380, (p) => (levelPunch = p));
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_max' });
			await wait(3000);
			capShow = false;
			levelPunch = 0;
		},
	});

	/** the big-win scene's geometry, for the level on screen. Landscape: the
	 *  figure stands in the left third, the title plate and the amount panel
	 *  share the right two thirds (never over the figure). Portrait: title and
	 *  amount in the upper half, the figure below them. */
	// 12-12: the amount sits on the crowned, laurelled plate (heroSquad/hud/win_plate.png, batch 4) instead of the
	// plain maroon panel, where ink numerals on dark maroon hardly read; gold numerals on the plate's field now.
	// FIELD = the maroon field inside the plate (measured on the 604 x 432 art: x 96..503, y 124..243).
	const PANEL = { w: 151, h: 108 };
	// 12-19 KO big_win_plate.png 151x108: the navy window is x 13..138, y 37..71 (centred)
	const FIELD = { w: 125 / 151, h: 34 / 108, dy: 0 };
	const scene = $derived.by(() => {
		const level = capShow ? 2 : bigLevel;
		const canvas = context.stateLayoutDerived.canvasSizes();
		const main = context.stateLayoutDerived.mainLayout();
		const inFeature = stateGame.gameType === 'freegame';
		const person = inFeature ? 'hhRival' : LEVEL_PERSON[level];
		const who = inFeature ? ('rival' as const) : LEVEL_WHO[level];
		const portrait = main.width < main.height;
		const aspect = PERSON_SIZE[person][0] / PERSON_SIZE[person][1];
		const ph = portrait ? Math.min(main.height * 0.46, (main.width * 0.8) / aspect) : Math.min(main.height * 0.92, (main.width * 0.31) / aspect);
		const pw = ph * aspect;
		const plateW = portrait ? main.width * 0.86 : Math.min(main.width * 0.5, main.height * 1.05);
		const plateH = (plateW * TITLE_PLATE.h) / TITLE_PLATE.w;
		const panelW = plateW * (portrait ? 0.8 : 0.72);
		const panelH = (panelW * PANEL.h) / PANEL.w;
		const cx = portrait ? main.width / 2 : main.width * (2 / 3);
		const titleY = portrait ? main.height * 0.16 : main.height * 0.3;
		return {
			level,
			bg: capShow ? 'koBigWinBg3' : LEVEL_BG[level],
			canvas,
			cover: Math.max(canvas.width / BG_ART.w, canvas.height / BG_ART.h),
			person,
			who,
			pw,
			ph,
			px: portrait ? main.width / 2 : main.width / 6,
			py: main.height + 10,
			cx,
			titleY,
			plateW,
			plateH,
			panelW,
			panelH,
			// the crown tucks up under the title a little (it is part of the plate, not the field)
			panelY: titleY + plateH * 0.5 + panelH * 0.4,
		};
	});
	/** BIG: ink letters with a thin cream edge; SUPER / MEGA / MAX: racing blue with an ink edge (red is reserved, palette.ts) */
	const titleStyle = $derived.by(() => {
		const hot = capShow || bigLevel >= 1;
		return {
			fontFamily: TITLE_FONT,
			fontWeight: TITLE_FONT_WEIGHT,
			fontSize: scene.plateW * 0.1,
			letterSpacing: 4,
			fill: hot ? UI_COLORS.indigo : UI_COLORS.ink,
			stroke: { color: hot ? UI_COLORS.ink : UI_COLORS.paper, width: hot ? scene.plateW * 0.008 : scene.plateW * 0.006, join: 'round' as const },
		};
	});

	// ── review 2026-11-18 ("Poor animations", "Low quality assets") ─────────────
	// Each level now ARRIVES: a white flash and a shake, the figure slides in from
	// its side with an overshoot, light rays turn behind the title, the title
	// swings on its ropes, the amount panel pulses, petals drift through. The
	// title is the painted wordmark (art/2026-11-18-review-fix r8-r11) once it is
	// loaded; the plate + font is only the fallback.
	let clock = $state(0);
	let levelAt = $state(0);
	let burstKey = $state(0);
	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const f = (now: number) => {
			clock += Math.min(0.05, (now - last) / 1000);
			last = now;
			raf = requestAnimationFrame(f);
		};
		raf = requestAnimationFrame(f);
		return () => cancelAnimationFrame(raf);
	});
	const sinceLevel = $derived(clock - levelAt);

	// 12-19 KO: confetti (design/build_ko_fx.py) replaces Hero Squad's fireworks below. Was: 12-11 fireworks over the big-win screen (pixelfx firework-burst in the heroes' gold / mage violet / archer
	// green, design/build_hero_fx.py): rockets burst one after another in the sky band left and right of the title,
	// more of them each level (BIG 1, SUPER 2, MEGA / MAX 3 in the air), whole art pixels at any screen size
	const fwApp = getContextApp();
	const fwSheets = (['confetti_a', 'confetti_b', 'confetti_c'] as const).map(
		(k) => (((fwApp.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[`kofx_${k}`] as Texture[] | undefined) ?? [],
	);
	const FW_CYCLE = 1.8;
	const fireworks = $derived.by(() => {
		if (!(bigShow || capShow) || !fwSheets[0].length) return [];
		const lanes = capShow ? 3 : bigLevel + 1;
		const { width, height } = scene.canvas;
		const k = Math.max(2, Math.round((height * 0.3) / 88));
		const out: { id: string; tex: Texture; x: number; y: number; k: number }[] = [];
		for (let lane = 0; lane < lanes; lane++) {
			// each lane fires every FW_CYCLE s (a burst runs ~1.7 s), the lanes staggered evenly
			const t = clock + (lane * FW_CYCLE) / lanes;
			const n = Math.floor(t / FW_CYCLE) * lanes + lane;
			const age = t % FW_CYCLE;
			const frames = fwSheets[n % 3].length ? fwSheets[n % 3] : fwSheets[0];
			const f = Math.floor(age * 15);
			if (f >= frames.length) continue;
			// golden-ratio scatter over the top 55 % of the screen, alternating sides of the title
			const r = (n * 0.618034) % 1;
			const side = n % 2 === 0 ? r * 0.38 : 0.62 + r * 0.38;
			out.push({ id: `${lane}`, tex: frames[f], x: Math.round(width * side), y: Math.round(height * (0.18 + ((n * 0.381966) % 1) * 0.32)), k });
		}
		return out;
	});
	let boardAt = $state(0);
	const boardPop = $derived.by(() => {
		const t = clock - boardAt;
		if (t < 0.3) return 0.6 + 0.4 * (1 + 2.4 * (t / 0.3 - 1) ** 3 + 1.4 * (t / 0.3 - 1) ** 2);
		return 1 + 0.025 * Math.sin(t * 11);
	});
	const levelFlash = $derived(sinceLevel < 0.3 ? 0.55 * (1 - sinceLevel / 0.3) : 0);
	const levelShake = $derived(sinceLevel < 0.45 ? 1 - sinceLevel / 0.45 : 0);
	const figureIn = $derived(Math.min(1, sinceLevel / 0.45));
	const figureDx = $derived(-(1 - (1 + 2.2 * (figureIn - 1) ** 3 + 1.2 * (figureIn - 1) ** 2)) * 420);
	const panelPulse = $derived(sinceLevel < 0.35 ? 1 + 0.18 * Math.sin((sinceLevel / 0.35) * Math.PI) : 1 + 0.015 * Math.sin(clock * 5));
	const TITLE_ART = ['bbTitleBig', 'bbTitleSuper', 'bbTitleMega'];
	const titleArtKey = $derived(capShow ? 'bbTitleMax' : TITLE_ART[bigLevel]);
	const loaded = $derived((context.stateApp.loadedAssets ?? {}) as Record<string, unknown>);
	const hasTitleArt = $derived(!!loaded[titleArtKey]);
	const RAYS = 14;
	const RAY_INDEX = Array.from({ length: RAYS }, (_, n) => n);

	const slam = (p: number) => (p <= 0 ? 0 : p >= 1 ? 1 : 1 + 0.6 * (1 - p) ** 2 * Math.cos(p * 3.2));
	const closing = $derived(levelPunch > 1 ? levelPunch - 1 : 0);
</script>

<!-- 10x-25x: the number in the middle of the board, on its own ink plate -->
{#if boardShow}
	<MainContainer>
		<!-- review 2026-11-18: the painted gold tag (hud/tag_plate.png) instead of a
		     code-drawn dark plate; it pops in and the figures beat while counting -->
		<Container x={centre.x} y={centre.y} scale={boardPop}>
			<Sprite key="fxGlow" anchor={0.5} width={centre.w * 0.75} height={centre.h * 0.42} tint={0xf2c45a} alpha={0.45} blendMode="add" />
			<Sprite key="bbTagPlate" anchor={0.5} width={centre.w * 0.5} height={(centre.w * 0.5 * 132) / 384} />
			<GoldText
				variant="ink"
				text={bookEventAmountToCurrencyString(Math.round(boardValue))}
				fontSize={centre.h * 0.1}
				maxWidth={centre.w * 0.4}
				fill={UI_COLORS.ink}
				fontFamily={DISPLAY_FONT}
				fontWeight={DISPLAY_FONT_WEIGHT}
			/>
		</Container>
	</MainContainer>
{/if}

<!-- >= 25x: the big-win screen, one scene per level -->
{#if bigShow || capShow}
	<Container alpha={1 - closing}>
		<Sprite key={scene.bg} anchor={0.5} x={scene.canvas.width / 2} y={scene.canvas.height / 2} width={BG_ART.w * scene.cover} height={BG_ART.h * scene.cover} roundPixels />
	</Container>
	<WinCoins />
	<!-- petals behind the figure, title and amount: they never cross a number -->
	<Petals active={bigShow || capShow} count={16} />
	<Container alpha={1 - closing}>
		{#each fireworks as fw (fw.id)}
			<BaseSprite texture={fw.tex} x={fw.x} y={fw.y} anchor={0.5} scale={fw.k} roundPixels />
		{/each}
	</Container>
	<MainContainer>
		<!-- the whole scene shakes on each level's arrival -->
		<Container
			x={levelShake ? Math.sin(clock * 95) * 16 * levelShake : 0}
			y={levelShake ? Math.cos(clock * 81) * 12 * levelShake : 0}
		>
		<Container alpha={1 - closing}>
			<!-- the figure arrives with its level and moves all through it: 1126J its rig plays win_big on
			     the level's arrival (burstKey) and then idles, with the same slow push-in from the soles
			     (winFigureMotion.pushAt) and the same feet, height and facing as the still; until a
			     figure's rig is exported its level keeps WinFigure (the still warped: sway, breath, head;
			     H25 2026-11-17). The figure is re-keyed per person: BIG -> SUPER -> MEGA always changes. -->
			{#key scene.person}
				<Container x={scene.px + figureDx} y={scene.py + (1 - Math.min(1, levelPunch)) * 80}>
					<CardCast who={scene.who} hero={heroPick.hero} height={scene.ph * pushAt(sinceLevel)} act={{ clip: 'win_big', seq: burstKey }} again={0.9}>
						{#snippet fallback()}
							<WinFigure key={scene.person} kind={LEVEL_KIND[scene.level]} x={0} y={0} width={scene.pw} height={scene.ph} />
						{/snippet}
					</CardCast>
				</Container>
			{/key}
		</Container>
		<Container alpha={1 - closing}>
			<!-- light rays turning behind the title (soft streaks, additive, tier-tinted) -->
			<Container x={scene.cx} y={scene.titleY} rotation={clock * 0.18}>
				{#each RAY_INDEX as ray (ray)}
					<Sprite
						key="fxStreak"
						anchor={{ x: 0.5, y: 1 }}
						rotation={(ray / RAYS) * Math.PI * 2}
						width={scene.plateW * 0.2}
						height={scene.plateW * (0.85 + 0.15 * Math.sin(clock * 1.7 + ray))}
						tint={capShow || bigLevel === 2 ? 0xe8922e : bigLevel === 1 ? 0xe9b440 : 0xf0c860}
						alpha={(0.42 + 0.14 * Math.sin(clock * 2.3 + ray * 1.7)) * Math.min(1, sinceLevel / 0.25 + 0.3)}
					/>
				{/each}
			</Container>
			<!-- the title: painted wordmark when delivered (12-12: it slams and breathes but never turns — a rotated
			     pixel sprite goes jagged) -->
			<Container
				x={scene.cx}
				y={scene.titleY}
				scale={slam(Math.min(1, levelPunch)) * (1 + 0.02 * Math.sin(clock * 2.4))}
			>
				{#if hasTitleArt}
					<Sprite key={titleArtKey} anchor={0.5} width={scene.plateW * 1.12} height={(scene.plateW * 1.12 * 64) / 150} roundPixels />
				{:else}
					<Sprite key="bbWinTitlePlate" anchor={0.5} width={scene.plateW} height={scene.plateH} />
					<Text anchor={0.5} y={scene.plateH * 0.12} text={capShow ? 'MAX WIN' : LEVEL_TEXT[bigLevel]} style={titleStyle} />
				{/if}
				{#key burstKey}
					<FxBurst scale={1.8} />
				{/key}
			</Container>
			<!-- the amount on the crowned plate (hud/win_plate.png), gold numerals on its field -->
			<Container x={scene.cx} y={scene.panelY} scale={panelPulse}>
				<Sprite key="hsWinPlate" anchor={0.5} width={scene.panelW} height={scene.panelH} roundPixels />
				<GoldText
					y={scene.panelH * FIELD.dy}
					text={bookEventAmountToCurrencyString(Math.round(capShow ? capValue : bigValue))}
					fontSize={scene.panelH * FIELD.h * 0.66}
					maxWidth={scene.panelW * FIELD.w * 0.9}
					fontFamily={DISPLAY_FONT}
					fontWeight={DISPLAY_FONT_WEIGHT}
				/>
			</Container>
		</Container>
		</Container>
	</MainContainer>
	{#if levelFlash > 0}
		<Container alpha={levelFlash}>
			<Sprite key="fxGlow" anchor={0.5} x={scene.canvas.width / 2} y={scene.canvas.height / 2} width={scene.canvas.width * 2.2} height={scene.canvas.height * 2.2} tint={0xfff6e0} blendMode="add" />
		</Container>
	{/if}
	<PressToContinue showLabel={false} tone="light" onpress={() => (skip = true)} />
{/if}
