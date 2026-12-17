<script lang="ts">
	/**
	 * The feature-buy menu, FangFrenzy's own (DeadwoodExpress's layout, the castle's night purple and moon silver):
	 * one card per buy, each with an emblem on a lit scene, a title, what it does, the price in big figures and one
	 * full-width button.
	 *
	 * 12-12 polish (user: the buy bonus interface needs more polish): the activation that is running says ACTIVE and
	 * cannot be bought twice; a card the balance cannot cover greys its button and says why; every card shows its
	 * own RTP and maximum win under the price; the cards rise in one after another (not under reduced motion).
	 *
	 * Replaces the shared ModalBuyBonus, whose cards are text over a flat
	 * panel — the only free-text comment a sibling game's review left was "Bonus
	 * buy menu is too simple". Kept in this app rather than in
	 * components-ui-html: the look is this game's, not the library's.
	 *
	 * Two buys (the 50x hold and spin, the 100x free spins) and three
	 * activations (Scarab 5x / 10x, Moon Boost 1.5x) that stay on, paid per spin,
	 * until switched off from the Buy Bonus button. The emblems are drawn in
	 * the delivered scene illustrations.
	 *
	 * Choosing a card hands over to the shared ModalBuyBonusConfirm, exactly as
	 * the shared menu did.
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import BuyMenuBetPill from './BuyMenuBetPill.svelte';
	import BuyEmblem from './BuyEmblem.svelte';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import config from '../../game/config';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	// One accent per card over the shared night-purple palette (moon gold only on the Moon Boost card); the emblems
	// are the BuyEmblem illustrations (design/build_fang_buy_art_v2.py).
	type Card = {
		/** the meta's titles say BUY (FREE SPINS...), which the button already
		 *  says; the card is named by what it is */
		title: string;
		accent: string;
		tag: string;
		emblem: 'coins' | 'arch' | 'scarab' | 'sure' | 'sun';
		/** the row under the title: respin pips (Hold and Spin) and a one-line label */
		meter: { pips: number; label: string };
		points: string[];
		hot?: boolean;
	};

	const CARDS: Record<string, Card> = {
		HOLDANDSPIN: {
			title: 'HOLD AND SPIN',
			accent: '#cfe3e8',
			tag: 'COINS',
			emblem: 'coins',
			meter: { pips: 3, label: '3 RESPINS' },
			points: [
				'Coins stick and reset the respins',
				`Max win ${(config.betModes.holdandspin?.max_win ?? 1000).toLocaleString()}×`,
			],
		},
		BONUS: {
			title: 'FREE SPINS',
			accent: '#7fe0d8',
			tag: 'FREE SPINS',
			emblem: 'arch',
			meter: { pips: 0, label: 'BAT WHEEL' },
			points: [`${config.betModes.bonus.spins} free spins`, 'Every winning spin turns the Bat Wheel'],
			hot: true,
		},
		SCARAB5: {
			title: 'BAT SPIN',
			accent: '#ac7bd3',
			tag: 'ACTIVATE',
			emblem: 'scarab',
			meter: { pips: 0, label: 'BAT WHEEL ON EVERY WIN' },
			points: ['Any line win turns the Bat Wheel', 'Stays on until switched off'],
		},
		SCARAB10: {
			title: 'BAT SURE WIN',
			accent: '#d34d70',
			tag: 'ACTIVATE',
			emblem: 'sure',
			meter: { pips: 0, label: 'A LINE WIN EVERY SPIN' },
			points: ['Every spin lands a line win', 'Every spin turns the Bat Wheel'],
			hot: true,
		},
		SUNBOOST: {
			title: 'MOON BOOST',
			accent: '#ffd34e',
			tag: 'ACTIVATE',
			emblem: 'sun',
			meter: { pips: 0, label: 'MOON WHEEL MORE OFTEN' },
			points: ['The Moon Wheel about 1 spin in 38', 'Stays on until switched off'],
		},
	};

	const modes = $derived(stateMetaDerived.betModeMetaList().filter((m) => m.type === 'buy'));
	const activations = $derived(
		stateMetaDerived.betModeMetaList().filter((m) => m.type === 'activate'),
	);
	const groups = $derived([
		{ key: 'buy', label: '', list: modes },
		{ key: 'activate', label: 'ACTIVATE · ON FOR EVERY SPIN', list: activations },
	]);
	// social play: no betting words anywhere the player can read
	const social = $derived(stateUrlDerived.social());

	const close = () => (stateModal.modal = null);
	const isOn = (mode: string) => `${stateBet.activeBetModeKey ?? ''}`.toUpperCase() === mode;
	const affordable = (multiplier: number) => stateBet.betAmount > 0 && stateBet.balanceAmount >= stateBet.betAmount * multiplier;
	type ModeMath = { rtp?: number; max_win?: number };
	const mathOf = (mode: string) => (config.betModes as Record<string, ModeMath | undefined>)[mode.toLowerCase()];
	const pctOf = (rtp?: number) => `${((rtp ?? config.rtp) * 100).toFixed(2)}%`;
	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	};
