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

	/**
	 * The feature-buy menu, overriding the shared one: one CARD per buy mode
	 * (STRAIGHT DASH, WHEEL TO WHEEL, GREEN FLAG, TITLE CHASE; titles from
	 * featureRules FEATURE_NAMES via betModeMeta, costs from config). Each card is
	 * the hanging sign hud/buy_plate.png (buy_plate_lit on
	 * hover / focus: the plate itself lights, never a white box): what the buy
	 * lands drawn on the sign's paper (the racing car / VS symbol for the two spin
	 * buys, buy_icon_fg / buy_icon_sfg for the free games), the title and the
	 * price on the paper (numbers on clean paper, never on the picture); the
	 * one-line summary (rulesText tiers) and the button under the sign.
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
		stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);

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
	$effect(() => {
		if (!root) return;
		const node = root;
		const ro = new ResizeObserver(updateMore);
		ro.observe(node);
		requestAnimationFrame(updateMore);
		return () => ro.disconnect();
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
							style:--plate={`url("${src('bbUiBuy')}")`}
							style:--plate-lit={`url("${src('bbUiBuyLit')}")`}
							onclick={() => choose(betMode.mode)}
							aria-label={`${betMode.text.title} ${betMode.costMultiplier}x`}
						>
							<!-- what the buy lands, hung in the rope triangle above the paper -->
							<img class="icon" class:symbol={art?.symbol} src={art?.icon} alt="" />
							<span class="paper">
								<span class="title" class:long={betMode.text.title.length > 14}>{betMode.text.title}</span>
								<span class="mult">{betMode.costMultiplier}×</span>
								<span class="money">{numberToCurrencyString(cost)}</span>
							</span>
						</button>
						<p class="gives">{art?.summary}</p>
						<button type="button" class="go" disabled={!canBuy} onclick={() => choose(betMode.mode)}>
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
		width: min(96vw, 64rem);
		max-height: 90vh;
		overflow-x: hidden;
		overflow-y: auto;
		padding: 1rem 1rem 1.3rem;
		color: var(--capo-bone);
		font-family: var(--gb-body-font);
	}

	header {
		text-align: center;
		margin-bottom: 0.8rem;

		h2 {
			font-family: var(--hm-title-font);
			font-size: 1.5rem;
			letter-spacing: 0.06em;
			margin: 0 0 0.2rem;
			color: var(--capo-gold);
		}

		.lede {
			margin: 0 auto 0.7rem;
			max-width: 34rem;
			font-size: 0.82rem;
			line-height: 1.35;
			opacity: 0.85;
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
		grid-template-columns: repeat(4, minmax(0, 14.5rem));
		justify-content: center;
		gap: 0.7rem;

		@media (max-width: 62rem) {
			grid-template-columns: repeat(2, minmax(0, 15rem));
		}
		@media (max-width: 30rem) {
			grid-template-columns: repeat(2, minmax(0, 1fr));
			gap: 0.45rem;
		}
	}

	.card {
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	/* the hanging sign (buy_plate 789x862); its paper is about 10-85 % across
	   and 47-80 % down (measured on the screenshot), the rope triangle above */
	.sign {
		position: relative;
		width: 100%;
		aspect-ratio: 789 / 862;
		padding: 0;
		border: 0;
		cursor: pointer;
		background: var(--plate) center / 100% 100% no-repeat;
		filter: drop-shadow(0 5px 10px rgba(0, 0, 0, 0.45));
		transition: transform 0.12s ease-out;

		&::after {
			/* the lit plate, cross-faded in on hover: the plate itself lights */
			content: '';
			position: absolute;
			inset: -1.5% -1.6%;
			background: var(--plate-lit) center / 100% 100% no-repeat;
			opacity: 0;
			transition: opacity 0.15s;
			pointer-events: none;
		}

		&:hover:not(:disabled),
		&:focus-visible {
			transform: translateY(-2px);

			&::after {
				opacity: 1;
			}
		}

		&:disabled {
			cursor: not-allowed;
			filter: grayscale(0.7) brightness(0.75);
		}
	}

	.paper {
		position: absolute;
		z-index: 1;
		left: 12%;
		right: 17%;
		top: 47%;
		bottom: 21%;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 0.1rem;
		color: var(--capo-ink);
	}

	.icon {
		position: absolute;
		z-index: 1;
		left: 50%;
		top: 9%;
		width: 40%;
		margin-left: -22%;
		aspect-ratio: 1;
		object-fit: contain;
		filter: drop-shadow(0 3px 4px rgba(0, 0, 0, 0.4));
		animation: bob 2.4s ease-in-out infinite;
	}

	.title {
		font-family: var(--hm-title-font);
		font-size: clamp(0.68rem, 0.95vw, 0.88rem);
		line-height: 1.05;
		letter-spacing: 0.03em;
		text-align: center;
		color: var(--capo-ink);
	}

	/* a name over 14 letters steps down a size (1123E: all four names, STRAIGHT DASH / WHEEL TO WHEEL
	   included, now read at the same size; the old 12 split the cards into two sizes) */
	.title.long {
		max-width: 86%;
		font-size: clamp(0.6rem, 0.8vw, 0.74rem);
	}

	.mult {
		font-family: var(--hm-title-font);
		font-size: clamp(1rem, 1.9vw, 1.5rem);
		line-height: 1;
		color: var(--capo-wine);
	}

	.money {
		font-size: clamp(0.6rem, 0.9vw, 0.76rem);
		color: var(--capo-wine);
	}

	.card.top .mult {
		font-size: clamp(1.1rem, 2.2vw, 1.75rem);
	}

	.gives {
		margin: 0.35rem 0 0.45rem;
		padding: 0 0.25rem;
		font-size: 0.72rem;
		line-height: 1.3;
		min-height: 2.6em;
		/* takes the slack so every card's BUY button stands on one line */
		flex: 1 0 auto;
		text-align: center;
		opacity: 0.88;
	}

	.go {
		width: 92%;
		padding: 0.45rem 0.4rem;
		border: 2px solid var(--capo-ink);
		border-radius: 0.5rem;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-size: 0.85rem;
		letter-spacing: 0.04em;
		color: var(--capo-ink);
		background: linear-gradient(180deg, var(--capo-gold-light), var(--capo-gold) 60%, var(--capo-gold-dark));
		box-shadow: 0 2px 0 rgba(0, 0, 0, 0.45);

		&:hover:not(:disabled) {
			background: linear-gradient(180deg, #f3cd78, #e8b452 60%, #c99838);
		}

		&:disabled {
			cursor: not-allowed;
			filter: grayscale(0.8) brightness(0.7);
		}
	}

	.short {
		margin: 0.3rem 0 0;
		font-size: 0.68rem;
		text-align: center;
		color: var(--capo-gold-light);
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
		left: -1rem;
		right: -1rem;
		bottom: 0;
		padding: 1rem 0 0.25rem;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.1rem;
		background: linear-gradient(180deg, rgba(14, 16, 34, 0), rgba(14, 16, 34, 0.92) 55%);
		font-family: var(--hm-title-font);
		font-size: 0.68rem;
		letter-spacing: 0.06em;
		color: var(--capo-gold);

		svg {
			width: 1.4rem;
			height: 0.9rem;
			fill: none;
			stroke: var(--capo-gold);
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

	/* short landscape windows (pop-out L 800x450 and below): the four cards in
	   one row at a smaller size, the header tightened */
	@media (max-height: 34rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			padding: 0.6rem 0.8rem 1rem;
			max-height: 96vh;
		}
		header {
			margin-bottom: 0.4rem;

			h2 {
				font-size: 1.15rem;
			}
			.lede {
				font-size: 0.72rem;
				margin-bottom: 0.35rem;
			}
		}
		.cards {
			grid-template-columns: repeat(4, minmax(0, 11rem));
			gap: 0.5rem;
		}
		/* the button straight under its sign, so every BUY is on the first
		   screen; the summaries follow under the buttons */
		.go {
			order: 1;
			margin-top: 0.3rem;
			font-size: 0.78rem;
			padding: 0.32rem 0.3rem;
		}
		.short {
			order: 2;
		}
		.gives {
			order: 3;
			font-size: 0.66rem;
			min-height: 0;
			margin: 0.3rem 0 0;
		}
	}

	/* pop-out S (400x225): the one-line summaries give way (the confirm card
	   that follows every BUY carries the same text) so the four signs and
	   their buttons fit */
	@media (max-height: 17rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			padding: 0.3rem 0.5rem 0.3rem;
		}
		header {
			margin-bottom: 0.25rem;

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
			gap: 0.5rem;
		}
		.gives {
			display: none;
		}
		.go {
			margin-top: 0.25rem;
			font-size: 0.66rem;
			padding: 0.22rem 0.2rem;
		}
		.paper {
			gap: 0;
		}
		.title,
		.title.long {
			max-width: 100%;
			font-size: 0.5rem;
			letter-spacing: 0;
			line-height: 1;
		}
		.mult,
		.card.top .mult {
			font-size: 0.9rem;
		}
		.money {
			font-size: 0.52rem;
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
