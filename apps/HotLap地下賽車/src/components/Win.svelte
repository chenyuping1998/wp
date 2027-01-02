<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData };
</script>

<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import BannerMesh from './BannerMesh.svelte';
	import { FadeContainer, WinCountUpProvider } from 'components-pixi';
	import { waitForResolve, waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCountUpString, bookEventAmountToBetAmountMultiplier } from 'utils-shared/amount';
	import TierWatch from './TierWatch.svelte';
	import { musicClock } from '../game/musicClock';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';
	import { OnMount } from 'components-shared';

	import WinCoins from './WinCoins.svelte';
	import BigWinFx from './BigWinFx.svelte';
	import ExhaustBurst from './ExhaustBurst.svelte';
	import WinAmountFlare from './WinAmountFlare.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';

	const context = getContext();

	// One blank podium plate for every tier (design/build_hotlap_ui.py, 1280×720); the tier's name and the amount are
	// written on it, so the step up a tier re-slams the same plate under a new name.
	const TIER_NAME: Record<string, { text: string; fill: number[] }> = {
		big: { text: 'BIG WIN', fill: [0xffffff, 0xd3dae0, 0x8f99a3] },
		superwin: { text: 'SUPER WIN', fill: [0xfff3dc, 0xffb25a, 0xc9660f] },
		mega: { text: 'MEGA WIN', fill: [0xfff0e0, 0xff8a3a, 0xc4360c] },
		epic: { text: 'EPIC WIN', fill: [0xffe6df, 0xff5a3c, 0xb4120c] },
		max: { text: 'MAX WIN', fill: [0xfffbe6, 0xffd24a, 0xc98a08] },
	};
	const BANNER_KEY: Record<string, string> = {
		big: 'gbWinBannerBig',
		superwin: 'gbWinBannerSuperwin',
		mega: 'gbWinBannerMega',
		epic: 'gbWinBannerEpic',
		max: 'gbWinBannerMax',
	};
	const BANNER_RATIO = 560 / 1000;
	// presentation intensity scales with the tier
	const TIER_FX: Record<string, { mult: number; glowTint: number }> = {
		big: { mult: 1, glowTint: 0xffb066 },
		superwin: { mult: 1.15, glowTint: 0xff8a26 },
		mega: { mult: 1.3, glowTint: 0xff4a1c },
		epic: { mult: 1.5, glowTint: 0xff2a1f },
		max: { mult: 1.8, glowTint: 0xffcf4a },
	};

	// ── the climb (2026-11-29): a big win opens on BIG and the plaque steps up SUPER → MEGA → EPIC as the rolling
	// number passes each tier's floor (the math's standard win levels: 15 / 30 / 50 / 100 × the bet), each step with
	// its own slam, burst and fanfare on the BGM's next eighth note. MAX lands when the count does. Skipping the
	// count jumps straight to the paid tier in one step.
	const CLIMB = ['big', 'superwin', 'mega', 'epic'];
	const FLOOR: Record<string, number> = { big: 15, superwin: 30, mega: 50, epic: 100 };
	const climbAlias = (shown: number, done: boolean, data: WinLevelData) => {
		const top = CLIMB.indexOf(data.alias === 'max' ? 'epic' : data.alias);
		if (top < 0) return data.alias;
		const x = bookEventAmountToBetAmountMultiplier(shown);
		let k = 0;
		while (k < top && x >= FLOOR[CLIMB[k + 1]]) k++;
		return done ? (data.alias === 'max' ? 'max' : CLIMB[top]) : CLIMB[k];
	};
	const onTierStep = (alias: string) => {
		startShake();
		startImpact();
		burstShown = true;
		context.eventEmitter.broadcast({ type: 'soundWinTier', tier: alias, delay: musicClock.untilNext(1 / 2) });
	};

	let reduced=$state(false);onMount(()=>{reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;});
 let shakeTimer:ReturnType<typeof setInterval>|undefined,impactTimer:ReturnType<typeof setInterval>|undefined;
 const clearImpact=()=>{clearInterval(shakeTimer);clearInterval(impactTimer);shake={x:0,y:0};flash=0;punch=1;};
 let show = $state(false);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let oncomplete = $state(() => {});
	let presentation = $state(0);
	let countSkipped = $state(false);
	let canDismissAt = 0;

	// camera shake as the presentation slams in
	let shake = $state({ x: 0, y: 0 });
	const startShake = () => {
 clearInterval(shakeTimer);if(reduced)return;
		const start = Date.now();
		shakeTimer = setInterval(() => {
			const p = (Date.now() - start) / 700;
			if (p >= 1) {
				shake = { x: 0, y: 0 };
				clearInterval(shakeTimer);
				return;
			}
			const amp = 11 * (1 - p) ** 3;
			shake = { x: .47*amp*Math.sin(28*p), y: amp*Math.sin(34*p) };
		}, 16);
	};

	// hit-stop impact frame: white flash + scale punch on the slam-in
	let flash = $state(0);
	let punch = $state(1);
	const startImpact = () => {
 clearInterval(impactTimer);if(reduced)return;
		const start = Date.now();
		impactTimer = setInterval(() => {
			const p = (Date.now() - start) / 280;
			if (p >= 1) {
				flash = 0;
				punch = 1;
				clearInterval(impactTimer);
				return;
			}
			flash = Math.max(0, 0.24 * (1 - p * 1.4));
			punch = 1 + .17 * Math.cos(7.6*p) * (1-p)**2;
		}, 16);
	};

	// ── plaque FX clock: entrance overshoot, breathing glow, periodic blink,
	// bat flights on the top tiers ──────────────────────
	let fxNow = $state(-1);
	let fxRaf = 0;
	let burstShown = $state(false);
	let nextBurstAt = 0;

	const startBannerFx = () => {
		cancelAnimationFrame(fxRaf);

		nextBurstAt = 0;
		burstShown = true;
		const start = performance.now();
		const tick = (now: number) => {
			fxNow = (now - start) / 1000;
			const mult = winLevelData ? (TIER_FX[winLevelData.alias]?.mult ?? 1) : 1;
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

	};
	onDestroy(()=>{stopBannerFx();clearImpact();});

	const bannerPose = $derived.by(() => {
		if (fxNow < 0||reduced) return { scale: 1, glow: 0.25, blink: 0 };
		const t = fxNow;
		// entrance: overshoot slam matching the hit-stop flash
		const scale =
			t < 0.34
				? 0.42 + 0.78 * (1 - (1 - t / 0.34) ** 3)
				: 1.2 - 0.2 * Math.min(1, (t - 0.34) / 0.22) + 0.015 * Math.sin(t * 3.2);
		// periodic blink: a bright additive pulse every ~2.3s + entrance flare
		const phase = (t + 1.9) % 2.3;
		const blink = Math.max(
			t < 0.3 ? 0.55 * (1 - t / 0.3) : 0,
			phase < 0.32 ? 0.34 * (1 - phase / 0.32) : 0,
		);
		return {
			scale,
			glow: 0.42 + 0.24 * (0.5 + 0.5 * Math.sin(t * 2.6)),
			blink,
		};
	});

	context.eventEmitter.subscribeOnMount({
		winShow: () => (show = true),
		winHide: () => {
			show = false;
 clearImpact();
 stopBannerFx();
		},
		winUpdate: async (emitterEvent) => {
			presentation += 1;
			countSkipped = false;
			canDismissAt = 0;
			amount = emitterEvent.amount;
			winLevelData = emitterEvent.winLevelData;
			if (emitterEvent.winLevelData.type === 'big') {
				startShake();
				startImpact();
				startBannerFx();
			}
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show}>
	{#if winLevelData}
		{@const isBigWin = winLevelData.type === 'big'}
		{@const duration = winLevelData.presentDuration}
		{#key presentation}
		<WinCountUpProvider {amount} {duration} oncomplete={() => {}}>
			{#snippet children({ countUpAmount, startCountUp, finishCountUp, countUpCompleted })}
				{@const settled = countSkipped || countUpCompleted}
				{@const shownAmount = settled ? amount : countUpAmount}
				{#if isBigWin}
					<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />
				{/if}

				<OnMount
					onmount={async () => {
						const currentPresentation = presentation;
						// impact hold: freeze a few frames under the white flash before
						// the numbers start rolling
						if (isBigWin) await waitForTimeout(90);
						if (currentPresentation !== presentation || !show) return;
						if (!countSkipped) await startCountUp();
						await waitForTimeout(isBigWin ? 1300 : 300);
						if (currentPresentation === presentation && show) oncomplete();
					}}
				/>

				{#if isBigWin}
					{@const fx = TIER_FX[winLevelData.alias] ?? TIER_FX.big}
					<MainContainer>
						<BigWinFx
							x={context.stateGameDerived.boardLayout().x + shake.x * 0.4}
							y={context.stateGameDerived.boardLayout().y + shake.y * 0.4}
							intensity={fx.mult}
						/>
					</MainContainer>
				{/if}

				<MainContainer>
					<Container
						x={context.stateGameDerived.boardLayout().x + shake.x}
						y={context.stateGameDerived.boardLayout().y + shake.y}
						scale={punch}
					>
						{#if isBigWin}
							{@const alias = climbAlias(shownAmount, settled, winLevelData)}
							{@const fx = TIER_FX[alias] ?? TIER_FX.big}
							{@const bannerKey = BANNER_KEY[alias] ?? BANNER_KEY.big}
							{@const bw = SYMBOL_SIZE * 5.2}
							{@const bh = bw * BANNER_RATIO}
							<TierWatch value={alias} onstep={onTierStep} />
							<Container scale={bannerPose.scale}>
								<!-- breathing glow bed behind the plaque -->
								<Sprite
									key="fxGlow"
									anchor={0.5}
									tint={fx.glowTint}
									blendMode="add"
									width={bw * 1.45}
									height={bh * 1.8}
									alpha={bannerPose.glow}
								/>
								<ExhaustBurst tier={alias} width={bw} y={bh * .06} />
								<!-- Keep a stable draw order while Pixi appends newly mounted meshes and flare frames. -->
								<Container label="Win plaque">
									{#key alias}
										<BannerMesh key={bannerKey} width={bw} height={bh} blink={bannerPose.blink} landed={settled} />
									{/key}
								</Container>
								<Container label="Win amount flare">
									<WinAmountFlare y={bh * 0.14} width={bw * 0.72} />
								</Container>
								<GoldText y={-bh * .05} text={(TIER_NAME[alias] ?? TIER_NAME.big).text} fill={(TIER_NAME[alias] ?? TIER_NAME.big).fill}
									fontSize={bh * .2} maxWidth={bw * .58} maxHeight={bh * .24} />
								<GoldText
									y={bh * 0.14}
									maxWidth={bw * .62}
									maxHeight={bh * .34}
									text={bookEventAmountToCountUpString(shownAmount, amount)}
									fontSize={bh * .3}
								/>
							</Container>
							{#if burstShown}
								<FxBurst scale={1.7} flavour="jungle" oncomplete={() => (burstShown = false)} />
							{/if}
						{:else}
							<!-- small wins: just the rolling amount over the board -->
							<GoldText
								maxWidth={context.stateLayoutDerived.canvasSizes().width /
									context.stateLayoutDerived.mainLayout().scale}
								text={bookEventAmountToCountUpString(shownAmount, amount)}
								fontSize={SYMBOL_SIZE}
							/>
						{/if}
					</Container>
				</MainContainer>

				<WinCoins emit={!settled} levelAlias={winLevelData?.alias} />

				{#if flash > 0}
					<CanvasSizeRectangle backgroundColor={0xffb066} backgroundAlpha={flash} />
				{/if}

				<PressToContinue
					showLabel={isBigWin}
					position="betweenBoardAndBottom"
					onpress={() => {
						if (!show) return;
						if (countSkipped || countUpCompleted) {
							if (performance.now() >= canDismissAt) oncomplete();
							return;
						}
						// Set the displayed amount even during the entrance hold, before the tween starts.
						countSkipped = true;
						canDismissAt = performance.now() + 180;
						finishCountUp();
					}}
				/>
			{/snippet}
		</WinCountUpProvider>
		{/key}
	{/if}
</FadeContainer>
