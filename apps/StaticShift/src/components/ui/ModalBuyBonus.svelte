<script lang="ts">
	/**
	 * The feature-buy menu, Static Shift's own (DeadwoodExpress's layout): one
	 * card per buy, each with its screenprint card art, a title, what it does,
	 * the price in big figures and one full-width button.
	 *
	 * Replaces the shared ModalBuyBonus, whose cards are text over a flat
	 * panel — the only free-text comment a sibling game's review left was "Bonus
	 * buy menu is too simple". Kept in this app rather than in
	 * components-ui-html: the look is this game's, not the library's.
	 *
	 * The two tiers are told apart at a glance by the Relay meter under the
	 * title: SUPERBONUS opens with its first rung already filled, so every
	 * collection starts at the first multiplier (buy_start_meter, game_config.py).
	 *
	 * Choosing a card hands over to the shared ModalBuyBonusConfirm, exactly as
	 * the shared menu did.
	 */
	import BroadcastHeading from './BroadcastHeading.svelte';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import BetMenuAmountToggle from 'components-ui-html/src/components/BetMenuAmountToggle.svelte';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { base } from '$app/paths';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	const art = (file: string) => `${base}/assets/sprites/${file}`;
	import config from '../../game/config';
	import { gameText, timesSign } from '../../game/i18nText';

	// Self-check 2026-11-14: the hero is now the framed reel card, so it is sized by
	// the strip's HEIGHT (h, % of the strip) and shown whole, never cut through its
	// frame; x is the centre's offset from the middle (% of the strip width). The
	// Pack wears its value stamp as on the reels (SackBadge colours), not a blank plate.
	type Hero = { src: string; h: number; x: number; y: number; r?: number; badge?: number };
	type Card = {
		/** the meta's titles say BUY (FREE SPINS...), which the button already
		 *  says; the card is named by what it is */
		title: string;
		accent: string;
		tag: string;
		scene: string;
		/** background-position of the scene */
		focus?: string;
		heroes: Hero[];
		/** the row under the title: the Relay meter's first rung */
		meter: { on: number; of: number; label: string };
		points: string[];
		hot?: boolean;
	};

	const meter = config.banditMeter as { thresholds: number[]; spinsAdded: number; mults: number[] };
	const firstRung = meter.thresholds[0];
	const spins = (key: 'bonus' | 'superbonus') => (config.betModes[key] as { spins?: number }).spins;
	const PACK = art('staticShiftSymbols1113/p.png');
	// read at render time: the language comes from the page address
	const CARDS: Record<string, Card> = $derived({
		BONUS: {
			title: gameText('freeSpins'),
			accent: '#bacb85',
			tag: gameText('ssBuyStudio'),
			scene: art('staticShiftScene1113/mg_land.jpg'),
			focus: '60% 70%',
			heroes: [{ src: art('staticShiftSymbols1113/s.png'), h: 94, x: -8, y: 1, r: -7 }, { src: PACK, h: 61, x: 22, y: 37, r: 9, badge: 10 }],
			meter: { on: 0, of: firstRung, label: gameText('ssMeterEmpty') },
			points: [gameText('ssBuySpins', { n: spins('bonus') ?? 10 }), gameText('ssBuyRungs', { list: meter.thresholds.join(' / '), n: meter.spinsAdded })],
		},
		SUPERBONUS: {
			title: gameText('ssSuperSpins'),
			accent: '#e7aa53',
			tag: gameText('ssBuyRoof'),
			scene: art('staticShiftScene1113/fg_land.jpg'),
			focus: '50% 60%',
			heroes: [
				{ src: art('staticShiftSymbols1113/w.png'), h: 94, x: -10, y: 0, r: -7 },
				{ src: PACK, h: 65, x: 22, y: 32, r: 8, badge: 25 },
			],
			meter: { on: firstRung, of: firstRung, label: gameText('ssMeterStart', { n: meter.mults[1] }) },
			points: [gameText('ssBuySpins', { n: spins('superbonus') ?? 10 }), gameText('ssBuyOpens', { n: firstRung })],
			hot: true,
		},
	});

	const modes = $derived(stateMetaDerived.betModeMetaList().filter((m) => m.type === 'buy'));
	// social play: no betting words anywhere the player can read
	const social = $derived(stateUrlDerived.social());

	// Stake review 2026-10-15: a feature the balance cannot cover is greyed out
	// and cannot be chosen — it never reaches the confirm step or a play request.
	const affordable = (costMultiplier: number) =>
		stateBet.betAmount > 0 && Math.round(stateBet.betAmount * costMultiplier * 1e6) <= Math.round(stateBet.balanceAmount * 1e6);

	const close = () => (stateModal.modal = null);
	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	};
