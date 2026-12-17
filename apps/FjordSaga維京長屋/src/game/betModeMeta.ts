import type { BetModeData } from 'state-shared';
import { stateBet, stateUrlDerived } from 'state-shared';
import { numberToCurrencyString } from 'utils-shared/amount';

import config from './config';
import { featureTextVars } from './featureRules';
import { gameText, gameTextEn } from './i18nText';

// Wild Alchemy ships three math modes: base play plus two feature buys. The
// shared library ships a template default (ANTE / SUPER ANTE / …) with no
// backing math here, so the shared meta is overridden with exactly what the
// math supports — otherwise the buy screen offers unplayable options.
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

export type FeatureBuy = {
	key: 'bonus' | 'super_bonus';
	mode: 'BONUS' | 'SUPER_BONUS';
	/** product name — English in every language, as on the intro card and rules */
	title: string;
	/** i18nText key of the one-sentence feature summary */
	summaryKey: 'buySummaryFree' | 'buySummarySuper';
};

/**
 * The two buys, in price order. SPEC §1: FREE GAME opens 6 spins at ×1; SUPER
 * FREE GAME opens one step up the ladder. The figures in the copy are never
 * typed here — they come from config and FEATURE_RULES (featureTextVars).
 */
export const FEATURE_BUYS: FeatureBuy[] = [
	{ key: 'bonus', mode: 'BONUS', title: 'FREE GAME', summaryKey: 'buySummaryFree' },
	{ key: 'super_bonus', mode: 'SUPER_BONUS', title: 'SUPER FREE GAME', summaryKey: 'buySummarySuper' },
];

/**
 * The confirm dialog's paragraph (shared ModalBuyBonusConfirm renders it as
 * plain text). Real-money play reads i18nText in the player's language; social
 * play is English-only and words the bet as "amount" (socialTerms).
 * Arabic direction comes from the dir="rtl" wrapper in components/ui/Modals.svelte.
 */
const buyDialog = (buy: FeatureBuy, cost: number, rtp: number) => {
	const lang = stateUrlDerived.lang();
	const base = featureTextVars(lang);
	const vars = { ...base, ladder: base.ladderSteps, title: buy.title, cost, rtp: pct(lang, rtp) };
	const summary = gameText(buy.summaryKey, vars);
	// The actual amount, not only the multiple: the bet as it stands when the
	// dialog renders (stateBet is reactive, so a stepper change re-reads it).
	// Currency string from the shared formatter — two decimals, the currency's
	// own symbol (SC / GC in social play, never $). Isolated in Arabic so the
	// symbol and figures keep their order inside the right-to-left sentence.
	const money = numberToCurrencyString(stateBet.betAmount * cost);
	const amount = lang === 'ar' ? `\u2066${money}\u2069` : money;
	if (stateUrlDerived.social()) {
		return `Total amount: ${money}. Enter the ${buy.title} directly for ${cost}× your amount, at an RTP of ${vars.rtp}. ${summary} Landing ${vars.cells} or more Longship (Scatter) cells in normal play opens the same feature. Maximum win: ${vars.max}× your amount.`;
	}
	const gap = lang === 'ja' || lang === 'zh' ? '' : ' ';
	return `${gameText('buyTotal', { amount })}${gap}${gameText('buyDialog', { ...vars, summary })}`;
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

/**
 * Fjord Saga's active modes (2026-11-30, user): switched on from the feature menu and kept on, spin after
 * spin, until switched off (type 'activate'). Every spin is a base-game spin in which the WILD conversion
 * is guaranteed; the two dearer ones also guarantee that the spin pays. Prices and RTP come from config.
 */
export type ActiveMode = {
	key: 'convert' | 'convert_big' | 'convert_win' | 'convert_big_win';
	mode: 'CONVERT' | 'CONVERT_BIG' | 'CONVERT_WIN' | 'CONVERT_BIG_WIN';
	title: string;
	/** a 2x2 or larger WILD is among the converted blocks */
	big: boolean;
	/** the spin always pays */
	pays: boolean;
};
export const ACTIVE_MODES: ActiveMode[] = [
	{ key: 'convert', mode: 'CONVERT', title: 'RUNE STRIKE', big: false, pays: false },
	{ key: 'convert_big', mode: 'CONVERT_BIG', title: 'THUNDER STRIKE', big: true, pays: false },
	{ key: 'convert_win', mode: 'CONVERT_WIN', title: 'RUNE STRIKE GOLD', big: false, pays: true },
	{ key: 'convert_big_win', mode: 'CONVERT_BIG_WIN', title: 'THUNDER STRIKE GOLD', big: true, pays: true },
];

/** what one active mode gives, in one line, in the player's language (social play: English) */
export const activeSummary = (a: ActiveMode) => {
	const key = a.big ? (a.pays ? 'activeSumBigWin' : 'activeSumBig') : a.pays ? 'activeSumWin' : 'activeSum';
	return stateUrlDerived.social() ? gameTextEn(key) : gameText(key);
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
				const rtp = pct(stateUrlDerived.lang(), mode.rtp);
				const max = mode.max_win.toLocaleString('en-US');
				const money = numberToCurrencyString(stateBet.betAmount * cost);
				if (stateUrlDerived.social())
					return `Each spin is played at ${cost}× your amount (${money}), at an RTP of ${rtp}. ${activeSummary(a)} ${a.title} stays on, spin after spin, until you switch it off. Maximum win: ${max}× your amount.`;
				const lang = stateUrlDerived.lang();
				// the currency string keeps its order inside a right-to-left sentence (as buyDialog)
				const amount = lang === 'ar' ? `⁦${money}⁩` : money;
				return gameText('activeDialog', { cost, money: amount, rtp, summary: activeSummary(a), title: a.title, max });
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

export const WILD_ALCHEMY_BET_MODE_META: Record<string, BetModeData> = {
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
/** kept for callers that still import the old name */
export const HARD_TIME_BET_MODE_META = WILD_ALCHEMY_BET_MODE_META;
