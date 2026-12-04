import type { BetModeData } from 'state-shared';

import config from './config';
import { pick, MODE_NAMES, modeName, getSocialTerms } from './socialTerms';
import { copy } from './copy';

/**
 * The bet modes the maths publishes (config.betModes): base, ante (EXTRA BET, an
 * activated mode: features appear more often - never a number, SPEC), buy_fg (Buy
 * FREE GAME) and buy_bonus (Buy BONUS). Every price, RTP and range is read from
 * config; social play gets its own wording through pick().
 */
const emptyAssets = { icon: '', volatility: '', button: '', dialogImage: '', dialogVolatility: '' };
const modes = config.betModes;
const rtpOf = (key: keyof typeof modes) => `${(modes[key].rtp * 100).toFixed(2)}%`;
const fgCounts = Object.keys(config.fgSpins).map(Number);

const idleTicker = () => pick(copy('placeBet'), copy('ready'));
const description = (key: 'buyFgDesc' | 'buyBonusDesc' | 'anteDesc', mode: keyof typeof modes) =>
	copy(key, {
		cost: modes[mode].cost,
		bet: getSocialTerms().bet,
		spins: config.fgSpins[String(Math.min(...fgCounts)) as keyof typeof config.fgSpins],
		respins: config.bonus.respins,
		rtp: rtpOf(mode),
		cap: config.maxWin.toLocaleString('en-US'),
	});
export const MODE_TEXT = {
	BUY_FG: () => description('buyFgDesc', 'buy_fg'),
	BUY_BONUS: () => description('buyBonusDesc', 'buy_bonus'),
	ANTE: () => description('anteDesc', 'ante'),
};

const buyMode = (key: 'BUY_FG' | 'BUY_BONUS', math: 'buy_fg' | 'buy_bonus', short: () => string): BetModeData => ({
	mode: key,
	costMultiplier: modes[math].cost,
	type: 'buy',
	parent: '',
	children: '',
	maxWin: modes[math].max_win,
	assets: { ...emptyAssets },
	text: {
		get title() {
			return MODE_NAMES[key].toUpperCase();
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
			return MODE_NAMES[key].toUpperCase();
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
				return modeName('ANTE').toUpperCase();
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
};
