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

	type Card = { tag: string; art: string[]; points: string[] };
	const CARDS: Record<string, Card> = {
		BUY_COIN: {
			tag: copy('oneSpin'),
			art: ['ttOrePrize', 'ttC'],
			points: [copy('prizeGuarantee', { count: config.buyCoin.minPrize, min: config.buyCoin.mults.min, max: config.buyCoin.mults.max }), copy('baseRulesApply')],
		},
		BONUS: {
			tag: 'BONUS',
			art: ['ttUpKEY', 'ttLoSILVER'],
			points: [copy('doubleWeights'), copy('resetRespins', { n: config.bonus.respins })],
		},
		BONUS_PLUS: {
			tag: 'BONUS +',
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
						<section class="card" class:poor={!ok}>
							<div class="scene">
								{#each card.art as key, i (key)}
									<img src={art(key)} alt="" style:left={`${22 + i * 34}%`} />
								{/each}
								<span class="tag">{card.tag}</span>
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
		background: var(--paper);
		border: 5px solid var(--ink);
		border-radius: 14px;
		color: var(--ink);
		font-family: var(--gb-display-font, sans-serif);
		text-align: center;
	}
	.head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h2) { margin: 0; color: var(--ink) !important; font: 800 30px var(--gb-display-font, sans-serif) !important; letter-spacing: 2px; }
	.cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 14px; }
	.card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: #fff; border: 4px solid var(--ink); border-radius: 10px; }
	.scene { position: relative; height: 130px; background: #d9c5a0; border-bottom: 4px solid var(--ink); }
	.scene img { position: absolute; top: 14px; width: 30%; }
	.tag { position: absolute; top: 8px; left: 8px; padding: 3px 9px; background: var(--dark); color: var(--paper); border-radius: 4px; font: 800 12px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.body { display: flex; flex: 1; flex-direction: column; padding: 10px; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h3) { margin: 0 0 6px; color: var(--ink) !important; font: 800 21px var(--gb-display-font, sans-serif) !important; letter-spacing: 1px; }
	ul { margin: 0 0 6px; padding: 0; list-style: none; font: 600 13px var(--gb-body-font, sans-serif); line-height: 1.4; }
	.desc { margin: 0 0 8px; color: var(--dark); font: 500 11px var(--gb-body-font, sans-serif); line-height: 1.35; }
	.cost { margin-top: auto; font: 800 40px var(--gb-display-font, sans-serif); }
	.cost small { font-size: 22px; }
	.buy { margin: 8px 0 2px; padding: 10px 8px; border: 4px solid var(--ink); border-radius: 8px; background: var(--dark); color: var(--paper); cursor: pointer; font: 800 16px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.buy:hover, .buy:focus-visible { outline: none; background: #d15c3c; }
	.buy:active { background: var(--ink); }
	.buy:disabled { background: #c4a775; color: #f4f4f4; cursor: not-allowed; }
	.card.poor .scene, .card.poor .cost { filter: grayscale(1); opacity: 0.5; }
	.buy span { display: block; margin-top: 2px; font: 700 12px var(--gb-body-font, sans-serif); }
	.foot { margin-top: 10px; color: var(--dark); font: 600 12px var(--gb-body-font, sans-serif); }
	@media (max-height: 700px) { .menu { padding: 10px; } .scene { height: 80px; } .scene img { width: 24%; top: 8px; } .desc { display: none; } .cost { font-size: 28px; } .foot { display: none; } }
	@media (max-height: 440px) { .scene { height: 52px; } .scene img { width: 18%; top: 4px; } ul { display: none; } }
	@media (max-width: 720px) { .cards { grid-template-columns: 1fr; } .scene { height: 70px; } .scene img { width: 16%; top: 6px; } .desc { display: none; } }

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.menu {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
	.card {
		border: 16px solid transparent !important;
		border-image: var(--tt-ticket) 72 66 fill / 16px stretch !important;
		background: none !important;
		border-radius: 0 !important;
	}
	.buy {
		border: 10px solid transparent !important;
		border-width: 10px 22px !important;
		border-image: var(--tt-btn) 70 110 fill / 10px 22px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		color: #f2e6c8 !important;
	}
	.buy:hover, .buy:focus-visible {
		border-image-source: var(--tt-btn-hover) !important;
		filter: none !important;
	}
	.buy:disabled {
		opacity: 0.5;
	}
</style>
