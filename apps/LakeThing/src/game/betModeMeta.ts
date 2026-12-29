import type { BetModeData } from 'state-shared';
import { stateBet, stateUrlDerived } from 'state-shared';
import { numberToCurrencyString } from 'utils-shared/amount';

import config from './config';
import { formatNumberIn, modeVars, type FeatureMode } from './featureRules';
import { gameText } from './i18nText';
import { sayIn } from './say';
import { forPlay } from './socialCopy';
import type { FeatureKey } from './typesBookEvent';

/**
 * The seven ways to play. `base`; two switches that stay on for every spin, TIP OUT THE BAG (3x) and GAP IN THE MIDDLE (6x);
 * four direct buys: LEAVE IT UP (100x), TALLER THAN THE DOOR (250x), NOTHING MISSING (500x), THROUGH THE ROOF (1,000x). The keys are
 * the maths' mode names in capitals; prices, RTP and max win are read from config.
 *
 * Social play cannot use betting words anywhere a player reads them. The texts are getters, read when they are shown and
 * not when this file loads, because social() needs the page's URL.
 */

/** what the shared type wants and this game shows nowhere: its bar and its menu have words of their own */
const UNSEEN = { button: '', tickerIdle: '', tickerSpin: '' };
const emptyAssets = { icon: '', volatility: '', button: '', dialogImage: '', dialogVolatility: '' };

/** RTP exactly as the maths has it: two decimals (three when it has three), Latin digits, the player's notation */
export const rtpIn = (lang: string, rtp: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`, {
		style: 'percent',
		minimumFractionDigits: 2,
		maximumFractionDigits: 3,
	}).format(rtp);

export type BuyKey = FeatureMode;
/** cheapest first: the buy menu's card order */
export const BUY_ORDER: BuyKey[] = ['holdstill', 'thisbig', 'endtoend', 'evenbigger'];
export type AnteKey = 'tipoff' | 'twologs';
/** cheapest first; turning one on turns the other off */
export const ANTE_ORDER: AnteKey[] = ['tipoff', 'twologs'];

/** product names: English in every language */
const nameOf = (key: BuyKey | AnteKey) => sayIn('en', `mode.${key}`);
/** a symbol's name as the pay table and the rules print it */
export const symbolName = (name: string) => sayIn(stateUrlDerived.lang(), `sym.${name}` as 'sym.H1');
/** one sentence on what it does, in the player's language */
export const modeSummary = (key: BuyKey | AnteKey, lang: string) => forPlay(sayIn(lang, `mode.${key}.desc`, modeVars(key)));
/** the name of a running feature: the mode's that bought it, its plain one when scatters started it */
export const modeOfFeature = (feature: FeatureKey, mode: string): BuyKey => {
	const key = mode.toLowerCase() as BuyKey;
	return BUY_ORDER.includes(key) ? key : feature === 'big' ? 'thisbig' : 'holdstill';
};

export type FeatureBuy = { key: BuyKey; mode: string; title: string };
export const FEATURE_BUYS: FeatureBuy[] = BUY_ORDER.map((key) => ({ key, mode: key.toUpperCase(), title: nameOf(key) }));

/** the confirm card's paragraph (plain text). Social play is English and says "amount" */
const buyDialog = (key: BuyKey) => {
	const lang = stateUrlDerived.lang();
	const mode = config.betModes[key];
	// the amount itself, not only the multiple; read when the card renders, so it follows the stepper
	const money = numberToCurrencyString(stateBet.betAmount * mode.cost);
	if (stateUrlDerived.social()) {
		return `Total amount: ${money}. Enter ${nameOf(key)} directly for ${mode.cost.toLocaleString('en-US')}× your amount, at an RTP of ${rtpIn('en', mode.rtp)}. ${modeSummary(key, 'en')} Maximum win: ${formatNumberIn('en', mode.max_win)}× your amount.`;
	}
	const amount = lang === 'ar' ? `\u2066${money}\u2069` : money;
	const gap = lang === 'ja' || lang === 'zh' ? '' : ' ';
	return `${gameText('buyTotal', { amount })}${gap}${gameText('buyDialog', {
		title: nameOf(key),
		cost: formatNumberIn(lang, mode.cost),
		rtp: rtpIn(lang, mode.rtp),
		summary: modeSummary(key, lang),
		max: formatNumberIn(lang, mode.max_win),
	})}`;
};

const buildBuy = (key: BuyKey): BetModeData => {
	const mode = config.betModes[key];
	const title = nameOf(key);
	return {
		mode: key.toUpperCase(),
		costMultiplier: mode.cost,
		type: 'buy',
		parent: '',
		children: '',
		maxWin: mode.max_win,
		assets: { ...emptyAssets },
		text: {
			...UNSEEN,
			title,
			get dialog() {
				return buyDialog(key);
			},
			get description() {
				return modeSummary(key, stateUrlDerived.lang());
			},
			get button() {
				const lang = stateUrlDerived.lang();
				return stateUrlDerived.social() ? `PLAY ${formatNumberIn('en', mode.cost)}×` : gameText('buyButton', { cost: formatNumberIn(lang, mode.cost) });
			},
		},
	};
};

const anteDialog = (key: AnteKey) => {
	const lang = stateUrlDerived.lang();
	const mode = config.betModes[key];
	const title = nameOf(key);
	if (stateUrlDerived.social()) {
		return `${title} totals ${mode.cost}× your amount, at an RTP of ${rtpIn('en', mode.rtp)}. ${modeSummary(key, 'en')} Wins are still counted on your base amount. ${title} stays on until you turn it off.`;
	}
	return gameText('anteDialog', { title, cost: mode.cost, rtp: rtpIn(lang, mode.rtp), summary: modeSummary(key, lang) });
};

const buildAnte = (key: AnteKey): BetModeData => {
	const mode = config.betModes[key];
	const title = nameOf(key);
	return {
		mode: key.toUpperCase(),
		costMultiplier: mode.cost,
		type: 'activate',
		parent: '',
		children: '',
		maxWin: mode.max_win,
		assets: { ...emptyAssets },
		text: {
			...UNSEEN,
			title,
			get dialog() {
				return anteDialog(key);
			},
			get description() {
				return modeSummary(key, stateUrlDerived.lang());
			},
		},
	};
};

export const ANTE_NAME = Object.fromEntries(ANTE_ORDER.map((key) => [key, nameOf(key)])) as Record<AnteKey, string>;
export const BUY_NAME = Object.fromEntries(BUY_ORDER.map((key) => [key, nameOf(key)])) as Record<BuyKey, string>;
/** every mode's name, by the capital key (replay card) */
export const MODE_NAME: Record<string, string> = Object.fromEntries([...BUY_ORDER, ...ANTE_ORDER].map((key) => [key.toUpperCase(), nameOf(key)]));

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
			...UNSEEN,
			title: 'BASE',
			dialog: '',
		},
	},
	...Object.fromEntries(ANTE_ORDER.map((key) => [key.toUpperCase(), buildAnte(key)])),
	...Object.fromEntries(BUY_ORDER.map((key) => [key.toUpperCase(), buildBuy(key)])),
};
