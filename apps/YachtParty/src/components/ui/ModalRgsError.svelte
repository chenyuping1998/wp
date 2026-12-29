<script lang="ts">
	/**
	 * The server-error notice, this game's own (12-08 package QA): the shared ModalError printed the server's code and
	 * message as JSON ("ERR_IPB" "Insufficient balance") and an object that was neither shape as [object Object]. The
	 * player reads one plain sentence in the page's language, never a raw code. The raw error is already logged by the
	 * request handler (createPrimaryMachines / Authenticate). The shared component is untouched (other games use it).
	 *
	 * 12-10 (self-check A7, Engine [274]): which sentence, first match wins:
	 *   1. ERR_IPB / insufficient: the shared localised insufficient-funds notice (as before);
	 *   2. ERR_GLE: the play-limit sentence (errorLimit);
	 *   3. the game server cannot be reached: the launch's own authenticate or replay request failed, a network
	 *      TypeError (fetch failed), or ERR_VAL (the request or session is not valid): errorConnection, "reload";
	 *   4. anything else: errorGeneric.
	 * The launch's own failure needs no code to recognise it: this notice is mounted inside the authenticated children
	 * (+layout.svelte: Authenticate > AuthenticatedRound > Game > Modals), i.e. only after authenticate (or the replay
	 * fetch) has finished, so an error already open when this component starts is that request's.
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal } from 'state-shared';
	import BaseContent from 'components-ui-html/src/components/BaseContent.svelte';
	import BaseTitle from 'components-ui-html/src/components/BaseTitle.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
	import { copy } from '../../game/copy';
	import { getSocialTerms } from '../../game/socialTerms';

	/** every string the error carries, however it is nested ({ error, message }, { error: { code, message } }, Error, string) */
	const strings = (e: unknown, depth = 0): string[] => {
		if (e == null || depth > 4) return [];
		if (typeof e === 'string') return [e];
		if (typeof e !== 'object') return [String(e)];
		if (e instanceof Error) return [e.name, e.message];
		return Object.values(e as Record<string, unknown>).flatMap((v) => strings(v, depth + 1));
	};
	/** the error the launch's authenticate / replay request left open, if any (read once, at mount: see above) */
	const launchError = stateModal.modal?.name === 'error' ? stateModal.modal.error : undefined;
	const error = $derived(stateModal.modal?.name === 'error' ? stateModal.modal.error : null);
	const kind = $derived.by(() => {
		const s = strings(error);
		if (s.some((v) => /ERR_IPB|insufficient/i.test(v))) return 'funds';
		if (s.some((v) => /ERR_GLE/.test(v))) return 'limit';
		const network = s.includes('TypeError') && s.some((v) => /fetch|network|load failed/i.test(v));
		if ((launchError !== undefined && error === launchError) || network || s.some((v) => /ERR_VAL/.test(v))) return 'connection';
		return 'generic';
	});
	const text = $derived(
		kind === 'funds'
			? i18nDerived.insufficientFunds()
			: kind === 'limit'
				? copy('errorLimit', { bet: getSocialTerms().bet })
				: kind === 'connection'
					? copy('errorConnection')
					: copy('errorGeneric'),
	);
</script>

{#if stateModal.modal?.name === 'error'}
	<Popup zIndex={zIndex.modal} persistent onclose={() => (stateModal.modal = null)}>
		<BaseContent maxWidth="100%">
			<BaseTitle>{i18nDerived.notification()}</BaseTitle>
			<p class="error-text" data-test="error-content" data-kind={kind}>{text}</p>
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
