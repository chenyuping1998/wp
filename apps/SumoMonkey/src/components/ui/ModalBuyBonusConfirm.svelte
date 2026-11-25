<script lang="ts">
	/**
	 * The feature-buy confirmation, Sumo Monkey's own: the same paper, ink and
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
	// the tier's accent on the menu card: OMAKASE (super) terracotta, DINNER ink
	const accent = $derived(stateBonus.selectedBetModeKey === 'SUPERBONUS' ? '#c47d60' : '#282828');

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
		<div class="ticket" class:inked={accent === '#282828'} style:--accent={accent}>
			<h2 style={`color: ${accent} !important`}>{mode.text.title}</h2>
			<p>{mode.text.dialog}</p>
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
	</Popup>
{/if}

<style>
	.ticket {
		--paper: #efeadc;
		--ink: #282828;
		--accent: #282828;
		position: relative;
		z-index: 3;
		width: min(500px, calc(100vw - 24px));
		max-height: calc(100vh - 20px);
		overflow: auto;
		box-sizing: border-box;
		padding: 22px 24px 20px;
		background: var(--paper);
		border: 6px solid var(--accent);
		/* the ink offset shadow the in-game plates carry */
		box-shadow: 8px 8px 0 var(--ink);
		color: var(--ink);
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
		border-top: 2px dashed var(--accent);
		border-bottom: 2px dashed var(--accent);
		font-size: 14px;
		line-height: 1.45;
	}
	.price {
		color: var(--accent);
		font: 400 40px var(--gb-display-font, sans-serif);
		line-height: 1;
	}
	.price small { font-size: 23px; }
	.price span {
		display: block;
		margin-top: 4px;
		color: var(--ink);
		font: 700 14px var(--gb-body-font, sans-serif);
	}
	.ok {
		width: 100%;
		margin-top: 14px;
		padding: 12px 8px;
		border: 0;
		background: var(--accent);
		color: var(--ink);
		cursor: pointer;
		font: 400 17px var(--gb-display-font, sans-serif);
		letter-spacing: 1px;
	}
	/* ink accent: ink lettering on it vanished into a blank black bar */
	.inked .ok { color: var(--paper); }
	.ok:hover, .ok:focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
	.ok:active { transform: translate(2px, 2px); }
	/* 11-24 painted (review 5.7 "Low quality assets"): the reel housing frame on the board's paper, like every
	   panel (Modals.svelte), and the confirm button the Prize Medallion slip — copper for the SUPER buy */
	.ticket {
		border: 52px solid transparent;
		border-image: var(--sm-frame) 84 / 52px / 0 round;
		background:
			var(--sm-paper) center / calc(100% - 28px) calc(100% - 28px) no-repeat,
			linear-gradient(#efeadc, #efeadc) center / calc(100% - 28px) calc(100% - 28px) no-repeat;
		background-origin: border-box;
		box-shadow: none;
		padding: 6px 10px 4px;
		filter: drop-shadow(0 10px 16px rgba(20, 18, 16, 0.5));
	}
	.ok, .inked .ok { border: 9px solid transparent; border-image: var(--sm-slip) 40 fill / 9px / 0 round; background: none; color: var(--ink); }
	.ticket:not(.inked) .ok { border-image-source: var(--sm-slip-copper); }
	.ok:hover, .ok:focus-visible { outline: none; filter: brightness(1.08) drop-shadow(0 0 5px rgba(196, 125, 96, 0.8)); }
	@media (max-width: 520px), (max-height: 520px) {
		.ticket { border-width: 30px; border-image-width: 30px; background-size: calc(100% - 16px) calc(100% - 16px), calc(100% - 16px) calc(100% - 16px); padding: 4px 6px 2px; }
	}
	@media (max-height: 420px) {
		.ticket { border-width: 6px; border-image-width: 6px; background-size: 100% 100%, 100% 100%; }
	}
	@media (max-width: 520px), (max-height: 520px) {
		.ticket { padding: 14px 14px 12px; }
		h2 { font-size: 20px; margin-bottom: 8px; }
		p { font-size: 12px; padding: 8px 0; margin-bottom: 8px; }
		.price { font-size: 30px; }
		.ok { margin-top: 8px; padding: 9px 6px; }
	}
</style>
