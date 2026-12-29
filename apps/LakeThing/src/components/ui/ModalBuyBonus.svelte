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
	import BetStepper from './BetStepper.svelte';
	import { rulesLang } from '../../game/rulesCommon';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText } from '../../game/i18nText';
	import { say } from '../../game/say';
	import { phrased } from '../../game/twoLines';
	import { stateApp } from '../../game/stateApp';
	import { formatNumberIn, openingOf } from '../../game/featureRules';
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
	 * runs, what is special about it, the price as a multiple and as money, BUY, its RTP. Under them the two switches for the
	 * main game: on until turned off, one at a time.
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
		boost: gameText('anteMenuTitle'),
		on: gameText('turnOn'),
		off: gameText('turnOff'),
	});

	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	/** each mode's painted card scene */
	const sceneOf = (key: BuyKey | AnteKey) => src(`lkCard_${key}`);
	/** a strip out of the painting (a small phone on its side) stands where the total over the cabinet is in its middle; all but one have it in the middle */
	const TAG_AT: Partial<Record<BuyKey, string>> = { holdstill: '71%' };
	// The stage does not load these (game/stateApp.ts): the browser fetches them once the game is up, so that the menu does
	// not open on empty cards.
	$effect(() => {
		if (!stateApp.loaded) return;
		for (const key of [...BUY_ORDER, ...ANTE_ORDER]) new Image().src = sceneOf(key);
	});

	/** the ticket's stub: how long it runs; NOTHING MISSING is a single spin, and says how many sections go up */
	const opening = (key: BuyKey) => (key === 'endtoend' ? { size: openingOf(key).open, unit: say('ui.reelsUnit') } : { size: openingOf(key).spins, unit: say('ui.spinsUnit') });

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

	// The two switches are 'activate' modes: one stays on until it is turned off; turning one on (through the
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
	// what is under the edge of a low window is said, for as long as there is something there (as in the stake list)
	let page = $state<HTMLElement>();
	let more = $state(false);
	/** there is something to scroll at all */
	let scrolls = $state(false);
	const look = () => {
		if (!page) return;
		scrolls = page.scrollHeight - page.clientHeight > 8;
		more = page.scrollHeight - page.clientHeight - page.scrollTop > 8;
	};
	$effect(() => {
		if (!page) return;
		// in the next frame: the line at the foot takes room from what is observed (see IntroFeatures.svelte)
		let due = 0;
		const observer = new ResizeObserver(() => {
			cancelAnimationFrame(due);
			due = requestAnimationFrame(look);
		});
		observer.observe(page);
		for (const part of page.children) observer.observe(part);
		return () => {
			observer.disconnect();
			cancelAnimationFrame(due);
		};
	});
	// the top tier wears red (kept for the dearest buy)
	const TOP: BuyKey = 'evenbigger';
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="lake-buy" dir={rtl} style:--frame={`url("${src('lkPanel')}")`} style:--boost={`url("${src('lkBoost')}")`} style:--boost-on={`url("${src('lkBoostOn')}")`}>
			<div class="page" class:scrolls bind:this={page} onscroll={look}>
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
							<div class="scene" style:background-image={`url("${sceneOf(key)}")`} style:--tag-at={TAG_AT[key]}>
								<!-- the opening, on its own stub (never on the painting) -->
								<div class="stub">
									<strong>{open.size}</strong>
									<span>{open.unit}</span>
								</div>
							</div>
							<div class="body">
								<h3 class="mode-name">{BUY_NAME[key]}</h3>
								<p class="line">{phrased(modeSummary(key, lang))}</p>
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
							{@const canTurn = on || affordable(config.betModes[ante.key].cost)}
							<section class="ante" class:on>
								<div class="picture" style:background-image={`url("${sceneOf(ante.key)}")`}></div>
								<div class="text">
									<h3 class="mode-name">{ANTE_NAME[ante.key]}</h3>
									<p>{modeSummary(ante.key, lang)}</p>
								</div>
								<div class="cost">
									<b>{fmtX(config.betModes[ante.key].cost)}×</b>
									<span class:short={!canTurn}>{canTurn ? `RTP ${rtpIn(lang, config.betModes[ante.key].rtp)}` : L.short}</span>
								</div>
								<button type="button" class="toggle" class:on disabled={!canTurn} onclick={() => toggleAnte(ante.key)}>{on ? L.off : L.on}</button>
							</section>
						{/each}
					</div>
				{/if}
			</div>

			<!-- not in what scrolls: no window cuts it in half -->
			<footer class:more class:scrolls>
				<strong>{gameText('introMaxWin', { max: fmtX(config.betModes.base.max_win) })}</strong>
				{#if scrolls}<span>{gameText('betScroll')}</span>{/if}
			</footer>
		</div>
	</Popup>
{/if}

<style lang="scss">
	@use './nine';

	.lake-buy {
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
		display: flex;
		flex-direction: column;
		padding: 0.35rem 1.4rem 1.1rem;
		color: var(--lake-paper);
		font-family: var(--gb-body-font);
		/* the painted panel (game/barKit.ts panel), 9-sliced */
		border-style: solid;
		--sheet: 50px;
		/* under the painted band, over the other sheet at its foot (barKit.ts popPanel.field) */
		border-width: calc(var(--sheet) * 0.88) calc(var(--sheet) * 0.46) calc(var(--sheet) * 0.46);
		@include nine.card(var(--frame), var(--sheet));

		@media (max-width: 40rem) {
			--sheet: 36px;
			padding: 0.35rem 0.6rem 0.4rem;
		}
	}

	.page {
		flex: 0 1 auto;
		min-height: 0;
		overflow: hidden auto;
		overscroll-behavior: contain;
		/* the marks over the title's capitals (Ö, İ), and the shadow under the last row: what scrolls cuts them off */
		margin-top: -0.5rem;
		padding: 0.5rem 0 4px;

		/* the bar has a strip of its own beside the cards, on the left in Arabic: never on a card or on the stepper's button */
		&.scrolls {
			scrollbar-gutter: stable;
			padding-inline-end: 4px;
		}
	}

	header {
		text-align: center;
		margin-bottom: 0.8rem;

		h2 {
			font-family: var(--lake-heading-font);
			font-weight: 700;
			font-size: 1.6rem;
			letter-spacing: 0.05em;
			margin: 0 0 0.15rem;
			color: var(--lake-ink);

			/* the close button is over the corner of the narrowest panels: the longest title stays clear of it */
			@media (max-width: 22rem) {
				padding-inline: 1.6rem;
				font-size: 1.4rem;
				letter-spacing: 0.02em;
				text-wrap: balance;
			}
		}

		.lede {
			margin: 0 auto 0.6rem;
			max-width: 36rem;
			font-size: max(0.8rem, var(--lake-least));
			line-height: 1.35;
			color: var(--lake-ink-soft);
		}

		.amount {
			display: flex;
			justify-content: center;
		}

		/* the shared stepper on the paper panel */
		.amount :global(.amount) {
			color: var(--lake-ink);
			text-shadow: none;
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

			.scene {
				height: auto;
				aspect-ratio: 2.3;
			}
		}
	}

	.ticket {
		container-type: inline-size;
		display: flex;
		flex-direction: column;
		min-width: 0;
		overflow: hidden;
		border-radius: 0.7rem;
		border: 3px solid var(--lake-paper);
		background: var(--lake-ink-soft);
		box-shadow: 0 4px 0 var(--lake-ink-deep);

		&.top {
			border-color: var(--lake-action-button);
			box-shadow: 0 4px 0 var(--lake-action-deep);
		}
	}

	.scene {
		position: relative;
		height: 8.4rem;
		background-size: cover;
		/* the paintings are 2:1 and their heads stand high in them: a lower window takes from the ground, never the ears */
		background-position: center top;
		border-bottom: 3px solid var(--lake-paper);

		.stub {
			position: absolute;
			left: 0.45rem;
			bottom: 0.45rem;
			display: flex;
			flex-direction: column;
			align-items: center;
			padding: 0.2rem 0.5rem 0.25rem;
			border-radius: 0.45rem;
			background: var(--lake-ink);
			border: 2px solid var(--lake-line);

			strong {
				font-family: var(--lake-number-font);
				font-weight: 700;
				font-size: 1.35rem;
				line-height: 1;
				color: var(--lake-paper);
			}
			span {
				font-size: max(0.66rem, var(--lake-least));
				letter-spacing: 0.06em;
				color: var(--lake-line-light);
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
			font-family: var(--lake-title-font);
			font-weight: 700;
			/* the longest name (TALLER THAN THE DOOR, 13.8 of its letters) has to fit its card, however wide that is */
			font-size: max(var(--lake-least), min(1.1rem, 6.9cqi));
			letter-spacing: 0.04em;
			color: var(--lake-paper);
			white-space: nowrap;
		}

		.line {
			flex: 1;
			margin: 0.15rem 0 0.45rem;
			line-height: 1.3;
			font-size: max(0.84rem, var(--lake-least));
			letter-spacing: 0.04em;
			color: var(--lake-line-light);
			overflow-wrap: break-word;

			&:lang(ja) {
				word-break: keep-all;
			}
		}
	}

	.price {
		display: flex;
		flex-direction: column;
		align-items: center;
		margin-bottom: 0.5rem;

		.x {
			font-family: var(--lake-number-font);
			font-size: 1.55rem;
			line-height: 1;
			color: var(--lake-line-light);
		}
		.money {
			margin-top: 0.1rem;
			font-size: max(0.8rem, var(--lake-least));
			white-space: nowrap;
			opacity: 0.9;
		}
	}

	/* the kit's painted START (BAR_KIT.popCta, slice 27), its lit drawing under the pointer */
	button {
		width: 100%;
		/* more above than below: the face's capitals stand high in their line (--face-drop, routes/+layout.svelte) */
		padding: calc(0.12rem + 0.1rem * var(--face-drop, 1)) 0.2rem calc(0.12rem - 0.1rem * var(--face-drop, 1));
		box-sizing: border-box;
		border: 9px solid transparent;
		@include nine.pill;
		border-radius: 0;
		cursor: pointer;
		font-family: var(--lake-title-font);
		font-weight: 700;
		font-size: max(0.9rem, var(--lake-least));
		letter-spacing: 0.04em;
		color: var(--lake-kit-cta-text);

		&:hover:not(:disabled),
		&:focus-visible {
			@include nine.pill-lit;
		}
		&:disabled {
			cursor: not-allowed;
			@include nine.tile(18px);
			opacity: 0.6;
		}
	}

	.foot {
		margin: 0.4rem 0 0;
		font-size: max(0.74rem, var(--lake-least));
		letter-spacing: 0.04em;
		opacity: 0.8;
	}

	.antes {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 0.5rem 0.6rem;
		margin-top: 0.8rem;
		/* the switches are paper, as the panel is: they lie on the green of the wall */
		padding: 0.45rem 0.55rem 0.55rem;
		border-radius: 0.7rem;
		background: var(--lake-page);

		h4 {
			grid-column: 1 / -1;
			margin: 0;
			font-family: var(--lake-title-font);
			font-weight: 700;
			font-size: max(0.95rem, var(--lake-least));
			letter-spacing: 0.05em;
			color: var(--lake-ink);
			text-align: center;
		}

		@media (max-width: 40rem) {
			grid-template-columns: minmax(0, 1fr);
		}
	}

	.ante {
		display: grid;
		/* the price over the button: the words have what is left */
		grid-template-columns: 5.6rem minmax(0, 1fr) auto;
		align-items: center;
		gap: 0.3rem 0.8rem;
		/* clear of the ticket's bitten sides and of its own edge at the foot */
		padding: 0.1rem 1.2rem 0.5rem;
		/* the switch's painted ticket, its mustard twin while it is on; the words in ink. Drawn whole: sliced, its two bites came out as long bows */
		border: 13px solid transparent;
		background: var(--boost) center / 100% 100% border-box no-repeat;
		color: var(--lake-ink);

		&.on {
			background-image: var(--boost-on);

			.cost b {
				color: inherit;
			}
		}

		/* a square out of a 2:1 painting: the part with the thing itself */
		.picture,
		.text {
			grid-row: span 2;
		}
		.picture {
			align-self: center;
			aspect-ratio: 1;
			background-size: cover;
			background-position: 88% center;
			border: 2px solid var(--lake-ink);
			border-radius: 0.3rem;
		}

		h3 {
			margin: 0;
			font-family: var(--lake-title-font);
			font-weight: 700;
			font-size: max(0.95rem, var(--lake-least));
			color: var(--lake-ink);
		}
		p {
			margin: 0.1rem 0 0;
			font-size: max(0.82rem, var(--lake-least));
			line-height: 1.3;
		}

		.cost {
			align-self: end;
			display: flex;
			flex-direction: column;
			align-items: center;
			white-space: nowrap;

			b {
				font-family: var(--lake-number-font);
				font-weight: 700;
				font-size: 1.1rem;
				color: var(--lake-action-deep);
			}
			span {
				font-size: max(0.72rem, var(--lake-least));
			}
			.short {
				max-width: 6.2rem;
				white-space: normal;
				text-align: center;
				line-height: 1.15;
			}
		}

		.toggle {
			align-self: start;
			width: auto;
			min-width: 6.5rem;

			/* turning it off costs nothing: the dark tile, lit rim under the pointer */
			&.on {
				@include nine.tile;
				color: var(--lake-kit-tile-text);

				&:hover,
				&:focus-visible {
					@include nine.tile-as(hover);
				}
			}
		}

		@media (max-width: 70rem) {
			/* the price is as wide as it is written: the button beside it gives way, never lies on it */
			grid-template-columns: 6rem minmax(min-content, 1fr) auto;

			/* the words over the whole width, the price beside the button under them */
			.text {
				grid-row: auto;
				grid-column: 2 / -1;
			}
			.cost {
				grid-column: 2;
				align-self: center;
				flex-flow: row wrap;
				align-items: baseline;
				column-gap: 0.6rem;
			}
			.toggle {
				grid-column: 3;
				align-self: center;
			}
		}
		/* a phone on its side: a smaller painting, so that the longest TURN ON (EINSCHALTEN) stands beside the price */
		@media (max-width: 58rem) and (orientation: landscape) {
			grid-template-columns: 4.6rem minmax(min-content, 1fr) auto;
			padding-inline: 1rem;
			column-gap: 0.6rem;

			.toggle {
				min-width: 0;
			}
		}
		/* a phone or a tablet held upright, or a small phone on its side: the words have the whole width beside the painting, the price its own line under them */
		@media (max-width: 30rem), (max-width: 56rem) and (orientation: portrait), (max-height: 26rem) and (max-width: 45.99rem) {
			grid-template-columns: 5.2rem minmax(0, 1fr);
			row-gap: 0.4rem;

			.picture {
				grid-row: span 3;
			}
			.cost {
				justify-content: space-between;
			}
			.toggle {
				grid-column: 2;
			}
			.cost .short {
				max-width: 15rem;
			}
		}
	}

	footer {
		flex: none;
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		column-gap: 1.2rem;
		margin-top: 0.4rem;
		padding: 0.4rem 0;
		line-height: 1.2;
		text-align: center;
		font-size: max(0.82rem, var(--lake-least));
		letter-spacing: 0.06em;
		color: var(--lake-ink-soft);
		/* where the cards go on under the edge */
		border-top: 2px solid transparent;

		/* an end of the line each, or a line each: MAX WIN stands right with the hint and without it */
		&.scrolls {
			justify-content: space-between;
			padding-inline: 1rem;
		}
		@media (orientation: portrait) {
			flex-direction: column;
			align-items: center;
		}

		&.more {
			border-top-color: rgba(var(--lake-line-dark-rgb), 0.55);
		}
		/* its place stays its own: the page does not jump when the end is reached */
		&:not(.more) span {
			visibility: hidden;
		}

		strong {
			font-family: var(--lake-number-font);
			font-weight: 700;
			color: var(--lake-ink);
		}
	}

	/* A laptop (1280 x 800): the paintings give way, and the boosts are whole on the screen */
	@media (max-height: 54rem) and (min-width: 62rem) {
		.scene {
			height: 6.2rem;
		}
	}

	/*
	 * Low landscape windows (a phone on its side, a small desktop window): every BUY has to be on the screen when the menu
	 * opens (house rule D9). Title and bet share a row, the paintings are lower, the price is one line, always four across.
	 */
	@media (max-height: 40rem) and (min-width: 46rem) {
		.lake-buy {
			--sheet: 30px;
			padding: 0.15rem 0.9rem 0.2rem;
		}
		/* the frame is close here: the cards must not scroll over its wood */
		.page {
			margin-top: 0;
			padding-top: 0.35rem;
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
				text-wrap: balance;
				font-size: max(0.75rem, var(--lake-least));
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
			height: clamp(3.5rem, 40vh - 7.5rem, 8.4rem);

			/* one line, at the foot: the total over the painted cabinet stays in sight, and no face's line is so high that the stub is cut off */
			.stub {
				flex-direction: row;
				align-items: baseline;
				gap: 0.3rem;
				left: 0.3rem;
				bottom: 0.3rem;
				padding: 0.05rem 0.4rem 0.1rem;
				line-height: 1.1;

				strong {
					font-size: 1rem;
				}
			}
		}

		footer {
			margin-top: 0;
			padding: 0.2rem 0 0;
		}

		.body {
			padding: 0.35rem 0.5rem 0.3rem;

			h3 {
				/* capitals: legible a little under the least size, and the name stays whole on a small phone's card */
				font-size: max(calc(var(--lake-least) * 0.86), min(1.1rem, 7.2cqi));
				letter-spacing: 0;
			}
			.line {
				margin: 0.1rem 0 0.3rem;
				font-size: max(0.8rem, var(--lake-least));
				line-height: 1.22;
				letter-spacing: 0.02em;
			}
		}

		/* a long price (MX$, IDR) goes under its multiplier when the two do not fit side by side */
		.price {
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
			border-width: 8px;
			padding-block: calc(0.02rem + 0.1rem * var(--face-drop, 1)) 0;
		}

		.foot {
			margin-top: 0.25rem;
			line-height: 1.15;
		}
	}

	/* A phone on its side: no window is so low that the sentence under the title is worth a card's last line */
	@media (max-height: 29rem) and (min-width: 46rem) {
		.lake-buy {
			--sheet: 24px;
			max-height: 99vh;
			padding: 0.1rem 0.9rem 0;
		}

		header {
			margin-bottom: 0.3rem;

			.lede {
				display: none;
			}
		}
		/* Japanese and Chinese stand higher in their lines: the RTP under BUY is still whole */
		.body {
			padding-inline: 0.3rem;

			.line {
				margin-bottom: 0.15rem;
				line-height: 1.16;
				letter-spacing: 0;
				text-wrap: pretty;

				/* a line more would push the RTP under the edge: there a line may end after any character, as in a book */
				&:lang(ja) {
					word-break: normal;
				}
			}
		}
		.price {
			margin-bottom: 0.15rem;
		}
		.foot {
			margin-top: 0.15rem;
		}
	}

	/* A small phone on its side (667 x 375): two by two, each card lying down, its painting at the start of the row */
	@media (max-height: 26rem) and (min-width: 39rem) and (max-width: 45.99rem) {
		.lake-buy {
			--sheet: 20px;
			max-height: 99vh;
			padding: 0.1rem 0.6rem 0;
		}
		.page {
			margin-top: 0;
			padding-top: 0.1rem;
		}

		footer {
			margin-top: 0;
			padding: 0.15rem 0 0;
		}

		header {
			display: grid;
			grid-template-columns: 1fr auto;
			align-items: center;
			margin-bottom: 0.1rem;
			/* the leaf on the frame's corner on one side, the close button on the other */
			padding: 0 3rem 0 0.5rem;
			text-align: start;

			h2 {
				font-size: 1.2rem;
			}
			.lede {
				display: none;
			}
		}

		.tickets {
			gap: 0.15rem 0.45rem;
		}
		.ticket {
			border-width: 2px;
			box-shadow: none;
		}

		.ticket {
			flex-direction: row;
		}

		.scene {
			flex: none;
			/* an upright strip out of a 2:1 painting, as wide as the widest total on it (1,440×) in the highest card */
			width: 4rem;
			height: auto;
			background-position: var(--tag-at, 50%) center;
			border-bottom: 0;
			border-inline-end: 3px solid var(--lake-paper);

			.stub {
				left: 0.25rem;
				bottom: 0.25rem;
				padding: 0.2rem 0.3rem 0.05rem;

				strong {
					font-size: 1rem;
				}
				/* ВРАЩЕНИЙ is wider than the strip, and the sentence beside it begins with the same words */
				span {
					display: none;
				}
			}
		}

		.body {
			display: grid;
			grid-template-columns: auto 1fr;
			grid-template-rows: auto 1fr auto auto;
			column-gap: 0.5rem;
			align-items: center;
			/* the name's capitals clear of the card's edge */
			padding: 0.22rem 0.3rem 0 0.35rem;
			text-align: start;

			h3 {
				grid-column: 1 / -1;
				font-size: max(0.88rem, var(--lake-least));
				line-height: 1.1;
			}
			.line {
				grid-column: 1 / -1;
				align-self: start;
				margin: 0;
				font-size: max(0.7rem, var(--lake-least));
				line-height: 1.06;
				letter-spacing: 0;
			}
		}

		.price {
			grid-row: 3 / span 2;
			align-items: flex-start;
			margin: 0;

			.x {
				font-size: 1.1rem;
			}
			.money {
				margin-top: 0;
				font-size: max(0.68rem, var(--lake-least));
			}
		}

		.tickets button {
			grid-row: 3;
			border-width: 6px;
			--ends-y: 9px;
			--ends-x: 9px;
			padding: 0.05rem 0.1rem 0;
			font-size: max(0.8rem, var(--lake-least));
		}

		/* under BUY, level with the money */
		.foot {
			grid-column: 2;
			margin: 0;
			text-align: center;
			font-size: max(0.66rem, var(--lake-least));
			line-height: 1.1;
		}
	}
	/* 640 x 360: what the wider strip takes is given back to the words, so the second row's buttons stay in sight */
	@media (max-height: 23rem) and (min-width: 39rem) and (max-width: 45.99rem) {
		.tickets {
			gap: 0.1rem 0.25rem;
		}
		.body {
			padding: 0.12rem 0.2rem 0 0.3rem;
		}
	}
</style>
