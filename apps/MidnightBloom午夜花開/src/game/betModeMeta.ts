import type { BetModeData } from 'state-shared';
import { stateUrlDerived } from 'state-shared';


import config from './config';
import { stateGame } from './stateGame.svelte';
import { HOSTESS_FEATURE, HOSTESS_NAME } from './hostessPlay.svelte';

// Midnight Bloom (2026-12-20 math): seven plays, each played as the chosen hostess's maths mode (base_vesper /
// base_isolde ...; game/hostessPlay.svelte.ts turns the logical key into that name for the request only). The keys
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
	startingWilds?: number;
	vineSpreadInterval?: number;
	minPotionDrops?: number;
};
type Modes = Record<string, ModeMath>;
const modes = config.betModes as Modes;
const who = () => stateGame.hostess;
const name = () => HOSTESS_NAME[who()];
const mathMode = (kind: string) => modes[`${kind}_${who()}`];
const word = (bet: string) => pick(bet, bet === 'bet' ? 'amount' : bet);

/** the hostess's own move, in one sentence (base game) */
const hostessMove = () =>
	who() === 'vesper'
		? 'Vesper grows 1 or 2 vines up from the bottom of the reels; every cell a vine reaches turns WILD'
		: 'Isolde splashes 2 to 4 Potions of 2×, 3× or 5× onto the reels; a winning line adds up the Potions on its winning symbols and multiplies its win by the total';
/** the hostess's free spins, in one sentence */
const featureRule = () =>
	who() === 'vesper'
		? `every WILD that lands sticks for the rest of the feature, and before each spin every sticky WILD grows a vine into one neighbouring cell, which becomes a sticky WILD too (up to ${config.stickyLimit})`
		: `every Potion that lands stays on its cell for the rest of the feature and adds onto any Potion already there (up to ${config.potionLimit}× a cell); a winning line multiplies its win by the sum of the Potions on its winning symbols`;

const activation = (a: {
	mode: string;
	kind: string;
	title: string;
	dialog: () => string;
	short: () => string;
}): BetModeData => ({
	mode: a.mode,
	costMultiplier: modes[`${a.kind}_vesper`].cost, // the same for both hostesses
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
	{ key: 'BONUS300', kind: 'bonus300', label: 'Grand Free Spins' },
	{ key: 'BONUS500', kind: 'bonus500', label: 'Royal Free Spins' },
] as const;

export const buyEnhancement = (mode: ModeMath | undefined): string => {
	if (mode?.startingWilds) return `Start with ${mode.startingWilds} sticky Wilds. Vines spread to at most one neighbouring cell every ${mode.vineSpreadInterval} spins.`;
	if (mode?.minPotionDrops) return `At least ${mode.minPotionDrops} Potions land every spin.`;
	return '';
};

const buyMode = ({ key, kind, label }: (typeof BUY_TIERS)[number]): BetModeData => ({
	mode: key,
	costMultiplier: modes[`${kind}_vesper`].cost,
	type: 'buy',
	parent: '',
	children: '',
	maxWin: modes[`${kind}_vesper`].max_win,
	assets: { ...emptyAssets },
	text: {
		get title() {
			return key === 'BONUS' ? pick('BUY FREE SPINS', 'FREE SPINS') : label;
		},
		get dialog() {
			const mode = mathMode(kind);
			const enhancement = buyEnhancement(mode);
			const rules = mode.startingWilds
				? `${enhancement} Wilds that land stick for the feature, up to ${config.stickyLimit} sticky Wilds.`
				: `In this feature ${featureRule()}.${enhancement ? ` ${enhancement}` : ''}`;
			return `Enter ${name()}'s ${HOSTESS_FEATURE[who()]} for ${mode.cost}× your ${word('bet')}. This option starts directly with a fixed award of ${mode.spins} Free Spins. No Scatters are required. RTP ${(mode.rtp * 100).toFixed(2)}%. ${rules} Maximum win: ${MAX_WIN} your ${word('bet')}.`;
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

	HOSTESS5: activation({
		mode: 'HOSTESS5',
		kind: 'hostess5',
		title: 'HOSTESS SPIN',
		dialog: () =>
			`For 5× your ${word('bet')} per spin, ${name()} acts on EVERY base game spin: ${hostessMove()}. Free Spins and the Moon Respin can still happen as usual. Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => `${name()} acts on every spin`,
	}),
	HOSTESS10: activation({
		mode: 'HOSTESS10',
		kind: 'hostess10',
		title: 'HOSTESS SURE WIN',
		dialog: () =>
			`For 10× your ${word('bet')} per spin, ${name()} acts on EVERY base game spin and every spin lands at least one line win: ${hostessMove()}. Free Spins and the Moon Respin can still happen as usual. Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => `${name()} acts and a line win, every spin`,
	}),
	BOOST: activation({
		mode: 'BOOST',
		kind: 'boost',
		title: 'MOON BOOST',
		dialog: () =>
			`For 1.5× your ${word('bet')} per spin, Scatters land more often: the Moon Respin and ${name()}'s Free Spins come about twice as often (Free Spins about once every 90 spins on average instead of about once every 180). Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => 'Scatters and Free Spins about twice as often',
	}),
};

// The maths names resolve to the same entries (a resumed or replayed round sets them, and the key holds one from
// onNewGameStart until the round plays). NOT enumerable: the menus list Object.values of the meta, and an alias
// listed would be the same card three times.
for (const key of Object.keys(META)) {
	for (const h of ['VESPER', 'ISOLDE']) {
		Object.defineProperty(META, `${key}_${h}`, { value: META[key], enumerable: false });
	}
}

export const GO_BANANAS_BET_MODE_META: Record<string, BetModeData> = META;
