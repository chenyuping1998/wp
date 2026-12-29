<script lang="ts">
	import { stateBet, stateReplay, stateUrlDerived } from 'state-shared';
	import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { zIndex } from 'constants-shared/zIndex';
	import { numberToCurrencyString, WIN_MAX_FRACTION_DIGITS } from 'utils-shared/amount';

	import { BET_MODE_META, MODE_NAME } from '../../game/betModeMeta';
	import { formatNumberIn } from '../../game/featureRules';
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
		totalCost: pick('replayTotalCost', 'Total Play Worth'),
		payoutMultiplier: pick('replayPayoutMult', 'Final Multiplier'),
		totalWin: pick('replayTotalWin', 'Total Win'),
		start: pick('replayStart', 'Start Replay'),
		foot: pick('replayFoot', 'This is a replay of a previous round. No plays will be placed.'),
	};
	const rtl = lang === 'ar' ? 'rtl' : undefined;

	// the mode's name as the buy menu has it (game/betModeMeta.ts), never the raw key
	const MODE_LABELS: Record<string, string> = {
		BASE: pick('modeBase', 'Base Game'),
		...MODE_NAME,
	};

	const modeKey = $derived(`${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase());
	const modeLabel = $derived(MODE_LABELS[modeKey] ?? modeKey);
	const costMultiplier = $derived(BET_MODE_META[modeKey]?.costMultiplier ?? 1);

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

	const fmtMult = (value: number) => `${formatNumberIn(lang, value)}×`;

	// The same six rows, handed to the bottom bar so they are still on screen
	// after the card is dismissed and after every run (stateReplay.summary): a
	// review has asked for the card's information on the replay's end bar.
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
				<dd>{modeLabel}</dd>
			</div>

			<div class="row spacer">
				<dt>{L.baseBet}</dt>
				<dd>{numberToCurrencyString(baseBet)}</dd>
			</div>
			<div class="row">
				<dt>{L.costMultiplier}</dt>
				<dd>{fmtMult(costMultiplier)}</dd>
			</div>
			<div class="row">
				<dt>{L.totalCost}</dt>
				<dd class="big">{numberToCurrencyString(totalCost)}</dd>
			</div>

			<div class="row spacer">
				<dt>{L.payoutMultiplier}</dt>
				<dd class="win">{fmtMult(payoutMultiplier)}</dd>
			</div>
			<div class="row">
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
			The play mark is drawn, not typed: most platforms hand a typed one to the colour emoji font.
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
	/* The game's own card and button (game/htmlKit.ts), as every other card has (house-rules A21). */
	.replay-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
		background: rgba(var(--marg-ink-deep-rgb), 0.86);
		backdrop-filter: blur(8px);
		-webkit-backdrop-filter: blur(8px);
		overflow-y: auto;
	}

	/* The card is a column whose rows block is the only part that may shrink or
	   scroll: the Start button and the footnote always stay on screen. On a
	   pop-out S window (400×225) a button below the fold means the replay cannot
	   be started, which a review has returned a game for. */
	.replay-card {
		width: min(26rem, 100%);
		max-height: 100%;
		display: flex;
		flex-direction: column;
		overflow: hidden;
		box-sizing: border-box;
		padding: 0.5rem 0.9rem 0.6rem;
		border-style: solid;
		border-color: transparent;
		border-width: 35px;
		border-image: var(--marg-kit-panel) 125 fill / 50px stretch;
		background: var(--marg-kit-panel-under);
		color: var(--marg-kit-panel-text);
		font-family: var(--gb-body-font, sans-serif);
		/* the weight the face is drawn in, for the words it does not have too (Modals.svelte) */
		font-weight: 600;
		text-align: center;
	}

	.replay-badge {
		align-self: center;
		font-weight: 700;
		font-size: max(0.8rem, var(--marg-least));
		letter-spacing: 0.16em;
		text-indent: 0.16em;
		color: var(--marg-vermilion-deep);
	}

	h2 {
		margin: 0.2rem 0 0.7rem;
		/* room for the marks over a capital (Ã) under the line above */
		padding-top: 0.2em;
		font-family: var(--marg-heading-font);
		font-weight: 700;
		text-transform: uppercase;
		font-size: 1.5rem;
		line-height: 1.15;
	}

	.replay-rows {
		flex: 1 1 auto;
		min-height: 0;
		overflow-y: auto;
		margin: 0;
		padding: 0 0.2rem;
		text-align: start;
	}

	.row {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 1rem;
		padding: 0.3rem 0;
		font-size: max(0.9rem, var(--marg-least));
	}

	/* the two halves, what it cost and what it paid, are ruled off like a bill */
	.row.spacer {
		margin-top: 0.5rem;
		padding-top: 0.6rem;
		border-top: 2px solid rgba(var(--marg-gold-dark-rgb), 0.55);
	}

	dt {
		opacity: 0.86;
	}

	dd {
		margin: 0;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
	}

	.win {
		color: var(--marg-vermilion-deep);
	}
	.big {
		font-size: 1.15rem;
	}

	.replay-start {
		flex: none;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		width: 100%;
		margin-top: 0.8rem;
		padding: 0.35rem 0.6rem;
		border-style: solid;
		border-color: transparent;
		border-width: 12px;
		border-image: var(--marg-kit-cta) 27 fill / 15px stretch;
		background: none;
		color: var(--marg-kit-cta-text);
		font-family: var(--hm-title-font, serif);
		font-size: 1.05rem;
		font-weight: 700;
		line-height: 1.1;
		cursor: pointer;
		transition: transform 0.1s ease;
	}

	/* sized off the label, in the label's own ink */
	.replay-start-mark {
		height: 0.85em;
		width: auto;
		fill: currentColor;
		flex: none;
	}

	.replay-start:hover {
		border-image-source: var(--marg-kit-cta-lit);
	}
	.replay-start:active {
		transform: scale(0.985);
	}

	.replay-foot {
		text-wrap: balance;
		margin: 0.6rem 0 0;
		font-size: max(0.72rem, var(--marg-least));
		opacity: 0.8;
	}

	/* Short landscape windows (pop-out S is 400×225): the six rows go into a
	   3×2 grid, the heading shrinks to one line, and everything fits without
	   scrolling so the whole summary and the Start button are visible at once. */
	@media (max-height: 420px) {
		.replay-backdrop {
			padding: 0.4rem;
		}
		.replay-card {
			width: min(38rem, 100%);
			/* over the first line: the marks on its capitals, which the card would cut off */
			padding: 0.25rem 0.3rem 0;
			border-width: 13px;
			border-image-width: 18px;
		}
		.replay-badge {
			font-size: var(--marg-least);
		}
		h2 {
			margin: 0.15rem 0 0;
			font-size: 1rem;
		}
		.replay-rows {
			margin-top: 0.2rem;
			padding: 0;
			display: grid;
			grid-template-columns: repeat(3, 1fr);
			grid-auto-flow: row;
			gap: 0.2rem 0.5rem;
			text-align: center;
		}
		.row,
		.row.spacer {
			margin: 0;
			padding: 0.15rem 0.25rem;
			border: 0;
			align-items: center;
			flex-direction: column;
			justify-content: center;
			gap: 0.05rem;
			font-size: max(0.68rem, var(--marg-least));
			line-height: 1.15;
		}
		.big {
			font-size: max(0.8rem, var(--marg-least));
		}
		.replay-start {
			margin-top: 0.3rem;
			padding: 0 0.6rem;
			border-width: 9px;
			border-image-width: 10px;
			font-size: max(0.9rem, var(--marg-least));
		}
		.replay-foot {
			margin-top: 0.25rem;
			font-size: var(--marg-least);
		}
	}

	/* Pop-out S itself: the root is 12 px there, so the sizes are said in pixels (Engine [195]) */
	@media (max-height: 260px) and (max-width: 500px) {
		.replay-badge {
			font-size: 10.5px;
		}
		h2 {
			font-size: 15px;
		}
		.replay-rows {
			gap: 0.2rem 0.3rem;
		}
		.row,
		.row.spacer {
			padding: 0.2rem 0;
			font-size: 11px;
		}
		.big {
			font-size: 12.5px;
		}
		.replay-start {
			font-size: 14px;
		}
		.replay-foot {
			font-size: 10.5px;
			line-height: 1.15;
		}
	}
</style>
