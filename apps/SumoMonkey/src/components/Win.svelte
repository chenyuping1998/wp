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
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import InkNumber from './InkNumber.svelte';
	import v9Layout from '../game/sumoV9Layout.json';
	import BannerMesh from './BannerMesh.svelte';
	import { FadeContainer, WinCountUpProvider } from 'components-pixi';
	import { waitForResolve, waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCurrencyString, bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';
	import { OnMount } from 'components-shared';

	import WinCoins from './WinCoins.svelte';
	import BigWinFx from './BigWinFx.svelte';
	import FxBurst from './FxBurst.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import PromptTag from './PromptTag.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';

	const context = getContext();

	// PAINTED TIER PLAQUES (review 2026-11-19, "Low quality assets"): five hanging
	// boards, each grander than the last (plain board -> gunbai -> rope frame ->
	// roof with tassels -> trophy and kesho-mawashi), the tier name brushed into
	// the art. The amount rolls in the blank ivory well measured by
	// design/build_review1119_assets.py (game/sumoV9Layout.json).
	const BANNER_KEY: Record<string, string> = {
		big: 'v9WinBig',
		superwin: 'v9WinSuper',
		mega: 'v9WinMega',
		epic: 'v9WinEpic',
		max: 'v9WinMax',
	};
	const BANNER_FILE: Record<string, keyof typeof v9Layout> = {
		big: 'win_big',
		superwin: 'win_super',
		mega: 'win_mega',
		epic: 'win_epic',
		max: 'win_max',
	};
	const BANNER_RATIO = 900 / 1600;
	const wellOf = (alias: string) => {
		const L = v9Layout[BANNER_FILE[alias] ?? 'win_big'] as { size: number[]; well: number[] };
		const [x0, y0, x1, y1] = L.well;
		return { cx: (x0 + x1) / 2 / L.size[0] - 0.5, cy: (y0 + y1) / 2 / L.size[1] - 0.5, w: (x1 - x0) / L.size[0], h: (y1 - y0) / L.size[1] };
	};
	// presentation intensity scales with the tier
	const TIER_FX: Record<string, { mult: number; glowTint: number }> = {
		big: { mult: 1, glowTint: 0xefeadc },
		superwin: { mult: 1.15, glowTint: 0xefeadc },
		mega: { mult: 1.3, glowTint: 0xc47d60 },
		epic: { mult: 1.5, glowTint: 0xc47d60 },
		max: { mult: 1.8, glowTint: 0xc47d60 },
	};

	let show = $state(false);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let oncomplete = $state(() => {});
	let onCountUpComplete = $state(() => {});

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

	// ── plaque FX clock: entrance overshoot, breathing glow, periodic blink,
	// rim twinkles and repeating bursts on the top tiers ──────────────────────
	let fxNow = $state(-1);
	let fxRaf = 0;
	let twinkles = $state<{ id: number; born: number; angle: number }[]>([]);
	let nextTwinkleAt = 0;
	let nextTwinkleId = 0;
	let burstShown = $state(false);
	let nextBurstAt = 0;

	const startBannerFx = () => {
		cancelAnimationFrame(fxRaf);
		twinkles = [];
		nextTwinkleAt = 0;
		nextBurstAt = 0;
		burstShown = true;
		const start = performance.now();
		const tick = (now: number) => {
			fxNow = (now - start) / 1000;
			const mult = winLevelData ? (TIER_FX[winLevelData.alias]?.mult ?? 1) : 1;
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

	const bannerPose = $derived.by(() => {
		if (fxNow < 0) return { scale: 1, glow: 0.4, blink: 0 };
		const t = fxNow;
		// entrance: overshoot slam matching the hit-stop flash
		const scale =
			t < 0.55
				? 0.42 + 0.78 * (1 - (1 - t / 0.55) ** 3)
				: 1.2 - 0.2 * Math.min(1, (t - 0.55) / 0.35) + 0.015 * Math.sin(t * 3.2);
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

	// small wins (review 2026-11-19): the amount stamps onto its paper tag —
	// in from 0.4 with an overshoot and a little rotation that settles
	let pop = $state({ scale: 1, rotation: 0 });
	const startPop = () => {
		const start = Date.now();
		const id = everyFrame(() => {
			const t = (Date.now() - start) / 1000;
			if (t >= 0.42) {
				pop = { scale: 1, rotation: 0 };
				id();
				return;
			}
			const p = t / 0.42;
			const k = 1 + 2.4 * (p - 1) ** 3 + 1.4 * (p - 1) ** 2;
			pop = { scale: 0.4 + 0.6 * k, rotation: -0.08 * (1 - p) ** 2 };
		});
	};

	context.eventEmitter.subscribeOnMount({
		winShow: () => (show = true),
		winHide: () => {
			show = false;
			stopBannerFx();
		},
		winUpdate: async (emitterEvent) => {
			amount = emitterEvent.amount;
			winLevelData = emitterEvent.winLevelData;
			if (emitterEvent.winLevelData.type === 'big') {
				startShake();
				startImpact();
				startBannerFx();
			} else {
				startPop();
			}
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<!-- A small win's whole display is shorter than a 500 ms fade: filmed 11-19
     the amount peaked as a grey see-through "50.80" over the symbols and faded
     out again without ever reading solid. Small wins snap in; the plaques keep
     the slow fade (Pickle 10-17). -->
<FadeContainer {show} duration={winLevelData?.type === 'big' ? 500 : 140}>
	{#if winLevelData}
		{@const isBigWin = winLevelData.type === 'big'}
		{@const duration = winLevelData.presentDuration}
		<WinCountUpProvider {amount} {duration} oncomplete={() => onCountUpComplete()}>
			{#snippet children({ countUpAmount, startCountUp, finishCountUp, countUpCompleted })}
				{#if isBigWin}
					<!-- The scrim dims the BOARD only (review 2026-11-19): drawn over
					     the whole canvas it also darkened the rikishi, so his big-win
					     celebration happened in the shadows (Pickle 11-18). -->
					{@const bl = context.stateGameDerived.boardLayout()}
					<MainContainer>
						<Graphics draw={(g) => {
							g.clear();
							const sc = bl.scale ?? 1;
							const pad = SYMBOL_SIZE * 0.35 * sc;
							const scrimW = bl.width * sc;
							const scrimH = bl.height * sc;
							g.roundRect(bl.x - scrimW / 2 - pad, bl.y - scrimH / 2 - pad, scrimW + pad * 2, scrimH + pad * 2, SYMBOL_SIZE * 0.2 * sc);
							g.fill({ color: 0x282828, alpha: 0.55 });
						}} />
					</MainContainer>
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
							{@const alias = winLevelData.alias}
							{@const fx = TIER_FX[alias] ?? TIER_FX.big}
							{@const bannerKey = BANNER_KEY[alias] ?? BANNER_KEY.big}
							{@const bw = SYMBOL_SIZE * 5.6}
							{@const bh = bw * BANNER_RATIO}
							{@const well = wellOf(alias)}
							<!-- a waiting plaque keeps moving (Pickle 11-18): it sways from its
							     hanging point and bobs while the amount rolls -->
							<Container scale={bannerPose.scale} y={fxNow > 0.9 ? bh * 0.012 * Math.sin((fxNow - 0.9) * 3.4) : 0}
								rotation={fxNow > 0.9 ? 0.022 * Math.sin((fxNow - 0.9) * 2.1) : 0.014 * Math.sin(fxNow * Math.PI)}>
								<Sprite key={bannerKey} anchor={.5} width={bw} height={bh} />
								<!-- the amount rolls inside the plaque's ivory well, in ink -->
								<Container x={bw * well.cx} y={bh * well.cy}>
									<InkNumber text={bookEventAmountToCountUpString(countUpAmount,amount)} fontSize={bh * well.h * 0.72} maxWidth={bw * well.w * 0.9}/>
								</Container>
							</Container>
							<!-- the prompt hangs under the plaque on its own paper tag (2026-11-23): at the screen
							     bottom it ran through the bet bar's labels -->
							<PromptTag y={bh * 0.5 * bannerPose.scale + SYMBOL_SIZE * 0.3} />
							{#if burstShown}
								
							{/if}
						{:else}
							<!-- small wins (review 2026-11-19): the amount used to be loose
							     ink stamped straight over the symbols, and the 500 ms fade
							     left it a grey ghost. It now rides on the game's own paper
							     tag — clean paper, ink figures, an offset ink shadow — so the
							     number never sits on artwork (house rule: numbers never on art). -->
							{@const tag = v9Layout.win_tag}
							{@const tw = SYMBOL_SIZE * 3.1}
							{@const th = (tw * tag.size[1]) / tag.size[0]}
							{@const wcx = ((tag.well[0] + tag.well[2]) / 2 / tag.size[0] - 0.5) * tw}
							{@const wcy = ((tag.well[1] + tag.well[3]) / 2 / tag.size[1] - 0.5) * th}
							<Container scale={pop.scale} rotation={pop.rotation - 0.03}>
								<Sprite key="v9WinTag" anchor={0.5} x={SYMBOL_SIZE * 0.05} y={SYMBOL_SIZE * 0.06} width={tw} height={th} tint={0x282828} alpha={0.5} />
								<Sprite key="v9WinTag" anchor={0.5} width={tw} height={th} />
								<InkNumber x={wcx} y={wcy} text={bookEventAmountToCountUpString(countUpAmount, amount)} fontSize={th * 0.56} maxWidth={((tag.well[2] - tag.well[0]) / tag.size[0]) * tw * 0.9} />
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
					showLabel={false}
					onpress={() => (countUpCompleted ? oncomplete() : finishCountUp())}
				/>
			{/snippet}
		</WinCountUpProvider>
	{/if}
</FadeContainer>
