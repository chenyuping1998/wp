<script lang="ts">
	/** The short notices (too little balance, a limit reached), in the shell of everything else the bar opens. */
	import { stateModal } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import { gameText } from '../../game/i18nText';
	import GlassSheet from './GlassSheet.svelte';

	const messageMap = $derived({
		lossLimitReached: i18nDerived.lossLimitReached(),
		singleWinLimitReached: i18nDerived.singleWinLimitReached(),
		insufficientFunds: i18nDerived.insufficientFunds(),
	});
	const close = () => (stateModal.modal = null);
</script>

{#if stateModal.modal?.name === 'message'}
	<GlassSheet title={i18nDerived.notification()} place="notice" onclose={close}>
		<p data-test="message-content">{messageMap[stateModal.modal.message]}</p>
		{#snippet foot()}
			<button type="button" class="gs-go" onclick={close}>{gameText('msgOk')}</button>
		{/snippet}
	</GlassSheet>
{/if}

<style>
	p { margin: 2px 0 4px; font-size: 16px; line-height: 1.5; overflow-wrap: anywhere; }
</style>
