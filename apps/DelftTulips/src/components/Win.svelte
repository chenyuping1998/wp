<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { waitForTimeout } from 'utils-shared/wait';
	// Amounts are rounded before formatting. The count-up provider hands over a
	// float and the formatter passes the fraction straight through, so a rolling
	// amount read $9,289.1716 and only snapped to two decimals on the final
	// frame. Book amounts are integer minor units, so rounding is exact.
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';

	import WinCoins from './WinCoins.svelte';
	import BigWinFx from './BigWinFx.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';
	import { TITLE_FONT } from '../game/fonts';
	import PressToContinue from './PressToContinue.svelte';
	import BigWinFigure from './BigWinFigure.svelte';
	import { bigWinLayout } from '../game/bigWinLayout';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import {symbolIdleClock} from '../game/symbolIdleClock.svelte';
	import artGeometry from '../game/artGeometry.json';
	import { winLevelMap, type WinLevel } from '../game/winLevelMap';
	import { plaqueThreshold } from '../game/winTiers';

	const context = getContext();

	// Tier plaques (gen-order-1109: wave crest, waterspout, coral palace, rising dragon, golden
	// dragon). The tier name is drawn by the program, so the art stays language-neutral.
	const BANNER_KEY: Record<string, string> = {
		big: 'mgWinBannerBig',
		superwin: 'mgWinBannerSuperwin',
		mega: 'mgWinBannerMega',
		epic: 'mgWinBannerEpic',
		max: 'mgWinBannerMax',
	};
	// These are title BARS, not plates: one well, filled by the tier name, and no
	// second line. So the amount is no longer inside the plaque — it sits below it,
	// which is also why it can now be half again the size it was.
	//
	// Each tier has its own aspect ratio, because the art gets taller as the
	// ornament grows (97px at BIG, 160px at MAX). Sizing them all by WIDTH keeps
	// the bars a consistent length on screen and lets the ornate ones stand taller,
	// which is the point of them.
	const BANNER_SOURCE: Record<string, { width:number; height:number; textY:number; textHeight:number; textWidth:number }> = artGeometry.banners;
	// presentation intensity scales with the tier
	const TIER_FX: Record<string, { mult: number; glowTint: number }> = {
		big: { mult: 1, glowTint: 0x5c89d6 },
		superwin: { mult: 1.15, glowTint: 0xffd75e },
		mega: { mult: 1.3, glowTint: 0xff9a6a },
		epic: { mult: 1.5, glowTint: 0xff6a5a },
		max: { mult: 1.8, glowTint: 0xfff0b0 },
	};
	let show = $state(false);
	$effect(()=>{symbolIdleClock.bannerPaused=show;});
	onDestroy(()=>{symbolIdleClock.bannerPaused=false;});

	// 天使奧丁 §6: the plaque climbs tier by tier while the amount counts up from 0 without a
	// break. BIG, SUPER... each last 3.0 s and the count crosses into the next tier as each ends;
	// the last tier counts to the top (BIG / SUPER ~1.7 s in, MEGA and up ~2.5 s) and holds,
	// 3.0 s in all (MEGA and up 5.0 s): BIG alone ~3.1 s, to SUPER ~6.3 s, to MEGA ~11.4 s.
	// Crossing into a tier flares at the amount; its name and plaque take over 0.25 s later.
	// The count starts as the plaque lands (0.3 s).
	type Step = { level: number; from: number; to: number; start: number; countEnd: number; end: number };
	const STEP_S = 3, SWAP_S = 0.25, COUNT_START_S = 0.3, SKIP_HOLD_S = 1;
	const lastStepS = (level: number) => (level >= 8 ? 5 : 3);
	const lastCountS = (level: number) => (level >= 8 ? 2.5 : 1.7);
	const planSteps = (finalLevel: number, total: number): Step[] => {
		const levels = [6, 7, 8, 9, 10].filter((level) => level <= finalLevel);
		return levels.map((level, i) => {
			const start = i * STEP_S;
			const last = i === levels.length - 1;
			return {
				level,
				from: i === 0 ? 0 : plaqueThreshold(level),
				to: last ? total : plaqueThreshold(levels[i + 1]),
				start,
				countEnd: last ? start + lastCountS(level) : start + STEP_S,
				end: last ? start + lastStepS(level) : start + STEP_S,
			};
		});
	};

	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let steps = $state.raw<Step[]>([]);
	let elapsed = $state(0);
	let finish = () => {};
	let skipTo = -1;
	const isBigWin = $derived(winLevelData?.type === 'big');
	const stepIndex = $derived.by(() => {
		let index = 0;
		for (let i = 1; i < steps.length; i++) if (elapsed >= steps[i].start) index = i;
		return index;
	});
	// the tier on show lags the crossing by SWAP_S
	const shownIndex = $derived(stepIndex > 0 && elapsed < steps[stepIndex].start + SWAP_S ? stepIndex - 1 : stepIndex);
	const shownData = $derived(isBigWin && steps.length ? winLevelMap[steps[shownIndex].level as WinLevel] : winLevelData);
	const countUpAmount = $derived.by(() => {
		const step = steps[stepIndex];
		if (!step) return amount;
		const from = stepIndex === 0 ? Math.max(step.start, COUNT_START_S) : step.start;
		const t = Math.max(0, Math.min(1, (elapsed - from) / Math.max(0.01, step.countEnd - from)));
		// steady through the tiers it passes, easing only into the final figure
		const k = stepIndex === steps.length - 1 ? 1 - (1 - t) ** 2 : t;
		return step.from + (step.to - step.from) * k;
	});
	const countUpCompleted = $derived(steps.length > 0 && elapsed >= steps[steps.length - 1].countEnd);

	// Only the plaque's bounded entrance moves. No screen flash or camera shake.
	// Plaque entrance on each tier, steady light, rim twinkles and top-tier stone bursts.
	let fxNow = $state(-1);
	let poseFrom = $state(0);
	let fxRaf = 0;
	let twinkles = $state<{ id: number; born: number; angle: number }[]>([]);
	let nextTwinkleAt = 0;
	let nextTwinkleId = 0;
	let burstShown = $state(false);
	let nextBurstAt = 0;
	// the tier-up flare at the amount: a ball of the new tier's light and a burst of paper
	let flareKey = $state(0);
	let flareAt = $state(-10);
	let flareTint = $state(0xffffff);
	const flare = $derived(fxNow < 0 ? 1 : Math.min(1, (fxNow - flareAt) / 0.45));

	const startBannerFx = () => {
		cancelAnimationFrame(fxRaf);
		twinkles = [];
		nextTwinkleAt = 0;
		nextBurstAt = 0;
		burstShown = true;
		poseFrom = 0;
		const start = performance.now();
		const tick = (now: number) => {
			fxNow = (now - start) / 1000;
			const mult = shownData ? (TIER_FX[shownData.alias]?.mult ?? 1) : 1;
			if (fxNow >= nextTwinkleAt) {
				twinkles = [
					...twinkles.filter(({ born }) => fxNow - born < 0.7),
					{ id: nextTwinkleId++, born: fxNow, angle: Math.random() * Math.PI * 2 },
				];
				nextTwinkleAt = fxNow + (0.34 - 0.1 * mult) + Math.random() * 0.2;
			} else {
				const alive = twinkles.filter(({ born }) => fxNow - born < 0.7);
				if (alive.length !== twinkles.length) twinkles = alive;
			}
			// epic/max keep erupting while the presentation holds
			if (mult >= 1.5 && fxNow >= nextBurstAt) {
				burstShown = true;
				nextBurstAt = fxNow + 1.6;
			}
			fxRaf = requestAnimationFrame(tick);
		};
		fxRaf = requestAnimationFrame(tick);
	};
	const stopBannerFx = () => {
		cancelAnimationFrame(fxRaf);
		fxNow = -1;
		twinkles = [];
	};
	onDestroy(stopBannerFx);

	// ── full-screen scene (Stone 11-18: 「報獎也想像帥刀浪人一樣用全畫面的」, 天使奧丁 §6 每級專屬背景) ──
	// The tier's own colour over the mode's plate, the calendar stone turning behind title and amount, the
	// mode's caster raising the staff / mirror. Each tier ARRIVES: the title slams in (奧丁 In:
	// small and low, rushes up past its place, settles by 0.7 s), a flash, and from SUPER up the
	// whole scene shakes (house-rules A 「夠大時整個場景震動」).
	const SCENE_TINT: Record<string, number> = { big: 0x2c5db1, superwin: 0x3168c6, mega: 0xf2b13a, epic: 0xff7a3a, max: 0xd8324a };
	// each tier's own painted scene (天使奧丁 §6 每級專屬背景場景; art 2026-11-18-bigwin-scenes)
	const SCENE_KEY: Record<string, string> = { big: 'bigWinSceneBig', superwin: 'bigWinSceneSuper', mega: 'bigWinSceneMega', epic: 'bigWinSceneEpic', max: 'bigWinSceneMax' };
	const SHAKE: Record<string, number> = { big: 0, superwin: 6, mega: 10, epic: 13, max: 16 };
	let sceneKind = $state<'mg' | 'fg'>('mg');
	// one figure per big win (a fresh raise, the right mode), gone once the scene has faded out
	let figureKey = $state(0);
	let figureOn = $state(false);
	const easeOut = (u: number) => 1 - (1 - u) ** 3;
	/** title slam; a tier-up skips the 0.25 s hold (its flare at the amount already led it) */
	const slam = $derived.by(() => {
		if (fxNow < 0) return { s: 1, y: 0, a: 1 };
		const t = fxNow - poseFrom + (poseFrom > 0 ? 0.25 : 0);
		if (t < 0.25) return { s: 0.3 + 0.2 * (t / 0.25), y: 0.35, a: 0.6 * (t / 0.25) };
		if (t < 0.4) { const u = easeOut((t - 0.25) / 0.15); return { s: 0.5 + 0.8 * u, y: 0.35 - 0.55 * u, a: 1 }; }
		if (t < 0.58) { const u = (t - 0.4) / 0.18; return { s: 1.3 - 0.33 * u, y: -0.2 + 0.22 * u, a: 1 }; }
		if (t < 0.7) { const u = (t - 0.58) / 0.12; return { s: 0.97 + 0.03 * u, y: 0.02 * (1 - u), a: 1 }; }
		return { s: 1 + 0.012 * Math.sin((t - 0.7) * 2.4), y: 0, a: 1 };
	});
	const sinceTier = $derived(fxNow < 0 ? 9 : fxNow - poseFrom);
	/** the tier on show before the last swap: its scene stays under the new one while that fades in (0.3 s) */
	const prevAlias = $derived(isBigWin && steps.length && shownIndex > 0 ? (winLevelMap[steps[shownIndex - 1].level as WinLevel]?.alias ?? 'big') : '');
	const sceneIn = $derived(prevAlias ? Math.min(1, sinceTier / 0.3) : 1);
	const flash = $derived(sinceTier < 0.32 ? (poseFrom > 0 ? 0.42 : 0.6) * (1 - sinceTier / 0.32) : 0);
	const shake = $derived.by(() => {
		const amp = SHAKE[shownData?.alias ?? 'big'] ?? 0;
		if (!amp || poseFrom <= 0 || sinceTier > 0.45) return { x: 0, y: 0 };
		const k = amp * (1 - sinceTier / 0.45);
		return { x: Math.sin(fxNow * 97) * k, y: Math.cos(fxNow * 83) * k * 0.75 };
	});
	/** the figure slides in once, from its side (landscape: right, portrait: below), with a small overshoot */
	const figIn = $derived.by(() => {
		if (fxNow < 0) return 0;
		const u = Math.min(1, fxNow / 0.5);
		return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2;
	});

	// each new tier: the flare at the amount, then (SWAP_S later) its plaque comes in
	let lastShown = -1;
	$effect(() => {
		const index = shownIndex;
		if (!isBigWin || index === lastShown) return;
		const first = lastShown < 0;
		lastShown = index;
		if (first) return;
		poseFrom = Math.max(0, fxNow);
		context.eventEmitter.broadcast({ type: 'soundBigWinBlast', tier: Math.min(5, Math.max(1, steps[index].level - 5)) as 1 | 2 | 3 | 4 | 5 });
	});
	let lastStep = -1;
	$effect(() => {
		const index = stepIndex;
		if (!isBigWin || index === lastStep) return;
		const first = lastStep < 0;
		lastStep = index;
		if (first) return;
		const alias = winLevelMap[steps[index].level as WinLevel]?.alias ?? 'big';
		flareTint = TIER_FX[alias]?.glowTint ?? 0xffffff;
		flareAt = Math.max(0, fxNow);
		flareKey++;
	});

	const play = (total: number, data: WinLevelData) =>
		new Promise<void>((resolve) => {
			amount = total;
			winLevelData = data;
			// the scene belongs to the mode the win happened in (FG: the priestess in the sun temple)
			sceneKind = context.stateGame.gameType === 'freegame' ? 'fg' : 'mg';
			if (data.type === 'big') { figureKey++; figureOn = true; }
			lastShown = -1;
			lastStep = -1;
			skipTo = -1;
			elapsed = 0;
			steps =
				data.type === 'big'
					? planSteps(data.level, total)
					: [{ level: data.level, from: 0, to: total, start: 0, countEnd: data.presentDuration / 1000, end: data.presentDuration / 1000 + 0.2 }];
			if (data.type === 'big') startBannerFx();
			let raf = 0, last = performance.now(), done = false;
			// the count ticks while the amount runs and lands on a closing hit
			const big = data.type === 'big';
			let counting = false, landed = false;
			const countSound = () => {
				if (!big || landed) return;
				if (!counting && elapsed >= COUNT_START_S) {
					counting = true;
					context.eventEmitter.broadcast({ type: 'soundCue', cue: 'sfx_bigwin_count', loop: true });
				}
				if (elapsed >= steps[steps.length - 1].countEnd) {
					landed = true;
					context.eventEmitter.broadcast({ type: 'soundCueStop', cue: 'sfx_bigwin_count' });
					context.eventEmitter.broadcast({ type: 'soundCue', cue: 'sfx_bigwin_end' });
				}
			};
			const end = () => {
				if (done) return;
				done = true;
				if (big) context.eventEmitter.broadcast({ type: 'soundCueStop', cue: 'sfx_bigwin_count' });
				cancelAnimationFrame(raf);
				document.removeEventListener('visibilitychange', onVisibility);
				elapsed = steps[steps.length - 1].end;
				finish = () => {};
				resolve();
			};
			// a hidden tab gets no frames: settle on the final figure instead of hanging
			const onVisibility = () => {
				last = performance.now();
				if (document.hidden) end();
			};
			document.addEventListener('visibilitychange', onVisibility);
			finish = end;
			const tick = (now: number) => {
				const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
				last = now;
				elapsed = skipTo >= 0 && elapsed < skipTo ? skipTo : elapsed + dt;
				countSound();
				if (elapsed >= steps[steps.length - 1].end) end();
				else raf = requestAnimationFrame(tick);
			};
			raf = requestAnimationFrame(tick);
		});

	// a press while counting jumps to the final tier and figure and holds it a moment; a press
	// after that closes the plaque
	const press = () => {
		const final = steps[steps.length - 1];
		if (!final) return;
		if (!countUpCompleted) skipTo = Math.max(final.countEnd, final.end - SKIP_HOLD_S);
		else finish();
	};

	context.eventEmitter.subscribeOnMount({
		winShow: () => (show = true),
		winHide: async () => {
			show = false;
			const shownKey = figureKey;
			await waitForTimeout(500);
			if (figureKey === shownKey) figureOn = false;
			stopBannerFx();
		},
		winUpdate: async (emitterEvent) => {
			await play(emitterEvent.amount, emitterEvent.winLevelData);
		},
	});
