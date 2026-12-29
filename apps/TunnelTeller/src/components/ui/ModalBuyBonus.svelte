<script lang="ts">
	import { fitTitle } from './fitTitle';
	/**
	 * The buy menu: one card per buy the maths publishes - Assay Spin (buy_coin),
	 * Vault Bonus (bonus), Grand Vault (bonus_plus) - each with the symbols that
	 * buy brings (12-06: no blank coin faces - they read as missing art), the
	 * price as the card's headline (Bounty Blade's order: art, name, price,
	 * button, what it does), and one button. A buy the balance cannot cover is greyed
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
	import { capNudge } from '../../game/capNudge';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const art = (key: string) => `${base}/assets/tunnel/${key}.webp`;

	type Card = { tag: string; art: string[]; points: string[] };
	const CARDS: Record<string, Card> = {
		BUY_COIN: {
			tag: copy('oneSpin'),
			art: ['ttOrePrize', 'ico/objW'],
			points: [copy('prizeGuarantee', { count: config.buyCoin.minPrize, min: config.buyCoin.mults.min, max: config.buyCoin.mults.max }), copy('baseRulesApply')],
		},
		BONUS: {
			tag: 'BONUS',
			art: ['ico/objS', 'ttUpPOT'],
			points: [copy('doubleWeights'), copy('resetRespins', { n: config.bonus.respins })],
		},
		BONUS_PLUS: {
			tag: 'BONUS +',
			art: ['ico/objS', 'ttUpTELLER', 'ttUpPOT'],
			points: [copy('grandWeights'), copy('highVolatility')],
		},
	};

	const modes = $derived(stateMetaDerived.betModeMetaList().filter((m) => m.type === 'buy'));
	const social = $derived(stateUrlDerived.social());
	const close = () => (stateModal.modal = null);
	const affordable = (costMultiplier: number) =>
		stateBet.betAmount > 0 && Math.round(stateBet.betAmount * costMultiplier * 1e6) <= Math.round(stateBet.balanceAmount * 1e6);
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
					<h2 use:fitTitle={social}>{social ? copy('features') : copy('buyFeature')}</h2>
				</div>
				<div class="amount"><BetMenuAmountToggle /></div>
			</div>
			<div class="cards">
				{#each modes as mode (mode.mode)}
					{@const card = CARDS[mode.mode]}
					{#if card}
						{@const ok = affordable(mode.costMultiplier)}
						<section class="card" class:poor={!ok}>
							<div class="scene" class:three={card.art.length === 3}>
								{#each card.art as key, i (key)}
									{#if key === 'ttOrePrize'}
										<!-- the prize ore's face is drawn by the game; here it carries the range it pays (a bare face read as missing art) -->
										<span class="coin"><img src={art(key)} alt="" /><b>{config.buyCoin.mults.min}–{config.buyCoin.mults.max}×</b></span>
									{:else}
										<img src={art(key)} alt="" class:hero={card.art.length === 3 && i === 1} />
									{/if}
								{/each}
								<span class="tag">{card.tag}</span>
							</div>
							<div class="body">
								<h3>{MODE_NAMES[mode.mode as keyof typeof MODE_NAMES].toUpperCase()}</h3>
								<div class="cost">{mode.costMultiplier}<small>×</small><span>{numberToCurrencyString(stateBet.betAmount * mode.costMultiplier)}</span></div>
								<!-- 12-08: --tt-cap-nudge (game/capNudge.ts) centres Cyrillic / Hangul / Devanagari captions on the plate -->
								<button class="buy" style:--tt-cap-nudge={capNudge(ok ? mode.text.button : copy('insufficientBalance'), { heavy: true })} disabled={!ok} aria-disabled={!ok} onclick={() => ok && choose(mode.mode)}>
									{ok ? mode.text.button : copy('insufficientBalance')}
								</button>
								<ul>
									{#each card.points as p (p)}<li>{p}</li>{/each}
								</ul>
								<p class="desc">{textOf(mode.mode)}</p>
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
	/* 12-11: a flex item will not shrink below its longest word, so a long French title (FONCTIONNALITÉ) widened the
	   heading past the panel and was clipped; keep it inside the panel so fitTitle can shrink the word instead */
	.titles { min-width: 0; max-width: 100%; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h2) { margin: 0; color: var(--ink) !important; font: 800 30px var(--gb-title-font, var(--gb-display-font, sans-serif)) !important; letter-spacing: 2px; }
	.cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 14px; }
	.card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: #fff; border: 4px solid var(--ink); border-radius: 10px; }
	.scene { position: relative; display: flex; align-items: center; justify-content: center; gap: 4%; height: 128px; padding: 6px 8px 14px; box-sizing: border-box; background: #e8d6ae; border-bottom: 3px solid var(--ink); }
	/* the symbols themselves, as big as the strip allows (12-06: were 30 % wide and sat on the top edge) */
	.scene img { flex: 0 1 auto; height: 92%; max-width: 46%; object-fit: contain; }
	.scene img.hero { height: 100%; }
	/* three symbols share the strip: each at most a third, so none is cut by the card's edge (12-06, Grand Vault at 1440) */
	.scene.three img { max-width: 30%; }
	.scene .coin { position: relative; display: flex; align-items: center; justify-content: center; height: 92%; aspect-ratio: 1; container-type: inline-size; }
	.scene .coin img { height: 100%; max-width: none; }
	.scene .coin b { position: absolute; color: var(--ink); font: 800 15cqw var(--gb-display-font, sans-serif); /* a share of the coin, not the screen: at 390×844 a 17px label spilled over the coin's plate */ letter-spacing: 0; white-space: nowrap; }
	/* the kind of buy as a ribbon on the strip's lower edge, between the symbols and the name (12-06: in the top corner it covered the art) */
	.tag { position: absolute; z-index: 1; left: 50%; bottom: 0; transform: translate(-50%, 50%); white-space: nowrap; padding: 3px 9px; background: var(--dark); color: var(--paper); border-radius: 4px; font: 800 12px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.body { display: flex; flex: 1; flex-direction: column; padding: 16px 10px 10px; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h3) { margin: 0 0 6px; color: var(--ink) !important; font: 800 21px var(--gb-title-font, var(--gb-display-font, sans-serif)) !important; letter-spacing: 1px; }
	ul { margin: 8px 0 0; padding: 0; list-style: none; font: 600 13px var(--gb-body-font, sans-serif); line-height: 1.4; }
	.desc { margin: 6px 0 0; padding: 0 12px; color: var(--dark); font: 500 12px var(--gb-body-font, sans-serif); line-height: 1.35; }
	/* the price is the card's headline: the multiplier in red, the amount it costs at this bet under it */
	.cost { color: var(--mid); font: 800 40px/1 var(--gb-display-font, sans-serif); }
	.cost small { font-size: 24px; }
	.cost span { display: block; margin-top: 3px; color: var(--ink); font: 700 14px var(--gb-body-font, sans-serif); }
	.buy { margin: 8px 0 2px; padding: calc(10px + var(--tt-cap-nudge, 0em)) 8px calc(10px - var(--tt-cap-nudge, 0em)); border: 4px solid var(--ink); border-radius: 8px; background: var(--dark); color: var(--paper); cursor: pointer; font: 800 16px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.buy:hover, .buy:focus-visible { outline: none; background: #d15c3c; }
	.buy:active { background: var(--ink); }
	.buy:disabled { background: #c4a775; color: #f4f4f4; cursor: not-allowed; }
	.card.poor .scene, .card.poor .cost { filter: grayscale(1); opacity: 0.5; }
	.foot { margin-top: 10px; color: var(--dark); font: 600 12px var(--gb-body-font, sans-serif); }
	/* short screens (Stake's in-page frame is about 1000 x 450): everything still inside the frame, nothing scrolls (12-06) */
	@media (max-height: 700px) { .menu { padding: 2px 12px; } .head h2 { font-size: 26px; } .cards { margin-top: 4px; gap: 12px; } .scene { height: 58px; padding-bottom: 12px; } .body { padding: 14px 8px 6px; } .cost { font-size: 28px; } .cost small { font-size: 17px; } .cost span { font-size: 12px; } .buy { margin-top: 6px; padding: calc(6px + var(--tt-cap-nudge, 0em)) 8px calc(6px - var(--tt-cap-nudge, 0em)); } ul { margin-top: 4px; font-size: 12px; line-height: 1.25; } .desc { display: none; } .foot { display: none; } }
	/* on a short screen the labelled coin is too small to read its range: the nugget alone, the line below says 2×–30× */
	@media (max-height: 700px) { .scene .coin { display: none; } }
	/* the bet stepper's framed squares are 64 px; on a short screen they set the header's height */
	@media (max-height: 700px) { .amount :global(button) { transform: scale(0.75); } .head { margin: -6px 0 -8px; } }
	@media (max-height: 440px) { .scene { height: 56px; } ul li + li { display: none; } }
	/* 12-11: German's long second line ran into the card's painted bottom-corner flourishes on 1000 x 452 */
	@media (max-height: 700px) { ul { padding: 0 14px; line-height: 1.12; } }
	@media (max-width: 720px) { .cards { grid-template-columns: 1fr; } .scene { height: 96px; } .body { flex: 1; } .desc { display: none; } }

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.menu {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		/* paper under the frame: if the frame image ever fails to load the panel is still paper, not bare ink text whose
		   drop-shadow doubles every letter (what front v10-v13 showed on the platform, Stone 12-06) */
		background: #f2e6c8 padding-box !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
	.card {
		border: 16px solid transparent !important;
		border-image: var(--tt-ticket) 72 66 fill / 16px stretch !important;
		background: #fbf3df padding-box !important;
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
	/* 12-11: on a phone the close button sits inside the panel's top-right corner (Modals.svelte) - keep the heading
	   clear of it (the rules title's dash touched the × plate on iPhone) */
	@media (orientation: portrait) and (max-width: 700px) { .titles h2 { padding-right: 40px; box-sizing: border-box; } }
</style>
