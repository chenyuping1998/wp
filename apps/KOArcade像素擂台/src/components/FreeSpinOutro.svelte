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
	import { stateGame } from '../game/stateGame.svelte';
	import { DISPLAY_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { FadeContainer } from 'components-pixi';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle } from 'components-layout';
	import { stateUi } from 'state-shared';

	import { getContext } from '../game/context';
	import { hudLayout } from '../game/hudLayout';
	import { canvasLine, gameText } from '../game/i18nText';
	import { featureScaled } from '../game/timeScale';
	import { shouldAutoAdvance } from '../game/autoAdvance';
	import FreeSpinAnimation from './FreeSpinAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinCoins from './WinCoins.svelte';
	import GoldText from './GoldText.svelte';
	import FxBurst from './FxBurst.svelte';
	import Petals from './Petals.svelte';
	import CardCast from './CardCast.svelte';
	import { heroPick } from '../game/heroPick.svelte';
	import type { CardAct } from '../game/cardCast';
	import { Container, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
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

	/** word mark art px: deep_dungeon 168x28, boss_lair 141x30 */
	// 12-18 KO word marks (design/build_ko_words.py, 216x44 art): SURVIVAL / SUPER SURVIVAL / ULTRA SURVIVAL
	const titleWord = $derived(
		stateGame.ultra ? { key: 'koWordUltra', aspect: 44 / 216 } : bonusType === 'SFG' ? { key: 'koWordSuper', aspect: 44 / 216 } : { key: 'koWordSurvival', aspect: 44 / 216 },
	);
	const lead = canvasLine(gameText('youHaveWon'));
	const inSpins = $derived(canvasLine(gameText('inFreeSpins', { n: stateUi.freeSpinCounterTotal })));

	const COUNT_MS = 2400;
	// Review 2026-11-18 ("Poor animations"): the outro was the same still card for
	// six seconds. The count now starts once the card has landed; when it lands
	// on the total the hunted target's poster is cut through (white flash, a
	// ink brush cut (not red: no blood, SPEC), the paper halves slide apart a little), the total
	// slams with a burst and a shake, and afterwards it keeps a heartbeat while
	// petals drift. `clock` runs from the moment the outro shows.
	const COUNT_DELAY_MS = 650;
	let clock = $state(0);
	let cutAt = $state(-1);
	let burst = $state(false);
	let clockRaf = 0;
	const runClock = () => {
		cancelAnimationFrame(clockRaf);
		clock = 0;
		cutAt = -1;
		let last = performance.now();
		const f = (now: number) => {
			clock += (Math.min(0.05, (now - last) / 1000)) * featureTimeScale();
			last = now;
			clockRaf = requestAnimationFrame(f);
		};
		clockRaf = requestAnimationFrame(f);
	};
	onDestroy(() => cancelAnimationFrame(clockRaf));
	const sinceCut = $derived(cutAt < 0 ? -1 : clock - cutAt);
	const shake = $derived(sinceCut >= 0 && sinceCut < 0.4 ? 1 - sinceCut / 0.4 : 0);
	const beat = $derived(sinceCut > 0.4 ? Math.max(0, Math.sin((((sinceCut - 0.4) % 1.6) / 1.6) * Math.PI * 2)) ** 6 : 0);
	const numberScale = $derived(
		sinceCut < 0 ? 1 + 0.02 * Math.sin(clock * 18) * (counting ? 1 : 0) : sinceCut < 0.3 ? 1 + 0.35 * (1 - sinceCut / 0.3) ** 2 : 1 + 0.07 * beat,
	);

	// ── the hunted target's poster beside the card ─────────────────────────────
	const board = $derived(context.stateGameDerived.boardLayout());
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(main.width < main.height);
	const hud = $derived(hudLayout(context));
	/** the figure's height / width as drawn below (people/rival.png at 900 / 710 of the poster width) */
	const ASPECT = 900 / 710;
	/** portrait: clear space between the figure's head (hop included) and the free-spin counter, main units */
	const COUNTER_GAP = 18;
	const cardW = $derived(Math.min(board.width * board.scale * 0.8, main.width * 0.94));
	const cardH = $derived((cardW * 607) / 1318);
	const poster = $derived.by(() => {
		const key = 'hhRival'; // the rival driver (still) until the rigs arrive (brief 1123C §8)
		if (portrait) {
			// 1123D: she stood on the card's top edge with her head under the free-spin counter (1123C finding);
			// now her feet are tucked 18 % of her height behind the card (it is drawn over her) and she is never
			// taller than the room between the card and the counter, hop included
			const SINK = 0.18;
			const HOP = 0.1 / ASPECT;
			const room = board.y - cardH * 0.5 - (hud.counter.y + hud.counter.height) - COUNTER_GAP;
			const h = Math.max(0, Math.min(cardW * 0.4 * ASPECT, room / (1 - SINK + HOP)));
			const w = h / ASPECT;
			// above the card's centre: no side to turn to, she keeps the still's facing
			return { key, x: 0, y: -cardH * 0.5 - h * (0.5 - SINK), rot: -0.05, w, facing: 'left' as const };
		}
		const w = cardH * 1.05;
		// left of the card: mirrored to look at it (1126L; the still looked away). The lean keeps its sign:
		// flipped (+0.13) it put her hat's right edge ~0.16w right of her centre, ~0.04w behind the card's
		// edge (the card is drawn over her); as is it clears the edge by ~0.12w
		return { key, x: -cardW * 0.5 - w * 0.12, y: -cardH * 0.05, rot: -0.13, w, facing: 'right' as const };
	});
	const posterIn = $derived(Math.min(1, Math.max(0, (clock - 0.15) / 0.3)));
	/**
	 * 1126J: the rival is her Spine rig (CardCast) where the still people/rival.png stood, on this card's
	 * clock: she slides in watching (watch -> watch_loop) while the total counts, and when it lands — the
	 * burst, the shake — she breaks into win_big, then idles until BACK. The still is the fallback for a
	 * showing whose rig is missing or not yet loaded. The side-band rival stands down meanwhile
	 * (bookEventHandlerMap freeSpinEnd sets stateGame.featureSplashShow until the swap back), so only one
	 * of her is on screen. In landscape she is mirrored to look at the card (1126L, `facing`).
	 */
	const outroAct = $derived<CardAct>(cutAt >= 0 ? { clip: 'win_big', seq: 2 } : { clip: 'watch', seq: 1 });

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
			burst = true;
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing' });
			context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
			await new Promise<void>((resolve) => {
				resolveBack = resolve;
				if (shouldAutoAdvance()) setTimeout(resolve, featureScaled(1500));
			});
			show = false;
		},
	});
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.6} />
	{#if show}
		<!-- coins behind the panel: they never cover the total -->
		<WinCoins emit={counting} />
		<MainContainer>
			<Container x={board.x + (shake ? Math.sin(clock * 90) * 12 * shake : 0)} y={board.y + (shake ? Math.cos(clock * 77) * 9 * shake : 0)}>
				<Sprite key="fxGlow" anchor={0.5} width={cardW * 1.9} height={cardW * 1.2} tint={0xf3c86a} alpha={Math.min(1, clock / 0.6) * (0.3 + 0.1 * Math.sin(clock * 2.2) + 0.35 * beat)} blendMode="add" />
				{#if posterIn > 0}
					{@const cut = sinceCut < 0 ? 0 : Math.min(1, sinceCut / 0.18)}
					{@const apart = sinceCut < 0 ? 0 : Math.min(1, sinceCut / 0.5)}
					<Container
						x={poster.x - 700 * (1 - posterIn) ** 3}
						y={poster.y}
						rotation={poster.rot - 0.8 * (1 - posterIn) ** 3 + 0.01 * Math.sin(clock * 1.3)}
						alpha={posterIn}
					>
						<!-- the rival beside the card (no cut: this game has no blades). When the total lands a
						     star pops behind her and her rig plays win_big (1126J); the still fallback keeps
						     the 1123C small hop. The star mounts at the landing, after her, so zIndex -1 keeps it
						     behind her (1126K: it was drawn in front for its 0.6 s). -->
						<!-- 12-11 the star that popped behind the figure is gone (no star shapes in this game) -->
						<CardCast who="rival" hero={heroPick.hero} y={(poster.w * ASPECT) / 2} height={poster.w * ASPECT} act={outroAct} rate={featureTimeScale()} facing={poster.facing} again={1.4}>
							{#snippet fallback()}
								<Container scale={{ x: poster.facing === 'right' ? -1 : 1, y: 1 }}>
									<Sprite key={poster.key} anchor={0.5} y={-apart * (1 - apart) * poster.w * 0.4} width={poster.w * (900 / 710) * (402 / 1024)} height={poster.w * (900 / 710)} />
								</Container>
							{/snippet}
						</CardCast>
					</Container>
				{/if}
			</Container>
		</MainContainer>
		<!-- petals drift BEHIND the card: they never cross the total -->
		<Petals active={show} />
		<!-- 12-02: the winner's wreath (art/2026-12-02-fg-cards); ink on its cream plaque as before.
		     12-05 (「結算牌子太大 字太小」): the wreath 1.15 -> 0.92, every line ~35 % larger on the plaque -->
		<FreeSpinAnimation immediate art="total">
			{#snippet children({ sizes })}
				<!-- 12-11 batch 4: the feature's word mark (hud/words) over the paper's top -->
				<Sprite key={titleWord.key} anchor={0.5} y={-sizes.height * 0.42} width={sizes.width * 1.08} height={sizes.width * 1.08 * titleWord.aspect} roundPixels />
				<GoldText
					variant="ink"
					y={-sizes.height * 0.165}
					text={lead}
					fontSize={Math.min(sizes.height * 0.105, (sizes.width * 1.45) / lead.length)}
					maxWidth={sizes.width * 0.9}
					letterSpacing={3}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
				<Container y={sizes.height * 0.065}>
					<Sprite key="fxGlow" anchor={0.5} width={sizes.width * 0.75} height={sizes.height * 0.5} tint={UI_COLORS.gold} alpha={0.25 + 0.5 * beat + (counting ? 0.15 : 0)} blendMode="add" />
					<Container scale={numberScale}>
						<GoldText
							variant="ink"
							fontSize={sizes.height * 0.3}
							text={bookEventAmountToCountUpString(shown, amount)}
							maxWidth={sizes.width * 0.9}
							fill={UI_COLORS.indigo}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
					</Container>
					{#if burst}
						<FxBurst scale={1.5} oncomplete={() => (burst = false)} />
					{/if}
				</Container>
				{#if !capped}
				<GoldText
					variant="ink"
					y={sizes.height * 0.33}
					text={inSpins}
					fontSize={Math.min(sizes.height * 0.105, (sizes.width * 1.45) / inSpins.length)}
					maxWidth={sizes.width * 0.9}
					letterSpacing={3}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
				{/if}
			{/snippet}
		</FreeSpinAnimation>
		<PressToContinue
			tone="light"
			label={gameText('back')}
			position="betweenBoardAndBottom"
			onpress={() => (counting ? finish() : resolveBack())}
		/>
	{/if}
</FadeContainer>
