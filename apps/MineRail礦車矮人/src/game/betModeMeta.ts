import type { BetModeData } from 'state-shared';
import { stateBet, stateUrlDerived } from 'state-shared';
import { numberToCurrencyString } from 'utils-shared/amount';

import config from './config';
import { FEATURE_NAMES, featureTextVars } from './featureRules';
import { gameText } from './i18nText';
import { rulesLang } from './rulesCommon';
import { gameRulesText } from './rulesText';
import { getSocialTerms } from './socialTerms';


// Hairpin Heat ships five math modes: base play and four buys (two one-spin
// buys, two free games). The shared library's template default (ANTE / SUPER
// ANTE / ...) has no backing math here, so the meta is exactly what the math
// supports; otherwise the buy screen offers unplayable options.
//
// Social play cannot use betting terminology anywhere the player can read it:
// `pick` chooses at access time rather than at module load, because social()
// reads the page URL, which is not available while this module is evaluated.
const pick = (normal: string, socialText: string) =>
	stateUrlDerived.social() ? socialText : normal;

const emptyAssets = {
	icon: '',
	volatility: '',
	button: '',
	dialogImage: '',
	dialogVolatility: '',
};

/** RTP in the player's notation (96,05 % in de), Latin digits */
const pct = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`, {
		style: 'percent',
		minimumFractionDigits: 2,
		maximumFractionDigits: 2,
	}).format(value);

const idleTicker = () => pick('PLACE YOUR BET', 'READY TO PLAY');

export type FeatureBuyKey = 'buy_car' | 'buy_vs' | 'bonus' | 'super_bonus';

export type FeatureBuy = {
	key: FeatureBuyKey;
	mode: 'BUY_CAR' | 'BUY_VS' | 'BONUS' | 'SUPER_BONUS';
	/** product name, English in every language */
	title: string;
	/** one-sentence summary in the player's language: the feature card's own line (rulesText `tiers`) */
	summary: () => string;
};

/** rulesText `tiers`: [0] GREEN FLAG, [1] TITLE CHASE, [2] STRAIGHT DASH spin, [3] WHEEL TO WHEEL spin */
const tier = (index: 0 | 1 | 2 | 3) => () =>
	gameRulesText(rulesLang(), getSocialTerms(), stateUrlDerived.social()).tiers[index];

/**
 * The four buys, in price order (SPEC §1). Figures are never typed here: they
 * come from config (costs, RTP, max win) and FEATURE_RULES (featureTextVars).
 */
export const FEATURE_BUYS: FeatureBuy[] = [
	{ key: 'buy_car', mode: 'BUY_CAR', title: FEATURE_NAMES.car, summary: tier(2) },
	{ key: 'buy_vs', mode: 'BUY_VS', title: FEATURE_NAMES.duel, summary: tier(3) },
	{ key: 'bonus', mode: 'BONUS', title: FEATURE_NAMES.fg, summary: tier(0) },
	{ key: 'super_bonus', mode: 'SUPER_BONUS', title: FEATURE_NAMES.sfg, summary: tier(1) },
];

/**
 * The confirm dialog's paragraph (shared ModalBuyBonusConfirm renders it as plain text).
 * Built from figures, the feature's own translated line and the translated max-win label, so it
 * reads in the player's language without a sentence frame of its own.
 */
const buyDialog = (buy: FeatureBuy, cost: number, rtp: number) => {
	const lang = stateUrlDerived.lang();
	const vars = featureTextVars(lang);
	const money = numberToCurrencyString(stateBet.betAmount * cost);
	const amount = lang === 'ar' ? `\u2066${money}\u2069` : money;
	return `${buy.title} ${cost}× = ${amount}. RTP ${pct(lang, rtp)}. ${buy.summary()} ${gameText('introMaxWin', vars)}.`;
};

const buildBuy = (buy: FeatureBuy): BetModeData => {
	const mode = config.betModes[buy.key];
	const cost = mode.cost;
	return {
		mode: buy.mode,
		costMultiplier: cost,
		type: 'buy',
		parent: '',
		children: '',
		maxWin: mode.max_win,
		assets: { ...emptyAssets },
		text: {
			title: buy.title,
			get dialog() {
				return buyDialog(buy, cost, mode.rtp);
			},
			// only the shared BonusCards reads this; this game's own ModalBuyBonus does not
			get description() {
				return pick(`${cost}× BET — ${buy.title}`, `${cost}× AMOUNT — ${buy.title}`);
			},
			get button() {
				return stateUrlDerived.social() ? `PLAY ${cost}×` : gameText('buyButton', { cost });
			},
			get tickerIdle() {
				return idleTicker();
			},
			tickerSpin: `${buy.title} ACTIVATED`,
			bannerText: '',
		},
	};
};

export const BOUNTY_BLADE_BET_MODE_META: Record<string, BetModeData> = {
	BASE: {
		mode: 'BASE',
		costMultiplier: config.betModes.base.cost,
		type: 'default',
		parent: '',
		children: '',
		maxWin: config.betModes.base.max_win,
		assets: { ...emptyAssets },
		text: {
			title: 'BASE',
			dialog: '',
			button: '',
			betAmountLabel: '',
			get tickerIdle() {
				return idleTicker();
			},
			tickerSpin: 'GOOD LUCK',
			bannerText: '',
		},
	},
	...Object.fromEntries(FEATURE_BUYS.map((buy) => [buy.mode, buildBuy(buy)])),
};

