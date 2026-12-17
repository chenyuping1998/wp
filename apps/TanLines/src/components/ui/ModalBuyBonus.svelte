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
	import { FEATURE_RULES, drawSteps, formatNumberIn } from '../../game/featureRules';
	import {
		ANTE_NAME,
		ANTE_ORDER,
		BUY_NAME,
		anteSummary,
		buyStart,
		rtpIn,
		type AnteKey,
		type BuyKey,
	} from '../../game/betModeMeta';

	/**
	 * The feature menu, overriding the shared one (layout after Fishnet Fatale's ticket menu, the newest sibling with
	 * several buys and two switches; Stone 12-17 scope, ART_BRIEF batch E):
	 *
	 *   - one TICKET per buy, cheapest first: its own painted card scene across the top (QUALIFIER morning court,
	 *     ROUND OF 16 afternoon, DRAW the draw drum, SEMIFINAL night final), the opening it buys (spins and
	 *     multiplier; DRAW the mystery range), the price as a multiple and as money, BUY, its RTP;
	 *   - under them, the two switches for base spins, WARM UP and POWER SERVE: on until turned off, one at a time.
	 *
	 * Every figure is read from config (featureRules / betModeMeta); the copy is the player's language in real-money
	 * play (i18nText, 16 locales), socialTerms' vetted English in social play. Numbers sit on plain navy or cream
	 * fields, never on the painted scene (house rule E1). Colours: the beach palette (navy, teal, coral, cream, sand).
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
	/** each buy's painted card scene (art batch E, export_E.py); the night plate stands in until it is in */
	const SCENE: Record<BuyKey, string> = {
		bonus: 'tlBuyQualifier',
		round16: 'tlBuyRound16',
		draw: 'tlBuyDraw',
		semifinal: 'tlBuySemifinal',
	};
	const sceneOf = (key: BuyKey) => src(SCENE[key]) || src(key === 'semifinal' ? 'waSceneFgBase' : 'waSceneMgBase');

	/** what the buy opens with: spins and multiplier, or DRAW's range */
	const opening = (key: BuyKey) => {
		const start = buyStart(key);
		if (start) return { spins: String(start.spins), mult: `×${start.mult}`, line: gameText('startsAt', { m: start.mult }) };
		const steps = drawSteps();
		return {
			spins: `${steps[0].spins}–${steps.at(-1)!.spins}`,
			mult: `×${steps[0].mult}–×${steps.at(-1)!.mult}`,
			line: gameText('drawStart'),
		};
	};

	// 1,000×, not 1000×: the multiple grouped the player's way, Latin digits
	const fmtX = (n: number) => formatNumberIn(lang, n);
	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) => stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);

	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	};

	// WARM UP / POWER SERVE are 'activate' modes: one stays on until it is turned off; turning one on (through the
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
	// the top tier wears coral (the reserved accent for the dearest buy)
	const TOP: BuyKey = 'semifinal';
	const ladderTop = FEATURE_RULES.ladder.at(-1);
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="tl-buy" use:popupGhost dir={rtl} style:--frame={`url("${src('waPanel')}")`}>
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
					<section class="ticket" class:top={key === TOP} class:mystery={key === 'draw'}>
						<div class="scene" style:background-image={`url("${sceneOf(key)}")`}>
							<!-- the opening, on its own navy stub (never on the painting) -->
							<div class="stub">
								<strong>{open.spins}</strong>
								<span>{L.spins}</span>
							</div>
							<div class="mult">{open.mult}</div>
						</div>
						<div class="body">
							<h3>{BUY_NAME[key]}</h3>
							<p class="line">{open.line}</p>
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
							<div class="text">
								<h3>{ANTE_NAME[ante.key]}</h3>
								<p>{anteSummary(ante.key, lang)}</p>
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

			<footer><strong>{gameText('introMaxWin', { max: fmtX(config.betModes.base.max_win) })}</strong> · ×{FEATURE_RULES.ladder[0]} → ×{ladderTop}</footer>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.tl-buy {
		/*
		 * Sit above Popup's full-screen click-to-close layer (z-index 2 inside the same stacking context): without
		 * position + z-index the panel renders under it and a click on a card closes the menu instead of buying.
		 */
		position: relative;
		z-index: 100;
		width: min(96vw, 66rem);
		max-height: 90vh;
		overflow-y: auto;
		padding: 1.2rem 1.3rem 1rem;
		color: #faf7f0;
		font-family: var(--gb-body-font);
		/* the painted panel (tanLinesHud/panel.png, 1060x639: navy field in a white-painted rim), 9-sliced */
		border-style: solid;
		border-width: 1.6rem;
		border-image: var(--frame) 110 fill stretch;
	}

	header {
		text-align: center;
		margin-bottom: 0.8rem;

		h2 {
			font-family: var(--hm-title-font);
			font-weight: 400;
			font-size: 1.6rem;
			letter-spacing: 0.05em;
			margin: 0 0 0.15rem;
			color: #1d2b4a;
		}

		.lede {
			margin: 0 auto 0.6rem;
			max-width: 36rem;
			font-size: 0.8rem;
			line-height: 1.35;
			color: #24365c;
		}

		.amount {
			display: flex;
			justify-content: center;
		}

		/* the shared stepper on the cream panel: navy figures, navy-and-yellow buttons */
		.amount :global(.amount) {
			color: #1d2b4a;
			text-shadow: none;
		}
		.amount :global(.sign) {
			border-color: #1d2b4a;
			background: #f6c445;
			box-shadow: 0 3px 0 #b8862a;
		}
		.amount :global(.sign:hover:not(:disabled)) {
			background: #ffd65e;
			border-color: #1d2b4a;
		}
		.amount :global(.bar) {
			background: #1d2b4a;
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
		border: 3px solid #faf7f0;
		background: #24365c;
		box-shadow: 0 4px 0 #0f1a30;

		&.top {
			border-color: #f0604d;
			box-shadow: 0 4px 0 #7a2a20;
		}
	}

	.scene {
		position: relative;
		height: 7.2rem;
		background-size: cover;
		background-position: center;
		border-bottom: 3px solid #faf7f0;

		.stub {
			position: absolute;
			left: 0.45rem;
			bottom: 0.45rem;
			display: flex;
			flex-direction: column;
			align-items: center;
			padding: 0.2rem 0.5rem 0.25rem;
			border-radius: 0.45rem;
			background: #1d2b4a;
			border: 2px solid #2fb3a8;

			strong {
				font-family: var(--hm-number-font);
				font-weight: 400;
				font-size: 1.35rem;
				line-height: 1;
				color: #faf7f0;
			}
			span {
				font-size: 0.55rem;
				letter-spacing: 0.06em;
				color: #9fe3dc;
			}
		}

		.mult {
			position: absolute;
			right: 0.45rem;
			top: 0.45rem;
			padding: 0.15rem 0.5rem;
			border-radius: 0.45rem;
			background: #f6c445;
			border: 2px solid #1d2b4a;
			font-family: var(--hm-number-font);
			font-size: 1.05rem;
			color: #1d2b4a;
		}
	}

	.ticket.mystery .scene .mult {
		background: #2fb3a8;
		color: #faf7f0;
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
			font-weight: 400;
			font-size: 1.1rem;
			letter-spacing: 0.04em;
			color: #faf7f0;
			white-space: nowrap;
		}

		.line {
			margin: 0.1rem 0 0.45rem;
			font-size: 0.7rem;
			letter-spacing: 0.04em;
			color: #9fe3dc;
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
			color: #f6c445;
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
		padding: 0.45rem 0.4rem;
		border: 2px solid #faf7f0;
		border-radius: 0.55rem;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-weight: 400;
		font-size: 0.9rem;
		letter-spacing: 0.04em;
		color: #faf7f0;
		background: #f0604d;
		box-shadow: 0 3px 0 #7a2a20;

		/* hover lights the button's own plate (never grey) */
		&:hover:not(:disabled) {
			background: #ff7a63;
		}
		&:disabled {
			cursor: not-allowed;
			background: #5d6f8f;
			box-shadow: 0 3px 0 #2a3756;
		}
	}

	.foot {
		margin: 0.4rem 0 0;
		font-size: 0.62rem;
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
			font-weight: 400;
			font-size: 0.95rem;
			letter-spacing: 0.05em;
			color: #1d2b4a;
			text-align: center;
		}

		@media (max-width: 40rem) {
			grid-template-columns: 1fr;
		}
	}

	.ante {
		display: grid;
		grid-template-columns: 1fr auto auto;
		align-items: center;
		gap: 0.7rem;
		padding: 0.55rem 0.75rem;
		border-radius: 0.6rem;
		border: 2px solid #8fa3c4;
		background: #24365c;

		&.on {
			border-color: #2fb3a8;
			background: #1f4a5a;
		}

		h3 {
			margin: 0;
			font-family: var(--hm-title-font);
			font-weight: 400;
			font-size: 0.95rem;
			color: #faf7f0;
		}
		p {
			margin: 0.1rem 0 0;
			font-size: 0.68rem;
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
				font-weight: 400;
				font-size: 1.1rem;
				color: #f6c445;
			}
			span {
				font-size: 0.6rem;
				opacity: 0.8;
			}
		}

		.toggle {
			width: auto;
			min-width: 6.5rem;
			background: #2fb3a8;
			box-shadow: 0 3px 0 #17605a;

			&:hover {
				background: #45cbbf;
			}
			&.on {
				background: #1d2b4a;
				box-shadow: 0 3px 0 #0b1426;
			}
		}

		@media (max-width: 40rem) {
			grid-template-columns: 1fr auto;

			.toggle {
				grid-column: 1 / -1;
			}
		}
	}

	footer {
		margin-top: 0.8rem;
		text-align: center;
		font-size: 0.72rem;
		letter-spacing: 0.06em;
		color: #24365c;

		strong {
			font-family: var(--hm-number-font);
			font-weight: 400;
			color: #1d2b4a;
		}
	}
</style>
