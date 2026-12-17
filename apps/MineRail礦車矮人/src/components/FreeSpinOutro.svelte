<script lang="ts" module>
	export type EmitterEventFreeSpinOutro = {
		type: 'freeSpinOutroShow';
		amount: number;
		bonusType: 'FG' | 'SFG';
		/** the round ended at the win cap: no "IN N FREE SPINS" line (spins were left unplayed) */
		capped?: boolean;
	};
</script>

<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	import { DISPLAY_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { FadeContainer } from 'components-pixi';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle } from 'components-layout';
	import { stateUi } from 'state-shared';

	import { getContext } from '../game/context';
	import { canvasLine, gameText } from '../game/i18nText';
	import { FEATURE_NAMES } from '../game/featureRules';
	import { featureScaled } from '../game/timeScale';
	import { shouldAutoAdvance } from '../game/autoAdvance';
	import FreeSpinAnimation, { CART_BRAKE_MS } from './FreeSpinAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import GoldText from './GoldText.svelte';
	import MineWordmark from './MineWordmark.svelte';
	import MineFx from './MineFx.svelte';
	import Petals from './Petals.svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { featureTimeScale } from '../game/timeScale';
	import { onDestroy } from 'svelte';

	/**
	 * Free-game outro (SPEC §2.6): a full-screen panel with the feature's name,
	 * the total counting up, and BACK. Waits for BACK; autoplay presses it after
	 * the count (shouldAutoAdvance). A tap during the count finishes the count.
	 * INTERIM panel (FreeSpinAnimation) until the bounty-poster art arrives.
	 */
	const context = getContext();

	let show = $state(false);
	let amount = $state(0);
	let shown = $state(0);
	let counting = $state(false);
	let bonusType = $state<'FG' | 'SFG'>('FG');
	let capped = $state(false);
	let finish: () => void = () => {};
	let resolveBack: () => void = () => {};

	const title = $derived(bonusType === 'SFG' ? FEATURE_NAMES.sfg : FEATURE_NAMES.fg);
	const inSpins = $derived(canvasLine(gameText('inFreeSpins', { n: stateUi.freeSpinCounterTotal })));

	const COUNT_MS = 2400;
	// Review 2026-11-18 ("Poor animations"): the outro was the same still card for
	// six seconds. The count now starts once the card has landed; when it lands
	const COUNT_DELAY_MS = CART_BRAKE_MS + 120;
	let clock = $state(0);
	let cutAt = $state(-1);
	let clockRaf = 0;
	const runClock = () => {
		cancelAnimationFrame(clockRaf);
		clock = 0;
		cutAt = -1;
		let last = performance.now();
		let braked = false;
		const f = (now: number) => {
			clock += (Math.min(0.05, (now - last) / 1000)) * featureTimeScale();
			last = now;
			if (!braked && clock >= CART_BRAKE_MS / 1000) {
				braked = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'cast_land', volume: 0.64 });
			}
			clockRaf = requestAnimationFrame(f);
		};
		clockRaf = requestAnimationFrame(f);
	};
	onDestroy(() => cancelAnimationFrame(clockRaf));
	const sinceCut = $derived(cutAt < 0 ? -1 : clock - cutAt);
	const beat = $derived(sinceCut > 0.4 ? Math.max(0, Math.sin((((sinceCut - 0.4) % 1.6) / 1.6) * Math.PI * 2)) ** 6 : 0);
	const numberScale = $derived(
		sinceCut < 0 ? 1 + 0.02 * Math.sin(clock * 18) * (counting ? 1 : 0) : sinceCut < 0.3 ? 1 + 0.35 * (1 - sinceCut / 0.3) ** 2 : 1 + 0.07 * beat,
	);

	context.eventEmitter.subscribeOnMount({
		freeSpinOutroShow: async (event) => {
			amount = event.amount;
			bonusType = event.bonusType;
			capped = !!event.capped;
			shown = 0;
			show = true;
			counting = true;
			runClock();
			await new Promise<void>((resolve) => setTimeout(resolve, featureScaled(COUNT_DELAY_MS)));
			await new Promise<void>((resolve) => {
				const start = performance.now();
				let done = false;
				finish = () => {
					done = true;
				};
				const frame = (now: number) => {
					const p = done ? 1 : Math.min(1, (now - start) / featureScaled(COUNT_MS));
					shown = amount * (1 - (1 - p) ** 3);
					if (p < 1) requestAnimationFrame(frame);
					else resolve();
				};
				requestAnimationFrame(frame);
			});
			shown = amount;
			counting = false;
			cutAt = clock;
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing' });
			context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
			await new Promise<void>((resolve) => {
				resolveBack = resolve;
				if (shouldAutoAdvance()) setTimeout(resolve, featureScaled(1500));
			});
			show = false;
			cancelAnimationFrame(clockRaf);
		},
	});
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.6} />
	{#if show}
		<Petals active={show} />
		<FreeSpinAnimation immediate art="cart">
			{#snippet children({ sizes, art })}
				<MineWordmark text={title} y={art.top - art.height * 0.065} width={art.width * 1.05} height={art.height * 0.15} />
				<Container>
					<Sprite key="fxGlow" anchor={0.5} width={sizes.width * 0.75} height={sizes.height * 0.5} tint={UI_COLORS.gold} alpha={0.25 + 0.5 * beat + (counting ? 0.15 : 0)} blendMode="add" />
					<MineFx effect="mrOreReward" progress={sinceCut / 0.76}
						y={sizes.height * 0.32} width={sizes.width * 0.92} alpha={0.87} />
					<Container scale={numberScale}>
						<GoldText
							variant="ink"
							fontSize={sizes.height * 0.58}
							text={bookEventAmountToCountUpString(shown, amount)}
							maxWidth={sizes.width * 0.92}
							fill={UI_COLORS.ink}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
					</Container>
				</Container>
				{#if !capped}
				<GoldText
					variant="gold"
						y={art.bottom + art.height * 0.065}
					text={inSpins}
						fontSize={Math.min(art.height * 0.055, (art.width * 1.05) / inSpins.length)}
						maxWidth={art.width * 0.92}
					letterSpacing={3}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
				{/if}
			{/snippet}
		</FreeSpinAnimation>
		{#if clock >= COUNT_DELAY_MS / 1000}
			<PressToContinue
				tone="light"
				label={gameText('back')}
				position="betweenBoardAndBottom"
				onpress={() => (counting ? finish() : resolveBack())}
			/>
		{/if}
	{/if}
</FadeContainer>
