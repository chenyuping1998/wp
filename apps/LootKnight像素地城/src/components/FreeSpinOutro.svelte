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
	import { BOARD_ART_DOT } from '../game/constants';
	import { displaySize, displayWide } from '../game/displayText';
	import { FadeContainer } from 'components-pixi';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { CanvasSizeRectangle } from 'components-layout';
	import { stateUi } from 'state-shared';

	import { getContext } from '../game/context';
	import { canvasLine, gameText } from '../game/i18nText';
	import { FEATURE_NAMES } from '../game/featureRules';
	import { featureScaled } from '../game/timeScale';
	import { shouldAutoAdvance } from '../game/autoAdvance';
	import FreeSpinAnimation from './FreeSpinAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinCoins from './WinCoins.svelte';
	import PixelText from './PixelText.svelte';
	import DisplayText from './DisplayText.svelte';
	import Hoard from './Hoard.svelte';
	import FxBurst from './FxBurst.svelte';
	import Embers from './Embers.svelte';
	import CardCast from './CardCast.svelte';
	import type { CardAct } from '../game/cardCast';
	import { musicClock } from '../game/musicClock';
	import { countBeat, countStep } from '../game/countBeat';
	import { Container } from 'pixi-svelte';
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

	const title = $derived(bonusType === 'SFG' ? FEATURE_NAMES.sfg : FEATURE_NAMES.fg);
	const lead = canvasLine(gameText('youHaveWon'));
	const inSpins = $derived(canvasLine(gameText('inFreeSpins', { n: stateUi.freeSpinCounterTotal })));

	const COUNT_MS = 2400;
	// Review 2026-11-18 ("Poor animations"): the outro was the same still card for
	// six seconds. The count now starts once the card has landed; when it lands
	// on the total the hunted target's poster is cut through (white flash, a
	// ink brush cut (not red: no blood, SPEC), the paper halves slide apart a little), the total
	// slams with a burst and a shake, and afterwards it keeps a heartbeat while
	// embers drift. `clock` runs from the moment the outro shows.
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
		sinceCut < 0 ? 1 : sinceCut < 0.3 ? 1 + 0.35 * (1 - sinceCut / 0.3) ** 2 : 1 + 0.07 * beat,
	);

	// ── the card, and the boss beside it ──
	const board = $derived(context.stateGameDerived.boardLayout());
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(main.width < main.height);
	const dot = $derived(BOARD_ART_DOT * board.scale);
	const total = $derived(bookEventAmountToCountUpString(amount, amount));
	/** in dots of the board; the card is cut to the total it will show */
	const most = $derived(Math.min(330, Math.floor(main.width / dot) - 12));
	const size = $derived(displaySize(total, most - 36, 4, true));
	const card = $derived({ width: Math.max(226, Math.min(most, displayWide(total, size, true) + 40)), height: 152 + 14 * (size - 3) });
	const boss = $derived.by(() => {
		if (portrait) {
			const high = Math.min(main.height * 0.28, board.y - (card.height * dot) / 2 - 20);
			return { x: main.width / 2, y: board.y - (card.height / 2 - 4) * dot, high, cardX: main.width / 2 - board.x };
		}
		const high = main.height * 0.72;
		const wide = high * 0.74;
		const left = Math.max(0, (main.width - wide - card.width * dot) / 2);
		return { x: left + wide / 2 - 4 * dot, y: main.height * 0.92, high, cardX: left + wide + (card.width * dot) / 2 - board.x };
	});
	const posterIn = $derived(Math.min(1, Math.max(0, (clock - 0.15) / 0.3)));
	/** the boss slides in watching while the total counts; when it lands his staff goes up (the side-strip one stands down meanwhile) */
	/** 12-25: performance.now() of the beat the count ends on: she winds up for it while it runs */
	let landAt = $state(0);
	/** the player tapped the count to its end: she reacts at once */
	let early = $state(false);
	const outroAct = $derived<CardAct>(
		early
			? { clip: 'win_big', seq: 2, quick: featureTimeScale() > 1 }
			: { clip: 'watch', seq: landAt ? 1 : 0, at: landAt ? [landAt] : [], quick: featureTimeScale() > 1 },
	);

	context.eventEmitter.subscribeOnMount({
		freeSpinOutroShow: async (event) => {
			amount = event.amount;
			bonusType = event.bonusType;
			capped = !!event.capped;
			shown = 0;
			show = true;
			counting = true;
			early = false;
			landAt = 0;
			runClock();
			await new Promise<void>((resolve) => setTimeout(resolve, featureScaled(COUNT_DELAY_MS)));
			await new Promise<void>((resolve) => {
				const start = performance.now();
				landAt = musicClock.next(featureScaled(COUNT_MS));
				const tick = countBeat({
					landAt,
					from: start,
					play: (at, left) => context.eventEmitter.broadcast({ type: 'soundCue', name: 'count_tick', volume: 0.26 + 0.3 / (1 + left), rate: musicClock.step(countStep(left)), fit: true, at }),
				});
				let done = false;
				let rung = false;
				/** (said on the total, whenever it stops) */
				const leave = (at?: number) => amount > 0 && context.eventEmitter.broadcast({ type: 'soundVoice', cue: 'leave', who: 'rival', at, delay: 380 });
				/** the stamp the count stops on: put on the beat a frame or two ahead of it, at once when it is cut short */
				const ring = (at?: number) => {
					if (!rung) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing', at });
					if (!rung) leave(at);
					rung = true;
				};
				finish = () => {
					done = true;
					early = true;
				};
				const frame = (now: number) => {
					const p = done ? 1 : Math.min(1, (now - start) / (landAt - start));
					if (!done) tick(now);
					if (!done && landAt - now < 45) ring(landAt);
					shown = amount * (1 - (1 - p) ** 3);
					if (p < 1) return void requestAnimationFrame(frame);
					ring();
					resolve();
				};
				requestAnimationFrame(frame);
			});
			shown = amount;
			counting = false;
			cutAt = clock;
			burst = true;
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
			<Container x={boss.x - 700 * (1 - posterIn) ** 3 + (shake ? Math.sin(clock * 90) * 8 * shake : 0)} y={boss.y} alpha={posterIn > 0 ? 1 : 0}>
				<CardCast who="rival" height={boss.high} act={outroAct} facing={portrait ? 'left' : 'right'} again={1.4}>
					{#snippet fallback()}{/snippet}
				</CardCast>
			</Container>
		</MainContainer>
		<!-- behind the card: they never cross the total -->
		<Embers active={show} />
		<!-- the total as large as the card can say it: its size is the one the last amount fits, so it does not change while
		     it counts (12-05 「結算牌子太大 字太小」) -->
		<FreeSpinAnimation immediate width={card.width} height={card.height} dx={boss.cardX}>
			{#snippet children({ dot })}
				{@const face = (card.width - 30) * dot}
				{@const top = -card.height / 2}
				<!-- the gold runs up the card's foot as the total counts -->
				<Hoard kind="lkHeap" x={0} y={(card.height / 2 + 8) * dot} {dot} value={shown / Math.max(1, amount)} rain={counting ? 22 : 0} from={card.height * dot * 1.6} />
				<Container>
				<DisplayText text={title} {dot} size={1} metal={bonusType === 'SFG' ? 'ruby' : 'gold'} y={(top + 24) * dot} maxWidth={face} />
				<PixelText text={lead} {dot} size={2} y={(top + 46) * dot} maxWidth={face} />
				<Container y={(top + 62 + 7 * size) * dot} scale={numberScale}>
					<DisplayText text={bookEventAmountToCountUpString(shown, amount)} {dot} {size} even metal="ember" maxWidth={face} />
				</Container>
				{#if !capped}
					<PixelText text={inSpins} {dot} size={2} y={(top + 74 + 14 * size) * dot} maxWidth={face} />
				{/if}
				</Container>
				{#if burst}
					<FxBurst y={(top + 62 + 7 * size) * dot} scale={1.5} oncomplete={() => (burst = false)} />
				{/if}
			{/snippet}
		</FreeSpinAnimation>
		<PressToContinue
			dx={boss.cardX + board.x - main.width / 2}
			label={gameText('back')}
			onpress={() => (counting ? finish() : resolveBack())}
		/>
	{/if}
</FadeContainer>
