<script lang="ts">
	/**
	 * The server-error notice, this game's own (ported 12-08 from Starboard Sweetheart's package QA): the shared ModalError printed the server's code and
	 * message as JSON ("ERR_IPB" "Insufficient balance") and an object that was neither shape as [object Object]. The
	 * player now reads one plain sentence in the page's language: the localised insufficient-balance notice for ERR_IPB,
	 * and a general "something went wrong, try again" for anything else. The raw error is already logged by the
	 * request handler (createPrimaryMachines). The shared component is untouched (other games use it).
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal } from 'state-shared';
	import BaseContent from 'components-ui-html/src/components/BaseContent.svelte';
	import BaseTitle from 'components-ui-html/src/components/BaseTitle.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
	import { copy } from '../../game/copy';

	/** every string the error carries, however it is nested ({ error, message }, { error: { code, message } }, Error, string) */
	const strings = (e: unknown, depth = 0): string[] => {
		if (e == null || depth > 4) return [];
		if (typeof e === 'string') return [e];
		if (typeof e !== 'object') return [String(e)];
		if (e instanceof Error) return [e.name, e.message];
		return Object.values(e as Record<string, unknown>).flatMap((v) => strings(v, depth + 1));
	};
	const error = $derived(stateModal.modal?.name === 'error' ? stateModal.modal.error : null);
	const lowBalance = $derived(strings(error).some((s) => /ERR_IPB|insufficient/i.test(s)));
	const text = $derived(lowBalance ? i18nDerived.insufficientFunds() : copy('errorGeneric'));
</script>

{#if stateModal.modal?.name === 'error'}
	<Popup zIndex={zIndex.modal} persistent onclose={() => (stateModal.modal = null)}>
		<BaseContent maxWidth="100%">
			<BaseTitle>{i18nDerived.notification()}</BaseTitle>
			<p class="error-text" data-test="error-content">{text}</p>
		</BaseContent>
	</Popup>
{/if}

<style>
	.error-text {
		margin: 0;
		max-width: 480px;
		padding: 1rem;
		text-align: center;
		white-space: normal;
	}
</style>
