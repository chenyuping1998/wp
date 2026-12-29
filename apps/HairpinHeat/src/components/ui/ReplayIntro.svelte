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
	/* 12-29: the same painted card as every other panel (game/htmlKit.ts: popup frame, red action pill), house-rules
	   D8 / D15. It was the template's near-black gradient card with a turquoise button, the first thing a reviewer
	   opening a replay link saw. */
	.replay-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
		/* as components-shared Popup's blur layer, behind the other panels */
		background: rgba(0, 0, 0, 0.5);
		backdrop-filter: blur(30px);
		-webkit-backdrop-filter: blur(30px);
		overflow-y: auto;
	}

	.replay-card {
		width: min(27rem, 100%);
		max-height: 100%;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 0.5rem 1rem 0.9rem;
		border: solid transparent;
		border-width: var(--hh-frame-w);
		border-image: var(--hh-frame) var(--hh-frame-cut) fill / var(--hh-frame-w) stretch;
		box-shadow: 0 8px 0 rgba(var(--capo-ink-deep-rgb), 0.35);
		color: var(--capo-ink);
		font-family: var(--gb-body-font);
		text-align: center;
	}

	.replay-badge {
		display: block;
		font-family: var(--hm-title-font);
		font-weight: 800;
		font-size: 0.85rem;
		letter-spacing: 0.14em;
		color: var(--capo-ink);
	}

	h2 {
		margin: 0.1rem 0 0.7rem;
		font-family: var(--hm-title-font);
		font-weight: 800;
		font-size: 1.7rem;
		letter-spacing: 0.04em;
		line-height: 1.1;
		color: var(--capo-wine);
	}

	.replay-rows {
		margin: 0;
		text-align: left;
	}

	.row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 0.34rem 0.55rem;
		font-size: 0.95rem;
	}

	/* a blank line between the cost group and the win group, so the two read as
	   separate halves rather than one long list */
	.row.spacer {
		margin-top: 0.6rem;
	}

	.row.highlight {
		margin-top: 0.1rem;
		padding: 0.42rem 0.55rem;
		background: rgba(var(--capo-ink-rgb), 0.09);
	}

	dt {
		font-weight: 600;
	}

	dd {
		margin: 0;
		font-weight: 800;
		font-variant-numeric: tabular-nums;
	}

	.accent {
		color: var(--capo-ink);
	}
	.win {
		color: #d8352a;
	}
	.big {
		font-size: 1.15rem;
	}

	.replay-start {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		width: 100%;
		min-height: 3.2rem;
		margin-top: 0.9rem;
		padding: 0 0.6rem;
		border: solid transparent;
		border-width: var(--hh-btn-w);
		border-image: var(--hh-btn) var(--hh-btn-cut) fill / var(--hh-btn-w) stretch;
		border-radius: 0;
		background: none;
		color: var(--capo-bone);
		font-family: var(--hm-title-font);
		font-size: 1.15rem;
		font-weight: 800;
		letter-spacing: 0.05em;
		cursor: pointer;
		transition: transform 0.1s ease;

		&:hover,
		&:focus-visible {
			border-image-source: var(--hh-btn-lit);
			outline: none;
		}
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

	.replay-start:active {
		transform: scale(0.985);
	}

	.replay-foot {
		margin: 0.6rem 0 0;
		font-size: 0.8rem;
		font-weight: 600;
		line-height: 1.3;
	}

	/* phones held upright: the thinner rail (htmlKit KIT_SCALE_S) */
	@media (max-width: 500px) {
		.replay-card {
			padding: 0.6rem 0.8rem 0.8rem;
			border-width: var(--hh-frame-w-s);
			border-image-width: var(--hh-frame-w-s);
		}
		.replay-start {
			border-width: var(--hh-btn-w-s);
			border-image-width: var(--hh-btn-w-s);
		}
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
			width: min(40rem, 100%);
			padding: 0.2rem 0.8rem 0.5rem;
			border-width: var(--hh-frame-w-s);
			border-image-width: var(--hh-frame-w-s);
		}
		h2 {
			margin: 0 0 0.4rem;
			font-size: 1.3rem;
		}
		.replay-rows {
			display: grid;
			grid-template-columns: 1fr 1fr;
			grid-template-rows: repeat(4, auto);
			grid-auto-flow: column;
			column-gap: 1.2rem;
			align-content: start;
		}
		.row,
		.row.spacer {
			margin-top: 0;
			padding: 0.24rem 0.45rem;
			font-size: 0.88rem;
		}
		.row.highlight {
			margin-top: 0.1rem;
			padding: 0.32rem 0.45rem;
		}
		.replay-start {
			min-height: 2.7rem;
			margin-top: 0.6rem;
			border-width: var(--hh-btn-w-s);
			border-image-width: var(--hh-btn-w-s);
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
			padding: 0 0.4rem 0.1rem;
			border-width: 12px 10px 10px 11px;
			border-image-width: 12px 10px 10px 11px;
		}
		.replay-badge {
			font-size: 0.72rem;
		}
		h2 {
			margin: 0 0 0.2rem;
			font-size: 1.15rem;
		}
		.replay-rows {
			column-gap: 0.6rem;
		}
		.row,
		.row.spacer {
			padding: 0.12rem 0.25rem;
			font-size: 0.86rem;
			gap: 0.4rem;
		}
		.row.highlight {
			padding: 0.16rem 0.25rem;
		}
		.big {
			font-size: 0.96rem;
		}
		.replay-start {
			min-height: 2.3rem;
			margin-top: 0.3rem;
			border-width: 6px 8px;
			border-image-width: 6px 8px;
			font-size: 1rem;
		}
		.replay-foot {
			margin-top: 0.25rem;
			font-size: 0.74rem;
		}
	}
</style>
