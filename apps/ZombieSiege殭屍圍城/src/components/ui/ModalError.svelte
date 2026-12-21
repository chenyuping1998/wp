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
		padding: 0.6rem 0.8rem;
		/* stepped slate plate (game/pixelFrames.ts) */
		border: 24px solid transparent;
		border-image: var(--hs-px-frame-panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--hs-ui-bone);
		font-family: var(--gb-body-font);
		text-align: center;
	}

	h2 {
		margin: 0 0 0.6rem;
		font-family: var(--hs-type-title-font);
		font-size: 1.25rem;
		letter-spacing: 0.08em;
		color: var(--hs-ui-gold-light);
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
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
		padding: 0.1rem 1rem;
		border: 12px solid transparent;
		border-image: var(--hs-px-btn-gold) 32 fill / 12px stretch;
		border-radius: 0;
		image-rendering: pixelated;
		background: none;
		box-shadow: none;
		cursor: pointer;
		font-family: var(--hs-type-title-font);
		font-size: 0.9rem;
		letter-spacing: 0.05em;
		color: var(--hs-ui-ink-deep);

		&:hover {
			border-image-source: var(--hs-px-btn-gold-lit);
		}
	}

	@media (max-height: 17rem) {
		.bb-error {
			padding: 0.3rem 0.5rem;
			border-width: 15px;
			border-image-width: 15px;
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
			padding: 0 0.8rem;
		}
	}
</style>
