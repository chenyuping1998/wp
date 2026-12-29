<script lang="ts">
	// The shared components-ui-html confirm, plus two things the 2026-12-17
	// self-check asked for (selfcheck-1216/REPORT.md):
	//   [222] CONFIRM prices the buy again — stake × the mode's multiplier against
	//         the balance — and raises the insufficient-balance notice instead of
	//         sending a play the balance cannot cover;
	//   A14   the dialog shows that price, so what the player confirms is what is
	//         charged (it only said "100× your bet").
	// Local to Static Shift so no other game's dialog changes with it.
	import { Button, Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateBet, stateBetDerived, stateModal, stateUi, INFINITY_MARK } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';

	import BaseIcon from 'components-ui-html/src/components/BaseIcon.svelte';
	import BaseTitle from 'components-ui-html/src/components/BaseTitle.svelte';
	import BaseContent from 'components-ui-html/src/components/BaseContent.svelte';
	import BaseScrollable from 'components-ui-html/src/components/BaseScrollable.svelte';
	import BaseButtonWrap from 'components-ui-html/src/components/BaseButtonWrap.svelte';
	import BaseButtonContent from 'components-ui-html/src/components/BaseButtonContent.svelte';
	import { stateBonus, stateBonusDerived } from 'components-ui-html/src/stateBonus.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	const price = $derived(stateBet.betAmount * (stateBonusDerived.selectedBetModeData()?.costMultiplier ?? 1));
	const affordable = $derived(stateBet.betAmount > 0 && Math.round(price * 1e6) <= Math.round(stateBet.balanceAmount * 1e6));

	const confirm = () => {
		if (!affordable) {
			stateModal.modal = { name: 'message', message: 'insufficientFunds' };
			return;
		}
		// a switched-on mode is back once the bought round is over (stateBet.leaveBuyMode)
		const previousMode = stateBetDerived.activeBetMode()?.type === 'activate' ? stateBet.activeBetModeKey : 'BASE';
		stateBet.activeBetModeKey = stateBonus.selectedBetModeKey;
		stateModal.modal = null;

		if (stateBonusDerived.selectedBetModeData().type === 'buy') {
			stateBet.returnBetModeKey = previousMode;
			eventEmitter.broadcast({ type: 'bet' });
		}

		if (stateBonusDerived.selectedBetModeData().type === 'activate') {
			stateUi.autoSpinsLossLimitText = INFINITY_MARK;
			stateUi.autoSpinsSingleWinLimitText = INFINITY_MARK;
		}
	};
</script>

{#if stateModal.modal?.name === 'buyBonusConfirm'}
	<Popup zIndex={zIndex.dialog} onclose={() => (stateModal.modal = { name: 'buyBonus' })}>
		<BaseContent maxWidth="500px">
			<BaseTitle>
				{stateBonusDerived.selectedBetModeData().text.title}
			</BaseTitle>
			<BaseScrollable type="column">
				<span class="ss-confirm-text">{stateBonusDerived.selectedBetModeData().text.dialog}</span>
			</BaseScrollable>
			<div class="ss-confirm-price" data-test="confirm-price">{numberToCurrencyString(price)}</div>
			<BaseButtonWrap type="max-width">
				<Button
					data-test="confirm-button"
					onclick={() => {
						eventEmitter.broadcast({ type: 'soundPressGeneral' });
						confirm();
					}}
				>
					<BaseIcon width="100%" height="3rem" />
					<BaseButtonContent>
						<span style="font-size: 1rem;">{i18nDerived.confirm()}</span>
					</BaseButtonContent>
				</Button>
			</BaseButtonWrap>
		</BaseContent>
	</Popup>
{/if}

<style>
	.ss-confirm-text {
		unicode-bidi: plaintext;
	}
	.ss-confirm-price {
		margin: 0.25rem 0 0.75rem;
		text-align: center;
		font-size: 1.75rem;
		font-weight: 700;
		line-height: 1.1;
		overflow-wrap: anywhere;
	}
	/* the smallest pop-out (400×225): the whole sentence stays readable above the price without scrolling (12-29) */
	@media (max-height: 300px) {
		.ss-confirm-text {
			display: block;
			font-size: 10.5px;
			line-height: 1.25;
		}
		.ss-confirm-price {
			margin: 0;
			font-size: 1.1rem;
		}
	}
</style>
