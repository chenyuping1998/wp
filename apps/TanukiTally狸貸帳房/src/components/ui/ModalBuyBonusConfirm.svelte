<script lang="ts">
	/**
	 * The Tunnel Teller feature confirmation: the same paper, ink and
	 * terracotta as the menu card it follows, instead of the shared dialog's
	 * charcoal panel and system sans — which read as a different game the moment
	 * the paper menu handed over to it.
	 *
	 * Behaviour is the shared ModalBuyBonusConfirm's, line for line: the same
	 * confirm(), the same sound, and closing returns to the menu.
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateBet, stateModal, stateUi, INFINITY_MARK } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { stateBonus, stateBonusDerived } from 'components-ui-html/src/stateBonus.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { numberToCurrencyString } from 'utils-shared/amount';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	const mode = $derived(stateBonusDerived.selectedBetModeData());
	// Each feature card keeps its own warm woodcut accent.
	const accent = $derived(stateBonus.selectedBetModeKey === 'BONUS_PLUS' ? '#8a3d21' : '#b3402d');

	const back = () => (stateModal.modal = { name: 'buyBonus' });
	// The real cost of this mode, not the base stake: a 100× buy on a $1 stake
	// is $100. isBetCostAvailable() cannot answer this — it reads the ACTIVE
	// mode, which is still BASE until confirm() switches it.
	const cost = $derived(stateBet.betAmount * mode.costMultiplier);
	// Engine guideline 222: an unaffordable buy must not reach /wallet/play.
	// This path broadcasts 'bet' straight to the game actor, past the bet
	// button's own balance guard, so it needs one of its own.
	const affordable = () => cost > 0 && cost <= stateBet.balanceAmount;
	const confirm = () => {
		stateBet.activeBetModeKey = stateBonus.selectedBetModeKey;

		if (mode.type === 'buy') {
			eventEmitter.broadcast({ type: 'bet' });
		}

		if (mode.type === 'activate') {
			stateUi.autoSpinsLossLimitText = INFINITY_MARK;
			stateUi.autoSpinsSingleWinLimitText = INFINITY_MARK;
		}
	};
</script>

{#if stateModal.modal?.name === 'buyBonusConfirm'}
	<Popup zIndex={zIndex.dialog} onclose={back}>
		<div class="ticket" style:--accent={accent}>
			<h2 style={`color: ${accent} !important`}>{mode.text.title}</h2>
			<p>{mode.text.dialog}</p>
			<div class="foot">
			<div class="price">
				{mode.costMultiplier}<small>×</small>
				<span>{numberToCurrencyString(cost)}</span>
			</div>
			<button
				class="ok"
				data-test="confirm-button"
				onclick={() => {
					if (!affordable()) {
						// same notice the bet button raises
						stateModal.modal = { name: 'message', message: 'insufficientFunds' };
						return;
					}
					confirm();
					eventEmitter.broadcast({ type: 'soundPressGeneral' });
					stateModal.modal = null;
				}}
			>
				{i18nDerived.confirm()}
			</button>
			</div>
		</div>
	</Popup>
{/if}

<style>
	.ticket {
		--paper: #f2e6c8;
		--ink: #1c1a18;
		--accent: #b3402d;
		position: relative;
		z-index: 3;
		width: min(500px, calc(100vw - 24px));
		max-height: calc(100vh - 20px);
		overflow: auto;
		box-sizing: border-box;
		padding: 22px 24px 20px;
		background: #1b2a47;
		border: 6px solid #0f1a30;
		border-radius: 10px 14px 9px 16px;
		/* the ink offset shadow the in-game plates carry */
		box-shadow: 10px 10px 0 #0f1a30;
		transform: rotate(-0.6deg);
		color: #f4ead2;
		font-family: var(--gb-body-font), Arial, sans-serif;
		text-align: center;
	}
	h2 {
		margin: 0 0 12px;
		font: 400 26px var(--gb-display-font, sans-serif);
		letter-spacing: 2px;
	}
	p {
		margin: 0 0 14px;
		padding: 12px 0;
		border-top: 2px dashed #e8b64a;
		border-bottom: 2px dashed #e8b64a;
		font-size: 14px;
		line-height: 1.45;
	}
	.price {
		color: #e8b64a;
		font: 400 40px var(--gb-display-font, sans-serif);
		line-height: 1;
	}
	.price small { font-size: 23px; }
	.price span {
		display: block;
		margin-top: 4px;
		color: #f4ead2;
		font: 700 14px var(--gb-body-font, sans-serif);
	}
	.ok {
		width: 100%;
		margin-top: 14px;
		padding: 12px 8px;
		border: 4px solid #0f1a30;
		border-radius: 6px;
		box-shadow: 5px 5px 0 #0f1a30;
		background: #c9472c;
		color: #f4ead2;
		cursor: pointer;
		font: 400 17px var(--gb-display-font, sans-serif);
		letter-spacing: 1px;
	}
	.ok:hover, .ok:focus-visible { outline: none; transform: translate(-2px, -2px); box-shadow: 7px 7px 0 #0f1a30; filter: saturate(1.15) brightness(1.08); }
	.ok:active { transform: translate(4px, 4px); box-shadow: 1px 1px 0 #0f1a30; }
	@media (max-width: 520px), (max-height: 520px) {
		.ticket { padding: 14px 14px 12px; }
		h2 { font-size: 20px; margin-bottom: 8px; }
		p { font-size: 12px; padding: 8px 0; margin-bottom: 8px; }
		.price { font-size: 30px; }
		.ok { margin-top: 8px; padding: 9px 6px; }
	}
	/* Pop-out S (400×225) and other short frames, self-check 2026-11-19 [195]:
	   the cost and CONFIRM fell below the window and only appeared after
	   scrolling inside the ticket. Here the ticket goes wide, the copy tightens,
	   and price + CONFIRM share one row at the foot so both are always in view. */
	@media (max-height: 360px) {
		.ticket {
			width: min(600px, calc(100vw - 16px));
			max-height: calc(100vh - 12px);
			padding: 8px 14px 10px;
			border-width: 4px;
			box-shadow: 6px 6px 0 #0f1a30;
		}
		h2 { font-size: 16px; margin-bottom: 4px; letter-spacing: 1px; }
		p { font-size: 10.5px; line-height: 1.3; padding: 4px 0; margin-bottom: 6px; }
		.foot { display: flex; align-items: center; gap: 12px; }
		.price { font-size: 24px; flex: 0 0 auto; text-align: left; }
		.price small { font-size: 15px; }
		.price span { font-size: 12px; margin-top: 2px; }
		.ok { margin-top: 0; padding: 8px 6px; font-size: 15px; box-shadow: 4px 4px 0 #0f1a30; }
	}

	/* Edo kit (12-05): the bar's own palette (MummyBar) — indigo panel, ochre rim, cream text, vermilion pill buttons, deep-indigo option chips that turn ochre when picked; flat CSS, no Tunnel nine-slice art */
	.ticket {
		border: 26px solid #1b2a47 !important;
		border-image: none !important;
		outline: 2px solid rgba(232, 182, 74, 0.45);
		outline-offset: -14px;
		background: #1b2a47 !important;
		border-radius: 18px !important;
		box-shadow: 0 0 0 4px #e8b64a, 0 12px 30px rgba(8, 14, 28, 0.5) !important;
		filter: none;
	}
	.ok {
		border: 10px solid #c9472c !important;
		border-width: 10px 22px !important;
		border-image: none !important;
		background: #c9472c !important;
		border-radius: 999px !important;
		box-shadow: 0 0 0 3px #0f1a30, 0 4px 0 2px #0f1a30 !important;
		color: #f4ead2 !important;
		transform: none !important;
	}
	.ok:hover, .ok:focus-visible {
		background: #de5a3c !important;
		border-color: #de5a3c !important;
		filter: none !important;
	}
</style>
