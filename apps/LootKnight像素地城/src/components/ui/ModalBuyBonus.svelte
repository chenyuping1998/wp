<script lang="ts">
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { page } from '../../game/pageDot.svelte';
	import { innerHeight, innerWidth } from 'svelte/reactivity/window';
	import { featureTextVars } from '../../game/featureRules';
	import { rulesLang } from '../../game/rulesCommon';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText } from '../../game/i18nText';
	import Panel from './Panel.svelte';
	import FeatureScene, { type Scene } from './FeatureScene.svelte';
	import DisplayWord from './DisplayWord.svelte';
	import BetStepper from './BetStepper.svelte';

	/**
	 * The feature-buy menu: a card for every buy mode with its live scene, its name on a ribbon, the price as a multiple of
	 * the stake, what it gives in a line and the plate that buys it. Titles from betModeMeta, costs from the config. One page
	 * on every screen (user 2027-01-01): the scene gives way where there is little room. The whole of what a mode does is in
	 * the confirm dialog and the rules.
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	// (read at render time: social() reads the page's address)
	const T = $derived(getSocialTerms());
	const social = $derived(stateUrlDerived.social());
	const buyList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'buy'));
	const L = $derived({
		title: social ? T.featureMenuTitle : gameText('buyMenuTitle'),
		short: social ? T.insufficientForMode : gameText('buyShort'),
	});
	const vars = $derived(featureTextVars(stateUrlDerived.lang()));
	const CARD = {
		BUY_CAR: { scene: 'dash', line: 'buyLineCar' },
		BUY_VS: { scene: 'duel', line: 'buyLineDuel' },
		BONUS: { scene: 'gate', line: 'buyLineFg' },
		SUPER_BONUS: { scene: 'lair', line: 'buyLineSfg' },
	} as const satisfies Record<string, { scene: Scene; line: Parameters<typeof gameText>[0] }>;
	/** dots across, the fewest high it can do with, and the most it takes */
	const SIZE = { land: [476, 262, 262], port: [212, 350, 430], small: [400, 222, 252] } as const;
	const view = $derived([innerWidth.current ?? window.innerWidth, innerHeight.current ?? window.innerHeight]);
	/** the largest dot all of it fits in: whole steps the screen can show evenly */
	const dot = $derived.by(() => {
		if (page.shape === 'land') return page.dot;
		const step = Math.min(0.5, 1 / window.devicePixelRatio);
		return Math.max(1, Math.min(page.dot * 2, Math.floor(Math.min(view[0] / SIZE[page.shape][0], view[1] / SIZE[page.shape][1]) / step) * step));
	});
	/** a low phone: the price stands on the button anyway */
	const tight = $derived(page.shape === 'port' && view[1] / dot < 400);
	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) => stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);
	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Panel title={L.title} wide={SIZE[page.shape][0]} high={SIZE[page.shape][2]} {dot} dir={rulesLang() === 'ar' ? 'rtl' : undefined} onclose={() => (stateModal.modal = null)}>
		<div class="buy {page.shape}" class:tight>
			<header><BetStepper {dot} /></header>
			<div class="cards">
				{#each buyList as mode (mode.mode)}
					{@const card = CARD[mode.mode as keyof typeof CARD]}
					{@const canBuy = affordable(mode.costMultiplier)}
					<section class:off={!canBuy}>
						<div class="window"><FeatureScene scene={card?.scene ?? 'chest'} {dot} /></div>
						<h3 class:long={mode.text.title.length > 15}>{mode.text.title}</h3>
						<div class="cost"><DisplayWord text={`${mode.costMultiplier}×`} {dot} /></div>
						<p>{card ? gameText(card.line, vars) : ''}</p>
						<button type="button" disabled={!canBuy} onclick={() => choose(mode.mode)}>
							{#if canBuy}<small>{mode.text.button}</small><strong>{numberToCurrencyString(costOf(mode.costMultiplier))}</strong>{:else}<small>{L.short}</small>{/if}
						</button>
					</section>
				{/each}
			</div>
		</div>
	</Panel>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	.buy { display: flex; flex-direction: column; height: 100%; }
	header { flex: none; margin-bottom: dots(7); }
	.cards { flex: 1; min-height: 0; display: grid; grid-template-columns: repeat(4, dots(108)); grid-auto-rows: minmax(0, 1fr); justify-content: center; gap: dots(5); }
	section {
		min-height: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		box-sizing: border-box;
		border: dots(16) solid transparent;
		border-image: var(--pl-card);
		text-align: center;
		&:hover:not(.off), &:focus-within:not(.off) { border-image: var(--pl-card-lit); }
		&.off { filter: grayscale(0.8) brightness(0.7); }
		> p { flex: 1 0 auto; display: flex; align-items: center; margin: 0 dots(-8) dots(5); font-size: max(12px, dots(8)); line-height: 1.25; }
	}
	/* the scene gives way: its middle is what stays */
	.window { flex: 0 100 dots(56); min-height: dots(12); overflow: hidden; display: flex; align-items: center; margin: dots(-10) dots(-9) 0; }
	h3 {
		position: relative;
		align-self: stretch;
		box-sizing: border-box;
		height: dots(24);
		flex: none;
		margin: dots(-9) dots(-20) dots(2);
		border: solid transparent;
		border-width: 0 dots(26);
		border-image: var(--pl-ribbon);
		display: flex;
		justify-content: center;
		white-space: nowrap;
		font: 700 dots(10) / #{dots(19)} var(--hm-title-font);
		color: var(--capo-bone);
		text-shadow: var(--d) var(--d) 0 #681d36;
		&.long { font-size: dots(6.667); }
	}
	.cost { flex: none; margin-bottom: dots(4); }
	button {
		box-sizing: border-box;
		flex: none;
		width: dots(92);
		min-height: dots(34);
		margin: 0 0 dots(-8);
		padding: 0;
		border: solid transparent;
		border-width: dots(9) dots(10);
		border-image: var(--pl-gold);
		background: none;
		color: var(--capo-ink-deep);
		cursor: pointer;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: dots(2);
		white-space: nowrap;
		image-rendering: pixelated;
		small { font: 700 dots(6.667) / 1 var(--hm-title-font); }
		strong { font: 700 dots(11) / 1 var(--hm-number-font); }
		&:hover { border-image: var(--pl-gold-lit); }
		&:active { border-image: var(--pl-gold-down); }
		&:disabled { border-image: var(--pl-off); color: var(--capo-parchment); cursor: not-allowed; white-space: normal; }
		&:focus-visible { outline: var(--d) solid var(--capo-bone); }
	}
	/* two and two on a phone held upright */
	.port {
		header { margin-bottom: dots(4); }
		.cards { grid-template-columns: repeat(2, dots(93)); gap: dots(2); }
		/* the same height on all four, whatever their text needs; the text only takes from it where nothing else is left */
		.window { --cut: 7; flex-basis: clamp(dots(12), (min(100vh, dots(430)) - dots(330)) / 2, dots(56)); }
		&.tight .window { flex-basis: clamp(dots(12), (min(100vh, dots(430)) - dots(300)) / 2, dots(56)); }
		&.tight .cost { display: none; }
		/* clear of the page's cross, which stands over the panel's corner here */
		&.tight header { margin-top: dots(5); }
		h3 { font-size: dots(6.667); }
		button { width: dots(76); small { font-size: max(10px, dots(5.334)); } strong { font-size: dots(8); } }
		section > p { font-size: max(12px, dots(6.667)); }
	}
	/* four in a low row: pop-outs, a phone on its side */
	.small {
		header { margin-bottom: dots(3); }
		.cards { grid-template-columns: repeat(4, dots(90)); gap: dots(4); }
		.window { --cut: 8; flex-basis: calc(min(100vh, dots(252)) - dots(202)); min-height: dots(6); }
		header { zoom: 0.8; }
		.cost { display: none; }
		h3 { font-size: dots(6.667); margin-inline: dots(-16); }
		section > p { font-size: max(11px, dots(8)); line-height: 1.15; margin: 0 dots(-12) dots(3); }
		button { width: dots(76); min-height: dots(25); gap: dots(1); small { font-size: max(9px, dots(6.667)); } strong { font-size: dots(8); } }
	}
</style>
