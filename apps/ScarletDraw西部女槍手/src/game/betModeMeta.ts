import type { BetModeData } from 'state-shared';
import { stateUrlDerived } from 'state-shared';


import config from './config';
import { stateGame } from './stateGame.svelte';
import { HOSTESS_FEATURE, HOSTESS_NAME } from './hostessPlay.svelte';

// Scarlet Draw (2027-01-01 math): seven plays, each played as the chosen hostess's maths mode (base_scarlett /
// base_delilah ...; game/hostessPlay.svelte.ts turns the logical key into that name for the request only). The keys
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
	startMultiplier?: number;
};
type Modes = Record<string, ModeMath>;
const modes = config.betModes as Modes;
const who = () => stateGame.hostess;
const name = () => HOSTESS_NAME[who()];
const mathMode = (kind: string) => modes[`${kind}_${who()}`];
const word = (bet: string) => pick(bet, bet === 'bet' ? 'amount' : bet);

/** how she collects, in one sentence */
const collectRule = () =>
	who() === 'scarlett'
		? `a Wild on the reels collects every bounty poster, and Scarlett's Quick Draw multiplies the total by ${config.drawValues.join('×, ')}×`
		: `a Wild on the reels collects every bounty poster; Delilah then holds her cell while every other cell spins once more, and collects again`;
/** her own move in the base game, in one sentence */
const hostessMove = (rich = false) => {
	const { min, max } = (rich ? config.richActPosters : config.actPosters)[who()];
	return `she nails up ${min} to ${max} ${rich ? 'richer ' : ''}bounty posters, lands as a Wild and collects them`;
};
const cylinderRule = `Every ${config.chambers} posters collected fill the cylinder and raise the collect multiplier one step (${config.collectLevels.join('×, ')}×) from the next collect`;

const activation = (a: {
	mode: string;
	kind: string;
	title: string;
	dialog: () => string;
	short: () => string;
}): BetModeData => ({
	mode: a.mode,
	costMultiplier: modes[`${a.kind}_scarlett`].cost, // the same for both hostesses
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
	{ key: 'BONUS300', kind: 'bonus300', label: 'Outlaw Free Spins' },
	{ key: 'BONUS500', kind: 'bonus500', label: 'Legend Free Spins' },
] as const;

/** the one line on a Free Spins card that is different from the tier below it */
export const buyEnhancement = (mode: ModeMath | undefined): string =>
	(mode?.startMultiplier ?? 1) > 1 ? `The collect multiplier starts at ${mode?.startMultiplier}×.` : '';

const buyMode = ({ key, kind, label }: (typeof BUY_TIERS)[number]): BetModeData => ({
	mode: key,
	costMultiplier: modes[`${kind}_scarlett`].cost,
	type: 'buy',
	parent: '',
	children: '',
	maxWin: modes[`${kind}_scarlett`].max_win,
	assets: { ...emptyAssets },
	text: {
		get title() {
			return key === 'BONUS' ? pick('BUY FREE SPINS', 'FREE SPINS') : label;
		},
		get dialog() {
			const mode = mathMode(kind);
			return `Enter ${name()}'s Free Spins (${HOSTESS_FEATURE[who()]}) for ${mode.cost}× your ${word('bet')}. This option starts directly with a fixed award of ${mode.spins} Free Spins. No Scatters are required. RTP ${(mode.rtp * 100).toFixed(2)}%. ${buyEnhancement(mode)} In this feature ${collectRule()}. ${cylinderRule}. Maximum win: ${MAX_WIN} your ${word('bet')}.`;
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

	DUEL5: activation({
		mode: 'DUEL5',
		kind: 'duel5',
		title: 'DUEL SPIN',
		dialog: () =>
			`For 5× your ${word('bet')} per spin, ${name()} acts on EVERY base game spin: ${hostessMove()}. As always, ${collectRule()}. Free Spins and the High Noon Respin can still happen as usual. Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => `${name()} collects bounties on every spin`,
	}),
	DUEL10: activation({
		mode: 'DUEL10',
		kind: 'duel10',
		title: 'SHOWDOWN SPIN',
		dialog: () =>
			`For 10× your ${word('bet')} per spin, ${name()} acts on EVERY base game spin: ${hostessMove(true)}. As always, ${collectRule()}. Free Spins and the High Noon Respin can still happen as usual. Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => `${name()} collects richer bounties on every spin`,
	}),
	BOOST: activation({
		mode: 'BOOST',
		kind: 'boost',
		title: 'HIGH NOON BOOST',
		dialog: () =>
			`For 1.5× your ${word('bet')} per spin, Scatters land more often: the High Noon Respin and ${name()}'s Free Spins come about twice as often (Free Spins about once every 115 spins on average instead of about once every 240). Stays active until switched off. Maximum win: ${MAX_WIN} your ${word('bet')}.`,
		short: () => 'Scatters and Free Spins about twice as often',
	}),
};

// The maths names resolve to the same entries (a resumed or replayed round sets them, and the key holds one from
// onNewGameStart until the round plays). NOT enumerable: the menus list Object.values of the meta, and an alias
// listed would be the same card three times.
for (const key of Object.keys(META)) {
	for (const h of ['SCARLETT', 'DELILAH']) {
		Object.defineProperty(META, `${key}_${h}`, { value: META[key], enumerable: false });
	}
}

export const GO_BANANAS_BET_MODE_META: Record<string, BetModeData> = META;
