<script lang="ts">
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import Panel from './Panel.svelte';
	import { gameText } from '../../game/i18nText';

	/**
	 * The plain notification (insufficient balance, loss / single-win limit),
	 * raised by the shared bet machines as stateModal.modal = { name: 'message' }.
	 *
	 * This app never mounted one, so the insufficient-balance press set a modal
	 * that drew nothing: no notice on screen ([222]), and the invisible modal kept
	 * the space-hold bet disabled until something cleared it.
	 *
	 * The copy is the shared i18nDerived strings:
	 * the 16 real-money translations, and Stake's social wording ("balance",
	 * "amount", never "funds" / "bet") when ?social=true — so the two cannot drift.
	 */
	const messageMap = $derived({
		lossLimitReached: i18nDerived.lossLimitReached(),
		singleWinLimitReached: i18nDerived.singleWinLimitReached(),
		insufficientFunds: i18nDerived.insufficientFunds(),
	});

	const rtl = $derived(stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined);
	const close = () => (stateModal.modal = null);
</script>

{#if stateModal.modal?.name === 'message'}
	<Panel title={i18nDerived.notification()} wide={210} dir={rtl} onclose={close}>
		<div role="alertdialog">
			<p data-test="message-content">{messageMap[stateModal.modal.message]}</p>
			<button type="button" onclick={close}>{gameText('msgOk')}</button>
		</div>
	</Panel>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	div { display: flex; flex-direction: column; align-items: center; gap: dots(8); padding: dots(6) dots(6) dots(8); text-align: center; }
	p { margin: 0; overflow-wrap: anywhere; }
	button {
		min-width: dots(80);
		box-sizing: border-box;
		min-height: dots(28);
		padding: 0 dots(8);
		border: solid transparent;
		border-width: dots(9) dots(10);
		border-image: var(--pl-gold);
		background: none;
		image-rendering: pixelated;
		font: 700 dots(6.667) / 1.2 var(--hm-title-font);
		color: var(--capo-ink-deep);
		cursor: pointer;
		&:hover { border-image: var(--pl-gold-lit); }
		&:active { border-image: var(--pl-gold-down); }
		&:focus-visible { outline: var(--d) solid var(--capo-bone); }
	}
</style>
