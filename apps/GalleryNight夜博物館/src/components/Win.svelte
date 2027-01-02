<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		/** slamAt: the beat the banner lands on (performance.now ms); its plate falls just before it */
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData; slamAt?: number };
</script>

<script lang="ts">
	import { flashScene } from '../game/boardKick.svelte';
	import { waveBoard } from '../game/boardWave.svelte';
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { FadeContainer, WinCountUpProvider } from 'components-pixi';
	import { waitForResolve, waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';
	import { OnMount } from 'components-shared';

	import WinCoins from './WinCoins.svelte';
	import BigWinFx from './BigWinFx.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { HUD_ART } from '../game/assetsHud';
	import { canvasLine, gameText } from '../game/i18nText';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { moment, musicClock } from '../game/musicClock';
	import { WIN_PLATE_FALL_S } from '../game/refTiming';
	import { winLevelMap } from '../game/winLevelMap';
	import type { SoundEffectName } from '../game/sound';
	import symbolManifest from '../game/artBriefSymbols.json';

	const context = getContext();

	// Tier words, set at runtime on the blank title plate (no lettering in art).
	const TIER_TEXT: Record<string, Parameters<typeof gameText>[0]> = {
		big: 'winBig',
		superwin: 'winSuper',
		mega: 'winMega',
		epic: 'winEpic',
		max: 'winMax',
	};
	// Presentation intensity per tier: more motes, a bigger slam.
	const TIER_FX: Record<string, { mult: number }> = {
		big: { mult: 1 },
		superwin: { mult: 1.15 },
		mega: { mult: 1.3 },
		epic: { mult: 1.5 },
		max: { mult: 1.8 },
	};

	// The text block over the scene, in canvas px: the title plate, and under
	// it the amount on its own dark plaque (ui-fs-counter-b). The plaque is not
	// decoration: the halls are drawn with props inside the art's nominal
	// text-safe zone (MEGA's flask on its pedestal sits right where the amount
	// falls), so the number gets a ground of its own on every tier (house rule
	// E1). Sized from that zone (layout/win.json: 960 of 1920 wide), never wider
	// than the canvas allows in portrait.
	const textBlock = $derived.by(() => {
		const canvas = context.stateLayoutDerived.canvasSizes();
		const sc = Math.max(canvas.width / 1920, canvas.height / 1080);
		const textW = Math.min(960 * sc * 0.92, canvas.width * 0.9);
		const plateW = textW * 0.82;
		const plateH = (plateW * HUD_ART.titlePlate.h) / HUD_ART.titlePlate.w;
		const plaqueW = textW * 0.74;
		const plaqueH = (plaqueW * HUD_ART.fsCounter.h) / HUD_ART.fsCounter.w;
		const gap = plateH * 0.04;
		const total = plateH + gap + plaqueH;
		return {
			x: canvas.width / 2,
			y: canvas.height / 2,
			textW,
			plateW,
			plateH,
			plaqueW,
			plaqueH,
			amountFont: plaqueH * HUD_ART.fsCounter.fieldH * 0.66,
			plateY: -total / 2 + plateH / 2,
			amountY: -total / 2 + plateH + gap + plaqueH / 2,
			halfHeight: total / 2 + 8,
		};
	});

	// ── the climb (2026-11-24): a big win no longer opens on its final tier. The banner
	// starts at BIG and steps up SUPER → MEGA → EPIC while the amount counts, each step
	// two beats of the BGM after the last (game/musicClock.ts; 1.2 s without sampled
	// music), with its own slam, flash, burst and tier sound; MAX lands when the count
	// does. The number shown is bent so it passes each tier's floor (25 / 50 / 100 /
	// 200x) exactly as the word changes, and still ends on the paid amount.
	const CLIMB = ['big', 'superwin', 'mega', 'epic'];
	const FLOOR: Record<string, number> = { big: 0, superwin: 50, mega: 100, epic: 200 };
	const ALIAS_LEVEL: Record<string, number> = { big: 2, superwin: 3, mega: 4, epic: 5, max: 6 };
	// 12-25 (user: tighter on the beat): the count starts HOLD_MS after the slam, and the steps were counted from
	// there, so every tier after the first came 90 ms behind its beat. They are counted from the slam now, and the
	// total stands on a beat too.
	const HOLD_MS = 90;
	type Climb = { tiers: string[]; knots: number[]; duration: number; toMax: boolean };
	let climb = $state<Climb>({ tiers: ['big'], knots: [0], duration: 0, toMax: false });
	const planClimb = (data: WinLevelData): Climb => {
		const toMax = data.alias === 'max';
		const top = CLIMB.indexOf(toMax ? 'epic' : data.alias);
		const tiers = top < 0 ? [data.alias] : CLIMB.slice(0, top + 1);
		const beat = musicClock.beat();
		const seg = beat ? beat * 2 : 1.2;
		const steps = tiers.length - 1 + (toMax ? 1 : 0);
		const least = steps ? Math.max(data.presentDuration, (steps + 1) * seg * 1000) : data.presentDuration;
		// whole beats (BIG alone: a bar of the base tune, four beats of the free games')
		const end = beat ? Math.round(least / (beat * 1000)) * beat * 1000 : least;
		const duration = end - HOLD_MS;
		// the share of the count at which each tier takes over (half a frame early: a step shows on the next frame)
		const knots = tiers.map((_, k) => (k ? (k * seg * 1000 - HOLD_MS - 8) / duration : 0));
		return { tiers, knots, duration, toMax };
	};
	/**
	 * 12-25: two notes lead from each step into the next, on the last two thirds of the beat before it: da-da-DUM, the
	 * same figure the reels stop in, a step higher each time, and once more into the total. (Nothing to lead into
	 * without the music's own time.) The coins under the count grow with the tiers.
	 */
	const PICKUP_NOTES = [[-5, 0], [0, 3], [3, 7], [7, 10], [10, 12]];
	let slamAt = 0;
	let counting = false;
	let bannerRun = 0;
	const leadOn = (index: number) => {
		if (!counting) return;
		context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop', gain: 0.72 + 0.1 * index });
		const beat = musicClock.beat();
		if (!beat) return;
		const next = index + 1 < climb.tiers.length ? (index + 1) * beat * 2 : (climb.duration + HOLD_MS) / 1000;
		const left = next - (performance.now() - slamAt) / 1000;
		[2 / 3, 1 / 3].forEach((before, i) => {
			const delay = left - before * beat;
			if (delay < 0) return;
			context.eventEmitter.broadcast({
				type: 'soundOnce', name: 'sfx_count_pickup', delay,
				gain: (0.8 + 0.25 * i) * (0.85 + 0.05 * index), rate: 2 ** (PICKUP_NOTES[Math.min(index, PICKUP_NOTES.length - 1)][i] / 12),
			});
		});
	};
	/** where the count is (0..1 of the paid amount) → the tier on the banner and the number to show */
	const climbAt = (p: number, paid: number) => {
		const { tiers, knots, toMax } = climb;
		let k = 0;
		while (k + 1 < tiers.length && p >= knots[k + 1]) k++;
		const from = FLOOR[tiers[k]] * 100;
		const to = k + 1 < tiers.length ? FLOOR[tiers[k + 1]] * 100 : paid;
		const end = k + 1 < tiers.length ? knots[k + 1] : 1;
		const u = end > knots[k] ? Math.min(1, (p - knots[k]) / (end - knots[k])) : 1;
		const shown = p >= 1 ? paid : Math.min(paid, from + (to - from) * u);
		const alias = toMax && p >= 1 ? 'max' : tiers[k];
		return { alias, shown, index: toMax && p >= 1 ? tiers.length : k };
	};
	// each step up: the slam, lighter than the opening one, and that tier's sound
	let tierAt = $state(-1);
	const onTier = (alias: string) => {
		startImpact(0.55);
		startShake();
		burstShown = true;
		tierAt = fxNow;
		const sfx = winLevelMap[ALIAS_LEVEL[alias] as keyof typeof winLevelMap]?.sound?.sfx;
		if (sfx) context.eventEmitter.broadcast({ type: 'soundOnce', name: sfx as SoundEffectName });
		const index = climb.tiers.indexOf(alias);
		if (index > 0) leadOn(index);
	};

	let show = $state(false);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let oncomplete = $state(() => {});
	let onCountUpComplete = $state(() => {});
 let countWasSkipped=$state(false);

	// camera shake as the presentation slams in
	// Both run on the display's own frame clock. They were setInterval(16), which
	// drifts against the refresh — on a 120 Hz screen every other frame repeated
	// the last offset and the shake stuttered instead of decaying.
	const onFrames = (ms: number, step: (p: number) => void) => {
		const start = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			const p = Math.min(1, (now - start) / ms);
			step(p);
			if (p < 1) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	};

	let shake = $state({ x: 0, y: 0 });
	let stopShake = () => {};
	const startShake = () => {
		stopShake();
		stopShake = onFrames(700, (p) => {
			const amp = 11 * (1 - p) ** 2;
			// 11-27: each game its own hit — spray a cartoon jitter, gallery no jolt at all (a hung picture
			// sways, it does not rattle), fjord a heavy vertical thud that rings out
			shake =
				p >= 1
					? { x: 0, y: 0 }
					: BANNER_THEME === 'gallery'
						? { x: 0, y: 0 }
						: BANNER_THEME === 'fjord'
							? { x: 0, y: 1.3 * amp * Math.sin(p * 38) }
							: { x: (Math.random() - 0.5) * 2 * amp, y: (Math.random() - 0.5) * 2 * amp };
		});
	};

	// hit-stop impact frame: white flash + scale punch on the slam-in
	let flash = $state(0);
	let punch = $state(1);
	let stopImpact = () => {};
	const startImpact = (strength = 1) => {
		stopImpact();
		// the room behind the board answers each tier's slam (boardKick.flashScene, round 20)
		flashScene(1.2 * strength);
		// and the symbols dance to it (boardWave, 11-27)
		waveBoard(Math.min(1, 0.55 + 0.35 * strength));
		// and the board takes the hit: the housing recoils on each tier's slam (round 47)
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: Math.min(1, 0.7 * strength) });
		// the figure answers each slam with a nod over its cheer (castSpine43 react layer, additive)
		context.stateGame.castImpulse = { kind: 'nod', seq: context.stateGame.castImpulse.seq + 1 };
		stopImpact = onFrames(280, (p) => {
			flash = p >= 1 ? 0 : Math.max(0, 0.8 * strength * (1 - p * 1.4));
			punch = p >= 1 ? 1 : 1 + 0.14 * (1 - p) ** 2;
		});
	};

	// 10x rung (winLevelMap withTenXRung): there is no banner to slam in, so the
	// count itself has to land. A small scale pop as the number stops, without
	// the big-win flash and shake.
	const startLandPop = () => {
		stopImpact();
		stopImpact = onFrames(260, (p) => {
			punch = p >= 1 ? 1 : 1 + 0.12 * Math.sin(Math.PI * p);
		});
	};


	// ── scene clock: drives the hall's fade / FG slide / motes (BigWinFx), the
	// title plate's entrance overshoot, and repeating bursts on the top tiers ──
	let fxNow = $state(-1);
	let fxRaf = 0;
	let burstShown = $state(false);
	let nextBurstAt = 0;
	/** seconds from the banner's first frame to its slam (12-25): the scene closes in and the plate falls over them */
	let landS = 0;

	const startBannerFx = (lead: number) => {
		cancelAnimationFrame(fxRaf);
		landS = lead;
		nextBurstAt = lead;
		const start = performance.now();
		const tick = (now: number) => {
			fxNow = (now - start) / 1000;
			const mult = winLevelData ? (TIER_FX[winLevelData?.alias ?? 'big']?.mult ?? 1) : 1;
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
		stopShake();
		stopImpact();
		// a pop or slam cut short must not leave the next win scaled or flashed
		shake = { x: 0, y: 0 };
		punch = 1;
		flash = 0;
		fxNow = -1;
	};
	onDestroy(stopBannerFx);

	// The title plate's entrance and its pop on each tier step — 2026-11-27 (user: keep improving; no two games
	// the same effect): one overshoot zoom in all three games until now. Each game hangs its plate its own way:
	//   spray    a sticker slapped on the wall: flies in big and turned, slams flat (squash), springs back,
	//            wobbles; a tier step re-slaps it with a small turn
	//   gallery  a painting hung: lowered from above on its top edge, swinging on the nail and settling; a tier
	//            step sets it swinging again
	//   fjord    a carved plank dropped: falls fast and heavy, lands with a squash and a small rebound, no turn;
	//            a tier step thumps it down again
	const BANNER_THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const keyAt = (keys: number[][], u: number) => {
		if (u <= keys[0][0]) return keys[0][1];
		for (let i = 1; i < keys.length; i++) {
			const [a, x] = keys[i - 1];
			const [b, y] = keys[i];
			if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
		}
		return keys[keys.length - 1][1];
	};
	const bannerPose = $derived.by(() => {
		const rest = { scale: 1, sx: 1, sy: 1, rot: 0, dx: 0, dy: 0 };
		if (fxNow < 0) return rest;
		const t = BANNER_THEME === 'gallery' ? fxNow - (landS - WIN_PLATE_FALL_S) : fxNow - 0.12;
		if (t < 0) return { ...rest, scale: 0 };
		const since = tierAt >= 0 ? fxNow - tierAt : 9;
		const breath = 1 + 0.012 * Math.sin(t * 3.2);
		const H = textBlock.plateH;
		if (BANNER_THEME === 'gallery') {
			// a painting dropped onto its nail: 12-25 it falls (it used to ease in), is caught on the slam's beat, the
			// wire gives a little and takes it back up, and it swings out. A tier step jolts it on the nail again.
			const u = Math.min(1, t / WIN_PLATE_FALL_S);
			const swingT = since < 1.6 ? since : t - WIN_PLATE_FALL_S;
			const first = since >= 1.6;
			const r = swingT > 0 ? (first ? 0.11 : 0.085) * Math.exp(-2.6 * swingT) * Math.sin(swingT * 7.5) : 0;
			const give = swingT > 0 ? (first ? 0.16 : 0.09) * Math.exp(-9 * swingT) * Math.sin(swingT * 26) : 0;
			const py = -H / 2;
			return { scale: breath, sx: 1, sy: 1, rot: r, dx: py * Math.sin(r), dy: -(1 - u * u) * H * 3.2 + give * H + py * (1 - Math.cos(r)) };
		}
		if (BANNER_THEME === 'fjord') {
			// falls (ease-in), lands with a squash and a little rebound, rigid
			const fall = Math.min(1, t / 0.24);
			const land = t - 0.24;
			const thud = (u: number) => keyAt([[0, 0], [0.05, 1], [0.14, -0.35], [0.26, 0.12], [0.38, 0]], u);
			const k = land >= 0 ? thud(land) : 0;
			const kt = since < 0.38 ? thud(since) : 0;
			const sq = Math.max(k, kt);
			return { scale: breath, sx: 1 + 0.06 * sq, sy: 1 - 0.1 * sq, rot: 0, dx: 0, dy: -(1 - fall * fall) * H * 3 + H * 0.05 * sq };
		}
		// spray: slapped on — big and turned, squash flat, spring back, wobble
		const k = keyAt([[0, 1.9], [0.16, 0.92], [0.26, 1.06], [0.36, 0.98], [0.46, 1]], t);
		const sq = keyAt([[0, 0], [0.14, 0], [0.18, 1], [0.28, -0.4], [0.4, 0.15], [0.5, 0]], t);
		const slap = since < 0.4 ? keyAt([[0, 0], [0.06, 1], [0.16, -0.4], [0.28, 0.15], [0.4, 0]], since) : 0;
		const turn = t < 0.16 ? -0.32 * (1 - t / 0.16) : 0.05 * Math.sin((t - 0.16) * 18) * Math.exp(-(t - 0.16) * 5);
		return { scale: k * breath * (1 + 0.12 * Math.max(0, slap)), sx: 1 + 0.12 * (sq + slap), sy: 1 - 0.16 * (sq + slap), rot: turn + 0.04 * slap, dx: 0, dy: 0 };
	});

	context.eventEmitter.subscribeOnMount({
		winShow: () => {
			show = true;
			// Tell the board a full-screen celebration is up, so its win-volley
			// dim stands down for the duration — see stateGame.winCelebrationShow.
			stateGame.winCelebrationShow = true;
		},
		winHide: () => {
			show = false;
			counting = false;
			bannerRun += 1;
			stateGame.winCelebrationShow = false;
			stopBannerFx();
		},
		winUpdate: async (emitterEvent) => {
			countWasSkipped=false;
            amount = emitterEvent.amount;
			winLevelData = emitterEvent.winLevelData;
			climb = planClimb(emitterEvent.winLevelData);
			tierAt = -1;
			slamAt = emitterEvent.slamAt ?? performance.now();
			if (emitterEvent.winLevelData.type === 'big') {
				const lead = Math.max(0, (slamAt - performance.now()) / 1000);
				startBannerFx(lead);
				const run = ++bannerRun;
				void moment(slamAt).then((left) => {
					if (run !== bannerRun || !show) return;
					burstShown = true;
					startShake();
					startImpact();
					context.eventEmitter.broadcast({ type: 'soundOnce', name: winLevelMap[2].sound?.sfx as SoundEffectName, delay: left });
					// 11-28: the plate lands with its game's sound (Lumina: a sticker's slap / a hung frame's creak / the anvil)
					context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_theme_banner', delay: left + (BANNER_THEME === 'fjord' ? 0.36 : BANNER_THEME === 'gallery' ? 0 : 0.28) });
					counting = true;
					leadOn(0);
				});
			}
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<!-- in by the slam: it opens WIN_PLATE_FALL_S before it -->
<FadeContainer {show} duration={show ? 260 : 400}>
	{#if winLevelData}
		{@const isBigWin = winLevelData.type === 'big'}
		{@const duration = isBigWin ? climb.duration : winLevelData.presentDuration}
		<WinCountUpProvider {amount} {duration} oncomplete={() => {counting=false;context.eventEmitter.broadcast({type:"soundCountUpEnd",skipped:countWasSkipped,land:isBigWin&&!climb.toMax});onCountUpComplete();}}>
			{#snippet children({ countUpAmount, startCountUp, finishCountUp, countUpCompleted })}
				<OnMount
					onmount={async () => {
						// impact hold: freeze a few frames under the white flash before
						// the numbers start rolling
						if (isBigWin) await moment(slamAt + HOLD_MS);
						await startCountUp();
						// the 10x rung counts (duration > 0) and lands on a pop
						const isCountUp = !isBigWin && duration > 0;
						if (isCountUp) startLandPop();
						await waitForTimeout(isBigWin ? 1300 : isCountUp ? 500 : 300);
						oncomplete();
					}}
				/>

				{#if isBigWin}
					{@const step = climbAt(amount > 0 ? countUpAmount / amount : 1, amount)}
					{@const alias = step.alias}
					{#key step.index}
						<OnMount onmount={() => { if (step.index > 0) onTier(step.alias); }} />
					{/key}
					{@const fx = TIER_FX[alias] ?? TIER_FX.big}
					{@const tb = textBlock}
					<!-- the hall: BG plate, sliding FG pieces, rising motes -->
					<BigWinFx {alias} t={fxNow} intensity={fx.mult} textHalfHeight={tb.halfHeight} />
					<Container x={tb.x + shake.x} y={tb.y + shake.y} scale={punch}>
						<Container x={bannerPose.dx} y={tb.plateY + bannerPose.dy} scale={{ x: bannerPose.scale * bannerPose.sx, y: bannerPose.scale * bannerPose.sy }} rotation={bannerPose.rot}>
							<Sprite key="waWinTitlePlate" anchor={0.5} width={tb.plateW} height={tb.plateH} />
							<GoldText
								variant="ink"
								text={canvasLine(gameText(TIER_TEXT[alias] ?? 'winBig'))}
								fontSize={tb.plateH * 0.3}
								maxWidth={tb.plateW * HUD_ART.titlePlate.fieldW * 0.94}
								letterSpacing={3}
								fill={0xa53e2b}
								fontFamily={TITLE_FONT}
								fontWeight={TITLE_FONT_WEIGHT}
							/>
						</Container>
						<!-- the amount on its plaque's dark field; precision from the FINAL
						     amount, held every frame (two decimals while it counts) -->
						<Container x={bannerPose.dx * 0.6} y={tb.amountY + bannerPose.dy * (BANNER_THEME === 'gallery' ? 1 : 0.85)} scale={{ x: bannerPose.scale * bannerPose.sx, y: bannerPose.scale * bannerPose.sy }} rotation={bannerPose.rot * 0.6}>
							<Sprite key="waFsCounter" anchor={0.5} width={tb.plaqueW} height={tb.plaqueH} />
							<GoldText
								y={tb.plaqueH * (HUD_ART.fsCounter.fieldCy - 0.5)}
								maxWidth={tb.plaqueW * HUD_ART.fsCounter.fieldW * 0.94}
								text={bookEventAmountToCountUpString(step.shown, amount)}
								fontSize={tb.amountFont}
								fontFamily={DISPLAY_FONT}
								fontWeight={DISPLAY_FONT_WEIGHT}
							/>
						</Container>
					</Container>
					{#if burstShown}
						<FxBurst x={tb.x} y={tb.y + tb.plateY} scale={1.7} oncomplete={() => (burstShown = false)} />
					{/if}
				{:else}
					<!-- small wins (not reached by this game's handlers, which only
					     raise the banner tiers): the amount on the plate over the board -->
					<MainContainer>
						<Container
							x={context.stateGameDerived.boardLayout().x}
							y={context.stateGameDerived.boardLayout().y}
							scale={punch}
						>
							<Sprite key="waWinTitlePlate" anchor={0.5} width={SYMBOL_SIZE * 4} height={(SYMBOL_SIZE * 4 * HUD_ART.titlePlate.h) / HUD_ART.titlePlate.w} />
							<GoldText
								variant="ink"
								maxWidth={SYMBOL_SIZE * 4 * HUD_ART.titlePlate.fieldW}
								text={bookEventAmountToCountUpString(countUpAmount, amount)}
								fontSize={SYMBOL_SIZE * 0.6}
								fontFamily={DISPLAY_FONT}
								fontWeight={DISPLAY_FONT_WEIGHT}
							/>
						</Container>
					</MainContainer>
				{/if}

				<WinCoins emit={!countUpCompleted} levelAlias={winLevelData?.alias} />

				{#if flash > 0}
					<CanvasSizeRectangle backgroundColor={0xffffff} backgroundAlpha={flash} />
				{/if}

				<PressToContinue
					showLabel={false}
					position="betweenBoardAndBottom"
					onpress={() => {
						// a press while the plate is still falling has no count to finish yet
						if (countUpCompleted) oncomplete();
						else if (!isBigWin || performance.now() > slamAt + HOLD_MS + 20) {
							countWasSkipped = true;
							finishCountUp();
						}
					}}
				/>
			{/snippet}
		</WinCountUpProvider>
	{/if}
</FadeContainer>
