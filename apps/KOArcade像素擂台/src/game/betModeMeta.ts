import type { BetModeData } from 'state-shared';
import { stateBet, stateUrlDerived } from 'state-shared';
import { numberToCurrencyString } from 'utils-shared/amount';

import config from './config';
import { FEATURE_NAMES, featureTextVars, formatNumberIn } from './featureRules';
import { gameText, gameTextEn } from './i18nText';
import { rulesLang } from './rulesCommon';
import { gameRulesText } from './rulesText';
import { getSocialTerms } from './socialTerms';


// Hero Squad ships four math modes: base play and three buys (one one-spin
// buy, two free games). The shared library's template default (ANTE / SUPER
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

export type FeatureBuyKey = 'super_move' | 'bonus' | 'super_bonus' | 'ultra_bonus';

export type FeatureBuy = {
	key: FeatureBuyKey;
	mode: 'SUPER_MOVE' | 'BONUS' | 'SUPER_BONUS' | 'ULTRA_BONUS';
	/** product name, English in every language */
	title: string;
	/** one-sentence summary in the player's language: the feature card's own line (rulesText `tiers`) */
	summary: () => string;
};

/** rulesText `tiers`: [0] SURVIVAL, [1] SUPER SURVIVAL, [2] SUPER MOVE spin, [3] ULTRA SURVIVAL */
const tier = (index: 0 | 1 | 2 | 3) => () =>
	gameRulesText(rulesLang(), getSocialTerms(), stateUrlDerived.social()).tiers[index];

/**
 * The three buys, in price order (SPEC §1). Figures are never typed here: they
 * come from config (costs, RTP, max win) and FEATURE_RULES (featureTextVars).
 */
export const FEATURE_BUYS: FeatureBuy[] = [
	{ key: 'super_move', mode: 'SUPER_MOVE', title: FEATURE_NAMES.car, summary: tier(2) },
	{ key: 'bonus', mode: 'BONUS', title: FEATURE_NAMES.fg, summary: tier(0) },
	{ key: 'super_bonus', mode: 'SUPER_BONUS', title: FEATURE_NAMES.sfg, summary: tier(1) },
	// 12-18 (user: 高倍數的買入 300x、500x): the same fight from x8
	{ key: 'ultra_bonus', mode: 'ULTRA_BONUS', title: FEATURE_NAMES.ufg, summary: tier(3) },
];

/**
 * KO Arcade's active modes (12-18, user: 低倍數的激活): switched on from the feature menu and kept on,
 * spin after spin, until switched off (type 'activate'; Fjord Saga's pattern). Prices and RTP come from
 * config; what each gives is one translated line (i18nText activeSum*).
 */
export type ActiveKey = 'fight_chance' | 'super_every' | 'double_super';
export type ActiveMode = {
	key: ActiveKey;
	mode: 'FIGHT_CHANCE' | 'SUPER_EVERY' | 'DOUBLE_SUPER';
	title: string;
	/** i18nText key of its one-line summary */
	sum: 'activeSumChance' | 'activeSumOne' | 'activeSumTwo';
	/** its spins never land Scatter (the SUPER MOVE and Scatter never share a spin) */
	noScatter: boolean;
};
export const ACTIVE_MODES: ActiveMode[] = [
	{ key: 'fight_chance', mode: 'FIGHT_CHANCE', title: FEATURE_NAMES.fever, sum: 'activeSumChance', noScatter: false },
	{ key: 'super_every', mode: 'SUPER_EVERY', title: FEATURE_NAMES.ready, sum: 'activeSumOne', noScatter: true },
	{ key: 'double_super', mode: 'DOUBLE_SUPER', title: FEATURE_NAMES.double, sum: 'activeSumTwo', noScatter: true },
];

/** what one active mode gives, in the player's language (social play: English) */
export const activeSummary = (a: ActiveMode) => {
	const lang = stateUrlDerived.lang();
	const social = stateUrlDerived.social();
	const vars = { ...featureTextVars(social ? 'en' : lang), n: a.sum === 'activeSumChance' ? featureTextVars(lang).feverX : 2 };
	const t = social ? gameTextEn : gameText;
	if (!a.noScatter) return t(a.sum, vars);
	// the two super modes: their punches, the multiplier the move can carry (12-21), no Scatter
	const { power } = gameRulesText(rulesLang(), getSocialTerms(), social);
	return `${t(a.sum, vars)} ${power} ${t('activeNoScatter', vars)}`;
};

const buildActive = (a: ActiveMode): BetModeData => {
	const mode = config.betModes[a.key];
	const cost = mode.cost;
	return {
		mode: a.mode,
		costMultiplier: cost,
		type: 'activate',
		parent: '',
		children: '',
		maxWin: mode.max_win,
		assets: { ...emptyAssets },
		text: {
			title: a.title,
			get dialog() {
				const lang = stateUrlDerived.lang();
				const rtp = pct(lang, mode.rtp);
				const max = mode.max_win.toLocaleString('en-US');
				const money = numberToCurrencyString(stateBet.betAmount * cost);
				if (stateUrlDerived.social())
					return `Each spin is played at ${cost}× your amount (${money}), at an RTP of ${rtp}. ${activeSummary(a)} ${a.title} stays on, spin after spin, until you switch it off. Maximum win: ${max}× your amount.`;
				// the currency string keeps its order inside a right-to-left sentence (as buyDialog)
				const amount = lang === 'ar' ? `\u2066${money}\u2069` : money;
				return gameText('activeDialog', { times: cost, value: amount, rtp, summary: activeSummary(a), title: a.title, max });
			},
			get description() {
				return pick(`${cost}× BET — ${a.title}`, `${cost}× AMOUNT — ${a.title}`);
			},
			get button() {
				return stateUrlDerived.social() ? 'ACTIVATE' : gameText('activeButton');
			},
			betAmountLabel: a.title,
			get tickerIdle() {
				return stateUrlDerived.social() ? `${a.title} IS ACTIVE` : gameText('activeTicker', { title: a.title });
			},
			tickerSpin: 'GOOD LUCK',
			bannerText: '',
		},
	};
};

/**
 * The confirm dialog's paragraph (shared ModalBuyBonusConfirm renders it as plain text).
 * Built from figures, the feature's own translated line and the translated max-win label, so it
 * reads in the player's language without a sentence frame of its own.
 */
const buyDialog = (buy: FeatureBuy, cost: number, rtp: number, maxWin: number) => {
	const lang = stateUrlDerived.lang();
	// each mode has its own cap (12-21: super_move 5,000x)
	const vars = { ...featureTextVars(lang), max: formatNumberIn(lang, maxWin) };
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
				return buyDialog(buy, cost, mode.rtp, mode.max_win);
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
	...Object.fromEntries(ACTIVE_MODES.map((a) => [a.mode, buildActive(a)])),
};

