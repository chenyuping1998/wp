import type { BetModeData } from 'state-shared';
import { stateBet, stateUrlDerived } from 'state-shared';
import { numberToCurrencyString } from 'utils-shared/amount';

import config from './config';
import { FEATURE_NAMES, featureTextVars } from './featureRules';
import { MODE_TEXT } from './modeText';
import { gameText, gameTextEn } from './i18nText';


// The modes are exactly what the math ships (SPEC §4): base, the active modes (type 'activate', kept on
// spin after spin) and the buys. Social play cannot use betting terminology anywhere the player can read
// it, so `pick` chooses at access time (social() reads the page URL).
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

export type FeatureBuyKey = 'bonus' | 'super_bonus' | 'mega_bonus';

export type FeatureBuy = {
	key: FeatureBuyKey;
	mode: 'BONUS' | 'SUPER_BONUS' | 'MEGA_BONUS';
	/** product name, English in every language */
	title: string;
	/** one-sentence summary in the player's language */
	summary: () => string;
};

/** the buy card / confirm dialog line, in the player's language (social play: English) */
export const buySummary = (mode: string) => {
	const social = stateUrlDerived.social();
	return MODE_TEXT[mode]?.(social ? gameTextEn : gameText) ?? '';
};

/** The three buys, in price order (SPEC §4). Prices, RTP and max win come from config. */
export const FEATURE_BUYS: FeatureBuy[] = [
	{ key: 'bonus', mode: 'BONUS', title: FEATURE_NAMES.buy1, summary: () => buySummary('BONUS') },
	{ key: 'super_bonus', mode: 'SUPER_BONUS', title: FEATURE_NAMES.buy2, summary: () => buySummary('SUPER_BONUS') },
	{ key: 'mega_bonus', mode: 'MEGA_BONUS', title: FEATURE_NAMES.buy3, summary: () => buySummary('MEGA_BONUS') },
];

/**
 * The active modes (12-18, user: 低倍數的激活): switched on from the feature menu and kept on, spin after
 * spin, until switched off (type 'activate'; Fjord Saga's pattern).
 */
export type ActiveKey = 'wolf_tracks' | 'building_day';
export type ActiveMode = {
	key: ActiveKey;
	mode: 'WOLF_TRACKS' | 'BUILDING_DAY';
	title: string;
};
export const ACTIVE_MODES: ActiveMode[] = [
	{ key: 'wolf_tracks', mode: 'WOLF_TRACKS', title: FEATURE_NAMES.act1 },
	{ key: 'building_day', mode: 'BUILDING_DAY', title: FEATURE_NAMES.act2 },
];

/** what one active mode gives, in the player's language (social play: English) */
export const activeSummary = (a: ActiveMode) => buySummary(a.mode);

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

export const BET_MODE_META: Record<string, BetModeData> = {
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