</script>

<FadeContainer {show} duration={500}>
	{#if winLevelData}
		{#if isBigWin}
			{@const alias = shownData?.alias ?? 'big'}
			{@const fx = TIER_FX[alias] ?? TIER_FX.big}
			{@const tint = SCENE_TINT[alias] ?? SCENE_TINT.big}
			{@const bannerKey = BANNER_KEY[alias] ?? BANNER_KEY.big}
			{@const src = BANNER_SOURCE[alias] ?? BANNER_SOURCE.big}
			{@const canvas = context.stateLayoutDerived.canvasSizes()}
			{@const main = context.stateLayoutDerived.mainLayout()}
			{@const L = bigWinLayout(main, { x: (canvas.width / main.scale - main.width) / 2, y: (canvas.height / main.scale - main.height) / 2 }, sceneKind, src.height / src.width)}
			{@const cover = Math.max(canvas.width / 1920, canvas.height / 1080) * 1.04}
			<!-- the whole scene shakes as SUPER and up land -->
			<Container x={shake.x} y={shake.y}>
				<!-- backdrop over the whole canvas: the tier's painted scene; on a tier-up the new one fades in
				     over the old (the flash covers the swap) -->
				<Container>
					{#if prevAlias && sceneIn < 1}
						<Sprite key={SCENE_KEY[prevAlias] ?? SCENE_KEY.big} anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={1920 * cover} height={1080 * cover} />
					{/if}
				</Container>
				<Sprite key={SCENE_KEY[alias] ?? SCENE_KEY.big} anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={1920 * cover} height={1080 * cover} alpha={sceneIn} />
				<!-- a little of the tier's light over the whole scene, more at the edges: the title reads first -->
				<CanvasSizeRectangle backgroundColor={0x120a04} backgroundAlpha={0.1} />
				<MainContainer>
					<!-- the tier's light behind title and amount -->
					<Sprite key="fxGlow" anchor={0.5} x={L.cx} y={L.wheelY} width={L.wheel * 2.2} height={L.wheel * 1.7} tint={tint} blendMode="add" alpha={0.55} />
					<BigWinFx x={L.cx} y={L.wheelY} radius={L.wheel * 0.62} intensity={fx.mult} vignette={false} />
					<!-- the Delft tulip plate turning behind title and amount (Plumed Altar: the calendar stone) -->
					<Sprite key="bigWinSunwheel" anchor={0.5} x={L.cx} y={L.wheelY} width={L.wheel} height={L.wheel} rotation={fxNow * 0.05} alpha={0.5} />
					<Sprite key="bigWinSunwheel" anchor={0.5} x={L.cx} y={L.wheelY} width={L.wheel} height={L.wheel} rotation={fxNow * 0.05} blendMode="add" tint={tint} alpha={0.1 + 0.08 * Math.sin(fxNow * 2.2)} />
				</MainContainer>
				<!-- coins burst from the amount and fall BEHIND title, plate and figure: never over a digit -->
				<WinCoins emit={!countUpCompleted} levelAlias={shownData?.alias} origin={{ x: L.cx, y: L.amountY }} />
				<MainContainer>

					<!-- the mode's caster (the side cast stays behind the scene) -->
					<Container x={L.portrait ? 0 : (1 - figIn) * L.figTravel} y={L.portrait ? (1 - figIn) * L.figTravel : 0} alpha={Math.min(1, figIn * 3)}>
						{#if figureOn}
							{#key figureKey}
								<BigWinFigure kind={sceneKind} x={L.figX} y={L.figY} scale={L.figScale} />
							{/key}
						{/if}
					</Container>

					<!-- the title: tier bar + tier name (program-drawn: locales and social terms) -->
					<Container x={L.cx} y={L.titleY + slam.y * L.bh} scale={slam.s} alpha={slam.a}>
						<Sprite key="fxGlow" anchor={0.5} tint={fx.glowTint} blendMode="add" width={L.bw * 1.3} height={L.bh * 3.2} alpha={0.42} />
						<!-- the title's paper bursts erupt BEHIND the bar (a fixed layer: later pieces would land on the name) -->
						<Container>
							{#if burstShown}
								<FxBurst scale={1.7 * (L.bw / 756)} flavour="paper" oncomplete={() => (burstShown = false)} />
							{/if}
						</Container>
						<Sprite key={bannerKey} anchor={0.5} width={L.bw} height={L.bh} />
						<GoldText text={shownData?.text ?? 'BIG WIN'} fontFamily={TITLE_FONT} y={L.bh * src.textY}
							fontSize={L.bh * src.textHeight * 0.8} maxWidth={L.bw * src.textWidth * 0.86} />
						<!-- twinkles running the rim -->
						{#each twinkles as tw (tw.id)}
							{@const p = Math.min(1, (fxNow - tw.born) / 0.7)}
							<Sprite
								key="fxStar"
								anchor={0.5}
								x={Math.cos(tw.angle) * L.bw * 0.46}
								y={Math.sin(tw.angle) * L.bh * 0.46}
								rotation={p * 2}
								tint={0xffffff}
								blendMode="add"
								width={L.bh * 0.55 * Math.sin(p * Math.PI)}
								height={L.bh * 0.55 * Math.sin(p * Math.PI)}
								alpha={Math.sin(p * Math.PI)}
							/>
						{/each}
					</Container>

					<!-- the amount on the obsidian plate (a clean plate, never over the art) -->
					<Sprite key="mgUiTicker" anchor={0.5} x={L.cx} y={L.amountY} width={L.pw} height={L.ph} />
					<!-- a fixed layer for the tier-up flare and its burst: pieces created later would otherwise
					     be appended on top of the digits -->
					<Container>
						{#if flare < 1}
							<Sprite
								key="fxGlow"
								anchor={0.5}
								x={L.cx}
								y={L.amountY}
								tint={flareTint}
								blendMode="add"
								width={L.ph * (1.6 + 4.2 * flare)}
								height={L.ph * (1.6 + 4.2 * flare)}
								alpha={1 - flare}
							/>
						{/if}
						{#key flareKey}
							{#if flareKey > 0}
								<FxBurst x={L.cx} y={L.amountY} scale={1.1 * (L.bw / 756)} flavour="paper" />
							{/if}
						{/key}
					</Container>
					<!-- the digits last: the tier-up flare and its paper burst stay under them -->
					<GoldText
						x={L.cx}
						y={L.amountY}
						maxWidth={L.pw * 0.84}
						text={bookEventAmountToCountUpString(Math.round(countUpAmount), amount)}
						fontSize={L.ph * 0.56}
					/>
				</MainContainer>
			</Container>
			<!-- each tier lands with a flash -->
			{#if flash > 0}
				<Container alpha={flash}>
					<Sprite key="fxGlow" anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={canvas.width * 2.2} height={canvas.height * 2.2} tint={0xfff4dc} blendMode="add" />
				</Container>
			{/if}
			<PressToContinue x={L.pressX} y={L.pressY} onpress={press} />
		{:else}
			<MainContainer>
				<Container x={context.stateGameDerived.boardLayout().x} y={context.stateGameDerived.boardLayout().y - (context.stateLayoutDerived.layoutType() === 'portrait' ? 0 : 52)}>
					<!-- small wins: just the rolling amount over the board -->
					<GoldText
						maxWidth={context.stateLayoutDerived.canvasSizes().width /
							context.stateLayoutDerived.mainLayout().scale}
						text={bookEventAmountToCountUpString(Math.round(countUpAmount), amount)}
						fontSize={SYMBOL_SIZE}
					/>
				</Container>
			</MainContainer>
			<WinCoins emit={!countUpCompleted} levelAlias={shownData?.alias} />
			<PressToContinue position="betweenBoardAndBottom" onpress={press} />
		{/if}
	{/if}
</FadeContainer>
