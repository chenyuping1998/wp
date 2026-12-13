import type { BetModeData } from 'state-shared';
import { stateUrlDerived } from 'state-shared';

import config from './config';
import { pearlRules } from './pearlRules';

// Fishnet Fatale ships six math modes (math-sdk fishnet_fatale v1, 2026-12-13): base play; FRONT ROW (math mode
// `ante`, more Starburst Signs; wins and big-win tiers stay on the 1x bet); and four direct buys into FREE SPINS
// that differ in length and chips: MATINEE (10 spins), LATE SHOW (15), HEADLINER (15, about twice the chips) and
// MIDNIGHT GALA (20, every chip ×10 or more). The keys are the math mode names upper-cased.
//
// Every figure is read from `config` (sync_math_config.mjs), never typed in: the dialog is the last thing a player
// reads before spending, so it must not drift from the maths.
//
// Social play cannot use betting terminology anywhere the player can read it — that includes the feature-buy cards,
// their confirmation dialog and the ticker. `pick` chooses at access time rather than at module load: social()
// reads the page URL, which is not available while this module is being evaluated. The text fields below are
// getters for the same reason; they are still plain string properties as far as BetModeData is concerned.
const pick = (normal: string, socialText: string) => (stateUrlDerived.social() ? socialText : normal);

type BuyKey = 'matinee' | 'bonus' | 'super_bonus' | 'gala';
const pct = (rtp: number) => `${(rtp * 100).toFixed(2)}%`;
const spins = (key: BuyKey) => (config as { buySpins: Record<BuyKey, number> }).buySpins[key];
const galaValues = (config as { galaValues: number[] }).galaValues;
const anteCost = config.betModes.ante.cost;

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
};
const SHORT: Record<BuyKey, string> = {
	matinee: 'the shortest show',
	bonus: 'the classic show',
	super_bonus: 'about twice as many chips',
	gala: `every chip ×${Math.min(...galaValues)}+`,
};

function buyMode(key: BuyKey, name: string): BetModeData {
	const m = config.betModes[key];
	const cost = m.cost;
	const rtp = pct(m.rtp);
	const maxWin = m.max_win.toLocaleString('en-US');
	const n = spins(key);
	const body = (unit: string) =>
		`${n} free spins. ${CHIP_LINE[key]}On a spin with a win, every chip on the board joins a TOTAL MULTIPLIER that never resets during the feature, and that total multiplies the spin. Maximum win: ${maxWin}× your ${unit}.`;
	return {
		mode: key.toUpperCase(),
		costMultiplier: cost,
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

export const BUY_MODE_ORDER: BuyKey[] = ['matinee', 'bonus', 'super_bonus', 'gala'];
export const BUY_MODE_NAME: Record<BuyKey, string> = {
	matinee: 'MATINEE',
	bonus: 'LATE SHOW',
	super_bonus: 'HEADLINER',
	gala: 'MIDNIGHT GALA',
};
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
	ANTE: {
		mode: 'ANTE',
		costMultiplier: anteCost,
		type: 'activate',
		parent: '',
		children: '',
		maxWin: config.betModes.ante.max_win,
		assets: { ...emptyAssets },
		text: {
			title: 'FRONT ROW',
			get dialog() {
				return pick(
					`FRONT ROW costs ${anteCost}× your bet and brings more Starburst Signs, raising the chance to trigger FREE SPINS, at ${pct(config.betModes.ante.rtp)} RTP. Wins and big-win levels are still counted on your base bet. FRONT ROW stays on until you turn it off.`,
					`FRONT ROW totals ${anteCost}× your amount and brings more Starburst Signs, raising the chance to trigger FREE SPINS, at ${pct(config.betModes.ante.rtp)} RTP. Wins are still counted on your base amount. FRONT ROW stays on until you turn it off.`,
				);
			},
			description: 'More Starburst Signs: a higher chance of FREE SPINS.',
			button: 'ACTIVATE',
			betAmountLabel: 'FRONT ROW',
			tickerIdle: 'FRONT ROW IS ON',
			tickerSpin: 'GOOD LUCK',
			bannerText: '',
		},
	},
	MATINEE: buyMode('matinee', BUY_MODE_NAME.matinee),
	BONUS: buyMode('bonus', BUY_MODE_NAME.bonus),
	SUPER_BONUS: buyMode('super_bonus', BUY_MODE_NAME.super_bonus),
	GALA: buyMode('gala', BUY_MODE_NAME.gala),
};
