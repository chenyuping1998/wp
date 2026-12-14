import type { BetModeData } from 'state-shared';
import { stateUrlDerived } from 'state-shared';

import config from './config';
import { pearlRules } from './pearlRules';

// Fishnet Fatale ships eight math modes (math-sdk fishnet_fatale v2, 2026-12-14: the market price ladder, house-rules
// A10): base play; two switches for base spins that bring more Neon Stars, FRONT ROW (math mode `ante`) and
// VIP BOOTH (`ante_vip`, the dearer one, even more Stars; wins and big-win tiers stay on the 1x bet for both); and
// five direct buys into FREE SPINS that differ in length and chips: MATINEE (10 spins), LATE SHOW (15), HEADLINER
// (15, about twice the chips), MIDNIGHT GALA (20, every chip ×10 or more) and SHOWSTOPPER (20, every chip ×10 or
// more and about twice as many). The keys are the math mode names upper-cased.
//
// Every figure is read from `config` (sync_math_config.mjs), never typed in: the dialog is the last thing a player
// reads before spending, so it must not drift from the maths.
//
// Social play cannot use betting terminology anywhere the player can read it — that includes the feature-buy cards,
// their confirmation dialog and the ticker. `pick` chooses at access time rather than at module load: social()
// reads the page URL, which is not available while this module is being evaluated. The text fields below are
// getters for the same reason; they are still plain string properties as far as BetModeData is concerned.
const pick = (normal: string, socialText: string) => (stateUrlDerived.social() ? socialText : normal);

export type BuyKey = 'matinee' | 'bonus' | 'super_bonus' | 'gala' | 'revue';
// RTP exactly as the maths has it: two decimals, three when the maths has three (VIP BOOTH 96.045%). Rounding 96.045 to
// two places gave 96.05% here while stakecli reports 96.04% (12-14): the game must not disagree with the platform.
export const rtpText = (rtp: number) =>
	`${(Math.round(rtp * 100000) / 1000).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 3 })}%`;
const pct = rtpText;
const spins = (key: BuyKey) => (config as { buySpins: Record<BuyKey, number> }).buySpins[key];
const galaValues = (config as { galaValues: number[] }).galaValues;

const emptyAssets = {
	icon: '',
	volatility: '',
	button: '',
	dialogImage: '',
	dialogVolatility: '',
};

// what each buy adds to the shared FREE SPINS sentence
const CHIP_LINE: Record<BuyKey, string> = {
	matinee: '',
	bonus: '',
	super_bonus: `High-Roller Chips land about twice as often as in FREE SPINS, with the same values: ×${pearlRules.superMin} to ×${Math.max(...pearlRules.superValues)}. `,
	gala: `Every High-Roller Chip is worth ×${Math.min(...galaValues)} or more (×${Math.min(...galaValues)} to ×${Math.max(...galaValues)}). `,
	revue: `High-Roller Chips land about twice as often as in FREE SPINS, and every one is worth ×${Math.min(...galaValues)} or more (×${Math.min(...galaValues)} to ×${Math.max(...galaValues)}). `,
};
const SHORT: Record<BuyKey, string> = {
	matinee: 'the shortest show',
	bonus: 'the classic show',
	super_bonus: 'about twice as many chips',
	gala: `every chip ×${Math.min(...galaValues)}+`,
	revue: `twice the chips, every one ×${Math.min(...galaValues)}+`,
};

