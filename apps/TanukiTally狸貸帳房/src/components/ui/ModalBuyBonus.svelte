<script lang="ts">
	/**
	 * The buy menu, grey interim: one card per buy the maths publishes - Assay
	 * Spin (buy_coin), Vault Bonus (bonus), Grand Vault (bonus_plus) - each with
	 * its placeholder art, what it does (game/betModeMeta.ts, numbers from
	 * config), the price and one button. A buy the balance cannot cover is greyed
	 * and cannot be chosen (Stake review 2026-10-15). Choosing hands over to
	 * ModalBuyBonusConfirm.
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import BetMenuAmountToggle from 'components-ui-html/src/components/BetMenuAmountToggle.svelte';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { base } from '$app/paths';

	import config from '../../game/config';
	import { MODE_NAMES } from '../../game/socialTerms';
	import { copy } from '../../game/copy';
	import { MODE_TEXT } from '../../game/betModeMeta';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const art = (key: string) => `${base}/assets/tunnel/${key}.png`;

	type Card = { tag?: string; art: string[]; points: string[] };
	const CARDS: Record<string, Card> = {
		BUY_COIN: {
			tag: copy('oneSpin'),
			art: ['ttOrePrize', 'ttC'],
			points: [copy('prizeGuarantee', { count: config.buyCoin.minPrize, min: config.buyCoin.mults.min, max: config.buyCoin.mults.max }), copy('baseRulesApply')],
		},
		BONUS: {
			art: ['ttUpKEY', 'ttLoSILVER'],
			points: [copy('doubleWeights'), copy('resetRespins', { n: config.bonus.respins })],
		},
		BONUS_PLUS: {
			art: ['ttUpPOT', 'ttUpTELLER'],
			points: [copy('grandWeights'), copy('highVolatility')],
		},
	};

	const modes = $derived(stateMetaDerived.betModeMetaList().filter((m) => m.type === 'buy'));
	const social = $derived(stateUrlDerived.social());
	const close = () => (stateModal.modal = null);
	const affordable = (costMultiplier: number) =>
		stateBet.betAmount > 0 && stateBet.betAmount * costMultiplier <= stateBet.balanceAmount;
	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	};
	const rtp = (key: keyof typeof config.betModes) => `${(config.betModes[key].rtp * 100).toFixed(2)}%`;
	const textOf = (key: string) => (key in MODE_TEXT ? MODE_TEXT[key as keyof typeof MODE_TEXT]() : '');
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={close}>
		<div class="menu" dir={stateUrlDerived.lang() === 'ar' ? 'rtl' : 'ltr'}>
			<div class="head">
				<div class="titles">
					<h2>{social ? copy('features') : copy('buyFeature')}</h2>
				</div>
				<div class="amount"><BetMenuAmountToggle /></div>
			</div>
			<div class="cards">
				{#each modes as mode (mode.mode)}
					{@const card = CARDS[mode.mode]}
					{#if card}
						{@const ok = affordable(mode.costMultiplier)}
						<section class="card" class:poor={!ok} class:grand={mode.mode === 'BONUS_PLUS'}>
							<div class="scene">
								{#each card.art as key, i (key)}
									<img src={art(key)} alt="" style:left={`${22 + i * 34}%`} />
								{/each}
								{#if card.tag}<span class="tag">{card.tag}</span>{/if}
							</div>
							<div class="body">
								<h3>{MODE_NAMES[mode.mode as keyof typeof MODE_NAMES].toUpperCase()}</h3>
								<ul>
									{#each card.points as p (p)}<li>{p}</li>{/each}
								</ul>
								<p class="desc">{textOf(mode.mode)}</p>
								<div class="cost">{mode.costMultiplier}<small>×</small></div>
								<button class="buy" disabled={!ok} aria-disabled={!ok} onclick={() => ok && choose(mode.mode)}>
									{ok ? mode.text.button : copy('insufficientBalance')}
									<span>{numberToCurrencyString(stateBet.betAmount * mode.costMultiplier)}</span>
								</button>
							</div>
						</section>
					{/if}
				{/each}
			</div>
			<div class="foot">
				RTP: {MODE_NAMES.BUY_COIN} {rtp('buy_coin')} · {MODE_NAMES.BONUS} {rtp('bonus')} · {MODE_NAMES.BONUS_PLUS} {rtp('bonus_plus')} · {copy('maxWinHeading')} {config.maxWin.toLocaleString('en-US')}×
			</div>
		</div>
	</Popup>
{/if}

<style>
	.menu {
		--paper: #f2e6c8;
		--ink: #1c1a18;
		--mid: #b3402d;
		--dark: #623722;
		position: relative;
		z-index: 3;
		width: min(1020px, calc(100vw - 24px));
		max-height: calc(100vh - 20px);
		overflow: auto;
		box-sizing: border-box;
		padding: 18px 20px;
		background: #1b2a47;
		border: 5px solid #0f1a30;
		border-radius: 14px;
		color: #f4ead2;
		font-family: var(--gb-display-font, sans-serif);
		text-align: center;
	}
	.head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h2) { margin: 0; color: #f4ead2 !important; font: 800 30px var(--gb-display-font, sans-serif) !important; letter-spacing: 2px; }
	.cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 14px; }
	.card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: #24365a; border: 4px solid #0f1a30; border-radius: 10px; }
	.scene { position: relative; height: 130px; background: radial-gradient(ellipse at 44% 100%, #344a6b, #142238 68%); border-block-end: 1px solid #af8647; }
	.grand .scene { background: radial-gradient(ellipse at 54% 100%, #6c3a27, #1a263b 72%); }
	.scene img { position: absolute; top: 50%; width: 32%; height: 84%; object-fit: contain; transform: translate(-16%, -50%); filter: drop-shadow(0 4px 3px #0a122398); }
	.tag { position: absolute; inset-block-start: 8px; inset-inline-start: 8px; padding: 3px 9px; background: #a93a24; color: #fff6e2; border-radius: 4px; font: 800 12px var(--gb-display-font, sans-serif); letter-spacing: 0.5px; }
	.body { display: flex; flex: 1; flex-direction: column; padding: 10px; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h3) { margin: 0 0 6px; color: #f4ead2 !important; font: 800 21px var(--gb-display-font, sans-serif) !important; letter-spacing: 1px; }
	ul { margin: 0 0 6px; padding: 0; list-style: none; font: 600 13px var(--gb-body-font, sans-serif); line-height: 1.4; }
	.desc { margin: 0 0 8px; color: #e8b64a; font: 500 11px var(--gb-body-font, sans-serif); line-height: 1.35; }
	.cost { margin-top: auto; font: 800 40px var(--gb-display-font, sans-serif); }
	.cost small { font-size: 22px; }
	.buy { margin: 8px 0 2px; padding: 10px 8px; border: 4px solid #0f1a30; border-radius: 8px; background: #c9472c; color: #f4ead2; cursor: pointer; font: 800 16px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.buy:hover, .buy:focus-visible { outline: none; background: #d15c3c; }
	.buy:active { background: #a93a24; }
	.buy:disabled { background: #c4a775; color: #f4f4f4; cursor: not-allowed; }
	.card.poor .scene, .card.poor .cost { filter: grayscale(1); opacity: 0.5; }
	.buy span { display: block; margin-top: 2px; font: 700 12px var(--gb-body-font, sans-serif); }
	.foot { margin-top: 10px; color: #e8b64a; font: 600 12px var(--gb-body-font, sans-serif); }
	@media (max-height: 700px) { .menu { padding: 10px; } .scene { height: 80px; } .desc { display: none; } .cost { font-size: 28px; } .foot { display: none; } }
	@media (max-height: 440px) { .scene { height: 52px; } ul { display: none; } }
	@media (max-width: 720px) { .cards { grid-template-columns: 1fr; } .scene { height: 70px; } .desc { display: none; } }

	/* Edo kit (12-05): the bar's own palette (MummyBar) — indigo panel, ochre rim, cream text, vermilion pill buttons, deep-indigo option chips that turn ochre when picked; flat CSS, no Tunnel nine-slice art */
	.menu {
		border: 26px solid #1b2a47 !important;
		border-image: none !important;
		outline: 2px solid rgba(232, 182, 74, 0.45);
		outline-offset: -14px;
		background: #1b2a47 !important;
		border-radius: 18px !important;
		box-shadow: 0 0 0 4px #e8b64a, 0 12px 30px rgba(8, 14, 28, 0.5) !important;
		filter: none;
	}
	.card {
		border: 14px solid #24365a !important;
		border-image: none !important;
		background: #24365a !important;
		border-radius: 12px !important;
		box-shadow: 0 0 0 2px #e8b64a !important;
	}
	.buy {
		border: 10px solid #c9472c !important;
		border-width: 10px 22px !important;
		border-image: none !important;
		background: #c9472c !important;
		border-radius: 999px !important;
		box-shadow: 0 0 0 3px #0f1a30, 0 4px 0 2px #0f1a30 !important;
		color: #f4ead2 !important;
		transform: none !important;
	}
	.buy:hover, .buy:focus-visible {
		background: #de5a3c !important;
		border-color: #de5a3c !important;
		filter: none !important;
	}
	.buy:focus-visible { outline: 2px solid #fff6e2; outline-offset: 5px; }
	.buy:disabled {
		opacity: 0.5;
	}
</style>
