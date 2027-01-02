<script lang="ts">
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { gameText } from '../../game/i18nText';
	import Panel from './Panel.svelte';

	/**
	 * The game's own error notice, replacing the shared ModalError (which prints
	 * "Sorry, something went wrong." over the raw error, e.g. "TypeError: Failed
	 * to fetch" when the RGS cannot be reached; self-check 2026-11-14 [274]).
	 *
	 *   no RGS answer (a thrown fetch / network error, anything without an RGS
	 *   error code)  -> "The game could not reach its server. Please check your
	 *                   connection and reload the game."
	 *   an RGS error object { error, message } -> "The game server reported an
	 *                   error. Please reload the game." and the code in small type
	 *                   (for support), plus the message when it is plain words
	 *
	 * Both offer RELOAD. It stands above the opening card (which sits at
	 * zIndex.modal + 20), so a failed authenticate is said at once instead of
	 * after the player has tapped the card away.
	 */
	const rtl = stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined;

	type RgsError = { error?: unknown; message?: unknown };
	const error = $derived(stateModal.modal?.name === 'error' ? (stateModal.modal.error as unknown) : undefined);
	const rgs = $derived.by(() => {
		const e = error as RgsError | undefined;
		if (!e || typeof e !== 'object' || e instanceof Error) return null;
		if (typeof e.error !== 'string' || !e.error) return null;
		const message = typeof e.message === 'string' && !/^[[{"]/.test(e.message.trim()) ? e.message : '';
		return { code: e.error, message };
	});
	const reload = () => window.location.reload();
</script>

{#if stateModal.modal?.name === 'error'}
	<Panel title={gameText('errorTitle')} wide={212} over={40} persistent dir={rtl} onclose={() => (stateModal.modal = null)}>
		<div role="alertdialog">
			<p>{gameText(rgs ? 'errorServer' : 'errorConnection')}</p>
			{#if rgs}<p class="code">{rgs.code}{rgs.message ? ` · ${rgs.message}` : ''}</p>{/if}
			<button type="button" onclick={reload}>{gameText('errorReload')}</button>
		</div>
	</Panel>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	div { display: flex; flex-direction: column; align-items: center; gap: dots(6); padding: dots(6) dots(6) dots(8); text-align: center; }
	p { margin: 0; }
	.code { font-size: max(11px, dots(4)); color: var(--capo-parchment); word-break: break-word; }
	button {
		min-width: dots(90);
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
