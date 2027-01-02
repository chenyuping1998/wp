<script lang="ts">
	import { stateBet, stateBetDerived, stateConfig } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { getSocialTerms } from '../../game/socialTerms';
	import { page } from '../../game/pageDot.svelte';
	import DisplayWord from './DisplayWord.svelte';
	import KitArt from './KitArt.svelte';

	/** The − amount + stepper of the buy menu, in the kit's plates. */
	/** `dot`: the page's own, where it is not the menus' common one */
	const props: { dot?: number } = $props();
	const dot = $derived(props.dot ?? page.dot);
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
		<KitArt name="ic_minus" />
	</button>

	<span class="amount"><DisplayWord text={numberToCurrencyString(stateBet.betAmount)} {dot} maxWidth={dot * 90} /></span>

	<button
		class="sign"
		data-test="up-button"
		aria-label={`Increase ${T.bet}`}
		disabled={upDisabled}
		onclick={() => step(1)}
	>
		<KitArt name="ic_plus" />
	</button>
</div>

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	/* the stake is the number the player must not miss: big, on a well of its own */
	.bet-stepper { display: flex; align-items: center; justify-content: center; gap: dots(3); }
	.amount {
		box-sizing: border-box;
		min-width: dots(104);
		height: dots(26);
		border: dots(8) solid transparent;
		border-image: var(--pl-well);
		display: flex;
		align-items: center;
		justify-content: center;
	}
	.sign {
		box-sizing: border-box;
		width: dots(24);
		height: dots(24);
		padding: 0;
		border: solid transparent;
		border-width: dots(9) dots(10);
		border-image: var(--pl-stone);
		background: none;
		cursor: pointer;
		display: grid;
		place-items: center;
		image-rendering: pixelated;
		&:hover:not(:disabled) { border-image: var(--pl-stone-lit); }
		&:active:not(:disabled) { border-image: var(--pl-stone-down); }
		&:disabled { cursor: not-allowed; opacity: 0.4; }
		&:focus-visible { outline: var(--d) solid var(--capo-gold-light); }
	}
</style>
