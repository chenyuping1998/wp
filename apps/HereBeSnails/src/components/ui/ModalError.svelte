<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import assets from '../../game/assets';
	import { gameText } from '../../game/i18nText';

	/**
	 * What the player reads when something failed: plain words in their language, never the code or the raw error (the
	 * request that failed has already logged it). The card and its button are ModalMessage's.
	 *
	 *   connection   nothing came back from the server             -> RELOAD
	 *   server       the server answered with an error             -> RELOAD
	 *   replay       the link names a mode that is not this game's -> OK (the same link would fail again)
	 *   balance      a refusal over the balance: the round machine shows it in ModalMessage itself, so it only comes here
	 *                wrapped some other way, and then says the same sentence -> OK
	 */
	const error = $derived(stateModal.modal?.name === 'error' ? (stateModal.modal.error as unknown) : undefined);
	/** all the error says, however it is wrapped */
	const said = $derived(error instanceof Error ? error.message : typeof error === 'string' ? error : (JSON.stringify(error) ?? ''));
	const kind = $derived.by(() => {
		if (/cannot be replayed/i.test(said)) return 'replay';
		if (/ERR_IPB|insufficient/i.test(said)) return 'balance';
		const answered = error instanceof Error ? /returned HTTP/.test(said) : !!(error as { error?: unknown } | undefined)?.error;
		return answered ? 'server' : 'connection';
	});
	const title = $derived(kind === 'connection' ? gameText('errorTitle') : i18nDerived.notification());
	const body = $derived(
		{
			replay: () => gameText('errorReplay'),
			balance: () => i18nDerived.insufficientFunds(),
			server: () => gameText('errorServer'),
			connection: () => gameText('errorConnection'),
		}[kind](),
	);
	const reload = $derived(kind === 'server' || kind === 'connection');

	const rtl = $derived(stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined);
	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const close = () => (stateModal.modal = null);
	/** the one thing to do has the keyboard */
	const focused = (node: HTMLElement) => node.focus({ preventScroll: true });
</script>

{#if stateModal.modal?.name === 'error'}
	<!-- over everything that can be up when a request fails: the opening card (modal + 20) and the replay card (info + 10) -->
	<Popup zIndex={zIndex.info + 20} persistent onclose={close}>
		<div
			class="marg-error"
			dir={rtl}
			role="alertdialog"
			aria-labelledby="marg-error-title"
			style:--frame={`url("${src('maPanel')}")`}
		>
			<h2 id="marg-error-title">{title}</h2>
			<p data-test="error-content">{body}</p>
			<button type="button" class="ok" use:focused onclick={reload ? () => window.location.reload() : close}>{gameText(reload ? 'errorReload' : 'msgOk')}</button>
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* ModalMessage's card */
	.marg-error {
		/* above Popup's click-to-close layer (z 2 in the same stacking context) */
		position: relative;
		z-index: 100;
		box-sizing: border-box;
		width: min(92vw, 30rem);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.8rem;
		padding: 0.3rem 0.8rem 0.5rem;
		border-style: solid;
		/* the shared cards' numbers (Modals.svelte): the corners stay whole, the words on the plain paper */
		border-width: 35px;
		border-image: var(--frame) 125 fill / 50px stretch;
		background: var(--marg-kit-panel-under);
		color: var(--marg-ink);
		text-align: center;
		font-family: var(--gb-body-font);
		filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.5));
	}

	h2 {
		margin: 0;
		font-family: var(--marg-heading-font);
		font-size: 1.35rem;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--marg-vermilion-deep);
	}

	p {
		margin: 0;
		font-size: 1.02rem;
		line-height: 1.45;
		font-weight: 700;
		white-space: normal;
		overflow-wrap: anywhere;
		text-wrap: balance;
	}

	.ok {
		box-sizing: border-box;
		min-width: 7rem;
		padding: calc(0.175rem + 0.125rem * var(--face-drop, 1)) 1.1rem calc(0.175rem - 0.125rem * var(--face-drop, 1));
		border-style: solid;
		border-color: transparent;
		border-width: 12px;
		border-radius: 0;
		border-image: var(--marg-kit-cta) 27 fill / 12px stretch;
		/* under the painted button, and in its place when the line died before the painting came */
		background: var(--marg-vermilion-deep) padding-box;
		outline: none;
		color: var(--marg-kit-cta-text);
		/* !important: Modals.svelte sets every button in a pop-up to the body face */
		font-family: var(--hm-title-font, var(--gb-display-font)) !important;
		font-size: 1.05rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		cursor: pointer;
		filter: drop-shadow(0 3px 0 rgba(var(--marg-ink-deep-rgb), 0.35));
		transition: transform 0.12s ease;

		&:hover,
		&:focus-visible {
			border-image-source: var(--marg-kit-cta-lit);
		}

		&:active {
			transform: translateY(2px) scale(0.98);
		}
	}

	@media (max-width: 500px) {
		.marg-error {
			border-width: 27px;
			border-image-width: 37.5px;
			padding: 0.3rem 0.4rem 0.5rem;
		}
		h2 {
			font-size: 1.15rem;
		}
		p {
			font-size: 1.02rem;
		}
	}
	@media (max-height: 300px) {
		.marg-error {
			border-width: 15px 18px;
			border-image-width: 22px;
			gap: 0.4rem;
			padding: 0.1rem 0.5rem 0.2rem;
		}
	}
</style>
