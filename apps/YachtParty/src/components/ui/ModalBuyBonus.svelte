<script lang="ts">
	/**
	 * The buy menu: one card per buy the maths publishes - Buy BONUS (buy_bonus), Buy FREE GAME
	 * (buy_fg) and Buy DELUXE FREE GAME (buy_fg_deluxe, 2026-12-06), cheapest first - each with its art, what it does
	 * (game/betModeMeta.ts, numbers from config), the price and one button; under them
	 * the EXTRA BET switch (ante, an activated mode: "features appear more often", never
	 * a number). A buy the balance cannot cover is greyed and cannot be chosen (Stake
	 * review 2026-10-15). Choosing a buy hands over to ModalBuyBonusConfirm.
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
	import { modeLabel, getSocialTerms } from '../../game/socialTerms';
	import { copy } from '../../game/copy';
	import { capNudge } from '../../game/capNudge';
	import { MODE_TEXT, BUY_LETTERS, BUY_BONUS_SURE_ROUNDS, fgSpinsFor } from '../../game/betModeMeta';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const art = (key: string) => `${base}/assets/yacht/${key}.png`;

	type Card = { tag: string; art: string[]; points: string[] };
	const CARDS: Record<string, Card> = {
		BUY_FG: {
			tag: copy('freeGameTag'),
			art: ['ypS1', 'ypW'],
			points: [copy('loadFreeGameText', { n: BUY_LETTERS.buy_fg, spins: fgSpinsFor(BUY_LETTERS.buy_fg) }), copy('buyPlus2Sure', { plus2: copy('prize_freeSpinsPlus2') })],
		},
		BUY_FG_DELUXE: {
			tag: copy('deluxeTag'),
			art: ['ypS1', 'ypF4'],
			points: [copy('loadFreeGameText', { n: BUY_LETTERS.buy_fg_deluxe, spins: fgSpinsFor(BUY_LETTERS.buy_fg_deluxe) }), copy('buyPrizeSure')],
		},
		BUY_BONUS: {
			tag: copy('bonusTag'),
			art: ['ypS2', 'ypBOOTH'],
			points: [copy('respinsStart', { n: config.bonus.respins }), copy('buySeatsSure', { n: BUY_BONUS_SURE_ROUNDS })],
		},
	};
	const anteOn = $derived(stateBet.activeBetModeKey === 'ANTE');
	const toggleAnte = () => {
		stateBet.activeBetModeKey = anteOn ? 'BASE' : 'ANTE';
	};
	const modes = $derived(stateMetaDerived.betModeMetaList().filter((m) => m.type === 'buy').sort((a, b) => a.costMultiplier - b.costMultiplier));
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
					<h2>{social ? copy('features') : copy('buyFeature')}</h2>
				</div>
				<div class="amount"><BetMenuAmountToggle /></div>
			</div>
			<div class="cards" style="--n: {modes.length}">
				{#each modes as mode (mode.mode)}
					{@const card = CARDS[mode.mode]}
					{#if card}
						{@const ok = affordable(mode.costMultiplier)}
						<section class="card" class:poor={!ok}>
							<div class="scene">
								{#each card.art as key (key)}
									<img src={art(key)} alt="" />
								{/each}
								<span class="tag" style:--yp-cap-nudge={capNudge(card.tag)}>{card.tag}</span>
							</div>
							<div class="body">
								<h3>{modeLabel(mode.mode as 'BUY_FG' | 'BUY_BONUS' | 'BUY_FG_DELUXE')}</h3>
								<ul>
									{#each card.points as p (p)}<li>{p}</li>{/each}
								</ul>
								<p class="desc">{textOf(mode.mode)}</p>
								<div class="cost">{mode.costMultiplier}<small>×</small></div>
								<button class="buy" disabled={!ok} aria-disabled={!ok} onclick={() => ok && choose(mode.mode)}>
									{ok ? mode.text.button : copy('insufficientBalance')}
									<!-- a short screen hides the price line; a greyed button still says what the buy costs (12-06) -->
									<span>{ok ? '' : `${mode.costMultiplier}× · `}{numberToCurrencyString(stateBet.betAmount * mode.costMultiplier)}</span>
								</button>
							</div>
						</section>
					{/if}
				{/each}
			</div>
			<section class="ante" class:on={anteOn}>
				<div class="ante-text">
					<h3>{getSocialTerms().extraBet} · {config.betModes.ante.cost}×</h3>
					<p class="desc">{textOf('ANTE')}</p>
				</div>
				<button class="buy" style:--yp-cap-nudge={capNudge(anteOn ? copy('turnOff') : copy('turnOn'))} onclick={toggleAnte}>{anteOn ? copy('turnOff') : copy('turnOn')}</button>
			</section>
			<div class="foot">
				RTP: {modeLabel('BUY_BONUS')} {rtp('buy_bonus')} · {modeLabel('BUY_FG')} {rtp('buy_fg')} · {modeLabel('BUY_FG_DELUXE')} {rtp('buy_fg_deluxe')} · {modeLabel('ANTE')} {rtp('ante')} · {copy('maxWinHeading')} {config.maxWin.toLocaleString('en-US')}×
			</div>
		</div>
	</Popup>
{/if}

<style>
	.menu {
		/* the Riviera palette (SPEC §3 S2): white paper, navy ink, teal, deep navy */
		--paper: #fbf8f0;
		--ink: #1d2f4f;
		--mid: #1f8a8c;
		--dark: #2b4268;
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
	/* 12-10 (self-check R2): the shared toggle's figure (components-ui-html BetMenuAmountToggle, span.amount) broke at the
	   space before a suffix currency, "1.00" over "GC"; the figure and its currency stay on one line (game-side: the shared
	   file is used by live games) */
	.amount :global(.toggle-wrap > .amount) { white-space: nowrap; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h2) { margin: 0; color: var(--ink) !important; font: 800 30px var(--gb-display-font, sans-serif) !important; letter-spacing: 2px; }
	.cards { display: grid; grid-template-columns: repeat(var(--n, 2), minmax(0, 1fr)); gap: 16px; margin-top: 14px; }
	.card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: #fff; border: 4px solid var(--ink); border-radius: 10px; }
	.scene { position: relative; display: flex; align-items: center; justify-content: center; gap: 6%; height: 130px; padding: 8px 8px 16px; box-sizing: border-box; background: #1f8a8c; border-bottom: 4px solid var(--ink); }
	/* the symbols side by side in the strip's middle, as tall as it allows (12-06: placed by % from the left, the first hung
	   over the title at 1000x452 and the tag in the top corner covered it) */
	.scene img { flex: 0 1 auto; height: 100%; max-width: 44%; object-fit: contain; }
	/* the kind of buy as a ribbon on the strip's lower edge, between the symbols and the name */
	.tag { position: absolute; z-index: 1; left: 50%; bottom: 0; transform: translate(-50%, 50%); white-space: nowrap; padding: calc(3px + var(--yp-cap-nudge, 0px) / 2) 9px calc(3px - var(--yp-cap-nudge, 0px) / 2); background: var(--dark); color: var(--paper); border-radius: 4px; font: 800 12px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.body { display: flex; flex: 1; flex-direction: column; padding: 16px 10px 10px; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .menu h3) { margin: 0 0 6px; color: var(--ink) !important; font: 800 21px var(--gb-display-font, sans-serif) !important; letter-spacing: 1px; }
	ul { margin: 0 0 6px; padding: 0; list-style: none; font: 600 13px var(--gb-body-font, sans-serif); line-height: 1.4; }
	.desc { margin: 0 0 8px; color: var(--dark); font: 500 11px var(--gb-body-font, sans-serif); line-height: 1.35; }
	.cost { margin-top: auto; font: 800 40px var(--gb-display-font, sans-serif); }
	.cost small { font-size: 22px; }
	.buy { margin: 8px 0 2px; padding: 10px 8px; border: 4px solid var(--ink); border-radius: 8px; background: var(--dark); color: var(--paper); cursor: pointer; font: 800 16px var(--gb-display-font, sans-serif); letter-spacing: 1px; }
	.buy:hover, .buy:focus-visible { outline: none; background: #2a9fa1; }
	/* 12-13 (v12 rejected, Low quality assets; Tunnel 12-11): EXTRA BET on the kit's painted ticket (was a white CSS card
	   with a 4 px ink border); switched on, the title turns coral with a painted lamp lit beside it */
	.ante { display: flex; align-items: center; gap: 14px; margin-top: 14px; padding: 2px 6px; background: none; border: 14px solid transparent; border-image: var(--tt-ticket) 72 73 fill / 14px stretch; border-radius: 0; text-align: left; }
	.ante.on h3 { color: #c8423a !important; }
	.ante.on h3::before { content: ''; display: inline-block; width: 0.9em; height: 0.9em; margin-right: 0.35em; vertical-align: -0.1em; background: var(--tt-lamp) center / contain no-repeat; }
	.ante-text { flex: 1; }
	/* 12-07 self-check: TURN ON sat 1.9 px above its plate centre (--yp-cap-nudge: game/capNudge.ts) */
	.ante .buy { min-width: 120px; padding-top: calc(10px + var(--yp-cap-nudge, 0px)); padding-bottom: calc(10px - var(--yp-cap-nudge, 0px)); }
	.buy:active { background: var(--ink); }
	.buy:disabled { background: #d8bd86; color: #fbf8f0; cursor: not-allowed; }
	.card.poor .scene, .card.poor .cost { filter: grayscale(1); opacity: 0.5; }
	.buy span { display: block; margin-top: 2px; font: 700 12px var(--gb-body-font, sans-serif); }
	.foot { margin-top: 10px; color: var(--dark); font: 600 12px var(--gb-body-font, sans-serif); }
	/* short screens (Stake's in-page frame is about 1000 x 450): both cards and the EXTRA BET row inside the frame, nothing
	   scrolls (12-06: scrolled 535/372, the BUY plates cut mid-button and EXTRA BET below the fold). The price stays on the
	   button (BUY 65× and the amount), the card's two lines run as one. */
	@media (max-height: 700px) {
		.menu { padding: 2px 12px; }
		:global(html[data-ui-skin] .pop-up-wrap .menu h2) { font-size: 26px !important; }
		.head { margin: -6px 0 -8px; }
		.amount :global(button) { transform: scale(0.75); }
		.cards { margin-top: 4px; gap: 12px; }
		.scene { height: 58px; padding: 4px 8px 12px; }
		/* three cards (12-07: BONUS 80x, FREE GAME 100x, DELUXE 250x): the Russian FREE GAME line ran to three lines and
		   pushed EXTRA BET out of the frame (388/372); narrower side padding and 11.5 px keep every language at two lines */
		.body { padding: 14px 4px 4px; }
		/* one em, Josefin's own line height (typo metrics 750/-250): Latin titles are unchanged, but a fallback script's taller
		   line box no longer grows the card (12-06: the Hindi titles pushed the window to 373/372 and showed a scrollbar) */
		:global(html[data-ui-skin] .pop-up-wrap .menu h3) { margin-bottom: 2px; font-size: 19px !important; line-height: 1 !important; }
		ul { margin-bottom: 6px; font-size: 11.5px; line-height: 1.3; }
		ul li { display: inline; }
		ul li + li::before { content: ' · '; }
		.desc { display: none; }
		.cost { display: none; }
		/* the price line (.cost, whose margin-top: auto held the buttons level) is hidden here: the button takes the auto margin,
		   so a card with a one-line point keeps its button level with the others */
		.buy { margin-top: auto; padding: 4px 8px; }
		/* a greyed button says INSUFFICIENT BALANCE in a third of the frame: at 16 px the Russian / German words ran to two
		   lines and pushed EXTRA BET out (12-07, 393/372); 12 px keeps every language inside the frame */
		.buy:disabled { font-size: 12px; letter-spacing: 0; line-height: 1.15; }
		/* 12-14: the painted ticket edge is thinner here (the 1000 x 452 window scrolled 13 px with the 14 px edge) */
		.ante { margin-top: 6px; padding: 0 8px; border-width: 9px; border-image: var(--tt-ticket) 72 73 fill / 9px stretch; }
		.ante .buy { margin: 0; padding-top: calc(4px + var(--yp-cap-nudge, 0px)); padding-bottom: calc(4px - var(--yp-cap-nudge, 0px)); }
		.foot { display: none; }
	}
	@media (max-height: 440px) { .scene { height: 48px; } ul { display: none; } }
	@media (max-width: 720px) { .cards { grid-template-columns: 1fr; } .scene { height: 96px; } .desc { display: none; } }

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.menu {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		/* paper under the frame: if the frame image ever fails to load the panel is still paper, not bare ink text (the frame's
		   own middle colour; Tunnel Teller shipped v10-v13 without its frames, 12-06) */
		background: #f6d59e padding-box !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
	.card {
		border: 16px solid transparent !important;
		border-image: var(--tt-ticket) 72 73 fill / 16px stretch !important;
		background: #faf4e8 padding-box !important;
		border-radius: 0 !important;
	}
	.buy {
		border: 10px solid transparent !important;
		border-width: 10px 22px !important;
		border-image: var(--tt-btn) 81 110 fill / 12px 22px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		color: #fbf8f0 !important;
	}
	.buy:hover, .buy:focus-visible {
		border-image-source: var(--tt-btn-hover) !important;
		filter: none !important;
	}
	.buy:disabled {
		opacity: 0.5;
	}
</style>
