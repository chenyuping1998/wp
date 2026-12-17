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
	import BigWinFx from './BigWinFx.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import LightRays from './LightRays.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { winLevelMap, type WinLevel } from '../game/winLevelMap';

	const context = getContext();

	// -- the tier ladder (2026-11-23, user: more motion on the big wins; Saucer's ladder of 11-06) --
	// A big win no longer opens on its final plaque. The count climbs BIG -> SUPER -> MEGA -> EPIC -> MAX, one equal
	// slice of the count-up per tier, and each tier LANDS: the plaque is pulled back and slammed forward, the carved
	// title is pressed on again and the tea flies off it, the board shakes and that tier's fanfare plays over the bed
	// (soundWinTier, which bookEventHandlerMap no longer fires for the final tier up front). Inside each slice the
	// number runs between the maths' own thresholds (math-sdk get_win_level "standard", x bet), so the plaque never
	// names a tier the number has not reached. Skipping jumps to the final tier with one slam.
	const LADDER_X: Partial<Record<number, number>> = { 6: 15, 7: 30, 8: 50, 9: 100 };
	const tierSteps = (finalLevel: number) => {
		const out: number[] = [];
		for (let l = 6; l <= finalLevel; l++) out.push(l);
		return out.length ? out : [finalLevel];
	};
	/** the amount shown at linear count-up progress p, and which step of the ladder it is on */
	const climb = (p: number, finalAmount: number, ladder: number[]) => {
		const n = ladder.length;
		if (n <= 1 || p >= 1) return { shown: finalAmount * Math.min(1, Math.max(0, p)), step: p >= 1 ? Math.max(0, n - 1) : 0 };
		const seg = Math.min(n - 1, Math.floor(Math.max(0, p) * n));
		const local = Math.max(0, p) * n - seg;
		const thr = (level: number) => Math.min(finalAmount, (LADDER_X[level] ?? Infinity) * BOOK_AMOUNT_MULTIPLIER);
		const from = seg === 0 ? 0 : thr(ladder[seg]);
		const to = seg === n - 1 ? finalAmount : Math.max(from, thr(ladder[seg + 1]));
		return { shown: from + (to - from) * local, step: seg };
	};
	let steps = $state<number[]>([]);
	let landedStep = -1;
	let tierAlias = $state('big');

	// screenprint tier plaques (design/build_screenprint_ui.py) — 1000×560: a
	// coloured title band (the tier NAME is runtime type, below) over a paper
	// well the amount rolls in
	const BANNER_KEY: Record<string, string> = {
		big: 'v8WinBig',
		superwin: 'v8WinSuper',
		mega: 'v8WinMega',
		epic: 'v8WinEpic',
		max: 'v8WinMax',
	};
	const BANNER_RATIO = 560 / 1000;
	// Carved-jade tier titles (design/build_wordmarks.py, 1024x300) - they were a
	// line of pixi Text on the plaque's dark panel.
	const WORDMARK_KEY: Record<string, string> = {
		big: 'v8WordmarkBig',
		superwin: 'v8WordmarkSuperwin',
		mega: 'v8WordmarkMega',
		epic: 'v8WordmarkEpic',
		max: 'v8WordmarkMax',
	};
	// ray colours per tier, the same families as the hue-shifted plaques
	const TIER_RAYS: Record<string, [number, number]> = {
		big: [0xe6c27a, 0x6fae8f],
		superwin: [0xe6c27a, 0x6aa6d6],
		mega: [0xf0b070, 0xd9584a],
		epic: [0xe6c27a, 0xa47ad8],
		max: [0xffe08a, 0xe6c27a],
	};
	// the tier names, set in the display face on the plaque's title band (never
	// baked into the art); the yellow MAX band takes ink, the others paper
	const TIER_TITLE: Record<string, string> = {
		big: 'BIG WIN',
		superwin: 'SUPER WIN',
		mega: 'MEGA WIN',
		epic: 'EPIC WIN',
		max: 'MAX WIN',
	};
	// presentation intensity scales with the tier
	const TIER_FX: Record<string, { mult: number; glowTint: number }> = {
		big: { mult: 1, glowTint: 0xefeadc },
		superwin: { mult: 1.15, glowTint: 0xefeadc },
		mega: { mult: 1.3, glowTint: 0xb87b60 },
		epic: { mult: 1.5, glowTint: 0xb87b60 },
		max: { mult: 1.8, glowTint: 0xb87b60 },
	};

	let show = $state(false);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let oncomplete = $state(() => {});
	let onCountUpComplete = $state(() => {});

	// camera shake as the presentation slams in
	let shake = $state({ x: 0, y: 0 });
	const startShake = (gain = 1) => {
		const start = Date.now();
		const id = everyFrame(() => {
			const p = (Date.now() - start) / 700;
			if (p >= 1) {
				shake = { x: 0, y: 0 };
				id();
				return;
			}
			const amp = 11 * gain * (1 - p) ** 2;
			shake = { x: (Math.random() - 0.5) * 2 * amp, y: (Math.random() - 0.5) * 2 * amp };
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

	// 'enter' brings the plaque in; 'upgrade' is the re-slam on each tier it climbs
	let fxKind = $state<'enter' | 'upgrade'>('enter');
	const startBannerFx = (kind: 'enter' | 'upgrade' = 'enter') => {
		cancelAnimationFrame(fxRaf);
		fxKind = kind;
		const start = performance.now();
		let landed = false;
		const blastAt = kind === 'enter' ? 380 : 40;
		const tick = (now: number) => {
			fxNow = (now - start) / 1000;
			if (!landed && now - start >= blastAt) { landed = true; context.eventEmitter.broadcast({ type: 'soundBigWinBlast' }); }
			fxRaf = requestAnimationFrame(tick);
		};
		fxRaf = requestAnimationFrame(tick);
	};
	const stopBannerFx = () => {
		cancelAnimationFrame(fxRaf);
		fxNow = -1;
	};
	onDestroy(stopBannerFx);

	// one tier of the ladder lands
	const landTier = (stepIndex: number, kind: 'enter' | 'upgrade') => {
		landedStep = stepIndex;
		const data = winLevelMap[steps[stepIndex] as WinLevel];
		if (!data) return;
		tierAlias = data.alias;
		landBurst = false;
		landFired = false;
		startShake(kind === 'enter' ? 1 : 0.7);
		startImpact();
		startBannerFx(kind);
		context.eventEmitter.broadcast({ type: 'soundWinTier', tier: data.alias });
	};

	// The title slams onto the plaque just after the plaque lands (380ms), with
	// leaves thrown off it; the payoff - flare and a second burst - is held for
	// the moment the amount stops counting.
	let landBurst = $state(false);
	let landFired = false;
	let doneBurst = $state(false);
	let doneAt = $state(-1);
	// the hold (slot-motion-recipes §2.5): once landed the title breathes 1 <-> 1.06 and the plaque only 1 <-> 1.015,
	// out of phase, so the plaque is never a still picture while the count runs
	const settledFor = $derived(fxNow < 0 ? 0 : Math.max(0, fxNow - (fxKind === 'enter' ? 0.62 : 0.45)));
	const breathe = (amp: number, lag: number) => 1 + amp * Math.sin(2 * Math.PI * (settledFor - lag) / 1.6) * Math.min(1, settledFor / 0.4);
	const wordmarkScale = $derived.by(() => {
		if (fxNow < 0) return 1;
		// on an upgrade the new title is pressed on at once, like a seal
		const k = fxKind === 'enter' ? (fxNow - 0.34) / 0.26 : (fxNow - 0.06) / 0.2;
		if (k <= 0) return fxKind === 'enter' ? 0 : 1.25;
		if (k >= 1) return breathe(0.06, 0.1);
		return 1.7 - 0.7 * (1 - (1 - k) ** 3);
	});
	// the amount gives one 1 -> 1.3 -> 1 pulse the moment it stops counting
	const amountPulse = $derived.by(() => {
		if (doneAt < 0 || fxNow < 0) return 1;
		const t = fxNow - doneAt;
		if (t < 0 || t > 0.42) return 1;
		return t < 0.07 ? 1 + 0.3 * (t / 0.07) : 1 + 0.3 * (1 - (t - 0.07) / 0.35) ** 2;
	});
	$effect(() => {
		if (fxNow >= (fxKind === 'enter' ? 0.42 : 0.08) && !landFired) {
			landFired = true;
			landBurst = true;
		}
	});
	const halo = $derived.by(() => {
		if (fxNow < 0) return 0;
		const base = Math.min(0.45, (fxNow / 0.5) * 0.45);
		if (doneAt < 0) return base;
		return 0.45 + 0.55 * Math.exp(-(fxNow - doneAt) / 0.3);
	});
	const rays = $derived.by(() => {
		if (fxNow < 0) return 0;
		const rise = Math.min(1, fxNow / 0.6);
		if (doneAt < 0) return rise * 0.85;
		return 0.35 + 0.5 * Math.exp(-(fxNow - doneAt) / 0.8);
	});

	const bannerPose = $derived.by(() => {
		if (fxNow < 0) return { x: 0, y: 0, scale: 1, rotation: 0 };
		if (fxKind === 'upgrade') {
			// pulled back a touch (the wind-up), then slammed forward past full size and settled (0.42 s)
			const p = Math.min(1, fxNow / 0.42);
			const q = p - 0.16;
			const scale = p < 0.16 ? 1 - 0.07 * Math.sin((Math.PI / 2) * (p / 0.16)) : 1 + 0.15 * Math.exp(-7 * q) * Math.cos(10 * q);
			return { x: 0, y: 0, scale: scale * breathe(0.015, 0), rotation: p < 0.16 ? 0.01 : -0.03 * Math.exp(-8 * q) };
		}
		const p = Math.min(1, fxNow / .58);
		const eased = 1 - (1 - p) ** 3;
		return {
			x: -SYMBOL_SIZE * .4 * (1 - eased),
			y: -SYMBOL_SIZE * .23 * (1 - eased),
			scale: (.72 + .28 * eased + .045 * Math.sin(Math.PI * p)) * breathe(0.015, 0),
			rotation: -.09 * (1 - eased),
		};
	});

	context.eventEmitter.subscribeOnMount({
		winShow: () => (show = true),
		winHide: () => {
			show = false;
			stopBannerFx();
		},
		winUpdate: async (emitterEvent) => {
			amount = emitterEvent.amount;
			winLevelData = emitterEvent.winLevelData;
			landBurst = false;
			landFired = false;
			doneBurst = false;
			doneAt = -1;
			if (emitterEvent.winLevelData.type === 'big') {
				steps = tierSteps(emitterEvent.winLevelData.level);
				landTier(0, 'enter');
			}
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show} duration={500}>
	{#if winLevelData}
		{@const isBigWin = winLevelData.type === 'big'}
		{@const duration = winLevelData.presentDuration}
		<WinCountUpProvider {amount} {duration} oncomplete={() => {
			if (winLevelData?.type === 'big' && doneAt < 0) {
				doneAt = Math.max(0, fxNow);
				doneBurst = true;
			}
			onCountUpComplete();
		}}>
			{#snippet children({ countUpAmount, startCountUp, finishCountUp, countUpCompleted })}
				{#if isBigWin}
					<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />
				{/if}

				<OnMount
					onmount={async () => {
						// impact hold: freeze a few frames under the white flash before
						// the numbers start rolling
						if (isBigWin) await waitForTimeout(90);
						await startCountUp();
						await waitForTimeout(isBigWin ? 1300 : 300);
						oncomplete();
					}}
				/>

				<!-- behind the plaque: falling in front of it, the bananas buried the
				     tier name and the amount the whole presentation is there to show -->
				<WinCoins emit={!countUpCompleted} levelAlias={winLevelData?.alias} />

				{#if isBigWin}
					{@const fx = TIER_FX[tierAlias] ?? TIER_FX.big}
					<MainContainer>
						<BigWinFx
							x={context.stateGameDerived.boardLayout().x + shake.x * 0.4}
							y={context.stateGameDerived.boardLayout().y + shake.y * 0.4}
							intensity={fx.mult}
						/>
					</MainContainer>
				{/if}

				{#if isBigWin}
					{@const bwFx = SYMBOL_SIZE * 5.2}
					{@const rayColors = TIER_RAYS[tierAlias] ?? TIER_RAYS.big}
					<MainContainer>
						<!-- behind the plaque, over the scrim: never under a mask or filter -->
						<Container x={context.stateGameDerived.boardLayout().x} y={context.stateGameDerived.boardLayout().y}>
							<LightRays radius={bwFx * 0.95} alpha={rays} colors={rayColors} />
							<Sprite key="fxSoftGlow" anchor={0.5} blendMode="add" tint={rayColors[0]}
								width={bwFx * 1.5} height={bwFx * BANNER_RATIO * 1.8} alpha={halo * 0.4} />
						</Container>
					</MainContainer>
				{/if}

				<MainContainer>
					<Container
						x={context.stateGameDerived.boardLayout().x + shake.x}
						y={context.stateGameDerived.boardLayout().y + shake.y}
						scale={punch}
					>
						{#if isBigWin}
							{@const at = climb(amount > 0 ? countUpAmount / amount : 1, amount, steps)}
							{@const alias = winLevelMap[(steps[at.step] ?? winLevelData.level) as WinLevel]?.alias ?? winLevelData.alias}
							{@const bannerKey = BANNER_KEY[alias] ?? BANNER_KEY.big}
							{@const bw = SYMBOL_SIZE * 5.2}
							{@const bh = bw * BANNER_RATIO}
							{#key at.step}
								<OnMount onmount={() => { if (at.step > landedStep) landTier(at.step, 'upgrade'); }} />
							{/key}
							<Container x={bannerPose.x} y={bannerPose.y} scale={bannerPose.scale} rotation={bannerPose.rotation}>
								<Sprite key={bannerKey} anchor={.5} width={bw} height={bh}/>
								<!-- tier ornaments (design/build_splash_parts.py): a 1000x800 canvas, the
								     plaque centred in it, so the crown and pendants can overhang -->
								<Sprite key={`${bannerKey}Decor`} anchor={.5} width={bw} height={bw * 0.8} />
								{@const wmW = bw * 0.72}
								<Container y={-bh * 0.19} scale={wordmarkScale}>
									<Sprite key={WORDMARK_KEY[alias] ?? WORDMARK_KEY.big} anchor={0.5} width={wmW} height={wmW * (300 / 1024)} />
								</Container>
								{#if landBurst}
									<FxBurst flavour="tea" y={-bh * 0.19} scale={1.8} oncomplete={() => (landBurst = false)} />
								{/if}
								<!-- amount rolls inside the plaque's paper well, in ink -->
								<Container y={bh * 0.19} scale={amountPulse}>
									<InkNumber text={bookEventAmountToCountUpString(at.shown, amount)} fontSize={bh * 0.2} maxWidth={bw * 0.64}/>
								</Container>
								{#if doneBurst}
									<FxBurst flavour="tea" y={bh * 0.19} scale={2} oncomplete={() => (doneBurst = false)} />
									<FxBurst flavour="tea" y={bh * 0.19} scale={2.6} delay={110} />
								{/if}
							</Container>
						{:else}
							<!-- small wins: just the rolling amount over the board -->
							<GoldText
								maxWidth={context.stateLayoutDerived.canvasSizes().width /
									context.stateLayoutDerived.mainLayout().scale}
								text={bookEventAmountToCountUpString(countUpAmount, amount)}
								fontSize={SYMBOL_SIZE}
							/>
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
