<script lang="ts">
	import { stateBet, stateBetDerived, stateConfig } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import type { EmitterEventSound } from '../Sound.svelte';
	import { getSocialTerms } from '../../game/socialTerms';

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
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal | EmitterEventSound>();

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
		eventEmitter.broadcast({ type: 'soundOnce', name: delta > 0 ? 'ui_bet_up' : 'ui_bet_down' });
	};
</script>

<!-- less at the left, more at the right, as on the bar: in Arabic too -->
<div class="bet-stepper" dir="ltr">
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
		font-weight: 700;
		font-size: 1.25rem;
		line-height: 1;
		font-variant-numeric: tabular-nums;
		color: var(--marg-gold-light);
		text-shadow: 0 0 10px rgba(var(--marg-gold-rgb), 0.35);
	}

	.sign {
		position: relative;
		flex: none;
		width: 2.75rem;
		height: 2.75rem;
		padding: 0;
		/* the bar's own round button, its lit drawing under the pointer */
		border: 0;
		border-radius: 50%;
		background: var(--marg-kit-disc) center / 100% 100% no-repeat;
		cursor: pointer;
		transition: transform 0.1s ease;

		&:hover:not(:disabled) {
			background-image: var(--marg-kit-disc-lit);
		}

		&:active:not(:disabled) {
			transform: scale(0.94);
		}

		&:disabled {
			cursor: not-allowed;
			opacity: 0.35;
		}

		&:focus-visible {
			outline: 2px solid var(--marg-gold-light);
			outline-offset: 2px;
		}
	}

	// Both bars are positioned from the button's centre with a translate, so
	// they are centred by geometry, never by font metrics.
	.bar {
		position: absolute;
		left: 50%;
		top: 50%;
		width: 36%;
		height: 4px;
		border-radius: 2px;
		background: var(--marg-vellum);
		transform: translate(-50%, -50%);

		&.vertical {
			transform: translate(-50%, -50%) rotate(90deg);
		}
	}
</style>
