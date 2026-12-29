import type { BetModeData } from 'state-shared';
import { stateUrlDerived } from 'state-shared';

import { base } from '$app/paths';

import config from './config';
import { gameText } from './i18nText';

// Static Shift ships three math modes: base play and two free-spin buys. The
// keys here are the math mode names uppercased — stateBet looks them up with
// activeBetModeKey.toUpperCase(). The shared library ships a template default
// (ANTE / SUPER ANTE / …) with no backing math here, so we override the shared
// meta with exactly what the math supports.
//
// WHAT THE TWO BUYS DIFFER BY
//
// SUPERBONUS opens with the Relay meter already at its first rung — four
// Relays counted and every collection doubled — and that is the only thing it
// changes: same spin count, same reels. Priced at 150x because that is what the
// head start measured at (SPEC.md §9), not the 300x first proposed.
//
// Social play cannot use betting terminology anywhere the player can read it —
// that includes the feature cards, their confirmation dialog and the ticker.
// `pick` chooses at access time rather than at module load: social() reads the
// page URL, which is not available while this module is being evaluated.
//
// The text fields below are getters for the same reason; they are still plain
// string properties as far as BetModeData is concerned.
const pick = (normal: string, socialText: string) =>
	stateUrlDerived.social() ? socialText : normal;

// The buy menu and its confirm follow the player's language (12-29); English keeps the sentences below word for word.
const english = () => stateUrlDerived.lang() === 'en';
const buyDialog = (key: 'bonus' | 'superbonus') => {
	const mode = config.betModes[key];
	const summary =
		key === 'bonus'
			? gameText('ssBuySumSpins', { n: mode.spins, rungs: config.banditMeter.thresholds.join('\u00a0/\u00a0'), add: config.banditMeter.spinsAdded })
			: gameText('ssBuySumSuper', { n: mode.spins, rung: config.banditMeter.thresholds[0], mult: config.banditMeter.mults[1] });
	return gameText('ssBuyDialog', {
		title: gameText(key === 'bonus' ? 'freeSpins' : 'ssSuperSpins'),
		cost: mode.cost,
		rtp: `${(mode.rtp * 100).toFixed(2)}%`,
		summary,
		max: mode.max_win.toLocaleString('en-US'),
	});
};

const emptyAssets = {
	icon: '',
	volatility: '',
	button: '',
	dialogImage: '',
	dialogVolatility: '',
};

// The buy modal's card art. A DOM <img> src, not a pixi asset key — the cards
// are HTML, not canvas.
const cardArt = (name: string) => `${base}/assets/sprites/staticShiftUi/card_${name}.png`;

const MAX_WIN = '10,000×';
// from the synced math config, never typed: it was a literal '96%' and would
// have gone on saying so after the RTP moved
// per mode: base is lowest and each buy sits a little higher (house rule), so
// a feature's copy quotes its own figure, never base play's
const rtpOf = (key: 'bonus' | 'superbonus') => `${(config.betModes[key].rtp * 100).toFixed(2)}%`;
const meter = config.banditMeter;
const firstRung = meter.thresholds[0];
const firstMult = meter.mults[1];

export const STATIC_SHIFT_BET_MODE_META: Record<string, BetModeData> = {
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

	BONUS: {
		mode: 'BONUS',
		costMultiplier: config.betModes.bonus.cost,
		type: 'buy',
		parent: '',
		children: '',
		maxWin: config.betModes.bonus.max_win,
		assets: { ...emptyAssets, dialogImage: cardArt('bonus') },
		text: {
			get title() {
				return pick(english() ? 'BUY FREE SPINS' : gameText('freeSpins'), 'FREE SPINS');
			},
			get dialog() {
				return pick(
					!english() ? buyDialog('bonus') : `Buy direct entry into ${config.betModes.bonus.spins} FREE SPINS for ${config.betModes.bonus.cost}× your bet, at ${rtpOf('bonus')} RTP. Every Relay that lands takes every Signal Pack on the board, and at ${meter.thresholds.join(', ').replace(/, (\d+)$/, ' and $1')} Relays ${meter.spinsAdded} spins are added and the collect multiplier rises. Maximum win: ${MAX_WIN} your bet.`,
					`Enter ${config.betModes.bonus.spins} FREE SPINS directly for ${config.betModes.bonus.cost}× your amount, at ${rtpOf('bonus')} RTP. Every Relay that lands takes every Signal Pack on the board, and at ${meter.thresholds.join(', ').replace(/, (\d+)$/, ' and $1')} Relays ${meter.spinsAdded} spins are added and the collect multiplier rises. Maximum win: ${MAX_WIN} your amount.`,
				);
			},
			get description() {
				return pick(
					`${config.betModes.bonus.cost}× BET → ${config.betModes.bonus.spins} FREE SPINS, Relay meter starts empty`,
					`${config.betModes.bonus.cost}× AMOUNT → ${config.betModes.bonus.spins} FREE SPINS, Relay meter starts empty`,
				);
			},
			get button() {
				return pick(gameText('ssBuyButton', { cost: config.betModes.bonus.cost }), `PLAY ${config.betModes.bonus.cost}×`);
			},
			get tickerIdle() {
				return pick('PLACE YOUR BET', 'READY TO PLAY');
			},
			get tickerSpin() {
				return pick('BONUS BUY ACTIVATED', 'BONUS ACTIVATED');
			},
			bannerText: '',
		},
	},

	SUPERBONUS: {
		mode: 'SUPERBONUS',
		costMultiplier: config.betModes.superbonus.cost,
		type: 'buy',
		parent: '',
		children: '',
		maxWin: config.betModes.superbonus.max_win,
		assets: { ...emptyAssets, dialogImage: cardArt('superbonus') },
		text: {
			get title() {
				return pick(english() ? 'BUY SUPER FREE SPINS' : gameText('ssSuperSpins'), 'SUPER FREE SPINS');
			},
			get dialog() {
				return pick(
					!english() ? buyDialog('superbonus') : `Buy entry into ${config.betModes.superbonus.spins} FREE SPINS for ${config.betModes.superbonus.cost}× your bet, at ${rtpOf('superbonus')} RTP. The Relay meter opens at ${firstRung}, so every collection is already ×${firstMult} from the first spin. Maximum win: ${MAX_WIN} your bet.`,
					`Enter ${config.betModes.superbonus.spins} FREE SPINS for ${config.betModes.superbonus.cost}× your amount, at ${rtpOf('superbonus')} RTP. The Relay meter opens at ${firstRung}, so every collection is already ×${firstMult} from the first spin. Maximum win: ${MAX_WIN} your amount.`,
				);
			},
			get description() {
				return pick(
					`${config.betModes.superbonus.cost}× BET → ${config.betModes.superbonus.spins} FREE SPINS, collections start at ×${firstMult}`,
					`${config.betModes.superbonus.cost}× AMOUNT → ${config.betModes.superbonus.spins} FREE SPINS, collections start at ×${firstMult}`,
				);
			},
			get button() {
				return pick(gameText('ssBuyButton', { cost: config.betModes.superbonus.cost }), `PLAY ${config.betModes.superbonus.cost}×`);
			},
			get tickerIdle() {
				return pick('PLACE YOUR BET', 'READY TO PLAY');
			},
			get tickerSpin() {
				return pick('SUPER BONUS BUY ACTIVATED', 'SUPER BONUS ACTIVATED');
			},
			bannerText: '',
		},
	},
};