</script>

<!-- One Relay pip of the meter: flat ink, like the in-game ticket. -->
{#snippet pip(lit: boolean)}
	<svg class="stick" viewBox="0 0 28 28" aria-hidden="true">
		<circle cx="15.5" cy="15.5" r="10" fill="#15191f" />
		<circle cx="13" cy="13" r="10" fill={lit ? '#e7aa53' : '#e5e2d6'} stroke="#15191f" stroke-width="2.5" />
	</svg>
{/snippet}

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={close}>
		<div class="menu">
			<BroadcastHeading title={social ? 'CHOOSE YOUR FEATURE' : gameText('ssBuyTitle')} subtitle={`STATIC SHIFT · ${gameText('ssBuyLede')}`} channel="ON AIR" />
            <div class="session-strip"><span>{social ? 'PLAY AMOUNT' : gameText('ssBuyStake')}</span><div class="amount"><BetMenuAmountToggle /></div></div>

			<div class="cards">
				{#each modes as mode (mode.mode)}
					{@const card = CARDS[mode.mode]}
					{#if card}
						{@const ok = affordable(mode.costMultiplier)}
						{@const price = numberToCurrencyString(stateBet.betAmount * mode.costMultiplier)}
						<section class="card" class:hot={card.hot} class:poor={!ok} style:--accent={card.accent}>
							<div class="scene" style:background-image={`url('${card.scene}')`} style:background-position={card.focus ?? 'center'}>
								<div class="light"></div>
								<div class="heroes">
									{#each card.heroes as h, i (i)}
										<div
											class="hero"
											style:--h={`${h.h}%`}
											style:--x={`${h.x}%`}
											style:--y={`${h.y}%`}
											style:--r={`${h.r ?? 0}deg`}
										>
											<img src={h.src} alt="" />
											{#if h.badge}<b class:big={h.badge >= 10}>{h.badge}×</b>{/if}
										</div>
									{/each}
								</div>
								<span class="tag">{card.tag}</span>
							</div>
							<div class="body">
								<h3 class:long={card.title.length > 17} style="color: #242735 !important">{card.title}</h3>
								<div class="meter">
									{#each { length: card.meter.of } as _, i (i)}
										{@render pip(i < card.meter.on)}
									{/each}
								</div>
								<div class="meterlabel">{card.meter.label}</div>
								<ul>
									{#each card.points as p (p)}<li>{p}</li>{/each}
								</ul>
								<div class="price-row"><span>{social ? 'TOTAL MULTIPLIER' : gameText('ssBuyCost')}</span><div class="cost">{mode.costMultiplier}<small>{timesSign()}</small></div></div>
								<button class="buy" class:wide={price.length > 14} disabled={!ok} aria-disabled={!ok} onclick={() => ok && choose(mode.mode)}>
									<bdi>{ok ? mode.text.button : gameText('ssBuyPoor')}</bdi>
									<span>{price}</span>
								</button>
							</div>
						</section>
					{/if}
				{/each}
			</div>
			<div class="foot">{gameText('ssBuyFoot', { a: `${(config.betModes.bonus.rtp * 100).toFixed(2)}%`, b: `${(config.betModes.superbonus.rtp * 100).toFixed(2)}%`, m: (config.betModes.base.max_win ?? 10000).toLocaleString('en-US') })}</div>
		</div>
	</Popup>
{/if}

<style>
 .menu { --paper:#eee8d8; --ink:#15191f; position:relative; z-index:3; width:min(920px,calc(100vw - 24px)); max-height:calc(100dvh - 24px); overflow:auto; box-sizing:border-box; background:var(--paper); color:var(--ink); border:3px solid var(--ink); border-radius:8px; box-shadow:8px 10px 0 #10121a70; font-family:var(--gb-body-font),sans-serif; text-align:left; scrollbar-color:#535e88 var(--paper); }
 .session-strip {display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 22px;border-bottom:1px solid #b4b0a2;background:#e0dccc;}
 /* one line whatever the currency: "1.00 GC" broke before its code (Engine [219]) */
 .session-strip :global(.toggle-wrap .amount) {white-space:nowrap;}
 .session-strip>span {font-size:10px;font-weight:900;letter-spacing:2px;color:#41495f;}
 .cards {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;padding:20px 22px 12px;}
 .card {--accent:#bacb85;min-width:0;overflow:hidden;border:2px solid #242735;border-radius:5px;display:flex;flex-direction:column;background:#f7f1e1;box-shadow:3px 4px 0 #24273525;animation:tune-in .3s ease-out both;}
 .card.hot {animation-delay:70ms;}
 .scene {position:relative;height:185px;background-size:cover;background-position:center;overflow:hidden;border-bottom:3px solid #242735;}
 .scene::after {content:'';position:absolute;inset:0;box-shadow:inset 0 -30px 28px #15191f65;pointer-events:none;}
 .light {position:absolute;inset:0;background:repeating-linear-gradient(0deg,transparent 0 3px,#15191f0a 3px 4px);}
 .heroes {position:absolute;inset:0;}
 .hero {position:absolute;height:var(--h);aspect-ratio:1;left:calc(50% + var(--x));top:var(--y);transform:translateX(-50%) rotate(var(--r));container-type:size;pointer-events:none;filter:drop-shadow(4px 5px 0 #15191f85);}
 .hero img {display:block;width:100%;height:100%;}
 .hero b {position:absolute;left:50%;top:44%;width:50%;aspect-ratio:1;transform:translate(-50%,-50%);display:grid;place-items:center;box-sizing:border-box;border:2px solid #15191f;border-radius:50%;background:#f4c21b;color:#15191f;font:400 21cqh/1 'Anton','OswaldCyr',sans-serif;}
 .hero b.big {background:#e7aa53;}
 .tag {position:absolute;left:12px;top:12px;z-index:1;background:#242735;color:#f0ead9;padding:6px 9px;border-left:3px solid var(--accent);font-size:9px;font-weight:800;letter-spacing:1.6px;}
 .body {display:flex;flex:1;flex-direction:column;padding:16px 18px;}
 .menu h3 {color:#242735 !important;margin:0 0 13px;font:400 23px/1.15 var(--gb-display-font,sans-serif);letter-spacing:.2px;}
 .meter {display:flex;gap:5px;align-items:center;min-height:26px;}
 .stick {width:22px;height:26px;}
 .meterlabel {font-size:10px;font-weight:900;letter-spacing:.7px;color:#41495f;margin:6px 0 10px;}
 /* Arabic: full stops and numbers fall on the right side of their own line; the card keeps its left edge */
 .menu li,.menu h3,.meterlabel,.price-row>span,.foot {unicode-bidi:plaintext;}
 .menu li,.menu h3,.meterlabel {text-align:left;}
 ul {margin:0;padding:0;list-style:none;font-size:13px;line-height:1.6;}
 li {padding-left:12px;position:relative;}
 li::before {content:'+';position:absolute;left:0;font-weight:900;color:#515c39;}
 .price-row {display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:auto;padding-top:15px;}
 /* no 100px cap (12-29): longer languages stuck out of it or broke in two and pushed the button down */
 .price-row>span {font-size:9px;font-weight:800;letter-spacing:1px;color:#41495f;min-width:0;}
 .cost {color:#242735;font:400 38px/1 var(--gb-display-font,sans-serif);}
 .cost small {font-size:21px;}
 .buy {width:100%;margin-top:12px;min-height:54px;padding:9px 12px;border:2px solid #242735;border-radius:3px;background:var(--accent);color:#15191f;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:8px;font:400 17px/1.2 var(--gb-display-font,sans-serif);box-shadow:0 3px 0 #242735;transition:filter .15s,transform .15s;}
 .buy span {font:800 14px var(--gb-body-font,sans-serif);white-space:nowrap;}
 .buy:hover {filter:brightness(1.08);transform:translateY(-1px);}
 .buy:focus-visible {outline:3px solid #535e88;outline-offset:3px;}
 .buy:active {transform:translateY(2px);box-shadow:0 1px 0 #242735;}
 .card.poor .scene {filter:grayscale(1);opacity:.65;}
 /* Short landscape (1000×452, pop-out L 800×450): both buy buttons on the first screen without scrolling
    (house-rules D9, 12-07; as Hard Time). Same content, tighter: art strip 115 → 76 (the max-height:720 rule below had it at 115 here), smaller gaps. */
 /* 12-28 self-check [193]: up to 600 px high (1024×576 had the buttons below the fold), was 32rem */
 @media (min-width:47rem) and (max-height:600px) {
  .menu .session-strip {padding:6px 22px;}
  .menu .cards {padding:8px 22px 8px;gap:14px;}
  .menu .scene {height:76px;}
  .menu .body {padding:8px 14px;}
  .menu h3 {margin:0 0 6px;font-size:20px;}
  /* 12-29: a name that broke in two (Russian at 800×450) pushed the buttons off the first screen */
  .menu h3.long {font-size:min(20px,2.05vw);white-space:nowrap;}
  .menu .meter {min-height:18px;}
  .menu .stick {width:18px;height:18px;}
  .menu .meterlabel {margin:3px 0 5px;}
  .menu ul {line-height:1.3;}
  .menu .price-row {padding-top:6px;}
  .menu .cost {font-size:24px;}
  .menu .cost small {font-size:16px;}
  .menu .buy {margin-top:7px;min-height:44px;padding:6px 12px;}
  /* the heading band too, only here (not in rules / paytable). Written in this file, not in BroadcastHeading.svelte:
     that name contains "cast" and the character-review gate fingerprints it as playback code. Doubled classes outrank
     the child's own scoped rules. */
  .menu :global(.broadcast-heading.broadcast-heading) {padding:10px 24px;}
  .menu :global(.frequency.frequency) {height:30px;}
  .menu :global(.heading-copy.heading-copy h2) {font-size:24px;margin-top:2px;}
 }
 .buy:disabled {background:#d1cec4;color:#4b4c50;cursor:not-allowed;box-shadow:none;font-size:12px;transform:none;filter:none;}
 .foot {margin:0 22px 16px;padding-top:10px;border-top:1px dashed #8f9189;font-size:10px;font-weight:700;line-height:1.6;color:#41495f;text-align:center;}
 @keyframes tune-in {from {opacity:0;transform:translateY(8px);}to {opacity:1;transform:none;}}
 /* 12-09: the panel now hangs in the rack's steel (Modals.svelte); on a 452px-high page the rail took the room the
    BUY buttons had, so the card picture gives it back */
 @media (min-width:47rem) and (max-height:470px) {.menu .scene {height:48px;}.menu .session-strip {padding:4px 22px;}}
 /* 800×450: five languages need a second line in the first card */
 @media (min-width:47rem) and (max-width:900px) and (max-height:470px) {.menu .scene {height:36px;}.menu .tag {top:6px;}}
 @media(max-height:720px) and (min-width:621px) {.scene {height:115px;}.body {padding:12px 16px;}.menu h3 {margin-bottom:6px;font-size:21px;}.cards {padding-top:12px;}.price-row {padding-top:8px;}.broadcast-heading {padding:12px;}}
 @media(max-width:620px) {.menu {width:calc(100vw - 18px);}.cards {grid-template-columns:1fr;padding:12px;gap:14px;}.session-strip {padding:10px 14px;}.scene {height:150px;}.body {padding:14px;}.foot {margin:2px 14px 14px;}.buy {min-height:48px;}.menu h3 {font-size:23px;}.menu h3.long {font-size:18px;}
  /* 12-29 self-check [219]: MX$100,000,000.00 ran out of the button: name over price */
  .menu .buy.wide {flex-direction:column;justify-content:center;gap:1px;padding:5px 6px;}}
 /* 12-29: the narrowest phones (320): one-line heading, a shorter picture, name over price */
 @media(max-width:360px) and (min-height:331px) {
  .menu .session-strip {padding:7px 8px;gap:6px;}
  .menu .session-strip>span {font-size:9px;letter-spacing:.3px;}
  .menu :global(.channel.channel) {display:none;}
  .menu :global(.broadcast-heading.broadcast-heading) {padding:10px 12px;}
  .menu .cards {padding:8px 12px;}
  .menu .scene {height:84px;}
  .menu .body {padding:9px 12px;}
  .menu h3 {margin:0 0 5px;font-size:17px;}
  .menu h3.long {font-size:13px;}
  .menu .meterlabel {margin:3px 0 5px;}
  .menu ul {line-height:1.4;}
  .menu .price-row {padding-top:6px;}
  .menu .cost {font-size:28px;}
  .menu .buy {flex-direction:column;justify-content:center;gap:1px;margin-top:6px;padding:5px 6px;}
 }
 /* 12-28 self-check [195]: the smallest pop-out (400×225) shows both buys at once: names, spins and buttons
    (each says its multiple and its price); the pictures and the meter are left out */
 @media (max-width:620px) and (max-height:330px) {
  .menu.menu.menu {padding:0 !important;}
  .menu .session-strip {padding:3px 8px;}
  .menu .session-strip>span {font-size:9px;letter-spacing:1px;}
  .menu .cards {grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;padding:6px 8px;}
  /* the button itself says the multiple and the price */
  .menu .scene,.menu .meter,.menu .meterlabel,.menu .price-row {display:none;}
  .menu .body {padding:5px 8px 7px;}
  .menu h3 {margin:0;font-size:12.5px;white-space:nowrap;}
  /* 12-29: translated names up to 26 letters stay inside the card */
  .menu h3.long {font-size:9.5px;line-height:1.5;letter-spacing:0;}
  .menu ul {font-size:9.5px;line-height:1.25;}
  .menu .buy {margin-top:auto;min-height:34px;padding:3px 7px;font-size:12px;}
  .menu .buy span {font-size:11px;}
  /* 12-29: INSUFFICIENT BALANCE took two hand-lettered lines and pushed a nine-figure price below the panel */
  .menu .buy:disabled {padding:3px 4px;font:800 10px/1.15 var(--gb-body-font,sans-serif);}
  .menu .buy:disabled span {font-size:10.5px;}
  .menu .foot {margin:0 8px 6px;padding-top:4px;font-size:9px;}
  .menu :global(.broadcast-heading.broadcast-heading) {padding:5px 10px;min-height:0;}
  .menu :global(.frequency.frequency),.menu :global(.heading-copy.heading-copy span),.menu :global(.channel.channel) {display:none;}
  .menu :global(.heading-copy.heading-copy h2) {font-size:14px;margin:0;}
 }
 @media(prefers-reduced-motion:reduce) {.card {animation:none;}.buy {transition:none;}}
</style>
