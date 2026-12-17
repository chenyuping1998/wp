import type { BetModeData } from 'state-shared';

import config from './config';
import { pick, MODE_NAMES, getSocialTerms } from './socialTerms';
import { copy } from './copy';

/**
 * The bet modes the maths publishes (config.betModes): base, buy_coin (Assay
 * Spin), bonus (Vault Bonus), bonus_plus (Grand Vault). Every price, RTP and
 * range is read from config; social play gets its own wording through pick().
 */
const emptyAssets = { icon: '', volatility: '', button: '', dialogImage: '', dialogVolatility: '' };
const modes = config.betModes;
const MAX_WIN = `${config.maxWin.toLocaleString('en-US')}×`;
const rtpOf = (key: keyof typeof modes) => `${(modes[key].rtp * 100).toFixed(2)}%`;
const ore = `${config.buyCoin.mults.min}×–${config.buyCoin.mults.max}×`;

const idleTicker = () => pick(copy('placeBet'), copy('ready'));
const description = (key: 'buyCoinDesc' | 'bonusDesc' | 'bonusPlusDesc', mode: keyof typeof modes) => copy(key, {
 cost: modes[mode].cost, bet: getSocialTerms().bet, count: mode === 'buy_coin' ? config.buyCoin.minPrize : config.bonusTrigger,
 min: config.buyCoin.mults.min, max: config.buyCoin.mults.max, rtp: rtpOf(mode), cap: config.maxWin.toLocaleString('en-US'),
});
export const MODE_TEXT = {
 BUY_COIN: () => description('buyCoinDesc', 'buy_coin'),
 BONUS: () => description('bonusDesc', 'bonus'),
 BONUS_PLUS: () => description('bonusPlusDesc', 'bonus_plus'),
};

const buyMode = (key: 'BUY_COIN' | 'BONUS' | 'BONUS_PLUS', math: 'buy_coin' | 'bonus' | 'bonus_plus', short: () => string): BetModeData => ({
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

export const TUNNEL_TELLER_BET_MODE_META: Record<string, BetModeData> = {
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
	BUY_COIN: buyMode('BUY_COIN', 'buy_coin', MODE_TEXT.BUY_COIN),
	BONUS: buyMode('BONUS', 'bonus', MODE_TEXT.BONUS),
	BONUS_PLUS: buyMode('BONUS_PLUS', 'bonus_plus', MODE_TEXT.BONUS_PLUS),
};
