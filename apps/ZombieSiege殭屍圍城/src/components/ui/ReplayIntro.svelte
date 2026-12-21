<script lang="ts">
	import { stateBet, stateReplay, stateUrlDerived } from 'state-shared';
	import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { zIndex } from 'constants-shared/zIndex';
	import { numberToCurrencyString, WIN_MAX_FRACTION_DIGITS } from 'utils-shared/amount';

	import { BOUNTY_BLADE_BET_MODE_META, FEATURE_BUYS } from '../../game/betModeMeta';
	import { gameText } from '../../game/i18nText';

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
		badge: pick('replayBadge', 'REPLAY'),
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
<div class="replay-backdrop" style:z-index={zIndex.info + 10}>
	<div class="replay-card" dir={rtl}>
		<span class="replay-badge">{L.badge}</span>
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

		<!--
			The play mark is drawn, not typed. It was a literal ▶ (U+25B6 BLACK
			RIGHT-POINTING TRIANGLE), which most platforms hand to the colour emoji
			font — so on the magenta button it arrived as a black-and-white system
			glyph at whatever size and baseline that font chose, ignoring the button's
			colour entirely. Same class of defect as the volatility bolts on the
			opening card, same fix.
		-->
		<button class="replay-start" onclick={props.onstart}>
			<svg class="replay-start-mark" viewBox="0 0 12 14" aria-hidden="true">
				<path d="M1 1v12l10-6z" />
			</svg>
			{L.start}
		</button>

		<p class="replay-foot">{L.foot}</p>
	</div>
</div>

