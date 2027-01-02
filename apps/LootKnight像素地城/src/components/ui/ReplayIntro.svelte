<script lang="ts">
	import { stateBet, stateReplay, stateUrlDerived } from 'state-shared';
	import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { zIndex } from 'constants-shared/zIndex';
	import { numberToCurrencyString, WIN_MAX_FRACTION_DIGITS } from 'utils-shared/amount';

	import { BOUNTY_BLADE_BET_MODE_META, FEATURE_BUYS } from '../../game/betModeMeta';
	import { gameText } from '../../game/i18nText';
	import { page } from '../../game/pageDot.svelte';
	import '../../game/pixelFrames';

	// Replay start card.
	//
	// A replay used to begin the instant the data arrived, with nothing said about
	// what was being replayed. Certification asks that the cost, the multiplier and
	// the final amount are all visible before it runs, so the round is gated behind
	// this panel.
	//
	// It is shown ONCE, before the first run. Re-running is the bar's replay button
	// instead — a panel that covered the board every time the round ended got in
	// the way of watching it.
	//
	// Stake.us naming: "Base Bet" / "Cost Multiplier" / "Payout Multiplier" are
	// restricted in social play and become "Base Play" / "Feature Multiplier" /
	// "Final Multiplier".

	type Props = {
		onstart: () => void;
	};

	const props: Props = $props();

	const social = stateUrlDerived.social();
	const lang = stateUrlDerived.lang();
	// Real-money play reads the card in the player's language (game/i18nText.ts,
	// 16 locales); social play is English-only and keeps the Stake.US naming.
	// Named pick(normal, social) like everywhere else so design/check_social_words
	// guards the social argument; the normal side is the i18nText key.
	const pick = (key: Parameters<typeof gameText>[0], socialText: string) => (social ? socialText : gameText(key));

	const L = {
		title: pick('replayTitle', 'Play Replay'),
		mode: pick('replayMode', 'Mode'),
		baseBet: pick('replayBaseBet', 'Base Play'),
		costMultiplier: pick('replayCostMult', 'Feature Multiplier'),
		// "Total Play Cost" would still carry the restricted word "cost"
		totalCost: pick('replayTotalCost', 'Total Play Amount'),
		payoutMultiplier: pick('replayPayoutMult', 'Final Multiplier'),
		totalWin: pick('replayTotalWin', 'Total Win'),
		start: pick('replayStart', 'Start Replay'),
		foot: pick('replayFoot', 'This is a replay of a previous round. No plays will be placed.'),
	};
	const rtl = lang === 'ar' ? 'rtl' : undefined;

	// The mode label has to read the way the game itself names the mode. The raw
	// key ("BONUS_HITS") and the buy-card caption ("BUY 500×") are both wrong here
	// — one is machine naming, the other is a call to action.
	//
	// Derived from FEATURE_TIERS rather than written out again. The hardcoded copy
	// that was here still said "Neon Nights" / "Sunset Hits" / "Ocean Drive" long
	// after the tiers became Soldier / Capo / The Don everywhere else, which is
	// exactly what a third handwritten list of the same three names gets you.
	const MODE_LABELS: Record<string, string> = {
		BASE: pick('modeBase', 'Base Game'),
		...Object.fromEntries(FEATURE_BUYS.map((buy) => [buy.mode, buy.title])),
	};

	const modeKey = $derived(`${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase());
	const modeLabel = $derived(MODE_LABELS[modeKey] ?? modeKey);
	const costMultiplier = $derived(BOUNTY_BLADE_BET_MODE_META[modeKey]?.costMultiplier ?? 1);

	// stateBet.betAmount is the base stake the replay was recorded at; the total
	// cost is that stake times the mode's cost multiplier.
	const baseBet = $derived(stateBet.betAmount);
	const totalCost = $derived(baseBet * costMultiplier);

	// stateReplay.round, not stateBet.betToResume — the latter is cleared the
	// moment the round starts, and this card is shown again afterwards.
	const round = $derived(
		stateReplay.round as unknown as { payoutMultiplier?: number; payout?: number } | null,
	);
	const payoutMultiplier = $derived(round?.payoutMultiplier ?? 0);
	// `payout` is authoritative and comes back in API units. The multiplier is the
	// fallback: like every book amount it is quoted against the base stake, not
	// against the total cost.
	const totalWin = $derived(
		typeof round?.payout === 'number'
			? round.payout / API_AMOUNT_MULTIPLIER
			: baseBet * payoutMultiplier,
	);

	const fmtMult = (value: number) => `${Number(value.toFixed(4))}x`;

	// The same six rows, handed to the bottom bar so they are still on screen
	// after the card is dismissed and after every run (stateReplay.summary).
	// Stake review of Deadwood Express, 2026-10-04: the replay's end bar lacked
	// the card's information. Ported from Deadwood's ReplayIntro (2026-10-14).
	$effect(() => {
		stateReplay.summary = [
			{ label: L.mode, value: modeLabel },
			{ label: L.baseBet, value: numberToCurrencyString(baseBet) },
			{ label: L.costMultiplier, value: fmtMult(costMultiplier) },
			{ label: L.totalCost, value: numberToCurrencyString(totalCost) },
			{ label: L.payoutMultiplier, value: fmtMult(payoutMultiplier), tone: 'win' },
			{ label: L.totalWin, value: numberToCurrencyString(totalWin, WIN_MAX_FRACTION_DIGITS), tone: 'win' },
		];
	});
</script>

<!-- above the paytable/info layer: the round must not start behind an open panel -->
<div class="replay-backdrop {page.shape}" style:z-index={zIndex.info + 10} style:--d={`${page.dot}px`}>
	<div class="replay-card" dir={rtl}>
		<h2>{L.title}</h2>

		<dl class="replay-rows">
			<div class="row">
				<dt>{L.mode}</dt>
				<dd class="accent">{modeLabel}</dd>
			</div>

			<div class="row spacer">
				<dt>{L.baseBet}</dt>
				<dd class="accent">{numberToCurrencyString(baseBet)}</dd>
			</div>
			<div class="row">
				<dt>{L.costMultiplier}</dt>
				<dd class="accent">{fmtMult(costMultiplier)}</dd>
			</div>
			<div class="row highlight">
				<dt>{L.totalCost}</dt>
				<dd class="accent big">{numberToCurrencyString(totalCost)}</dd>
			</div>

			<div class="row spacer">
				<dt>{L.payoutMultiplier}</dt>
				<dd class="win">{fmtMult(payoutMultiplier)}</dd>
			</div>
			<div class="row highlight">
				<dt>{L.totalWin}</dt>
				<!--
					Four decimals, like every other win figure. A stake is 2dp, but a
					win of 2000 book units on a minimum stake is $0.002 and renders as
					"$0.00" at 2dp — no longer matching the JSON the server sent, which
					is the certification line "Game displays sub-cent payouts
					correctly". The replay panel is exactly the surface that gets
					missed when sweeping for this.
				-->
				<dd class="win big">{numberToCurrencyString(totalWin, WIN_MAX_FRACTION_DIGITS)}</dd>
			</div>
		</dl>

		<button class="replay-start" onclick={props.onstart}>
			{L.start}
		</button>

		<p class="replay-foot">{L.foot}</p>
	</div>
</div>

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	.replay-backdrop { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; background: rgba(var(--capo-ink-deep-rgb), 0.8); }
	.replay-card {
		box-sizing: border-box;
		width: min(100vw, dots(236));
		max-height: 100vh;
		overflow-y: auto;
		border: dots(24) solid transparent;
		border-image: var(--pl-panel);
		image-rendering: pixelated;
		color: var(--capo-bone);
		font: 400 max(12px, dots(5.334)) / 1.3 var(--gb-body-font);
		text-align: center;
		padding-bottom: dots(4);
	}
	h2 {
		height: dots(24);
		margin: 0 0 dots(6);
		border: solid transparent;
		border-width: 0 dots(26);
		border-image: var(--pl-ribbon);
		font: 700 dots(8) / #{dots(19)} var(--hm-title-font);
		text-transform: uppercase;
		white-space: nowrap;
		text-shadow: var(--d) var(--d) 0 #681d36;
	}
	.replay-rows { margin: 0; border: dots(8) solid transparent; border-image: var(--pl-well); }
	.row { display: flex; align-items: center; justify-content: space-between; gap: dots(6); padding: dots(2) dots(3); text-align: start; }
	/* the stake's half and the win's */
	.spacer { margin-top: dots(3); border-top: var(--d) solid var(--lk-stone); padding-top: dots(4); }
	.highlight { font-weight: 700; }
	dt { color: var(--capo-parchment); }
	dd { margin: 0; font-weight: 700; color: var(--capo-gold); white-space: nowrap; }
	.win { color: var(--capo-gold-light); }
	.big { font: 700 dots(6.667) / 1.2 var(--hm-number-font); }
	.replay-start {
		width: 100%;
		margin-top: dots(6);
		box-sizing: border-box;
		min-height: dots(28);
		padding: 0 dots(8);
		border: solid transparent;
		border-width: dots(9) dots(10);
		border-image: var(--pl-gold);
		background: none;
		image-rendering: pixelated;
		font: 700 dots(6.667) / 1.2 var(--hm-title-font);
		color: var(--capo-ink-deep);
		cursor: pointer;
		&:hover { border-image: var(--pl-gold-lit); }
		&:active { border-image: var(--pl-gold-down); }
		&:focus-visible { outline: var(--d) solid var(--capo-bone); }
	}
	.replay-foot { margin: dots(5) 0 0; font-size: max(10px, dots(4)); color: var(--capo-parchment); }
	/* a short window: the two halves side by side, so that the plate that starts it is on the screen (self-check 11-14 [243]) */
	.small {
		.replay-card { width: min(100vw, dots(326)); padding: 0; border-width: dots(8) dots(16); border-image-width: dots(24); }
		h2 { margin-bottom: dots(2); }
		.replay-rows { display: grid; grid: auto-flow / 1fr 1fr; grid-template-rows: repeat(4, auto); grid-auto-flow: column; column-gap: dots(6); padding: 0; margin: 0 dots(4); }
		.row { padding: var(--d) 0; }
		.spacer { margin: 0; border: 0; }
		.replay-start { width: dots(180); margin-top: dots(3); }
		.replay-foot { margin-top: dots(2); }
	}
</style>