function buyMode(key: BuyKey, name: string): BetModeData {
	const m = config.betModes[key];
	const cost = m.cost.toLocaleString('en-US'); // 1,000×, not 1000×
	const rtp = pct(m.rtp);
	const maxWin = m.max_win.toLocaleString('en-US');
	const n = spins(key);
	const body = (unit: string) =>
		`${n} free spins. ${CHIP_LINE[key]}On a spin with a win, every chip on the board joins a TOTAL MULTIPLIER that never resets during the feature, and that total multiplies the spin's symbol wins. Maximum win: ${maxWin}× your ${unit}.`;
	return {
		mode: key.toUpperCase(),
		costMultiplier: m.cost,
		type: 'buy',
		parent: '',
		children: '',
		maxWin: m.max_win,
		assets: { ...emptyAssets },
		text: {
			title: name,
			get dialog() {
				return pick(
					`Buy direct entry into ${name} FREE SPINS for ${cost}× your bet, at ${rtp} RTP. ${body('bet')}`,
					`Enter ${name} FREE SPINS directly for ${cost}× your amount, at ${rtp} RTP. ${body('amount')}`,
				);
			},
			get description() {
				return pick(`${cost}× BET → ${n} FREE SPINS, ${SHORT[key]}`, `${cost}× AMOUNT → ${n} FREE SPINS, ${SHORT[key]}`);
			},
			get button() {
				return pick(`BUY ${cost}×`, `PLAY ${cost}×`);
			},
			get tickerIdle() {
				return pick('PLACE YOUR BET', 'READY TO PLAY');
			},
			tickerSpin: `${name} IS ON`,
			bannerText: '',
		},
	};
}

export const BUY_MODE_ORDER: BuyKey[] = ['matinee', 'bonus', 'super_bonus', 'gala', 'revue'];
export const BUY_MODE_NAME: Record<BuyKey, string> = {
	matinee: 'MATINEE',
	bonus: 'LATE SHOW',
	super_bonus: 'HEADLINER',
	gala: 'MIDNIGHT GALA',
	revue: 'SHOWSTOPPER',
};

// the two base-spin switches, cheapest first (ModalBuyBonus lists them in this order; turning one on turns the other off)
export type AnteKey = 'ante' | 'ante_vip';
export const ANTE_ORDER: AnteKey[] = ['ante', 'ante_vip'];
export const ANTE_NAME: Record<AnteKey, string> = { ante: 'FRONT ROW', ante_vip: 'VIP BOOTH' };
const ANTE_MORE: Record<AnteKey, string> = { ante: 'more Neon Stars', ante_vip: 'even more Neon Stars than FRONT ROW' };
export const anteDescription = (key: AnteKey) =>
	key === 'ante' ? 'More Neon Stars: a higher chance of FREE SPINS.' : 'Even more Neon Stars: the highest chance of FREE SPINS.';

function anteMode(key: AnteKey): BetModeData {
	const m = config.betModes[key];
	const name = ANTE_NAME[key];
	return {
		mode: key.toUpperCase(),
		costMultiplier: m.cost,
		type: 'activate',
		parent: '',
		children: '',
		maxWin: m.max_win,
		assets: { ...emptyAssets },
		text: {
			title: name,
			get dialog() {
				return pick(
					`${name} costs ${m.cost}× your bet and brings ${ANTE_MORE[key]}, raising the chance to trigger FREE SPINS, at ${pct(m.rtp)} RTP. Wins and big-win levels are still counted on your base bet. ${name} stays on until you turn it off.`,
					`${name} totals ${m.cost}× your amount and brings ${ANTE_MORE[key]}, raising the chance to trigger FREE SPINS, at ${pct(m.rtp)} RTP. Wins are still counted on your base amount. ${name} stays on until you turn it off.`,
				);
			},
			description: anteDescription(key),
			button: 'ACTIVATE',
			betAmountLabel: name,
			tickerIdle: `${name} IS ON`,
			tickerSpin: 'GOOD LUCK',
			bannerText: '',
		},
	};
}
export const buySpins = spins;

export const MEDUSA_GAZE_BET_MODE_META: Record<string, BetModeData> = {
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
				return pick('PLACE YOUR BET', 'READY TO PLAY');
			},
			tickerSpin: 'GOOD LUCK',
			bannerText: '',
		},
	},
	ANTE: anteMode('ante'),
	ANTE_VIP: anteMode('ante_vip'),
	MATINEE: buyMode('matinee', BUY_MODE_NAME.matinee),
	BONUS: buyMode('bonus', BUY_MODE_NAME.bonus),
	SUPER_BONUS: buyMode('super_bonus', BUY_MODE_NAME.super_bonus),
	GALA: buyMode('gala', BUY_MODE_NAME.gala),
	REVUE: buyMode('revue', BUY_MODE_NAME.revue),
};
