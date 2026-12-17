import type { BetModeData } from 'state-shared';
import { stateBet, stateUrlDerived } from 'state-shared';
import { numberToCurrencyString } from 'utils-shared/amount';

import config from './config';
import { FEATURE_RULES, featureTextVars, formatNumberIn, startAt } from './featureRules';
import { gameText } from './i18nText';

// Tan Lines ships seven math modes (math-sdk tan_lines v1, SPEC §1, Stone 12-16): base play; two switches for base
// spins, WARM UP (math mode `ante`, 3×: FREE SPINS far more often) and POWER SERVE (`power`, 6×: every spin spikes
// and at least one player card turns WILD) — wins and big-win levels stay on the 1× bet for both; and four direct
// buys into the free game that open on different ladder steps: QUALIFIER (100×, ×1), ROUND OF 16 (250×, ×2),
// DRAW (500×, the opening step is drawn, ×1 to ×12) and SEMIFINAL (1,000×, ×5). The keys are the math mode names
// upper-cased. The shared library's template default (ANTE / SUPER ANTE / …) has no backing math here, so it is
// overridden with exactly what the math supports.
//
// Every figure is read from config (design/sync_math_config.py), never typed in: the dialog is the last thing a
// player reads before spending, so it must not drift from the maths.
//
// Social play cannot use betting terminology anywhere the player can read it: `pick` chooses at access time rather
// than at module load, because social() reads the page URL, which is not available while this module is evaluated.
const pick = (normal: string, socialText: string) => (stateUrlDerived.social() ? socialText : normal);

const emptyAssets = {
	icon: '',
	volatility: '',
	button: '',
	dialogImage: '',
	dialogVolatility: '',
};

/**
 * RTP exactly as the maths has it: two decimals, three when the maths has three, Latin digits, in the player's
 * notation (96,05 % in de). Rounding a three-decimal RTP to two places would disagree with what stakecli reports.
 */
