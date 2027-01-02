<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { BAR_FONT } from '../../game/fonts';
	import { GLASS_BAR } from '../../game/glassBar';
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
		<div class="bb-error" role="alertdialog" aria-labelledby="bb-error-title" dir={rtl} style:--accent={GLASS_BAR.accent} style:--panel={GLASS_BAR.panel} style:--bar-font={BAR_FONT}>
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
		width: min(92vw, 420px);
		max-height: 92vh;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 22px 24px;
		text-align: center;
		border: 1.8px solid #ffffffb8;
		border-radius: 20px;
		background: color-mix(in srgb, var(--panel) 96%, transparent);
		box-shadow: 0 0 0 1.5px rgba(0, 0, 0, 0.3), 0 12px 40px rgba(0, 0, 0, 0.55);
		color: #fff;
		font-family: var(--bar-font);
		font-weight: 700;
	}

	h2 {
		margin: 0;
		font: 800 18px/1.25 var(--bar-font);
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--accent);
		margin-bottom: 10px;
	}

	/* Modals.svelte sets the popups' faces with !important */
	.bb-error h2,
	.bb-error p,
	.bb-error .reload {
		font-family: var(--bar-font) !important;
	}

	.lead {
		margin: 0;
		font-size: 16px;
		line-height: 1.45;
	}

	.code {
		margin: 10px 0 0;
		font-size: 12px;
		opacity: 0.65;
		word-break: break-word;
	}

	.reload {
		margin-top: 16px;
		min-width: 9rem;
		padding: 0 1.6rem;
		height: 48px;
		border: 0;
		border-radius: 14px;
		background: var(--accent);
		color: #0a0d12;
		font: 900 17px/1 var(--bar-font);
		letter-spacing: 0.06em;
		cursor: pointer;

		&:hover {
			background: #fff;
		}
		&:focus-visible {
			outline: 2px solid #fff;
			outline-offset: 2px;
		}
	}

	@media (max-height: 300px) {
		.bb-error {
			padding: 12px 18px;
		}
		.lead {
			font-size: 14px;
		}
		.reload {
			margin-top: 8px;
			height: 40px;
		}
	}
</style>
