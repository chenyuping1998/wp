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
	 * card (bbPanel, hud/panel.png, nine-sliced with its own parchment fill) instead of a white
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
			style:--frame={`url("${src('bbPanel')}")`}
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
		border-width: 30px;
		border-image: var(--frame) 75 fill stretch;
		image-rendering: pixelated;
		/* hud/panel.png is the dark slate plate now: parchment text on it */
		color: var(--hs-ui-parchment);
		text-align: center;
		font-family: var(--gb-body-font);
		filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.5));
	}

	h2 {
		margin: 0;
		font-family: var(--hs-type-title-font, var(--gb-display-font));
		font-size: 1.35rem;
		letter-spacing: 0.08em;
		color: var(--hs-ui-gold-light);
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	p {
		margin: 0;
		font-size: 1.02rem;
		line-height: 1.45;
		font-weight: 700;
		white-space: normal;
		overflow-wrap: anywhere;
	}

	.ok {
		min-width: 7rem;
		padding: 0 1.2rem;
		border: 12px solid transparent;
		border-image: var(--hs-px-btn-gold) 32 fill / 12px stretch;
		border-radius: 0;
		image-rendering: pixelated;
		background: none;
		box-shadow: none;
		color: var(--hs-ui-ink-deep);
		font-family: var(--hs-type-title-font, var(--gb-display-font));
		font-size: 1.05rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		cursor: pointer;

		&:hover,
		&:focus-visible {
			border-image-source: var(--hs-px-btn-gold-lit);
			outline: none;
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
