import type { BetModeData } from 'state-shared';

import config from './config';
import { pick, modeLabel, getSocialTerms } from './socialTerms';
import { copy } from './copy';

/**
 * The bet modes the maths publishes (config.betModes): base, ante (EXTRA BET, an
 * activated mode: features appear more often - never a number, SPEC), buy_fg (Buy
 * FREE GAME), buy_bonus (Buy BONUS) and buy_fg_deluxe (Buy DELUXE FREE GAME, 2026-12-06). Every price, RTP and range is read from
 * config; social play gets its own wording through pick().
 */
const emptyAssets = { icon: '', volatility: '', button: '', dialogImage: '', dialogVolatility: '' };
const modes = config.betModes;
const rtpOf = (key: keyof typeof modes) => `${(modes[key].rtp * 100).toFixed(2)}%`;
const fgCounts = Object.keys(config.fgSpins).map(Number);

const idleTicker = () => pick(copy('placeBet'), copy('ready'));
/** What each buy fixes (math-sdk game_config.py, 2026-12-06 math v2; checked per book by design/check_books.py):
 *  buy_fg four love letters (BUY_FG_TRIGGER) and +2 GAMES always, never MORE HOSTS; buy_fg_deluxe five
 *  (BUY_FG_DELUXE_TRIGGER) and at least one balloon prize; buy_bonus guests seated in each of the first
 *  BUY_BONUS_SURE_DROPS rounds. Change these with the maths. */
export const BUY_LETTERS = { buy_fg: 4, buy_fg_deluxe: 5 } as const;
export const BUY_BONUS_SURE_ROUNDS = 5;
export const fgSpinsFor = (letters: number) => config.fgSpins[String(letters) as keyof typeof config.fgSpins];
const description = (key: 'buyFgDesc' | 'buyBonusDesc' | 'buyFgDeluxeDesc' | 'anteDesc', mode: keyof typeof modes) => {
	const letters = mode in BUY_LETTERS ? BUY_LETTERS[mode as keyof typeof BUY_LETTERS] : Math.min(...fgCounts);
	return copy(key, {
		cost: modes[mode].cost,
		bet: getSocialTerms().bet,
		n: letters,
		spins: fgSpinsFor(letters),
		plus2: copy('prize_freeSpinsPlus2'),
		hosts: copy('prize_wildPlus'),
		respins: config.bonus.respins,
		sure: BUY_BONUS_SURE_ROUNDS,
		rtp: rtpOf(mode),
		cap: config.maxWin.toLocaleString('en-US'),
	});
};
export const MODE_TEXT = {
	BUY_FG: () => description('buyFgDesc', 'buy_fg'),
	BUY_BONUS: () => description('buyBonusDesc', 'buy_bonus'),
	BUY_FG_DELUXE: () => description('buyFgDeluxeDesc', 'buy_fg_deluxe'),
	ANTE: () => description('anteDesc', 'ante'),
};

const buyMode = (key: 'BUY_FG' | 'BUY_BONUS' | 'BUY_FG_DELUXE', math: 'buy_fg' | 'buy_bonus' | 'buy_fg_deluxe', short: () => string): BetModeData => ({
	mode: key,
	costMultiplier: modes[math].cost,
	type: 'buy',
	parent: '',
	children: '',
	maxWin: modes[math].max_win,
	assets: { ...emptyAssets },
	text: {
		get title() {
			return modeLabel(key);
		},
		get dialog() {
			return MODE_TEXT[key]();
		},
		get description() {
			return short();
		},
		get button() {
			return `${pick(copy('buyAction'), copy('playAction'))} ${modes[math].cost}×`;
		},
		get tickerIdle() {
			return idleTicker();
		},
		get tickerSpin() {
			return modeLabel(key);
		},
		bannerText: '',
	},
});

export const GAME_BET_MODE_META: Record<string, BetModeData> = {
	BASE: {
		mode: 'BASE',
		costMultiplier: modes.base.cost,
		type: 'default',
		parent: '',
		children: '',
		maxWin: modes.base.max_win,
		assets: { ...emptyAssets },
		text: {
			title: 'BASE',
			dialog: '',
			button: '',
			betAmountLabel: '',
			get tickerIdle() {
				return idleTicker();
			},
			get tickerSpin() { return copy('goodLuck'); },
			bannerText: '',
		},
	},
	ANTE: {
		mode: 'ANTE',
		costMultiplier: modes.ante.cost,
		type: 'activate',
		parent: '',
		children: '',
		maxWin: modes.ante.max_win,
		assets: { ...emptyAssets },
		text: {
			get title() {
				return modeLabel('ANTE');
			},
			get dialog() {
				return MODE_TEXT.ANTE();
			},
			get description() {
				return MODE_TEXT.ANTE();
			},
			button: '',
			get tickerIdle() {
				return idleTicker();
			},
			get tickerSpin() {
				return copy('goodLuck');
			},
			bannerText: '',
		},
	},
	BUY_FG: buyMode('BUY_FG', 'buy_fg', MODE_TEXT.BUY_FG),
	BUY_BONUS: buyMode('BUY_BONUS', 'buy_bonus', MODE_TEXT.BUY_BONUS),
	BUY_FG_DELUXE: buyMode('BUY_FG_DELUXE', 'buy_fg_deluxe', MODE_TEXT.BUY_FG_DELUXE),
};
