<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import assets from '../../game/assets';
	import { gameText } from '../../game/i18nText';

	/**
	 * The plain notification (insufficient balance, loss / single-win limit),
	 * raised by the shared bet machines as stateModal.modal = { name: 'message' }, or 'autoSpinMessage' when it has ended autoplay.
	 *
	 * This app never mounted one, so the insufficient-balance press set a modal
	 * that drew nothing: no notice on screen ([222]), and the invisible modal kept
	 * the space-hold bet disabled until something cleared it.
	 *
	 * Local rather than the shared ModalMessage so it wears this game's parchment
	 * card (waPanel, nine-sliced with its own parchment fill) instead of a white
	 * hairline box on the sepia scrim. The copy is the shared i18nDerived strings —
	 * the 16 real-money translations, and Stake's social wording ("balance",
	 * "amount", never "funds" / "bet") when ?social=true — so the two cannot drift.
	 */
	const messageMap = $derived({
		lossLimitReached: i18nDerived.lossLimitReached(),
		singleWinLimitReached: i18nDerived.singleWinLimitReached(),
		insufficientFunds: i18nDerived.insufficientFunds(),
	});

	const rtl = $derived(stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined);
	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const close = () => (stateModal.modal = null);
	const modal = $derived(stateModal.modal?.name === 'message' || stateModal.modal?.name === 'autoSpinMessage' ? stateModal.modal : null);
</script>

{#if modal}
	<Popup zIndex={zIndex.modal} onclose={close}>
		<div
			class="marg-msg"
			dir={rtl}
			role="alertdialog"
			aria-labelledby="marg-msg-title"
			style:--frame={`url("${src('maPanel')}")`}
		>
			<h2 id="marg-msg-title">{i18nDerived.notification()}</h2>
			{#if modal.name === 'autoSpinMessage'}<p data-test="auto-spin-stop-info">{i18nDerived.autoSpinsStopInfo()}</p>{/if}
			<p data-test="message-content">{messageMap[modal.message]}</p>
			<button type="button" class="ok" onclick={close}>{gameText('msgOk')}</button>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.marg-msg {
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
		color: var(--marg-vermilion-deep);
	}

	p {
		margin: 0;
		font-size: 1.02rem;
		line-height: 1.45;
		font-weight: 700;
		white-space: normal;
		overflow-wrap: anywhere;
	}

	/* OK: the kit's red START button (BAR_KIT.popCta, slice 27, --marg-kit-cta) at 12 px corners, the lit drawing under
	   the pointer or keyboard focus (house-rules A21). */
	.ok {
		box-sizing: border-box;
		min-width: 7rem;
		padding: calc(0.175rem + 0.125rem * var(--face-drop, 1)) 1.1rem calc(0.175rem - 0.125rem * var(--face-drop, 1));
		border-style: solid;
		border-color: transparent;
		border-width: 12px;
		border-radius: 0;
		border-image: var(--marg-kit-cta) 27 fill / 12px stretch;
		background: none;
		color: var(--marg-kit-cta-text);
		/* !important: Modals.svelte sets every button in a pop-up to the body face (!important); buttons take
		   the title face here, as the confirm card's CONFIRM does */
		font-family: var(--hm-title-font, var(--gb-display-font)) !important;
		font-size: 1.05rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		cursor: pointer;
		filter: drop-shadow(0 3px 0 rgba(var(--marg-ink-deep-rgb), 0.35));
		transition: transform 0.12s ease;

		/* keyboard focus keeps the browser's focus ring on top of the lit drawing */
		&:hover,
		&:focus-visible {
			border-image-source: var(--marg-kit-cta-lit);
		}

		&:active {
			transform: translateY(2px) scale(0.98);
		}
	}

	@media (max-width: 500px) {
		.marg-msg {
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
		.marg-msg {
			border-width: 15px 18px;
			border-image-width: 22px;
			gap: 0.4rem;
			padding: 0.1rem 0.5rem 0.2rem;
		}
	}
</style>
