<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import assets from '../../game/assets';
	import config from '../../game/config';
	import { popupGhost } from './popupGhost';
	import BetStepper from './BetStepper.svelte';
	import { rulesLang } from '../../game/rulesCommon';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText } from '../../game/i18nText';
	import { say } from '../../game/say';
	import { stateApp } from '../../game/stateApp';
	import { FEATURE_RULES, formatNumberIn } from '../../game/featureRules';
	import {
		ANTE_NAME,
		ANTE_ORDER,
		BUY_NAME,
		BUY_ORDER,
		modeSummary,
		rtpIn,
		type AnteKey,
		type BuyKey,
	} from '../../game/betModeMeta';

	/**
	 * The feature menu. One ticket per buy, cheapest first: its own painting across the top with a stub saying how long it
	 * runs (free spins or winning lines), what is special about it, the price as a multiple and as money, BUY, its RTP.
	 * Under them the two switches for the main game, WARM ROOM and PACKED ROOM: on until turned off, one at a time.
	 *
	 * Every figure is read from config (featureRules, betModeMeta); the copy is the player's language, in social play
	 * socialTerms' English. Numbers sit on plain fields, never on the painting (house rule E1).
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const T = $derived(getSocialTerms());
	const social = $derived(stateUrlDerived.social());
	const lang = $derived(rulesLang());
	const rtl = $derived(lang === 'ar' ? 'rtl' : undefined);

	const buyList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'buy'));
	const anteList = $derived(
		ANTE_ORDER.map((key) => ({
			key,
			meta: stateMetaDerived.betModeMetaList().find((mode) => mode.mode === key.toUpperCase() && mode.type === 'activate'),
		})).filter((ante) => ante.meta),
	);

	const L = $derived({
		title: social ? T.featureMenuTitle : gameText('buyMenuTitle'),
		lede: social ? T.featureMenuLede : gameText('buyMenuLede', { n: buyList.length }),
		short: social ? T.insufficientForMode : gameText('buyShort'),
		spins: gameText('freeSpins'),
		boost: gameText('anteMenuTitle'),
		on: gameText('turnOn'),
		off: gameText('turnOff'),
	});

	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	/** each mode's painted card scene (art batch E, export_E.py) */
	const sceneOf = (key: BuyKey | AnteKey) => src(`swCard_${key}`);
	// The stage does not load these (game/stateApp.ts): the browser fetches them once the game is up, so that the menu does
	// not open on empty cards.
	$effect(() => {
		if (!stateApp.loaded) return;
		for (const key of [...BUY_ORDER, ...ANTE_ORDER]) new Image().src = sceneOf(key);
	});

	const isSale = (key: BuyKey) => key === 'glove' || key === 'grandglove';
	/** the ticket's stub: how long it runs, free spins or winning lines */
	const opening = (key: BuyKey) =>
		isSale(key)
			? { size: FEATURE_RULES.saleTarget, unit: say('ui.winningLines') }
			: { size: FEATURE_RULES.reserveSpins, unit: L.spins };

	// 1,000×, not 1000×: the multiple grouped the player's way, Latin digits
	const fmtX = (n: number) => formatNumberIn(lang, n);
	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	// in whole millionths, as stateBetDerived.isBetCostAvailable: 1.1 x 100 is 110.00000000000001
	const affordable = (multiplier: number) => stateBet.betAmount > 0 && Math.round(stateBet.balanceAmount * 1e6) >= Math.round(costOf(multiplier) * 1e6);

	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	};

	// WARM ROOM / PACKED ROOM are 'activate' modes: one stays on until it is turned off; turning one on (through the
	// confirm card) replaces the other, since the bet has one active mode.
	const isOn = (key: AnteKey) => `${stateBet.activeBetModeKey ?? ''}`.toUpperCase() === key.toUpperCase();
	const toggleAnte = (key: AnteKey) => {
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (isOn(key)) {
			stateBet.activeBetModeKey = 'BASE';
			stateModal.modal = null;
			return;
		}
		stateBonus.selectedBetModeKey = key.toUpperCase();
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	};
	// the top tier wears red (the reserved accent for the dearest buy)
	const TOP: BuyKey = 'grandglove';
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="swan-buy" use:popupGhost dir={rtl} style:--frame={`url("${src('swPanel')}")`}>
			<header>
				<h2>{L.title}</h2>
				<p class="lede">{L.lede}</p>
				<div class="amount"><BetStepper /></div>
			</header>

			<div class="tickets">
				{#each buyList as betMode (betMode.mode)}
					{@const key = betMode.mode.toLowerCase() as BuyKey}
					{@const open = opening(key)}
					{@const canBuy = affordable(betMode.costMultiplier)}
					<section class="ticket" class:top={key === TOP}>
						<div class="scene" style:background-image={`url("${sceneOf(key)}")`}>
							<!-- the opening, on its own green stub (never on the painting) -->
							<div class="stub">
								<strong>{open.size}</strong>
								<span>{open.unit}</span>
							</div>
						</div>
						<div class="body">
							<h3>{BUY_NAME[key]}</h3>
							<p class="line">{modeSummary(key, lang)}</p>
							<div class="price">
								<span class="x">{fmtX(betMode.costMultiplier)}×</span>
								<span class="money">{numberToCurrencyString(costOf(betMode.costMultiplier))}</span>
							</div>
							<button type="button" disabled={!canBuy} onclick={() => choose(betMode.mode)}>{betMode.text.button}</button>
							<p class="foot">{canBuy ? `RTP ${rtpIn(lang, config.betModes[key].rtp)}` : L.short}</p>
						</div>
					</section>
				{/each}
			</div>

			{#if anteList.length}
				<div class="antes">
					<h4>{L.boost}</h4>
					{#each anteList as ante (ante.key)}
						{@const on = isOn(ante.key)}
						<section class="ante" class:on>
							<div class="picture" style:background-image={`url("${sceneOf(ante.key)}")`}></div>
							<div class="text">
								<h3>{ANTE_NAME[ante.key]}</h3>
								<p>{modeSummary(ante.key, lang)}</p>
							</div>
							<div class="cost">
								<b>{fmtX(config.betModes[ante.key].cost)}×</b>
								<span>RTP {rtpIn(lang, config.betModes[ante.key].rtp)}</span>
							</div>
							<button type="button" class="toggle" class:on onclick={() => toggleAnte(ante.key)}>{on ? L.off : L.on}</button>
						</section>
					{/each}
				</div>
			{/if}

			<footer><strong>{gameText('introMaxWin', { max: fmtX(config.betModes.base.max_win) })}</strong></footer>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.swan-buy {
		/*
		 * Sit above Popup's full-screen click-to-close layer (z-index 2 inside the same stacking context): without
		 * position + z-index the panel renders under it and a click on a card closes the menu instead of buying.
		 */
		position: relative;
		z-index: 100;
		/* the frame counts: all four sides stay inside the window */
		box-sizing: border-box;
		width: min(97vw, 72rem);
		max-height: 96vh;
		overflow-y: auto;
		padding: 1.2rem 1.3rem 1rem;
		color: var(--swan-bone);
		font-family: var(--gb-body-font);
		/* the painted panel (game/barKit.ts panel), 9-sliced */
		border-style: solid;
		border-width: 1.6rem;
		border-image: var(--frame) 110 fill stretch;

		@media (max-width: 40rem) {
			padding: 0.9rem 0.6rem 0.8rem;
			border-width: 1rem;
		}
	}

	header {
		text-align: center;
		margin-bottom: 0.8rem;

		h2 {
			font-family: var(--hm-title-font);
			font-weight: 700;
			font-size: 1.6rem;
			letter-spacing: 0.05em;
			margin: 0 0 0.15rem;
			color: var(--swan-ink);
		}

		.lede {
			margin: 0 auto 0.6rem;
			max-width: 36rem;
			font-size: 0.8rem;
			line-height: 1.35;
			color: var(--swan-ink-soft);
		}

		.amount {
			display: flex;
			justify-content: center;
		}

		/* the shared stepper on the paper panel */
		.amount :global(.amount) {
			color: var(--swan-ink);
			text-shadow: none;
		}
		.amount :global(.sign) {
			border-color: var(--swan-ink);
			background: var(--swan-gold);
			box-shadow: 0 3px 0 var(--swan-gold-dark);
		}
		.amount :global(.sign:hover:not(:disabled)) {
			background: var(--swan-gold-light);
			border-color: var(--swan-ink);
		}
		.amount :global(.bar) {
			background: var(--swan-ink);
		}
	}

	.tickets {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 0.75rem;

		@media (max-width: 62rem) {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
		@media (max-width: 30rem) {
			grid-template-columns: 1fr;
		}
	}

	.ticket {
		display: flex;
		flex-direction: column;
		min-width: 0;
		overflow: hidden;
		border-radius: 0.7rem;
		border: 3px solid var(--swan-bone);
		background: var(--swan-ink-soft);
		box-shadow: 0 4px 0 var(--swan-ink-deep);

		&.top {
			border-color: var(--swan-wine-button);
			box-shadow: 0 4px 0 var(--swan-wine-deep);
		}
	}

	.scene {
		position: relative;
		height: 8.4rem;
		background-size: cover;
		background-position: center;
		border-bottom: 3px solid var(--swan-bone);

		.stub {
			position: absolute;
			left: 0.45rem;
			bottom: 0.45rem;
			display: flex;
			flex-direction: column;
			align-items: center;
			padding: 0.2rem 0.5rem 0.25rem;
			border-radius: 0.45rem;
			background: var(--swan-ink);
			border: 2px solid var(--swan-gold);

			strong {
				font-family: var(--hm-number-font);
				font-weight: 700;
				font-size: 1.35rem;
				line-height: 1;
				color: var(--swan-bone);
			}
			span {
				font-size: 0.66rem;
				letter-spacing: 0.06em;
				color: var(--swan-gold-light);
			}
		}

	}


	.body {
		flex: 1;
		display: flex;
		flex-direction: column;
		align-items: center;
		padding: 0.55rem 0.6rem 0.5rem;
		text-align: center;

		h3 {
			margin: 0;
			font-family: var(--hm-title-font);
			font-weight: 700;
			font-size: 1.1rem;
			letter-spacing: 0.04em;
			color: var(--swan-bone);
			white-space: nowrap;

			/* four across: the longest name has to fit its card */
			@media (min-width: 62rem) {
				font-size: min(1.1rem, 1.5vw);
			}
		}

		.line {
			flex: 1;
			margin: 0.15rem 0 0.45rem;
			line-height: 1.3;
			font-size: 0.84rem;
			letter-spacing: 0.04em;
			color: var(--swan-gold-light);
		}
	}

	.price {
		display: flex;
		flex-direction: column;
		align-items: center;
		margin-bottom: 0.5rem;

		.x {
			font-family: var(--hm-number-font);
			font-size: 1.55rem;
			line-height: 1;
			color: var(--swan-gold-light);
		}
		.money {
			margin-top: 0.1rem;
			font-size: 0.8rem;
			white-space: nowrap;
			opacity: 0.9;
		}
	}

	button {
		width: 100%;
		/* more above than below: the face's capitals stand high in their line (--face-drop, routes/+layout.svelte) */
		padding: calc(0.45rem + 0.1rem * var(--face-drop, 1)) 0.4rem calc(0.45rem - 0.1rem * var(--face-drop, 1));
		border: 2px solid var(--swan-bone);
		border-radius: 0.55rem;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-weight: 700;
		font-size: 0.9rem;
		letter-spacing: 0.04em;
		color: var(--swan-bone);
		background: var(--swan-wine-button);
		box-shadow: 0 3px 0 var(--swan-wine-deep);

		/* hover lights the button's own plate (never grey) */
		&:hover:not(:disabled) {
			background: var(--swan-wine);
		}
		&:disabled {
			cursor: not-allowed;
			background: #75877c;
			box-shadow: 0 3px 0 var(--swan-ink-deep);
		}
	}

	.foot {
		margin: 0.4rem 0 0;
		font-size: 0.74rem;
		letter-spacing: 0.04em;
		opacity: 0.8;
	}

	.antes {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 0.6rem;
		margin-top: 0.9rem;

		h4 {
			grid-column: 1 / -1;
			margin: 0;
			font-family: var(--hm-title-font);
			font-weight: 700;
			font-size: 0.95rem;
			letter-spacing: 0.05em;
			color: var(--swan-ink);
			text-align: center;
		}

		@media (max-width: 40rem) {
			grid-template-columns: 1fr;
		}
	}

	.ante {
		display: grid;
		grid-template-columns: 5.6rem 1fr auto auto;
		align-items: center;
		gap: 0.7rem;
		padding: 0.55rem 0.75rem;
		overflow: hidden;
		border-radius: 0.6rem;
		border: 2px solid #8fa89b;
		background: var(--swan-ink-soft);

		&.on {
			border-color: var(--swan-gold);
			background: var(--swan-ink-soft);
		}

		/* the right of the painting, where its subject is, out to the edge of the row */
		.picture {
			align-self: stretch;
			min-height: 3.6rem;
			margin-block: -0.55rem;
			margin-inline-start: -0.75rem;
			background-size: cover;
			background-position: 88% center;
			border-inline-end: 2px solid #8fa89b;
		}

		h3 {
			margin: 0;
			font-family: var(--hm-title-font);
			font-weight: 700;
			font-size: 0.95rem;
			color: var(--swan-bone);
		}
		p {
			margin: 0.1rem 0 0;
			font-size: 0.82rem;
			line-height: 1.3;
			opacity: 0.88;
		}

		.cost {
			display: flex;
			flex-direction: column;
			align-items: flex-end;
			white-space: nowrap;

			b {
				font-family: var(--hm-number-font);
				font-weight: 700;
				font-size: 1.1rem;
				color: var(--swan-gold-light);
			}
			span {
				font-size: 0.72rem;
				opacity: 0.8;
			}
		}

		.toggle {
			width: auto;
			min-width: 6.5rem;
			color: var(--swan-ink-deep);
			background: var(--swan-gold);
			box-shadow: 0 3px 0 var(--swan-gold-dark);

			&:hover {
				background: var(--swan-gold-light);
			}
			&.on {
				color: var(--swan-bone);
				background: var(--swan-ink);
				box-shadow: 0 3px 0 var(--swan-ink-deep);
			}
		}

		@media (max-width: 62rem) {
			grid-template-columns: 6rem 1fr auto;

			.picture {
				grid-row: span 2;
			}
			.toggle {
				grid-column: 2 / -1;
			}
		}
	}

	footer {
		margin-top: 0.8rem;
		text-align: center;
		font-size: 0.82rem;
		letter-spacing: 0.06em;
		color: var(--swan-ink-soft);

		strong {
			font-family: var(--hm-number-font);
			font-weight: 700;
			color: var(--swan-ink);
		}
	}

	/*
	 * Low landscape windows (a phone on its side, a small desktop window): every BUY has to be on the screen when the menu
	 * opens (house rule D9). Title and bet share a row, the paintings are lower, the price is one line, always four across.
	 */
	@media (max-height: 40rem) and (min-width: 46rem) {
		.swan-buy {
			padding: 0.45rem 0.9rem 0.6rem;
			border-width: 1rem;
		}

		header {
			display: grid;
			grid-template-columns: 1fr auto;
			column-gap: 1.5rem;
			align-items: center;
			margin-bottom: 0.5rem;
			/* the close button is over the panel's top right corner, in every language */
			padding-right: 3.2rem;
			text-align: start;

			h2 {
				font-size: 1.4rem;
				line-height: 1.1;
			}
			.lede {
				margin: 0;
				font-size: 0.75rem;
				line-height: 1.25;
			}
			.amount {
				grid-column: 2;
				grid-row: 1 / span 2;
			}
		}

		.tickets {
			grid-template-columns: repeat(4, minmax(0, 1fr));
			gap: 0.6rem;
		}

		.scene {
			height: clamp(4.6rem, 19vh, 8.4rem);
		}

		.body {
			padding: 0.35rem 0.5rem 0.3rem;

			h3 {
				font-size: min(1.1rem, 1.5vw);
			}
			.line {
				margin: 0.1rem 0 0.3rem;
				font-size: 0.8rem;
				line-height: 1.22;
				letter-spacing: 0.02em;
			}
		}

		.price {
			/* side by side while it fits; a long price goes under its multiple (CA$250,000,000.00 at 800x450 lost both ends) */
			flex-flow: row wrap;
			justify-content: center;
			align-items: baseline;
			gap: 0 0.5rem;
			max-width: 100%;
			margin-bottom: 0.3rem;

			.x {
				font-size: 1.35rem;
			}
			.money {
				margin-top: 0;
			}
		}

		.tickets button {
			padding-block: calc(0.35rem + 0.1rem * var(--face-drop, 1)) calc(0.35rem - 0.1rem * var(--face-drop, 1));
		}

		.foot {
			margin-top: 0.3rem;
		}
	}

	/* A small phone on its side (667 x 375): two by two, each card lying down, its painting at the start of the row */
	@media (max-height: 26rem) and (min-width: 39rem) and (max-width: 45.99rem) {
		.swan-buy {
			padding: 0.3rem 0.7rem 0.5rem;
			border-width: 0.8rem;
		}

		header {
			display: grid;
			grid-template-columns: 1fr auto;
			align-items: center;
			margin-bottom: 0.15rem;
			padding-right: 3rem;
			text-align: start;

			h2 {
				font-size: 1.2rem;
			}
			.lede {
				display: none;
			}
		}

		.tickets {
			gap: 0.35rem 0.45rem;
		}

		.ticket {
			flex-direction: row;
		}

		.scene {
			flex: none;
			width: 5.4rem;
			height: auto;
			border-bottom: 0;
			border-inline-end: 3px solid var(--swan-bone);

			.stub {
				left: 0.25rem;
				bottom: 0.25rem;
				padding: 0.1rem 0.3rem 0.15rem;

				strong {
					font-size: 1rem;
				}
				span {
					font-size: 0.56rem;
					letter-spacing: 0.02em;
				}
			}
		}

		.body {
			display: grid;
			grid-template-columns: auto 1fr;
			grid-template-rows: auto 1fr auto auto;
			column-gap: 0.5rem;
			align-items: center;
			padding: 0.25rem 0.45rem 0.25rem;
			text-align: start;

			h3 {
				grid-column: 1 / -1;
				font-size: 0.88rem;
				line-height: 1.1;
			}
			.line {
				grid-column: 1 / -1;
				align-self: start;
				margin: 0.05rem 0 0.15rem;
				font-size: 0.7rem;
				line-height: 1.13;
				letter-spacing: 0;
			}
		}

		.price {
			grid-row: 3;
			align-items: flex-start;
			margin: 0;

			.x {
				font-size: 1.1rem;
			}
			.money {
				margin-top: 0;
				font-size: 0.68rem;
			}
		}

		.tickets button {
			grid-row: 3;
			padding: 0.24rem 0.2rem 0.14rem;
			font-size: 0.8rem;
		}

		.foot {
			grid-column: 1 / -1;
			margin: 0;
			font-size: 0.66rem;
			line-height: 1.1;
		}
	}
</style>
