<script lang="ts">
	import { stateBet, stateBetDerived, stateConfig } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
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
	/* Loot Knight 12-05: pixel stepper. The stake is the number the player must not miss
	   (feedback: 押注數字要明顯), so it is big, gold, in the pixel face on a sunken ink well;
	   the buttons are stepped stone plates (--btn-stone from the buy menu, a flat fallback elsewhere). */
	.bet-stepper {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.6rem;
	}

	.amount {
		// Wide enough for "$1,000.00" so the two buttons do not jump sideways.
		min-width: 9.5rem;
		padding: 0.45rem 0.9rem;
		text-align: center;
		font-family: var(--hs-type-number-font, sans-serif);
		font-weight: 700;
		font-size: 1.75rem;
		line-height: 1;
		font-variant-numeric: tabular-nums;
		color: var(--hs-ui-gold-light);
		text-shadow: 3px 3px 0 var(--hs-ui-ink-deep);
		background: var(--hs-ui-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--hs-px-stone);
	}

	.sign {
		position: relative;
		flex: none;
		width: 3rem;
		height: 3rem;
		padding: 0;
		box-sizing: border-box;
		border: 12px solid var(--hs-px-stone);
		border-image: var(--btn-stone, none) 32 fill / 12px stretch;
		background: none;
		image-rendering: pixelated;
		cursor: pointer;

		&:hover:not(:disabled) {
			border-image-source: var(--btn-stone-lit, none);
		}

		&:active:not(:disabled) {
			transform: translateY(2px);
		}

		&:disabled {
			cursor: not-allowed;
			opacity: 0.35;
		}

		&:focus-visible {
			outline: 3px solid var(--hs-ui-gold-light);
			outline-offset: 2px;
		}
	}

	// Both bars are positioned from the button's centre with a translate, so
	// they are centred by geometry, never by font metrics. Square ends: pixel art.
	.bar {
		position: absolute;
		left: 50%;
		top: 50%;
		width: 15px;
		height: 3px;
		background: var(--hs-ui-gold-light);
		transform: translate(-50%, -50%);

		&.vertical {
			transform: translate(-50%, -50%) rotate(90deg);
		}
	}
</style>
