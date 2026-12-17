<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import assets from '../../game/assets';
	import { popupGhost } from './popupGhost';
	import { gameText } from '../../game/i18nText';

	/**
	 * The plain notification (insufficient balance, loss / single-win limit),
	 * raised by the shared bet machines as stateModal.modal = { name: 'message' }.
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
</script>

{#if stateModal.modal?.name === 'message'}
	<Popup zIndex={zIndex.modal} onclose={close}>
		<div
			class="wa-msg"
			use:popupGhost
			dir={rtl}
			role="alertdialog"
			aria-labelledby="wa-msg-title"
			style:--frame={`url("${src('waPanel')}")`}
		>
			<h2 id="wa-msg-title">{i18nDerived.notification()}</h2>
			<p data-test="message-content">{messageMap[stateModal.modal.message]}</p>
			<button type="button" class="ok" onclick={close}>{gameText('msgOk')}</button>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.wa-msg {
		/* above Popup's click-to-close layer (z 2 in the same stacking context) */
		position: relative;
		z-index: 100;
		box-sizing: border-box;
		width: min(92vw, 30rem);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.8rem;
		padding: 1.1rem 1.4rem 1.2rem;
		border-style: solid;
		border-width: 22px;
		border-image: var(--frame) 58 fill stretch;
		color: var(--capo-ink);
		text-align: center;
		font-family: var(--gb-body-font);
		filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.5));
	}

	h2 {
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font));
		font-size: 1.35rem;
		letter-spacing: 0.06em;
		color: var(--capo-wine-deep);
	}

	p {
		margin: 0;
		font-size: 1.02rem;
		line-height: 1.45;
		font-weight: 700;
		white-space: normal;
		overflow-wrap: anywhere;
	}

	/* OK: the bar kit's coral START button (BAR_KIT.popCta, slice 27, via game/htmlKit.ts's --tl-cta) at 12 px
	   corners, the lit drawing under the pointer or keyboard focus; navy words on coral (BAR_KIT.colors ctaText).
	   12-17, house-rules A21: it was a code-drawn navy box with a gold outline, next to the confirm card's painted
	   CONFIRM. Titan One is single-weight: 400. */
	.ok {
		box-sizing: border-box;
		min-width: 7rem;
		padding: 0.15rem 1.1rem;
		border-style: solid;
		border-color: transparent;
		border-width: 12px;
		border-radius: 0;
		border-image: var(--tl-cta) 27 fill / 12px stretch;
		background: none;
		color: var(--tl-cta-text);
		/* !important: Modals.svelte sets every button in a pop-up to the body face (!important); buttons take
		   Titan One here, as the confirm card's CONFIRM does */
		font-family: var(--hm-title-font, var(--gb-display-font)) !important;
		font-size: 1.05rem;
		font-weight: 400;
		letter-spacing: 0.08em;
		cursor: pointer;
		filter: drop-shadow(0 3px 0 rgba(var(--capo-ink-deep-rgb), 0.35));
		transition: transform 0.12s ease;

		/* keyboard focus keeps the browser's focus ring on top of the lit drawing */
		&:hover,
		&:focus-visible {
			border-image-source: var(--tl-cta-lit);
		}

		&:active {
			transform: translateY(2px) scale(0.98);
		}
	}

	@media (max-width: 500px) {
		.wa-msg {
			border-width: 16px;
			padding: 0.8rem 0.9rem 0.9rem;
		}
		h2 {
			font-size: 1.15rem;
		}
		p {
			font-size: 0.95rem;
		}
	}
</style>
