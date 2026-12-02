<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { gameText } from '../../game/i18nText';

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
	<Popup zIndex={zIndex.modal + 40} persistent onclose={() => (stateModal.modal = null)}>
		<div class="bb-error" role="alertdialog" aria-labelledby="bb-error-title" dir={rtl}>
			{#if rgs}
				<p id="bb-error-title" class="lead">{gameText('errorServer')}</p>
				<p class="code">{rgs.code}{rgs.message ? ` · ${rgs.message}` : ''}</p>
			{:else}
				<h2 id="bb-error-title">{gameText('errorTitle')}</h2>
				<p class="lead">{gameText('errorConnection')}</p>
			{/if}
			<button type="button" class="reload" onclick={reload}>{gameText('errorReload')}</button>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.bb-error {
		position: relative;
		z-index: 100;
		width: min(92vw, 26rem);
		max-height: 92vh;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 1.3rem 1.4rem 1.2rem;
		border-radius: 14px;
		border: 1px solid rgba(var(--capo-gold-rgb), 0.45);
		background: linear-gradient(180deg, rgba(var(--capo-ink-rgb), 0.98) 0%, rgba(var(--capo-ink-deep-rgb), 0.99) 100%);
		box-shadow: 0 12px 40px rgba(0, 0, 0, 0.75);
		color: var(--capo-bone);
		font-family: var(--gb-body-font);
		text-align: center;
	}

	h2 {
		margin: 0 0 0.6rem;
		font-family: var(--hm-title-font);
		font-size: 1.25rem;
		letter-spacing: 0.05em;
		color: var(--capo-gold);
	}

	.lead {
		margin: 0;
		font-size: 0.95rem;
		line-height: 1.45;
	}

	.code {
		margin: 0.6rem 0 0;
		font-size: 0.72rem;
		opacity: 0.6;
		word-break: break-word;
	}

	.reload {
		margin-top: 1rem;
		min-width: 9rem;
		padding: 0.55rem 1.2rem;
		border: 2px solid var(--capo-ink);
		border-radius: 0.5rem;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-size: 0.9rem;
		letter-spacing: 0.05em;
		color: var(--capo-ink);
		background: linear-gradient(180deg, var(--capo-gold-light), var(--capo-gold) 60%, var(--capo-gold-dark));
		box-shadow: 0 2px 0 rgba(0, 0, 0, 0.45);

		&:hover {
			background: linear-gradient(180deg, #f3cd78, #e8b452 60%, #c99838);
		}
	}

	@media (max-height: 17rem) {
		.bb-error {
			padding: 0.7rem 0.9rem 0.8rem;
		}
		h2 {
			font-size: 1rem;
			margin-bottom: 0.3rem;
		}
		.lead {
			font-size: 0.78rem;
		}
		.reload {
			margin-top: 0.55rem;
			padding: 0.35rem 1rem;
		}
	}
</style>
