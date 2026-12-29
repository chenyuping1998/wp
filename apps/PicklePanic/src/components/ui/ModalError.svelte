<script lang="ts">
	/**
	 * What the player reads when a request failed (12-29, from Static Shift v34: the shared box printed the raw code, "{}" for an
	 * Error, and could not be closed). Plain words in their language, and one thing to do:
	 *   balance / loss limit   the round was refused: the notice ModalMessage already has, closed with its own cross, and
	 *                          the balance is read again so the bar shows what the server holds
	 *   anything else          the server did not answer, or answered with an error: RELOAD (an open round comes back then)
	 */
	import { Popup } from 'components-shared';
	import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateBet, stateModal, stateUrlDerived } from 'state-shared';
	import BaseContent from 'components-ui-html/src/components/BaseContent.svelte';
	import BaseTitle from 'components-ui-html/src/components/BaseTitle.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import { gameText } from '../../game/i18nText';

	const error = $derived(stateModal.modal?.name === 'error' ? (stateModal.modal.error as unknown) : undefined);
	/** all the error says, however it is wrapped */
	const said = $derived(error instanceof Error ? error.message : typeof error === 'string' ? error : (JSON.stringify(error) ?? ''));
	const answered = $derived(error instanceof Error ? /returned HTTP/.test(said) : !!(error as { error?: unknown } | undefined)?.error);

	const refreshBalance = async () => {
		try {
			const host = stateUrlDerived.rgsUrl();
			const response = await fetch(`${/^https?:/i.test(host) ? '' : 'https://'}${host.replace(/\/+$/, '')}/wallet/balance`, {
				method: 'POST',
				body: JSON.stringify({ sessionID: stateUrlDerived.sessionID() }),
			});
			const amount = (await response.json())?.balance?.amount;
			if (typeof amount === 'number') stateBet.balanceAmount = amount / API_AMOUNT_MULTIPLIER;
		} catch (failed) {
			console.warn('balance refresh failed', failed);
		}
	};

	$effect(() => {
		if (stateModal.modal?.name !== 'error') return;
		if (/ERR_IPB|insufficient/i.test(said)) {
			stateModal.modal = { name: 'message', message: 'insufficientFunds' };
			void refreshBalance();
		} else if (/ERR_GLE/.test(said)) {
			stateModal.modal = { name: 'message', message: 'lossLimitReached' };
		}
	});
</script>

{#if stateModal.modal?.name === 'error'}
	<Popup zIndex={zIndex.modal} persistent onclose={() => (stateModal.modal = null)}>
		<BaseContent maxWidth="100%">
			<BaseTitle>{answered ? i18nDerived.notification() : gameText('errorTitle')}</BaseTitle>
			<p class="pp-error" data-test="error-content">{gameText(answered ? 'errorServer' : 'errorConnection')}</p>
			<div class="pp-act">
				<button type="button" class="pp-reload" data-test="error-reload" onclick={() => window.location.reload()}>{gameText('errorReload')}</button>
			</div>
		</BaseContent>
	</Popup>
{/if}

<style>
	.pp-error {
		unicode-bidi: plaintext;
		max-width: 480px;
		margin: 0;
		padding: 0.4rem 0.6rem 0.8rem;
		text-align: center;
		white-space: normal;
		line-height: 1.45;
	}
	.pp-act {
		width: 100%;
		display: flex;
		justify-content: center;
	}
	/* the kitchen's red plate, as DONE in the bet list */
	.pp-reload {
		min-height: 44px;
		padding: 10px 28px;
		border: 2px solid #171c1a;
		border-radius: 8px;
		background: #c45240;
		color: #f5e6be;
		font: 400 16px var(--gb-display-font) !important;
		cursor: pointer;
	}
	.pp-reload:focus-visible {
		outline: 2px solid #171c1a;
		outline-offset: 2px;
	}
	@media (hover: hover) {
		.pp-reload:hover {
			background: #d8664f;
		}
	}
</style>
