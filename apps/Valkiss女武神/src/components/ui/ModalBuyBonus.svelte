<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../../game/context';
	import config from '../../game/config';
	import { BUY_TIERS, buyEnhancement, type ModeMath } from '../../game/betModeMeta';
	import { logicalKey, canOpenHostessPick, openHostessPick, HOSTESS_FEATURE, HOSTESS_NAME } from '../../game/hostessPlay.svelte';
	import { getSocialTerms } from '../../game/socialTerms';
	import BuyEmblem from './BuyEmblem.svelte';
	import BuyMenuBetPill from './BuyMenuBetPill.svelte';

	const T = getSocialTerms();
	const context = getContext();
	const hostess = $derived(context.stateGame.hostess);
	const sigrun = $derived(hostess === 'sigrun');
	const social = $derived(stateUrlDerived.social());
	const canSwitch = $derived(canOpenHostessPick(context.stateXstateDerived.isIdle(), true));
	const close = () => { stateModal.modal = null; };

	const mathOf = (mode: string) =>
		(config.betModes as Record<string, ModeMath | undefined>)[`${mode.toLowerCase()}_${hostess}`];

	const offers = $derived({
		BOOST: {
			title: 'OPEN GATE', accent: '#ffb27a', art: 'gate',
			description: 'More Scatters. Free Spins about once in 90 spins.',
		},
		VALOR5: {
			title: 'VALKYRIE SPIN', accent: '#f2c56b', art: 'wings',
			description: sigrun ? 'Sigrun throws a spear of Wilds every spin.' : 'Freya drops 2 to 4 Shields every spin.',
		},
		VALOR10: {
			title: 'VALKYRIE SURE WIN', accent: '#ffd978', art: 'sure',
			description: sigrun ? 'A spear and a line win every spin.' : 'Shields and a line win every spin.',
		},
		BONUS: {
			title: HOSTESS_FEATURE[hostess], accent: sigrun ? '#ff9a55' : '#ffe3a1', art: sigrun ? 'spear' : 'shield',
			description: sigrun ? 'Wilds stick, and spears add more along a row.' : `Shields stay and stack up to ${config.potionLimit}× per cell.`,
		},
	} as const);
	const modes = $derived(stateMetaDerived.betModeMetaList());
	const groups = $derived([
		{ type: 'buy', label: 'FREE SPINS', items: modes.filter((m) => m.type === 'buy').toSorted((a, b) => a.costMultiplier - b.costMultiplier) },
		{ type: 'activate', label: 'ACTIVE SPINS', items: modes.filter((m) => m.type === 'activate').toSorted((a, b) => a.costMultiplier - b.costMultiplier) },
	]);
	const activeKey = $derived(logicalKey(stateBet.activeBetModeKey));

	function select(mode: string, on: boolean) {
		if (on) {
			stateBet.activeBetModeKey = 'BASE';
			return;
		}
		stateBonus.selectedBetModeKey = mode;
		context.eventEmitter.broadcast({ type: 'buyBonusConfirm' });
	}
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={close}>
		<div class="menu" role="dialog" aria-modal="true" aria-labelledby="bloom-feature-title">
			<header>
				<h2 id="bloom-feature-title">{social ? 'FEATURES' : 'BUY FEATURE'}</h2>
				<button type="button" class="swap" disabled={!canSwitch}
					onclick={() => openHostessPick(context.stateXstateDerived.isIdle(), true)}>
					<span>{HOSTESS_NAME[hostess]}</span>
					<span class="swap-label">CHANGE VALKYRIE</span>
				</button>
			</header>

			<div class="offers">
				{#each groups as group (group.type)}
					{#if group.items.length}
						<section class="group">
							<div class="section-title">
								<h3>{group.label}</h3>
								{#if group.type === 'buy'}
									<span>{T.featureMenuLede}</span>
								{:else}
									<span>Stays on until switched off</span>
								{/if}
							</div>
							<div class="cards">
								{#each group.items as mode (mode.mode)}
									{@const tier = BUY_TIERS.find(({ key }) => key === mode.mode)}
									{@const offer = tier && tier.key !== 'BONUS'
										? { ...offers.BONUS, title: tier.label }
										: offers[mode.mode as keyof typeof offers]}
									{@const repeat = group.type === 'activate'}
									{@const on = repeat && activeKey === mode.mode}
									{@const amount = stateBet.betAmount * mode.costMultiplier}
									{@const affordable = stateBet.betAmount > 0 && stateBet.balanceAmount >= amount}
									{@const math = mathOf(mode.mode)}
									{#if offer}
										<article class="offer" class:on style:--accent={offer.accent}>
											<div class="art">
												<BuyEmblem kind={offer.art} level={tier?.key === 'BONUS500' ? 3 : tier?.key === 'BONUS300' ? 2 : 1} />
												<span class="tag">{repeat ? `${mode.costMultiplier}× / SPIN` : `${math?.spins} FREE SPINS`}</span>
											</div>
											<div class="details">
												<h4>{offer.title}</h4>
												<p>{buyEnhancement(math) || offer.description}</p>
											</div>
											<div class="order">
												<strong>{numberToCurrencyString(amount)}</strong>
												<span class="terms">{repeat ? 'PER SPIN' : `${mode.costMultiplier}× ${social ? 'BASE PLAY AMOUNT' : 'BASE BET'}`}</span>
												<span class="odds">RTP {((math?.rtp ?? config.rtp) * 100).toFixed(2)}% · MAX {(math?.max_win ?? 10000).toLocaleString('en-US')}×</span>
												<button type="button" class="action" class:primary={!repeat}
													disabled={!on && !affordable} aria-pressed={repeat ? on : undefined}
													onclick={() => select(mode.mode, on)}>
													{on ? 'TURN OFF' : !affordable ? 'INSUFFICIENT BALANCE' : repeat ? 'ACTIVATE' : social ? 'PLAY' : 'BUY'}
												</button>
											</div>
										</article>
									{/if}
								{/each}
							</div>
						</section>
					{/if}
				{/each}
			</div>
			<footer><BuyMenuBetPill /></footer>
		</div>
	</Popup>
{/if}

<style>
	.menu {
		z-index: 3;
		position: relative;
		width: min(1100px, calc(100dvw - 24px));
		max-height: calc(100dvh - 26px);
		box-sizing: border-box;
		overflow: auto;
		padding: clamp(12px, 2.4vw, 28px);
		border: 1px solid #7d6136;
		border-radius: 6px;
		background: radial-gradient(ellipse at top, #3a2a20, #1d1512 54%, #120d0c);
		box-shadow: 0 16px 58px #000a, inset 0 0 0 3px #e0962a14;
		color: #f7ecdc;
		font-family: var(--gb-body-font, Nunito, sans-serif);
	}
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
		margin-bottom: 19px;
		padding-right: 24px;
	}
	h2, h3, h4, p { margin: 0; }
	h2 {
		font-family: var(--gb-display-font, serif);
		font-size: clamp(24px, 3vw, 39px);
		font-weight: 700;
		color: #ffffff;
	}
	.swap {
		display: grid;
		gap: 3px;
		padding: 7px 14px;
		min-height: 46px;
		text-align: left;
		border: 1px solid #7d6136;
		border-radius: 4px;
		background: #271d18;
		color: #ffffff;
		font: inherit;
		font-weight: 800;
	}
	.swap-label { color: #f2c56b; font-size: 10px; letter-spacing: .08em; }
	.offers { display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; }
	.group { display: grid; grid-template-rows: auto 1fr; min-width: 0; }
	.section-title {
		display: flex;
		align-items: baseline;
		flex-wrap: wrap;
		gap: 4px 12px;
		min-height: 30px;
	}
	.section-title h3 { font-size: 14px; letter-spacing: .11em; color: #f2c56b; }
	.section-title span { color: #c4ad91; font-size: 12px; }
	.cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
	.offer {
		display: grid;
		grid-template-rows: auto 1fr auto;
		min-width: 0;
		border: 1px solid color-mix(in srgb, var(--accent) 49%, #4a382c);
		border-radius: 4px;
		background: #1f1714;
		overflow: hidden;
	}
	.offer:hover, .offer.on { border-color: var(--accent); }
	.art {
		position: relative;
		isolation: isolate;
		height: clamp(92px, 13vw, 138px);
		background: #14100e;
		border-bottom: 1px solid #fff2;
	}
	.art::after {
		content: '';
		position: absolute;
		inset: 45% 0 0;
		background: linear-gradient(transparent, #0d0908c0);
	}
	.tag {
		position: absolute;
		z-index: 1;
		left: 8px;
		bottom: 7px;
		padding: 4px 7px;
		background: #120d0ce6;
		border: 1px solid color-mix(in srgb, var(--accent) 68%, #2c211c);
		border-radius: 2px;
		color: var(--accent);
		font-size: 11px;
		font-weight: 900;
	}
	.details { padding: 11px 10px 4px; }
	.details h4 { font-size: 16px; line-height: 1.15; color: var(--accent); text-transform: uppercase; }
	.details p { margin-top: 5px; font-size: 13px; line-height: 1.3; color: #e9dac5; }
	.order { display: grid; gap: 4px; margin: 7px 10px 10px; }
	.order strong {
		color: #ffffff;
		font-size: clamp(22px, 2.5vw, 36px);
		font-variant-numeric: tabular-nums;
		line-height: 1.12;
		overflow-wrap: anywhere;
	}
	.terms, .odds { color: #c4ad91; font-size: 10px; line-height: 1.25; }
	.action {
		min-height: 44px;
		width: 100%;
		margin-top: 4px;
		padding: 4px 6px;
		border: 1px solid var(--accent);
		border-radius: 3px;
		background: #2c211c;
		color: #ffffff;
		font-family: inherit;
		font-size: 12px;
		line-height: 1.2;
		font-weight: 900;
	}
	.action.primary { background: var(--accent); color: #140d06; }
	.action:not(:disabled):hover, .swap:not(:disabled):hover { filter: brightness(1.2); }
	.action:not(:disabled), .swap:not(:disabled) { cursor: pointer; }
	button:focus-visible { outline: 2px solid #ffd978; outline-offset: -4px; }
	button:disabled { opacity: .55; }
	footer { display: flex; justify-content: center; margin-top: 16px; padding-top: 10px; border-top: 1px solid #7d613680; }
	@media (max-width: 530px) {
		.cards { grid-template-columns: minmax(0, 1fr); }
		.offer { grid-template: auto auto / minmax(65px, .75fr) minmax(0, 2fr); }
		.art { grid-row: 1 / 3; height: auto; }
		.order { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); margin-top: 2px; }
		.action { grid-column: 2; grid-row: 1 / 4; margin: 0; }
		header { margin-bottom: 10px; }
		.swap { padding: 5px 8px; }
	}
	/* the platform's 1024x576 pop-out: the same page, a step smaller, so the bet row under it is not cut */
	@media (max-height: 640px) and (min-width: 781px) {
		.menu { zoom: .88; max-height: calc((100dvh - 26px) / .88); width: min(1100px, calc((100dvw - 24px) / .88)); }
	}
	/* desktop: every offer on one page. The pictures give way first, the prices never shrink. */
	@media (max-height: 900px) and (min-width: 781px) {
		.menu { padding: 12px 22px; }
		header { margin-bottom: 6px; }
		h2 { font-size: 28px; }
		.swap { min-height: 40px; padding: 4px 12px; }
		.offers { gap: 8px; }
		.section-title { min-height: 24px; padding-bottom: 6px; }
		.art { height: clamp(52px, calc((100dvh - 590px) / 2), 138px); }
		.details { padding: 7px 10px 0; }
		.details p { margin-top: 3px; font-size: 12px; }
		.order { grid-template-columns: 1fr 1fr; align-items: center; margin: 3px 10px 8px; }
		.order strong { grid-row: 1 / 3; font-size: 30px; }
		.terms, .odds { text-align: right; }
		.action { grid-column: 1 / 3; min-height: 38px; }
		footer { margin-top: 8px; padding-top: 6px; }
	}
</style>
