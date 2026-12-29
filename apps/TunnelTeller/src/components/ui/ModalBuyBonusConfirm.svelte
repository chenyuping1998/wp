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
	import { stateBet, stateBetDerived, stateModal, stateUi, INFINITY_MARK } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { stateBonus, stateBonusDerived } from 'components-ui-html/src/stateBonus.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { capNudge } from '../../game/capNudge';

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
	const affordable = () => cost > 0 && Math.round(cost * 1e6) <= Math.round(stateBet.balanceAmount * 1e6);
	const confirm = () => {
		// a switched-on mode is back once the bought round is over (stateBet.leaveBuyMode)
		const previousMode = stateBetDerived.activeBetMode()?.type === 'activate' ? stateBet.activeBetModeKey : 'BASE';
		stateBet.activeBetModeKey = stateBonus.selectedBetModeKey;

		if (mode.type === 'buy') {
			stateBet.returnBetModeKey = previousMode;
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
			<!-- 12-08: --tt-cap-nudge (game/capNudge.ts) centres Cyrillic / Hangul / Devanagari (regular weight) captions on the plate -->
			<button
				class="ok"
				style:--tt-cap-nudge={capNudge(i18nDerived.confirm(), { regular: true })}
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
		background: var(--paper);
		border: 6px solid var(--ink);
		border-radius: 10px 14px 9px 16px;
		/* the ink offset shadow the in-game plates carry */
		box-shadow: 10px 10px 0 var(--ink);
		transform: rotate(-0.6deg);
		color: var(--ink);
		font-family: var(--gb-body-font), Arial, sans-serif;
		text-align: center;
	}
	h2 {
		margin: 0 0 12px;
		font: 400 26px var(--gb-title-font, var(--gb-display-font, sans-serif));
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
		padding: calc(12px + var(--tt-cap-nudge, 0em)) 8px calc(12px - var(--tt-cap-nudge, 0em));
		border: 4px solid var(--ink);
		border-radius: 6px;
		box-shadow: 5px 5px 0 var(--ink);
		background: var(--accent);
		color: var(--paper);
		cursor: pointer;
		font: 400 17px var(--gb-display-font, sans-serif);
		letter-spacing: 1px;
	}
	.ok:hover, .ok:focus-visible { outline: none; transform: translate(-2px, -2px); box-shadow: 7px 7px 0 var(--ink); filter: saturate(1.15) brightness(1.08); }
	.ok:active { transform: translate(4px, 4px); box-shadow: 1px 1px 0 var(--ink); }
	@media (max-width: 520px), (max-height: 520px) {
		.ticket { padding: 14px 14px 12px; }
		h2 { font-size: 20px; margin-bottom: 8px; }
		p { font-size: 12px; padding: 8px 0; margin-bottom: 8px; }
		.price { font-size: 30px; }
		.ok { margin-top: 8px; padding: calc(9px + var(--tt-cap-nudge, 0em)) 6px calc(9px - var(--tt-cap-nudge, 0em)); }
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
			box-shadow: 6px 6px 0 var(--ink);
		}
		h2 { font-size: 16px; margin-bottom: 4px; letter-spacing: 1px; }
		p { font-size: 10.5px; line-height: 1.3; padding: 4px 0; margin-bottom: 6px; }
		.foot { display: flex; align-items: center; gap: 12px; }
		.price { font-size: 24px; flex: 0 0 auto; text-align: left; }
		.price small { font-size: 15px; }
		.price span { font-size: 12px; margin-top: 2px; }
		.ok { margin-top: 0; padding: calc(8px + var(--tt-cap-nudge, 0em)) 6px calc(8px - var(--tt-cap-nudge, 0em)); font-size: 15px; box-shadow: 4px 4px 0 var(--ink); }
	}

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.ticket {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
	.ok {
		border: 10px solid transparent !important;
		border-width: 10px 22px !important;
		border-image: var(--tt-btn) 70 110 fill / 10px 22px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		color: #f2e6c8 !important;
		transform: none !important;
	}
	.ok:hover, .ok:focus-visible {
		border-image-source: var(--tt-btn-hover) !important;
		filter: none !important;
		transform: none !important;
	}
</style>