export const rtpIn = (lang: string, rtp: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`, {
		style: 'percent',
		minimumFractionDigits: 2,
		maximumFractionDigits: 3,
	}).format(rtp);

const idleTicker = () => pick('PLACE YOUR BET', 'READY TO PLAY');

// ── the four buys ────────────────────────────────────────────────────────────────
export type BuyKey = 'bonus' | 'round16' | 'draw' | 'semifinal';
/** cheapest first: the buy menu's card order */
export const BUY_ORDER: BuyKey[] = ['bonus', 'round16', 'draw', 'semifinal'];
/** product names: English in every language, as on the intro card and in the rules (volleyball round names) */
export const BUY_NAME: Record<BuyKey, string> = {
	bonus: 'QUALIFIER',
	round16: 'ROUND OF 16',
	draw: 'DRAW',
	semifinal: 'SEMIFINAL',
};

/** How a fixed-start buy opens (multiplier, spins, points already collected); DRAW has no fixed start: null. */
export const buyStart = (key: BuyKey) => {
	const step = FEATURE_RULES.buyStartStep[key];
	return step === undefined ? null : startAt(step);
};

export type FeatureBuy = { key: BuyKey; mode: string; title: string };
export const FEATURE_BUYS: FeatureBuy[] = BUY_ORDER.map((key) => ({ key, mode: key.toUpperCase(), title: BUY_NAME[key] }));

/** The buy's one-paragraph summary in the player's language (i18nText), every figure from config. */
export const buySummary = (key: BuyKey, lang: string) => {
	const vars = featureTextVars(lang);
	const ladder = { ...vars, ladder: vars.ladderSteps };
	if (key === 'draw') return gameText('buySummaryDraw', ladder);
	const start = buyStart(key)!;
	if (start.mult === FEATURE_RULES.ladder[0]) return gameText('buySummaryFree', ladder);
	return gameText('buySummaryStart', { ...ladder, sm: start.mult, ss: start.spins, pts: start.points });
};

/**
 * The confirm dialog's paragraph (shared ModalBuyBonusConfirm renders it as plain text). Real-money play reads
 * i18nText in the player's language; social play is English-only and words the bet as "amount" (socialTerms).
 * Arabic direction comes from the dir="rtl" wrapper in components/ui/Modals.svelte.
 */
const buyDialog = (key: BuyKey) => {
	const lang = stateUrlDerived.lang();
	const mode = config.betModes[key];
	const vars = { ...featureTextVars(lang), title: BUY_NAME[key], cost: formatNumberIn(lang, mode.cost), rtp: rtpIn(lang, mode.rtp) };
	const summary = buySummary(key, lang);
	// The actual amount, not only the multiple: the bet as it stands when the dialog renders (stateBet is reactive,
	// so a stepper change re-reads it). Isolated in Arabic so the symbol and figures keep their order.
	const money = numberToCurrencyString(stateBet.betAmount * mode.cost);
	const amount = lang === 'ar' ? `⁦${money}⁩` : money;
	if (stateUrlDerived.social()) {
		return `Total amount: ${money}. Enter ${vars.title} directly for ${mode.cost.toLocaleString('en-US')}× your amount, at an RTP of ${rtpIn('en', mode.rtp)}. ${buySummary(key, 'en')} Landing ${vars.cells} or more Lifeguard Tower (Scatter) cells in normal play opens the same feature. Maximum win: ${featureTextVars('en').max}× your amount.`;
	}
	const gap = lang === 'ja' || lang === 'zh' ? '' : ' ';
	return `${gameText('buyTotal', { amount })}${gap}${gameText('buyDialog', { ...vars, summary })}`;
};

const buildBuy = (key: BuyKey): BetModeData => {
	const mode = config.betModes[key];
	const cost = mode.cost;
	const title = BUY_NAME[key];
	return {
		mode: key.toUpperCase(),
		costMultiplier: cost,
		type: 'buy',
		parent: '',
		children: '',
		maxWin: mode.max_win,
		assets: { ...emptyAssets },
		text: {
			title,
			get dialog() {
				return buyDialog(key);
			},
			// only the shared BonusCards reads this; this game's own ModalBuyBonus does not
			get description() {
				return pick(`${cost}× BET — ${title}`, `${cost}× AMOUNT — ${title}`);
			},
			get button() {
				// 1,000× grouped (Latin digits), like the price beside it
				const grouped = stateUrlDerived.social() ? cost.toLocaleString('en-US') : formatNumberIn(stateUrlDerived.lang(), cost);
				return stateUrlDerived.social() ? `PLAY ${grouped}×` : gameText('buyButton', { cost: grouped });
			},
			get tickerIdle() {
				return idleTicker();
			},
			tickerSpin: `${title} ACTIVATED`,
			bannerText: '',
		},
	};
};

// ── the two base-spin switches ───────────────────────────────────────────────────
export type AnteKey = 'ante' | 'power';
/** cheapest first; turning one on turns the other off (the bet has one active mode) */
export const ANTE_ORDER: AnteKey[] = ['ante', 'power'];
export const ANTE_NAME: Record<AnteKey, string> = { ante: 'WARM UP', power: 'POWER SERVE' };
const ANTE_SUMMARY_KEY: Record<AnteKey, 'anteWarmUp' | 'antePower'> = { ante: 'anteWarmUp', power: 'antePower' };
/** the switch's one-line description in the player's language */
export const anteSummary = (key: AnteKey, lang: string) => gameText(ANTE_SUMMARY_KEY[key], featureTextVars(lang));

const anteDialog = (key: AnteKey) => {
	const lang = stateUrlDerived.lang();
	const mode = config.betModes[key];
	const title = ANTE_NAME[key];
	if (stateUrlDerived.social()) {
		return `${title} totals ${mode.cost}× your amount, at an RTP of ${rtpIn('en', mode.rtp)}. ${anteSummary(key, 'en')} Wins are still counted on your base amount. ${title} stays on until you turn it off.`;
	}
	return gameText('anteDialog', { title, cost: mode.cost, rtp: rtpIn(lang, mode.rtp), summary: anteSummary(key, lang) });
};

const buildAnte = (key: AnteKey): BetModeData => {
	const mode = config.betModes[key];
	const title = ANTE_NAME[key];
	return {
		mode: key.toUpperCase(),
		costMultiplier: mode.cost,
		type: 'activate',
		parent: '',
		children: '',
		maxWin: mode.max_win,
		assets: { ...emptyAssets },
		text: {
			title,
			get dialog() {
				return anteDialog(key);
			},
			get description() {
				return anteSummary(key, stateUrlDerived.lang());
			},
			button: 'ACTIVATE',
			betAmountLabel: title,
			tickerIdle: `${title} IS ON`,
			tickerSpin: 'GOOD LUCK',
			bannerText: '',
		},
	};
};

/** every mode's player-facing name, keyed by the upper-case mode (replay card) */
export const MODE_NAME: Record<string, string> = {
	...Object.fromEntries(FEATURE_BUYS.map((buy) => [buy.mode, buy.title])),
	...Object.fromEntries(ANTE_ORDER.map((key) => [key.toUpperCase(), ANTE_NAME[key]])),
};

export const TAN_LINES_BET_MODE_META: Record<string, BetModeData> = {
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
	...Object.fromEntries(ANTE_ORDER.map((key) => [key.toUpperCase(), buildAnte(key)])),
	...Object.fromEntries(BUY_ORDER.map((key) => [key.toUpperCase(), buildBuy(key)])),
};