<style lang="scss">
	/* Capo Nostra palette: near-black card, gold trim, and the tier titles in
	   Cinzel — the same treatment as the Buy Bonus card and the panel headings.
	   What was here was Hot Miami's: indigo card, hot-magenta cost side, cyan win
	   side. Replay is a screen the operator opens from a round history, so it is
	   as player-facing as the paytable and cannot be the one panel still in the
	   old game's colours. Cost stays the muted gold and the win the bright cream,
	   so the two halves still separate without a second hue. */
	.replay-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
		background: rgba(var(--hs-ui-ink-deep-rgb), 0.86);
		overflow-y: auto;
	}

	.replay-card {
		width: min(24rem, 100%);
		max-height: 100%;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 0.5rem 0.7rem;
		/* stepped slate plate (game/pixelFrames.ts) */
		border: 24px solid transparent;
		border-image: var(--hs-px-frame-panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--hs-ui-bone);
		font-family: var(--gb-body-font, sans-serif);
		text-align: center;
	}

	.replay-badge {
		display: inline-block;
		padding: 0.2rem 0.7rem;
		background: var(--hs-ui-gold);
		box-shadow: 3px 3px 0 var(--hs-ui-ink-deep);
		color: var(--hs-ui-ink-deep);
		font-family: var(--hs-type-title-font, sans-serif);
		font-weight: 800;
		font-size: 0.7rem;
		letter-spacing: 0.08em;
	}

	h2 {
		margin: 0.55rem 0 1rem;
		font-family: var(--hs-type-title-font, serif);
		font-weight: 700;
		font-size: 1.5rem;
		letter-spacing: 0.08em;
		color: var(--hs-ui-gold-light);
		text-shadow: 3px 3px 0 var(--hs-ui-ink-deep);
	}

	.replay-rows {
		margin: 0;
		padding: 0.85rem;
		background: var(--hs-ui-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--hs-px-stone);
		text-align: left;
	}

	.row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 0.32rem 0;
		font-size: 0.85rem;
	}

	/* a blank line between the cost group and the win group, so the two read as
	   separate halves rather than one long list */
	.row.spacer {
		margin-top: 0.7rem;
	}

	.row.highlight {
		margin-top: 0.15rem;
		padding: 0.45rem 0.55rem;
		background: var(--hs-px-slate);
	}

	dt {
		opacity: 0.75;
	}

	dd {
		margin: 0;
		font-weight: 700;
	}

	.accent {
		color: var(--hs-ui-gold);
	}
	.win {
		color: var(--hs-ui-gold-light);
	}
	.big {
		font-size: 1.05rem;
	}

	.replay-start {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		width: 100%;
		margin-top: 1rem;
		padding: 0.2rem 1rem;
		border: 12px solid transparent;
		border-image: var(--hs-px-btn-gold) 32 fill / 12px stretch;
		border-radius: 0;
		image-rendering: pixelated;
		background: none;
		box-shadow: none;
		color: var(--hs-ui-ink-deep);
		font-family: var(--hs-type-title-font, serif);
		font-size: 1.05rem;
		font-weight: 700;
		cursor: pointer;
		transition:
			filter 0.2s ease,
			transform 0.1s ease;
	}

	/* Sized off the label rather than in rem, so the mark tracks the button text
	   at any root size. `currentColor` is the point of drawing it: it takes the
	   button's own ink, which the emoji glyph could not. */
	.replay-start-mark {
		height: 0.85em;
		width: auto;
		fill: currentColor;
		flex: none;
	}

	.replay-start:hover {
		border-image-source: var(--hs-px-btn-gold-lit);
	}
	.replay-start:active {
		transform: translateY(2px);
	}

	.replay-foot {
		margin: 0.7rem 0 0;
		font-size: 0.7rem;
		opacity: 0.6;
	}

	/* Short landscape windows (pop-out L 800x450, pop-out S 400x225): the card
	   must fit with Start Replay on screen, no scrolling (self-check 2026-11-14
	   [243]: the button was at y 306-345 of a 225 px window). The rows go into
	   two columns, the cost half left and the win half right, and everything
	   tightens. */
	@media (max-height: 34rem) and (min-aspect-ratio: 4/3) {
		.replay-backdrop {
			padding: 0.5rem;
		}
		.replay-card {
			width: min(36rem, 100%);
			padding: 0.8rem 1rem;
		}
		h2 {
			margin: 0.3rem 0 0.55rem;
			font-size: 1.2rem;
		}
		.replay-rows {
			display: grid;
			grid-template-columns: 1fr 1fr;
			grid-template-rows: repeat(4, auto);
			grid-auto-flow: column;
			column-gap: 1.2rem;
			padding: 0.55rem 0.7rem;
			align-content: start;
		}
		.row,
		.row.spacer {
			margin-top: 0;
			padding: 0.22rem 0;
			font-size: 0.8rem;
		}
		.row.highlight {
			margin-top: 0.1rem;
			padding: 0.3rem 0.45rem;
		}
		.replay-start {
			margin-top: 0.6rem;
			padding: 0.55rem 1rem;
		}
		.replay-foot {
			margin-top: 0.4rem;
		}
	}

	@media (max-height: 17rem) and (min-aspect-ratio: 4/3) {
		.replay-backdrop {
			padding: 0.25rem;
		}
		.replay-card {
			padding: 0.4rem 0.7rem 0.45rem;
			border-radius: 10px;
		}
		.replay-badge {
			font-size: 0.6rem;
			padding: 0.1rem 0.5rem;
		}
		h2 {
			margin: 0.15rem 0 0.3rem;
			font-size: 0.95rem;
		}
		.replay-rows {
			padding: 0.3rem 0.5rem;
			column-gap: 0.8rem;
		}
		.row,
		.row.spacer {
			padding: 0.1rem 0;
			font-size: 0.66rem;
			gap: 0.5rem;
		}
		.row.highlight {
			padding: 0.15rem 0.35rem;
		}
		.big {
			font-size: 0.78rem;
		}
		.replay-start {
			margin-top: 0.35rem;
			padding: 0.35rem 0.8rem;
			font-size: 0.85rem;
		}
		.replay-foot {
			margin-top: 0.2rem;
			font-size: 0.58rem;
		}
	}
</style>
