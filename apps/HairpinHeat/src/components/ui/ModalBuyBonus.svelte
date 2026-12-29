<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import assets from '../../game/assets';
	import { popupGhost } from './popupGhost';
	import BetStepper from './BetStepper.svelte';
	import { gameRulesText } from '../../game/rulesText';
	import { rulesLang } from '../../game/rulesCommon';
	import { stateUrlDerived } from 'state-shared';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText } from '../../game/i18nText';
	import '../../game/htmlKit'; // the painted kit's --hh-* urls on :root (12-06)

	/**
	 * The feature-buy menu, overriding the shared one: one CARD per buy mode
	 * (STRAIGHT DASH, WHEEL TO WHEEL, GREEN FLAG, TITLE CHASE; titles from
	 * featureRules FEATURE_NAMES via betModeMeta, costs from config).
	 *
	 * 12-06 (third review: Low quality assets): the whole menu is the painted kit (game/htmlKit.ts). The menu sits in
	 * the popup frame; each buy is a race-programme card (hud_1206/feature_card.png nine-sliced, its checker band
	 * across the top, the gold laurel round the cost multiple): what the buy lands (the racing car / VS symbol for the
	 * two spin buys, buy_icon_fg / buy_icon_sfg for the free games), the title and the price on the card's clean
	 * paper (numbers never on the picture), the one-line summary (rulesText tiers), and the painted red BUY pill.
	 * Hover lifts the card and lights its own pill (cta_btn_lit), never a white box. No gradient, no CSS-drawn border.
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	// Read at render time, like the other panels: social() reads the page URL.
	const T = $derived(getSocialTerms());
	const buyList = $derived(
		stateMetaDerived.betModeMetaList().filter((item) => item.type === 'buy'),
	);

	// The menu's own copy: the player's language in real-money play
	// (game/i18nText.ts, 16 locales), socialTerms' vetted English in social play.
	const social = $derived(stateUrlDerived.social());
	const L = $derived({
		title: social ? T.featureMenuTitle : gameText('buyMenuTitle'),
		lede: social ? T.featureMenuLede : gameText('buyMenuLede', { n: buyList.length }),
		short: social ? T.insufficientForMode : gameText('buyShort'),
	});
	const rtl = $derived(rulesLang() === 'ar' ? 'rtl' : undefined);

	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';

	/** Per-mode art, keyed by the maths mode so it cannot drift from betModeMeta. */
	type TierArt = { icon: string; symbol: boolean; summary: string; rank: number };
	const G = $derived(gameRulesText(rulesLang(), T, stateUrlDerived.social()));
	// rulesText tiers: [0] GREEN FLAG, [1] TITLE CHASE, [2] STRAIGHT DASH buy, [3] WHEEL TO WHEEL buy
	const TIER_ART = $derived<Record<string, TierArt>>({
		BUY_CAR: { icon: src('hhCarRest'), symbol: true, summary: G.tiers[2], rank: 1 },
		BUY_VS: { icon: src('bbVS'), symbol: true, summary: G.tiers[3], rank: 1 },
		BONUS: { icon: src('bbBuyIconFg'), symbol: false, summary: G.tiers[0], rank: 1 },
		SUPER_BONUS: { icon: src('bbBuyIconSfg'), symbol: false, summary: G.tiers[1], rank: 2 },
	});

	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) =>
		stateBet.betAmount > 0 && Math.round(stateBet.balanceAmount * 1e6) >= Math.round(costOf(multiplier) * 1e6);

	// A short window cannot show every card at once (pop-out S 400x225): the
	// cards then sit four in a row at a smaller size (styles below) and, when
	// the menu still runs past the bottom, a "scroll for more" cue with a
	// chevron stays at the bottom edge until the end is reached (self-check
	// 2026-11-14 [195]: only two of four cards were visible, with no cue).
	let root = $state<HTMLDivElement>();
	let more = $state(false);
	const updateMore = () => {
		if (!root) return;
		more = root.scrollHeight - root.clientHeight - root.scrollTop > 6;
	};
	// 12-07: a long price (MX$30,000,000.00 on a 390 px phone, 400x225) is wider than its card. Every price
	// steps down by one shared factor until the widest fits (one size on all four cards, like the bet list).
	const fitMoney = () => {
		if (!root) return;
		const node = root;
		node.style.removeProperty('--money-k');
		let k = 1;
		for (const el of node.querySelectorAll<HTMLElement>('.money')) {
			if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth) k = Math.min(k, el.clientWidth / el.scrollWidth);
		}
		if (k < 1) node.style.setProperty('--money-k', String(Math.max(0.55, Math.floor(k * 100) / 100)));
	};
	$effect(() => {
		if (!root) return;
		const node = root;
		const ro = new ResizeObserver(() => {
			fitMoney();
			updateMore();
		});
		ro.observe(node);
		requestAnimationFrame(() => {
			fitMoney();
			updateMore();
		});
		return () => ro.disconnect();
	});
	// the prices change with the bet (the stepper in the header)
	$effect(() => {
		void stateBet.betAmount;
		void buyList.length;
		if (!root) return;
		requestAnimationFrame(fitMoney);
	});

	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="hm-buy" use:popupGhost dir={rtl} bind:this={root} onscroll={updateMore}>
			<header>
				<h2>{L.title}</h2>
				<p class="lede">{L.lede}</p>
				<div class="amount"><BetStepper /></div>
			</header>

			<div class="cards">
				{#each buyList as betMode (betMode.mode)}
					{@const art = TIER_ART[betMode.mode]}
					{@const cost = costOf(betMode.costMultiplier)}
					{@const canBuy = affordable(betMode.costMultiplier)}
					<section class="card" class:top={art?.rank === 2} class:off={!canBuy}>
						<button
							type="button"
							class="sign"
							disabled={!canBuy}
							onclick={() => choose(betMode.mode)}
							aria-label={`${betMode.text.title} ${betMode.costMultiplier}x`}
						>
							<!-- the programme's checker band, then what the buy lands -->
							<span class="band" aria-hidden="true"></span>
							<img class="icon" class:symbol={art?.symbol} src={art?.icon} alt="" />
							<span class="paper">
								<span class="title" class:long={betMode.text.title.length > 14}>{betMode.text.title}</span>
								<span class="mult">{betMode.costMultiplier}×</span>
								<span class="money">{numberToCurrencyString(cost)}</span>
							</span>
						</button>
						<p class="gives">{art?.summary}</p>
						<button type="button" class="go" style={`--go-n: ${[...betMode.text.button].length}`} disabled={!canBuy} onclick={() => choose(betMode.mode)}>
							{betMode.text.button}
						</button>
						{#if !canBuy}
							<p class="short">{L.short}</p>
						{/if}
					</section>
				{/each}
			</div>
			<!-- zero height in the flow (it must not itself make the menu scroll);
			     the cue hangs up from the menu's visible bottom edge -->
			<div class="more" class:show={more} aria-hidden="true">
				<div class="cue">
					<span>{gameText('betScroll')}</span>
					<svg viewBox="-12 -8 24 16"><path d="M-9 -4 L0 4 L9 -4" /></svg>
				</div>
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.hm-buy {
		/* above Popup's click-to-close layer (z-index 2 in the same stacking
		   context); position: relative is load-bearing for z-index */
		position: relative;
		z-index: 100;
		width: min(96vw, 66rem);
		max-height: 92vh;
		box-sizing: border-box;
		overflow-x: hidden;
		overflow-y: auto;
		--pad-b: 0.9rem;
		padding: 0.3rem 0.9rem var(--pad-b);
		/* 12-06: the painted popup frame, nine-sliced, its cream field filled; an ink offset shadow */
		border: solid transparent;
		border-width: var(--hh-frame-w);
		border-image: var(--hh-frame) var(--hh-frame-cut) fill / var(--hh-frame-w) stretch;
		/* 12-07 phone memory (house-rules G10): box-shadow, not filter, on the scrolling panel (a filter paints the whole
		   scroll area into one more layer; the Sumo Monkey rules crashed an iPhone 12) */
		box-shadow: 0 8px 0 rgba(var(--capo-ink-deep-rgb), 0.35);
		color: var(--capo-ink);
		font-family: var(--gb-body-font);
		scrollbar-width: thin;
		scrollbar-color: var(--capo-wine) rgba(var(--capo-ink-rgb), 0.12);
	}

	header {
		text-align: center;
		margin-bottom: 0.8rem;

		h2 {
			font-family: var(--hm-title-font);
			font-size: 2rem;
			font-weight: 800;
			letter-spacing: 0.06em;
			margin: 0 0 0.25rem;
			color: var(--capo-wine);
		}

		.lede {
			margin: 0 auto 0.7rem;
			max-width: 40rem;
			font-size: 1rem;
			font-weight: 600;
			line-height: 1.35;
			color: var(--capo-ink);
		}

		.amount {
			display: flex;
			justify-content: center;
		}
	}

	/* four buys: four columns; two by two on a tablet / small landscape; one
	   column on a phone */
	.cards {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 15rem));
		justify-content: center;
		gap: 0.9rem;

		@media (max-width: 62rem) {
			grid-template-columns: repeat(2, minmax(0, 16rem));
		}
		@media (max-width: 30rem) {
			grid-template-columns: repeat(2, minmax(0, 1fr));
			gap: 0.5rem;
		}
	}

	/* the race-programme card: hud_1206/feature_card.png nine-sliced round the whole buy.
	   12-07: the BUY pill straight under its sign at every size, the summary under the pill. At 1440x900 the GREEN
	   FLAG summary (14 lines) pushed all four pills under the scroll cue. Each card spans four rows of the cards
	   grid (subgrid: sign / BUY / short / summary), so the pills of one row of cards stand on one line even where a
	   sign is taller (the top tier's bigger figure, a title on two lines); without subgrid the card still stacks. */
	.card {
		position: relative;
		display: grid;
		/* one column the card's own width: an auto column grew to the widest nowrap price and pushed the sign,
		   title and summary out past the card's right rim (MX$ at 390x844) */
		grid-template-columns: minmax(0, 1fr);
		grid-row: span 4;
		grid-template-rows: subgrid;
		row-gap: 0;
		align-content: start;
		padding: 0 0.35rem 0.4rem;
		border: solid transparent;
		border-width: var(--hh-card-w);
		border-image: var(--hh-card) var(--hh-card-cut) fill / var(--hh-card-w) stretch;
		/* 12-07 phone memory: the ink offset shadow as box-shadow on the frame's rounded corner, not a filter layer
		   per card inside the scroll area */
		border-radius: 1.1rem;
		box-shadow: 0 4px 0 rgba(var(--capo-ink-deep-rgb), 0.28);
		transition: transform 0.12s ease-out;

		&:has(button:hover:not(:disabled)),
		&:has(button:focus-visible) {
			transform: translateY(-3px);

			.go {
				border-image-source: var(--hh-btn-lit);
			}
		}

		&.off {
			opacity: 0.6;
		}
	}

	/* the card's rows, pinned (12-07): sign / BUY / not enough balance / summary. Placed by order they drifted: a card
	   without the "short" line put its summary in row 3, beside a neighbour's "short" line */
	.sign {
		grid-row: 1;
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		width: calc(100% + 0.7rem);
		margin: 0 -0.35rem;
		padding: 0 0.35rem;
		border: 0;
		background: none;
		cursor: pointer;
		color: var(--capo-ink);

		&:disabled {
			cursor: not-allowed;
		}
	}

	/* the checker band across the card's top, as painted (stretched to the card's inner width, square kept) */
	.band {
		display: block;
		width: 100%;
		aspect-ratio: 774 / 88;
		background: var(--hh-card-band) center / 100% 100% no-repeat;
	}

	.icon {
		width: 62%;
		aspect-ratio: 1;
		margin: 0.45rem 0 0.1rem;
		object-fit: contain;
		/* 12-07 phone memory: no filter and no bob per icon (four more layers in the scroll area); the cards lift on
		   hover */
	}

	.paper {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.15rem;
		width: 100%;
		color: var(--capo-ink);
	}

	.title {
		font-family: var(--hm-title-font);
		font-size: clamp(0.95rem, 1.2vw, 1.15rem);
		font-weight: 800;
		line-height: 1.05;
		letter-spacing: 0.03em;
		text-align: center;
		color: var(--capo-wine);
	}

	/* a name over 14 letters steps down a size (1123E: all four names, STRAIGHT DASH / WHEEL TO WHEEL
	   included, now read at the same size; the old 12 split the cards into two sizes) */
	.title.long {
		max-width: 96%;
		font-size: clamp(0.85rem, 1.05vw, 1rem);
	}

	/* the cost multiple in racing red (the multiplier-plate numbers are where red belongs). 12-07: on the plain card;
	   the painted laurel behind it crossed the figures (30×, 100×, 200× read through its leaves) */
	.mult {
		font-family: var(--hm-title-font);
		font-size: clamp(1.6rem, 2.3vw, 2.1rem);
		font-weight: 800;
		line-height: 1;
		padding: 0.1em 0 0.05em;
		color: #d8352a;
	}

	.money {
		display: block;
		max-width: 100%;
		white-space: nowrap;
		text-align: center;
		font-family: var(--hm-number-font, var(--hm-title-font));
		/* --money-k: fitMoney's shared step-down for a long currency */
		font-size: calc(clamp(0.95rem, 1.15vw, 1.1rem) * var(--money-k, 1));
		font-weight: 800;
		font-variant-numeric: tabular-nums;
		color: var(--capo-ink);
	}

	.card.top .mult {
		font-size: clamp(1.8rem, 2.6vw, 2.4rem);
	}

	.gives {
		grid-row: 4;
		margin: 0.45rem 0 0.1rem;
		padding: 0 0.2rem;
		font-size: 0.86rem;
		font-weight: 600;
		line-height: 1.32;
		text-align: center;
		color: var(--capo-ink);
	}

	/* the painted red pill (hud_1206/cta_btn.png; cta_btn_lit when its card is hovered) */
	.go {
		grid-row: 2;
		align-self: start;
		margin-top: 0.4rem;
		width: 100%;
		min-height: 2.9rem;
		padding: 0 0.3rem;
		border: solid transparent;
		border-width: var(--hh-btn-w);
		border-image: var(--hh-btn) var(--hh-btn-cut) fill / var(--hh-btn-w) stretch;
		background: none;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-size: 1.1rem;
		font-weight: 800;
		letter-spacing: 0.05em;
		color: var(--capo-bone);

		&:hover:not(:disabled) {
			border-image-source: var(--hh-btn-lit);
		}

		&:disabled {
			cursor: not-allowed;
		}
	}

	.short {
		grid-row: 3;
		margin: 0.3rem 0 0;
		font-size: 0.8rem;
		font-weight: 700;
		text-align: center;
		color: var(--capo-wine);
	}

	/* the scroll cue: pinned to the menu's bottom edge while there is more below */
	.more {
		position: sticky;
		bottom: 0;
		height: 0;
		pointer-events: none;
		opacity: 0;
		transition: opacity 0.2s;

		&.show {
			opacity: 1;
		}
	}

	.cue {
		position: absolute;
		left: -0.9rem;
		right: -0.9rem;
		/* down over the menu's bottom padding (--pad-b): the sticky edge is the padding edge, and a strip of the
		   cards' summaries showed under the cue (12-07, 1000x452 and 1440x900) */
		bottom: calc(-1 * var(--pad-b, 0px));
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.1rem;
		/* a solid cream strip with an ink rule (no gradient fade, 12-06) */
		padding: 0.35rem 0 calc(0.25rem + var(--pad-b, 0px));
		border-top: 2px solid var(--capo-ink);
		background: var(--capo-parchment);
		font-family: var(--hm-title-font);
		font-size: 0.8rem;
		font-weight: 800;
		letter-spacing: 0.06em;
		color: var(--capo-wine);

		svg {
			width: 1.4rem;
			height: 0.9rem;
			fill: none;
			stroke: var(--capo-wine);
			stroke-width: 3;
			stroke-linecap: round;
			stroke-linejoin: round;
			animation: nudge 1.2s ease-in-out infinite;
		}
	}

	@keyframes nudge {
		0%,
		100% {
			transform: translateY(0);
		}
		50% {
			transform: translateY(0.18rem);
		}
	}

	/* a small laptop window (1024x576, 1100x620, 1280x600; self-check 12-27 [193]: all four BUY pills lay under the scroll
	   cue): four cards in a row, a smaller picture and a tighter header keep the pills above it. The shorter windows
	   below take these over with their own sizes. */
	@media (max-height: 44rem) and (min-aspect-ratio: 4/3) {
		header {
			margin-bottom: 0.5rem;

			h2 {
				font-size: 1.6rem;
				margin: 0;
			}
			.lede {
				max-width: none;
				font-size: 0.92rem;
				margin-bottom: 0.45rem;
			}
		}
		.cards {
			grid-template-columns: repeat(4, minmax(0, 14rem));
			gap: 0.7rem;
		}
		.sign .icon {
			width: 34%;
			margin-top: 0.25rem;
		}
		/* "KAUFEN 30×" on one line: two lines pushed the pill under the scroll cue in the longer languages */
		.go {
			padding: 0;
			/* --go-n = the label's letters: a long one ("COMPRAR 200×") shrinks with the pill on 667-800 px windows */
			font-size: min(0.95rem, calc(18vw / var(--go-n, 9)));
			letter-spacing: 0.01em;
			white-space: nowrap;
		}
	}

	/* short landscape windows (pop-out L 800x450 and below): the four cards in
	   one row at a smaller size, the header tightened */
	@media (max-height: 34rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			--pad-b: 0.6rem;
			padding: 0.1rem 0.6rem var(--pad-b);
			max-height: 96vh;
			/* the frame at about two thirds of its desktop rail */
			border-width: 24px 20px 19px 21px;
			border-image-width: 24px 20px 19px 21px;
		}
		header {
			margin-bottom: 0.4rem;

			h2 {
				font-size: 1.4rem;
				margin: 0;
			}
			.lede {
				font-size: 0.85rem;
				margin-bottom: 0.35rem;
			}
		}
		/* 12-07: short enough that the BUY pills stay above the scroll cue at 1000x452 (50% put them under it; 30%
		   left them 1 px under its rule, package_ui_shots expect) */
		.sign .icon {
			width: 26%;
			margin-top: 0.15rem;
		}
		.cards {
			grid-template-columns: repeat(4, minmax(0, 12rem));
			gap: 0.55rem;
		}
		.card {
			border-width: 12px;
			border-image-width: 12px;
		}
		.title,
		.title.long {
			font-size: 0.85rem;
		}
		.mult,
		.card.top .mult {
			font-size: 1.4rem;
		}
		.money {
			font-size: calc(0.85rem * var(--money-k, 1));
		}
		.go {
			margin-top: 0.3rem;
			min-height: 2.4rem;
		}
		.gives {
			font-size: 0.76rem;
			margin: 0.3rem 0 0;
		}
	}

	/* a phone on its side (844x390, 667x375; self-check 12-27 [193]): the title and the stake share one line, the intro
	   line gives way, thinner rails; pop-out S below keeps its own layout */
	@media (max-height: 26rem) and (min-height: 17.01rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			--pad-b: 0.35rem;
			padding: 0 0.45rem var(--pad-b);
			border-width: 16px 13px 13px 14px;
			border-image-width: 16px 13px 13px 14px;
		}
		header {
			display: flex;
			align-items: center;
			justify-content: center;
			gap: 1.2rem;
			margin-bottom: 0.3rem;

			h2 {
				font-size: 1.15rem;
			}
			.lede {
				display: none;
			}
		}
		.sign .icon {
			width: 24%;
			margin: 0.1rem 0 0;
		}
		.card {
			border-width: 9px;
			border-image-width: 9px;
		}
		.paper {
			gap: 0.05rem;
		}
		.mult,
		.card.top .mult {
			font-size: 1.25rem;
		}
		.go {
			margin-top: 0.2rem;
			min-height: 2.1rem;
		}
	}

	/* pop-out S (400x225): the one-line summaries give way (the confirm card
	   that follows every BUY carries the same text) so the four signs and
	   their buttons fit */
	@media (max-height: 17rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			--pad-b: 0.2rem;
			padding: 0 0.3rem var(--pad-b);
			border-width: 12px 10px 10px 11px;
			border-image-width: 12px 10px 10px 11px;
		}
		header {
			margin-bottom: 0.2rem;

			h2 {
				font-size: 0.95rem;
				margin: 0;
			}
			.lede {
				display: none;
			}
		}
		.cards {
			grid-template-columns: repeat(4, minmax(0, 5.9rem));
			gap: 0.35rem;
		}
		.card {
			padding: 0 0.15rem 0.2rem;
			border-width: 7px;
			border-image-width: 7px;
		}
		.sign .icon {
			width: 42%;
			margin: 0.15rem 0 0;
		}
		.gives {
			display: none;
		}
		.go {
			margin-top: 0.2rem;
			min-height: 1.6rem;
			border-width: 6px 8px;
			border-image-width: 6px 8px;
			font-size: 0.66rem;
			letter-spacing: 0;
			white-space: normal;
		}
		.paper {
			gap: 0;
		}
		.title,
		.title.long {
			max-width: 100%;
			font-size: 0.55rem;
			letter-spacing: 0;
			line-height: 1;
		}
		.mult,
		.card.top .mult {
			font-size: 0.95rem;
		}
		.money {
			font-size: calc(0.58rem * var(--money-k, 1));
		}
	}

	@keyframes bob {
		0%,
		100% {
			transform: translateY(0);
		}
		50% {
			transform: translateY(-0.16rem);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.icon {
			animation: none;
		}
	}
</style>
