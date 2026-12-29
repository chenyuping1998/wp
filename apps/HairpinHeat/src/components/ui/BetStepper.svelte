<script lang="ts">
	import { stateBet, stateBetDerived, stateConfig } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { getSocialTerms } from '../../game/socialTerms';
	import '../../game/htmlKit'; // the painted kit's --hh-* urls on :root (12-06)

	/**
	 * The − amount + stepper, this game's own.
	 *
	 * Replaces components-ui-html's BetMenuAmountToggle in the Bet menu and the
	 * Buy Bonus menu. That one draws its signs as TEXT — a "-" and a "+" at 2rem in
	 * whatever face the <button> falls back to — and a glyph is centred by its
	 * line box, not by its ink. The box was exactly centred (measured: 0px) and
	 * the "+" still sat visibly low, because a plus sign's ink hangs under the
	 * middle of the em box in most sans faces. Review read it as misaligned.
	 *
	 * So the signs here are not type. They are two bars drawn with CSS about the
	 * button's own centre, which cannot be off-centre whatever font loads.
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	// screen-reader names: "bet" is restricted in social play (→ "amount")
	const T = $derived(getSocialTerms());

	const options = $derived(stateConfig.betAmountOptions);
	const index = $derived(options.findIndex((option) => option === stateBet.betAmount));
	const downDisabled = $derived(index <= 0);
	const upDisabled = $derived(index === -1 || index >= options.length - 1);

	const step = (delta: number) => {
		const next = options[index + delta];
		if (next === undefined) return;
		// Through setBetAmount, like the shared toggle: a raw assignment skips the
		// server's limits and the affordability check.
		stateBetDerived.setBetAmount(next);
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

<div class="bet-stepper">
	<button
		class="sign"
		data-test="down-button"
		aria-label={`Decrease ${T.bet}`}
		disabled={downDisabled}
		onclick={() => step(-1)}
	>
		<i class="bar"></i>
	</button>

	<span class="amount">{numberToCurrencyString(stateBet.betAmount)}</span>

	<button
		class="sign"
		data-test="up-button"
		aria-label={`Increase ${T.bet}`}
		disabled={upDisabled}
		onclick={() => step(1)}
	>
		<i class="bar"></i>
		<i class="bar vertical"></i>
	</button>
</div>

<style lang="scss">
	/* 12-06: the bar's own painted round buttons (hud_1206/round_btn.png, the lit face on hover) carrying the drawn −
	   and ＋ icons (hud/icon_decrease / icon_increase), the amount in racing blue on the cream panel; no CSS-drawn
	   discs, gradients or glows (third review: Low quality assets). The icons are images centred by their box, so
	   the old reason for CSS bars (a "+" glyph sitting low in its line box) still holds. */
	.bet-stepper {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.75rem;
	}

	.amount {
		// Wide enough for "$1,000.00" so the two buttons do not jump sideways
		// every time the amount gains or loses a digit.
		min-width: 7.5rem;
		text-align: center;
		font-family: var(--hm-number-font, sans-serif);
		font-weight: 800;
		font-size: 1.6rem;
		line-height: 1;
		font-variant-numeric: tabular-nums;
		color: var(--capo-wine);
	}

	.sign {
		position: relative;
		flex: none;
		width: 3.2rem;
		height: 3.2rem;
		padding: 0;
		border: 0;
		border-radius: 50%;
		background: var(--hh-disc) center / contain no-repeat;
		filter: drop-shadow(0 3px 0 rgba(var(--capo-ink-deep-rgb), 0.3));
		cursor: pointer;
		transition: transform 0.1s ease;

		&::after {
			content: '';
			position: absolute;
			inset: 24%;
			background: center / contain no-repeat;
		}

		&[data-test='down-button']::after {
			background-image: var(--hh-ic-decrease);
		}

		&[data-test='up-button']::after {
			background-image: var(--hh-ic-increase);
		}

		&:hover:not(:disabled) {
			background-image: var(--hh-disc-lit);
		}

		&:active:not(:disabled) {
			transform: scale(0.94);
		}

		&:disabled {
			cursor: not-allowed;
			opacity: 0.4;
		}

		&:focus-visible {
			outline: 2px solid var(--capo-wine);
			outline-offset: 2px;
		}
	}

	.bar {
		display: none;
	}
</style>
