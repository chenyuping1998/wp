import type { BetModeData } from 'state-shared';
import { stateUrlDerived } from 'state-shared';


import config from './config';
import { stateGame } from './stateGame.svelte';
import { HOSTESS_FEATURE, HOSTESS_NAME } from './hostessPlay.svelte';

// Ink Vixens (2027-01-01 math): seven plays, each played as the chosen hostess's maths mode (base_sable /
// base_ruby ...; game/hostessPlay.svelte.ts turns the logical key into that name for the request only). The keys
// here are the LOGICAL ones the shared bar and menus use, plus the hostess-suffixed names as aliases, because a
// resumed or replayed round arrives with the maths name and stateBet looks the meta up by whatever is set.
//
// Social play cannot use betting terminology anywhere the player can read it —
// that includes the feature cards, their confirmation dialog and the ticker.
// `pick` chooses at access time rather than at module load: social() reads the
// page URL, which is not available while this module is being evaluated.
const pick = (normal: string, socialText: string) =>
	stateUrlDerived.social() ? socialText : normal;

const emptyAssets = {
	icon: '',
	volatility: '',
	button: '',
	dialogImage: '',
	dialogVolatility: '',
};

const MAX_WIN = '10,000×';
export type ModeMath = {
	cost: number;
	max_win: number;
	rtp: number;
	spins?: number;
	startPanels?: number;
};
type Modes = Record<string, ModeMath>;
const modes = config.betModes as Modes;
const who = () => stateGame.hostess;
const name = () => HOSTESS_NAME[who()];
const mathMode = (kind: string) => modes[`${kind}_${who()}`];
const word = (bet: string) => pick(bet, bet === 'bet' ? 'amount' : bet);

/** her move in the base game, in one sentence */
const baseMove = () =>
	who() === 'sable'
		? 'draws one unbroken line through 2 to 4 neighbouring cells and every cell it crosses turns WILD'
		: 'recolors 1 or 2 low symbols across the whole board, and every one of them becomes the same high symbol';
/** her free spins, in one sentence */
const freeMove = () =>
	who() === 'sable'
		? `Sable draws her WILD line on every spin: ${config.freeNeedleLength[0]} cells long at first, up to ${config.freeNeedleLength.at(-1)} as panels are finished`
		: 'Ruby recolors a low symbol into a high symbol on every spin, and each finished panel recolors one low symbol for the rest of the feature';
const pieceRule = `Every winning line inks one segment of the back piece: ${config.panelLines} segments finish a panel, and all ${config.panels} panels make the Masterpiece, which multiplies every later line win by ${config.masterpiece}×`;

const activation = (a: {
	mode: string;
	kind: string;
	title: string;
	dialog: () => string;
	short: () => string;
}): BetModeData => ({
	mode: a.mode,
	costMultiplier: modes[`${a.kind}_sable`].cost, // the same for both hostesses
	type: 'activate',
	parent: '',
	children: '',
	maxWin: 10000,
	assets: { ...emptyAssets },
	text: {
		title: a.title,
		get dialog() {
			return a.dialog();
		},
		get description() {
			return pick(`${mathMode(a.kind).cost}× BET → ${a.short()}`, `${mathMode(a.kind).cost}× AMOUNT → ${a.short()}`);
		},
		button: 'ACTIVATE',
		betAmountLabel: a.title,
		tickerIdle: `${a.title} IS ACTIVE`,
		tickerSpin: 'GOOD LUCK',
		bannerText: '',
	},
});

export const BUY_TIERS = [
	{ key: 'BONUS', kind: 'bonus', label: 'Free Spins' },
	{ key: 'BONUS300', kind: 'bonus300', label: 'Half Sleeve Free Spins' },
	{ key: 'BONUS500', kind: 'bonus500', label: 'Full Sleeve Free Spins' },
] as const;

/** the one line on a Free Spins card that is different from the tier below it */
export const buyEnhancement = (mode: ModeMath | undefined): string =>
	mode?.startPanels ? `Starts with ${mode.startPanels} of ${config.panels} panels finished.` : '';

const buyMode = ({ key, kind, label }: (typeof BUY_TIERS)[number]): BetModeData => ({
	mode: key,
	costMultiplier: modes[`${kind}_sable`].cost,
	type: 'buy',
	parent: '',
	children: '',
	maxWin: modes[`${kind}_sable`].max_win,
	assets: { ...emptyAssets },
	text: {
		get title() {
			return key === 'BONUS' ? pick('BUY FREE SPINS', 'FREE SPINS') : label;
		},
		get dialog() {
			const mode = mathMode(kind);
			return `Enter ${name()}'s Free Spins (${HOSTESS_FEATURE[who()]}) for ${mode.cost}× your ${word('bet')}. This option starts directly with a fixed award of ${mode.spins} Free Spins. No Scatters are required. RTP ${(mode.rtp * 100).toFixed(2)}%. ${buyEnhancement(mode)} ${freeMove()}. ${pieceRule}. Maximum win: ${MAX_WIN} your ${word('bet')}.`;
		},
		get description() {
			const mode = mathMode(kind);
			return `${mode.cost}× ${word('bet').toUpperCase()} · ${mode.spins} FREE SPINS`;
		},
		get button() { return `${pick('BUY', 'PLAY')} ${mathMode(kind).cost}×`; },
		get tickerIdle() { return pick('PLACE YOUR BET', 'READY TO PLAY'); },
		tickerSpin: 'FREE SPINS ACTIVATED',
		bannerText: '',
	},
});

const META: Record<string, BetModeData> = {
	BASE: {
		mode: 'BASE',
		costMultiplier: 1,
		type: 'default',
		parent: '',
		children: '',
		maxWin: 10000,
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

	...Object.fromEntries(BUY_TIERS.map((tier) => [tier.key, buyMode(tier)])),

	INK5: activation({
		mode: 'INK5',
		kind: 'ink5',
		title: 'FRESH INK SPIN',
		dialog: () =>
			`For 5× your ${word('bet')} per spin, ${name()} acts on EVERY base game spin: she ${baseMove()}. Free Spins and the Second Pass Respin can still happen as usual. Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => `${name()} acts on every spin`,
	}),
	INK10: activation({
		mode: 'INK10',
		kind: 'ink10',
		title: 'DEEP INK SPIN',
		dialog: () =>
			`For 10× your ${word('bet')} per spin, ${name()} acts on EVERY base game spin and every spin has at least one winning line: she ${baseMove()}. Free Spins and the Second Pass Respin can still happen as usual. Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => `${name()} acts and every spin has a winning line`,
	}),
	BOOST: activation({
		mode: 'BOOST',
		kind: 'boost',
		title: 'STENCIL BOOST',
		dialog: () =>
			`For 1.5× your ${word('bet')} per spin, Scatters land more often: the Second Pass Respin and ${name()}'s Free Spins come about twice as often (Free Spins about once every 115 spins on average instead of about once every 220). Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => 'Scatters and Free Spins about twice as often',
	}),
};

// The maths names resolve to the same entries (a resumed or replayed round sets them, and the key holds one from
// onNewGameStart until the round plays). NOT enumerable: the menus list Object.values of the meta, and an alias
// listed would be the same card three times.
for (const key of Object.keys(META)) {
	for (const h of ['SABLE', 'RUBY']) {
		Object.defineProperty(META, `${key}_${h}`, { value: META[key], enumerable: false });
	}
}

export const GO_BANANAS_BET_MODE_META: Record<string, BetModeData> = META;
