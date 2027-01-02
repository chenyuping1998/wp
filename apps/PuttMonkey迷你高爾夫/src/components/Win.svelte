<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData };
</script>

<script lang="ts">
	import { everyFrame } from '../game/frameLoop';
	import { onDestroy } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import InkNumber from './InkNumber.svelte';
	import { FadeContainer, WinCountUpProvider } from 'components-pixi';
	import { waitForResolve, waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCurrencyString, bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';
	import { OnMount } from 'components-shared';

	import WinCoins from './WinCoins.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { secondsSinceBeat, msToBeat, gridMs } from '../game/musicClock';

	const context = getContext();

	// course-postcard tier plaques (design/build_putt_win_plaques.py, 2026-10-18)
	// — 1000×560: a view of the course over the card's paper, the tiers climbing
	// by the view and the printed border (cream → red → green → gold). The tier
	// NAME sits on the seam between view and paper, the amount on the paper.
	const BANNER_KEY: Record<string, string> = {
		big: 'v8WinBig',
		superwin: 'v8WinSuper',
		mega: 'v8WinMega',
		epic: 'v8WinEpic',
		max: 'v8WinMax',
	};
	const BANNER_RATIO = 560 / 1000;
	// the panel's top ink line, printed by build_putt_win_plaques.py
	const SEAM_Y = -0.057;
	// the top two tiers letter in gold, the rest in the logo's red
	const TITLE_FILL: Record<string, number> = { epic: 0xffcf4a, max: 0xffcf4a };
	// the tier names, set in the display face on the plaque's title band (never
	// baked into the art); the yellow MAX band takes ink, the others paper
	const TIER_TITLE: Record<string, string> = {
		big: 'BIG WIN',
		superwin: 'SUPER WIN',
		mega: 'MEGA WIN',
		epic: 'EPIC WIN',
		max: 'MAX WIN',
	};

	let show = $state(false);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let oncomplete = $state(() => {});

	// ─── the count-up on the music (2026-11-06) ───
	// A rolling amount gets a woodblock bed started in phase with the music
	// (Sound.svelte soundCountUp) and ends on a chime when it lands; meanwhile the
	// number itself gives a small kick on every beat the listener hears — the
	// PP-style "1 → 1.06, back in a quarter second" pulse, on the amount only:
	// the plaque does not move with it.
	const COUNT_BED_FROM_MS = 1000;
	const PULSE_AMP = 0.06;
	let counting = false;
	let pulse = $state(1);
	let stopPulseLoop: (() => void) | null = null;
	const startPulse = () => {
		stopPulseLoop?.();
		stopPulseLoop = everyFrame(() => {
			const since = secondsSinceBeat();
			pulse = since < 0 ? 1 : 1 + PULSE_AMP * Math.exp(-since * 10);
		});
	};
	const stopPulse = () => {
		stopPulseLoop?.();
		stopPulseLoop = null;
		pulse = 1;
	};
	const beginCount = (durationMs: number, big: boolean) => {
		if (durationMs < COUNT_BED_FROM_MS) return;
		counting = true;
		context.eventEmitter.broadcast({ type: 'soundCountUp', on: true, big });
		startPulse();
	};
	const endCount = (done: boolean) => {
		stopPulse();
		if (!counting) return;
		counting = false;
		context.eventEmitter.broadcast({ type: 'soundCountUp', on: false, done });
	};
	onDestroy(() => endCount(false));

	// camera shake as the presentation slams in
	let shake = $state({ x: 0, y: 0 });
	const startShake = () => {
		const start = Date.now();
		const id = everyFrame(() => {
			const p = (Date.now() - start) / 700;
			if (p >= 1) {
				shake = { x: 0, y: 0 };
				id();
				return;
			}
			const amp = 11 * (1 - p) ** 2;
			shake = { x: Math.sin(p * Math.PI * 8) * amp * 0.35, y: Math.sin(p * Math.PI * 6) * amp * 0.2 };
		});
	};

	// hit-stop impact frame: white flash + scale punch on the slam-in
	let flash = $state(0);
	let punch = $state(1);
	const startImpact = () => {
		const start = Date.now();
		const id = everyFrame(() => {
			const p = (Date.now() - start) / 280;
			if (p >= 1) {
				flash = 0;
				punch = 1;
				id();
				return;
			}
			flash = 0;
			punch = 1 + 0.14 * (1 - p) ** 2;
		});
	};

	// Plaque entrance overshoot and gentle hold motion.
	let fxNow = $state(-1);
	let fxRaf = 0;

	// The plaque comes down on an eighth of the music: LAND_MS from now at the
	// soonest, up to half a beat later; the drop is stretched to fit.
	const LAND_MS = 300;
	let landS = 0.38;
	const startBannerFx = () => {
		cancelAnimationFrame(fxRaf);
		const start = performance.now();
		const next = msToBeat(2), step = gridMs(2);
		const landMs = next + Math.max(0, Math.ceil((LAND_MS - next) / step)) * step;
		landS = landMs / 1000;
		let landed = false;
		const tick = (now: number) => {
			fxNow = (now - start) / 1000;
			if (!landed && now - start >= landMs) {
				landed = true;
				context.eventEmitter.broadcast({ type: 'soundBigWinBlast' });
				startShake();
				startImpact();
			}
			fxRaf = requestAnimationFrame(tick);
		};
		fxRaf = requestAnimationFrame(tick);
	};
	const stopBannerFx = () => {
		cancelAnimationFrame(fxRaf);
		fxNow = -1;
	};
	onDestroy(stopBannerFx);

	const bannerPose = $derived.by(() => {
		if (fxNow < 0) return { x: 0, y: 0, scale: 1, rotation: 0 };
		const p = Math.min(1, fxNow / (landS * 1.53));
		const tail = 1 - p;
		return {
			x: 0,
			y: -SYMBOL_SIZE * 0.95 * tail * tail,
			scale: 0.87 + 0.13 * p + 0.06 * Math.sin(Math.PI * p),
			rotation: 0.035 * tail,
		};
	});

	context.eventEmitter.subscribeOnMount({
		winShow: () => (show = true),
		winHide: () => {
			show = false;
			endCount(false);
			stopBannerFx();
		},
		winUpdate: async (emitterEvent) => {
			amount = emitterEvent.amount;
			winLevelData = emitterEvent.winLevelData;
			if (emitterEvent.winLevelData.type === 'big') {
				startBannerFx();
			}
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show} duration={500}>
	{#if winLevelData}
		{@const isBigWin = winLevelData.type === 'big'}
		{@const duration = winLevelData.presentDuration}
		<WinCountUpProvider {amount} {duration} oncomplete={() => endCount(true)}>
			{#snippet children({ countUpAmount, startCountUp, finishCountUp, countUpCompleted })}
				{#if isBigWin}
					<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />
				{/if}

				<OnMount
					onmount={async () => {
						// impact hold: freeze a few frames under the white flash before
						// the numbers start rolling
						if (isBigWin) await waitForTimeout(90);
						beginCount(duration, isBigWin);
						await startCountUp();
						await waitForTimeout(isBigWin ? 1300 : 300);
						oncomplete();
					}}
				/>

				<!-- Themed pins or parade beads travel at the sides, behind the plaque;
				     the title and amount remain unobscured. -->
				<WinCoins emit={!countUpCompleted} levelAlias={winLevelData?.alias} />

				<MainContainer>
					<Container
						x={context.stateGameDerived.boardLayout().x + shake.x}
						y={context.stateGameDerived.boardLayout().y + shake.y}
						scale={punch}
					>
						{#if isBigWin}
							{@const alias = winLevelData.alias}
							{@const bannerKey = BANNER_KEY[alias] ?? BANNER_KEY.big}
							{@const bw = SYMBOL_SIZE * 5.2}
							{@const bh = bw * BANNER_RATIO}
							<Container x={bannerPose.x} y={bannerPose.y} scale={bannerPose.scale} rotation={bannerPose.rotation}>
								<Sprite key={bannerKey} anchor={.5} width={bw} height={bh}/>
								<Text
									anchor={0.5}
									y={bh * SEAM_Y}
									text={TIER_TITLE[alias] ?? 'BIG WIN'}
									style={{
										fontFamily: GAME_FONT,
										fontSize: bh * 0.15,
										fontWeight: GAME_FONT_WEIGHT,
										letterSpacing: 4,
										fill: TITLE_FILL[alias] ?? 0xe5432f,
										stroke: { color: 0x1b2a22, width: bh * 0.028, join: 'round' as const },
									}}
								/>
								<!-- amount rolls inside the plaque's paper well, in ink -->
								<Container y={bh * 0.22} scale={pulse}>
									<InkNumber text={bookEventAmountToCountUpString(countUpAmount,amount)} fontSize={bh * 0.2} maxWidth={bw * 0.46}/>
								</Container>
							</Container>
						{:else}
							<!-- small wins: just the rolling amount over the board -->
							<Container scale={pulse}>
								<GoldText
									maxWidth={context.stateLayoutDerived.canvasSizes().width /
										context.stateLayoutDerived.mainLayout().scale}
									text={bookEventAmountToCountUpString(countUpAmount, amount)}
									fontSize={SYMBOL_SIZE}
								/>
							</Container>
						{/if}
					</Container>
				</MainContainer>

				{#if flash > 0}
					<CanvasSizeRectangle backgroundColor={0xffffff} backgroundAlpha={flash} />
				{/if}

				<!-- a small win rolls and moves on by itself: the press still skips
				     it, but the prompt only shows on the plaques that wait -->
				<PressToContinue
					position="betweenBoardAndBottom"
					showLabel={isBigWin}
					onpress={() => (countUpCompleted ? oncomplete() : finishCountUp())}
				/>
			{/snippet}
		</WinCountUpProvider>
	{/if}
</FadeContainer>