</script>


{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={close}>
		<div class="menu">
			<!-- the stake is changed from the pill at the foot (BuyMenuBetPill), as
			     the reference's buy menu does -->
			<div class="head">
				<div class="titles">
					<h2>{social ? 'FEATURES' : 'BUY FEATURE'}</h2>
					<div class="sub">CHOOSE YOUR CURSE</div>
				</div>
			</div>

			{#each groups as group (group.key)}
				{#if group.list.length}
				{#if group.label}<div class="group">{group.label}</div>{/if}
			<div class="cards">
				{#each group.list as mode, index (mode.mode)}
					{@const card = CARDS[mode.mode]}
					{@const on = isOn(mode.mode)}
					{@const canBuy = affordable(mode.costMultiplier)}
					{#if card}
						<section class="card" class:hot={card.hot} class:on style:--i={index}>
							<div class="scene">
								<div class="light"></div>
								<BuyEmblem kind={card.emblem} accent={card.accent} />
								<span class="tag">{card.tag}</span>
							</div>
							<div class="body">
								<h3>{card.title}</h3>
								<div class="meter">
									{#each { length: card.meter.pips } as _, i (i)}
										<span class="pip"></span>
									{/each}
								</div>
								<div class="meterlabel">{card.meter.label}</div>
								<ul>
									{#each card.points as p (p)}<li>{p}</li>{/each}
								</ul>
								<div class="cost">
									<span class="price-label">{social ? 'PLAY AMOUNT' : group.key === 'activate' ? 'PRICE PER SPIN' : 'FEATURE PRICE'}</span>
									<strong class="price-amount">{numberToCurrencyString(stateBet.betAmount * mode.costMultiplier)}</strong>
									<span class="price-factor">{mode.costMultiplier}× {social ? 'BASE PLAY AMOUNT' : 'BASE BET'}</span>
									<span class="price-meta">RTP {pctOf(mathOf(mode.mode)?.rtp)} · MAX {(mathOf(mode.mode)?.max_win ?? config.betModes.base.max_win).toLocaleString('en-US')}×</span>
								</div>
								<button class="buy" disabled={on || !canBuy} onclick={() => choose(mode.mode)}>
									{on ? 'ACTIVE' : mode.text.button}
								</button>
								{#if on}
									<p class="state">Switch it off with the feature button</p>
								{:else if !canBuy}
									<p class="state">{social ? 'Not enough balance for this feature' : 'Balance too low for this feature'}</p>
								{/if}
							</div>
						</section>
					{/if}
				{/each}
			</div>
				{/if}
			{/each}
			<div class="foot">
				Activations stay on, at their multiple of the {social ? 'play amount' : 'bet'} every spin, until switched off
				with the feature button.<br />
				All features play at {(config.rtp * 100).toFixed(0)}% RTP · Max win {(config.betModes.base?.max_win ?? 10000).toLocaleString()}×
			</div>
		</div>
		<BuyMenuBetPill />
	</Popup>
{/if}

<style>
	/* z-index 3: above the Popup's click-to-close layer (2), so a click on a
	   card is not a click outside it. The Popup draws its own close button. */
	.menu {
		/* One palette with the UI bar: the bar's night purple and silver (SplitBar, ModalBuyBonusConfirm).
		   2026-11-15: five per-card accents, a copper frame and gradient buttons
		   read as a different product from the bar; the card art carries the colour. */
		--panel: #2d213d;
		--edge: #8b7d9f;
		--card: #231a33;
		--cell: #1b1228;
		--cellEdge: #3d3050;
		--accent: #cfe3e8;
		--accentHi: #e6edf6;
		--accentLo: #b3c8ce;
		--ink: #231a3a;
		--muted: #b5b5b5;
		position: relative;
		z-index: 3;
		width: min(1040px, calc(100dvw - 16px));
		/* room under it for the bet pill */
		max-height: calc(100dvh - 92px);
		margin-bottom: 64px;
		overflow-x: hidden;
		overflow-y: auto;
		padding: 24px 24px 20px;
		box-sizing: border-box;
		background: var(--panel);
		border: 1px solid var(--edge);
		border-radius: 12px;
		box-shadow: 0 16px 48px #0009;
		color: #fff;
		text-align: center;
		font-family: 'Nunito', 'Segoe UI', Arial, sans-serif;
	}
	/* rivets on the frame */
	.menu::before,
	.menu::after {
		content: '';
		position: absolute;
		top: 10px;
		width: 10px;
		height: 10px;
		border-radius: 50%;
		display: none;
	}
	.menu::before {
		left: 10px;
	}
	.menu::after {
		right: 10px;
	}
	/* `.menu h2` / `.menu h3` and !important: the platform skin in Modals.svelte
	   paints every popup heading cream with !important
	   (html[data-ui-skin='platform'] .pop-up-wrap h2), which turned the gold
	   title and every card's coloured name the same off-white. These selectors
	   outrank it. */
	.head {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: center;
		gap: 10px 28px;
	}
	.menu h2,
	.menu h3 {
		color: #fff !important;
		text-shadow: none !important;
	}
	h2 {
		margin: 0;
		font: 800 28px/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.5px;
		color: #fff;
	}
	.sub {
		margin: 2px 0 0;
		color: var(--muted);
		font-size: 13px;
		letter-spacing: 3px;
	}
	.group {
		margin-top: 14px;
		font-size: 0.8rem;
		letter-spacing: 0.12em;
		color: var(--muted);
	}
	.cards {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
		gap: 16px;
		margin-top: 18px;
	}
	.card {
		--glow: color-mix(in srgb, var(--accent) 30%, transparent);
		display: flex;
		flex-direction: column;
		min-width: 0;
		border-radius: 12px;
		overflow: hidden;
		background: var(--card);
		border: 1px solid #ffffff1f;
		box-shadow: 0 6px 18px #0008;
		transition:
			transform 0.18s ease,
			box-shadow 0.18s ease;
	}
	/* Hover only where there is a real pointer: on a touch screen a :hover
	   sticks after the tap, and a card left lifted was one of the "controls stay
	   lit" findings against Deadwood Express. */
	@media (hover: hover) {
		.card:hover {
			transform: translateY(-6px);
			box-shadow:
				0 14px 30px #000c,
				0 0 22px var(--glow);
		}
	}
	/* the recommended cards: the bar's accent as the border, nothing else */
	.card.hot {
		border-color: var(--accent);
	}
	/* the activation that is running: lit edge and a soft moon glow (12-12) */
	.card.on {
		border-color: var(--accentHi);
		box-shadow:
			0 6px 18px #0008,
			0 0 0 1px var(--accentHi),
			0 0 24px var(--glow);
	}
	/* the cards rise in one after another (12-12); reduced motion keeps them still (rule below) */
	.card {
		/* backwards, not both: a held last frame would override the hover lift's transform */
		animation: cardIn 0.42s cubic-bezier(0.22, 1, 0.36, 1) backwards;
		animation-delay: calc(var(--i, 0) * 70ms + 60ms);
	}
	@keyframes cardIn {
		from {
			opacity: 0;
			transform: translateY(14px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}
	.menu .price-meta {
		display: block;
		margin-top: 6px;
		padding-top: 6px;
		border-top: 1px solid var(--cellEdge);
		color: var(--accentLo);
		font: 700 11px/1.3 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.5px;
	}
	.state {
		margin: 6px 0 0;
		text-align: center;
		font: 700 11px/1.3 'Nunito', 'Segoe UI', Arial, sans-serif;
		color: var(--accentLo);
	}
	.buy:disabled {
		cursor: not-allowed;
		filter: grayscale(0.7) brightness(0.75);
		transform: none;
	}
	.card.on .buy:disabled {
		filter: none;
		background: var(--cell);
		color: var(--accentHi);
		box-shadow: inset 0 0 0 1px var(--accentHi);
	}
	@media (prefers-reduced-motion: reduce) {
		.card,
		.card.hot,
		.spark,
		.buy:hover::after {
			animation: none;
			transition: none;
		}
	}

	/* a lit laboratory wall: the card's colour glowing on slate, with a band of
	   sandstone courses along the floor */
	.scene {
		position: relative;
		aspect-ratio: 16 / 12;
		max-height: 180px;
		background: var(--cell);
	}
	.scene::after {
		content: '';
		position: absolute;
		inset: 0;
		background: linear-gradient(180deg, #0000 60%, var(--card) 100%);
	}
	.light {
		position: absolute;
		left: 50%;
		top: 52%;
		width: 90%;
		aspect-ratio: 1;
		transform: translate(-50%, -50%);
		border-radius: 50%;
		display: none;
		z-index: 1;
	}
	/* the emblem is a 4:3 drawing, centred and as tall as the scene, so a short
	   screen capping the scene's height shrinks it whole instead of cropping */
	.emblem {
		position: absolute;
		top: 6%;
		bottom: 10%;
		left: 50%;
		aspect-ratio: 4 / 3;
		transform: translateX(-50%);
		z-index: 2;
		pointer-events: none;
	}
	.tag {
		position: absolute;
		left: 10px;
		top: 10px;
		z-index: 3;
		padding: 3px 9px;
		border-radius: 20px;
		font: 800 11px 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 1px;
		color: #fff;
		background: #000a;
		border: 1px solid #ffffff33;
	}
	.card.hot .tag {
		color: var(--ink);
		background: var(--accent);
		border-color: var(--accent);
	}

	.body {
		display: flex;
		flex: 1;
		flex-direction: column;
		padding: 4px 14px 14px;
	}
	h3 {
		display: grid;
		place-items: center;
		min-height: 42px;
		margin: 0 0 8px;
		font: 800 19px/1.15 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.5px;
		color: #fff;
	}
	.meter {
		display: flex;
		justify-content: center;
		gap: 5px;
		margin-bottom: 6px;
	}
	.defs {
		position: absolute;
		width: 0;
		height: 0;
	}
	.meter {
		align-items: flex-end;
		min-height: 24px;
	}
	.stick {
		width: 21px;
		height: 36px;
		overflow: visible;
	}
	.spark {
		transform-box: fill-box;
		transform-origin: center;
		animation: fizz 0.5s ease-in-out infinite alternate;
	}
	@keyframes fizz {
		from {
			opacity: 0.75;
			transform: scale(0.85) rotate(0deg);
		}
		to {
			opacity: 1;
			transform: scale(1.15) rotate(25deg);
		}
	}
	/* a respin: a small bronze coin with the turquoise ring */
	.pip {
		width: 20px;
		height: 20px;
		border-radius: 50%;
		background: var(--accent);
		box-shadow: inset 0 0 0 4px var(--cell);
	}
	.meterlabel {
		margin-bottom: 8px;
		font-size: 11px;
		letter-spacing: 1.5px;
		color: var(--muted);
	}
	ul {
		margin: 0 0 10px;
		padding: 0;
		list-style: none;
		font-size: 13px;
		line-height: 1.55;
		text-align: left;
		color: #d4d4d4;
	}
	li::before {
		content: '◆';
		position: relative;
		top: -1px;
		margin-right: 7px;
		font-size: 9px;
		color: var(--accent);
	}
	.cost {
		margin-top: auto;
		padding: 10px 6px;
		border: 1px solid var(--cellEdge);
		border-radius: 8px;
		background: var(--cell);
		font-variant-numeric: tabular-nums;
	}
	.menu .price-label {display:block;color:#d4d4d4;font:700 11px/1.3 'Nunito','Segoe UI',Arial,sans-serif;letter-spacing:.7px;}
	.menu .price-amount {display:block;margin:4px 0;color:var(--accent) !important;font:900 clamp(28px,3vw,38px)/1.15 'Nunito','Segoe UI',Arial,sans-serif;overflow-wrap:anywhere;}
	.menu .price-factor {display:block;color:#d4d4d4;font:700 12px/1.3 'Nunito','Segoe UI',Arial,sans-serif;}
	@media (max-height:640px) and (min-width:521px) {.cost{padding:6px 4px}.menu .price-amount{font-size:26px}}
	.buy {
		margin-top: 8px;
		padding: 11px 8px;
		border: 0;
		border-radius: 8px;
		cursor: pointer;
		font: 900 16px/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.5px;
		color: var(--ink);
		background: var(--accent);
	}
	/* the button answers the pointer: it brightens, lifts, glows in the
	   card's colour and a streak of light runs across it. Pointer devices only,
	   like the card's own lift — a :hover left behind by a tap would keep it lit. */
	.buy {
		position: relative;
		overflow: hidden;
		transition:
			filter 0.15s ease,
			transform 0.15s ease,
			box-shadow 0.15s ease;
	}
	.buy::after {
		content: '';
		position: absolute;
		top: 0;
		bottom: 0;
		left: -60%;
		width: 45%;
		background: linear-gradient(100deg, transparent, #fff6 50%, transparent);
		transform: skewX(-20deg);
		opacity: 0;
		pointer-events: none;
	}
	@media (hover: hover) {
		.buy:not(:disabled):hover {
			background: var(--accentHi);
			transform: translateY(-1px);
		}
		.buy:not(:disabled):hover::after {
			opacity: 1;
			animation: shine 0.7s ease-out;
		}
	}
	@keyframes shine {
		from {
			left: -60%;
		}
		to {
			left: 120%;
		}
	}
	.buy:focus-visible {
		outline: 2px solid #fff;
		outline-offset: 2px;
	}
	.buy:not(:disabled):active {
		transform: translateY(1px);
		background: var(--accentLo);
	}
	.buy span {
		display: block;
		margin-top: 2px;
		font: 600 12px 'Segoe UI', Arial, sans-serif;
		opacity: 0.8;
		overflow-wrap: anywhere;
	}
	.foot {
		margin-top: 14px;
		font-size: 12px;
		color: var(--muted);
	}

	/* SHORT SCREENS (a 1280x720 landscape and down): everything on one screen,
	   no scrolling to find the title or the buttons. The scenes give up height
	   first — they are decoration; the prices and the buttons are not. */
	@media (max-height: 820px) and (min-width: 521px) {
		.menu {
			padding: 16px 20px 12px;
		}
		.cards {
			margin-top: 12px;
		}
		.scene {
			max-height: 150px;
		}
		h3 {
			min-height: 0;
			margin-bottom: 6px;
		}
		.meterlabel {
			margin-bottom: 5px;
		}
		ul {
			margin-bottom: 4px;
			line-height: 1.4;
		}
		.cost {
			font-size: 40px;
		}
		.buy {
			padding: 9px 8px;
		}
		.foot {
			margin-top: 8px;
		}
	}
	@media (max-height: 640px) and (min-width: 521px) {
		h2 {
			font-size: 26px;
		}
		.sub {
			display: none;
		}
		.scene {
			max-height: 92px;
		}
		ul {
			font-size: 12px;
		}
		.cost {
			font-size: 30px;
		}
	}

	/* two by two only where there is height for it: a phone on its side keeps
	   the four in a row and sheds detail instead (below) */
	@media (max-width: 860px) and (min-height: 641px) {
		.cards {
			grid-template-columns: repeat(2, 1fr);
		}
	}
	/* A PHONE ON ITS SIDE (about 844 x 390): the four cards, the prices and the
	   buttons, and nothing else. The bullets and the footer go — the same facts
	   are in the confirmation that follows every choice. */
	@media (max-height: 480px) and (min-width: 521px) {
		.menu {
			padding: 10px 14px 10px;
		}
		h2 {
			font-size: 22px;
		}
		.cards {
			gap: 10px;
			margin-top: 8px;
		}
		.scene {
			max-height: 70px;
		}
		.tag {
			top: 6px;
			left: 6px;
			font-size: 9px;
		}
		h3 {
			font-size: 14px;
			margin-bottom: 4px;
		}
		.meter {
			min-height: 28px;
		}
		.stick {
			width: 15px;
			height: 26px;
		}
		.coin {
			width: 18px;
			height: 18px;
		}
		.meterlabel {
			font-size: 9px;
			letter-spacing: 1px;
		}
		ul,
		.foot {
			display: none;
		}
		.cost {
			font-size: 26px;
		}
		.cost small {
			font-size: 18px;
		}
		.buy {
			margin-top: 4px;
			padding: 6px;
			font-size: 13px;
		}
		.body {
			padding: 2px 8px 8px;
		}
	}
	@media (max-width: 520px) {
		.menu {
			padding: 14px 10px 12px;
		}
		.menu::after {
			display: none;
		}
		h2 {
			font-size: 26px;
		}
		.cards {
			grid-template-columns: minmax(0, 1fr);
			gap: 8px;
			margin-top: 12px;
		}
		.body {
			padding: 4px 10px 10px;
		}
		h3 {
			min-height: 0;
			margin-bottom: 4px;
			font-size: 15px;
		}
		.sub {
			display: none;
		}
		.scene {
			max-height: 96px;
		}
		.meter {
			min-height: 30px;
		}
		.meterlabel {
			margin-bottom: 4px;
		}
		.buy {
			padding: 8px 6px;
		}
		/* the RTP line is in the game rules; on a phone it cost the menu its fit */
		.foot {
			display: none;
		}
		.stick {
			width: 15px;
			height: 26px;
		}
		.coin {
			width: 20px;
			height: 20px;
		}
		.meterlabel {
			font-size: 10px;
			letter-spacing: 1px;
		}
		ul {
			margin-bottom: 4px;
			font-size: 11.5px;
			line-height: 1.35;
		}
		.cost {
			font-size: 30px;
		}
	}
	@media (max-width: 520px) and (max-height: 300px) {
		.menu {
			padding: 8px 10px;
		}
		.head {
			justify-content: space-between;
		}
		h2 {
			font-size: 20px;
		}
		.cards {
			margin-top: 6px;
		}
		.scene,
		ul {
			display: none;
		}
		.body {
			padding: 8px;
		}
		.meter {
			min-height: 26px;
			margin-bottom: 2px;
		}
		.cost {
			font-size: 25px;
		}
		.buy {
			margin-top: 3px;
		}
	}
</style>
