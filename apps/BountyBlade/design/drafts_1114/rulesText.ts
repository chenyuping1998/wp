import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
import config from './config';
import { FEATURE_RULES } from './featureRules';

type Terms = ReturnType<typeof getSocialTerms>;
export type GameText = {
	wild: string;
	lightTitle: string;
	light: readonly [string, string];
	beamsTitle: string;
	beams: string;
	scatter: (n: number) => string;
	tiers: readonly [string, string];
	ladderTitle: string;
	retrigger: string;
	symbols: Record<string, string>;
	ptSpecial: string;
	ptFoot: (max: string) => string;
};

/**
 * Bounty Blade's game-specific rules copy (SPEC §1), in English for every
 * language until the translation pass (HANDOFF.md, 2026-11-14): a short correct
 * text beats a translated description of another game. Every figure comes from
 * config (pays, lines, max win) or FEATURE_RULES (feature numbers).
 */
const SYMBOL_NAMES: Record<string, string> = {
	H1: 'Oni Mask',
	H2: 'Straw Hat',
	H3: 'Sake',
	H4: 'Onigiri',
	H5: 'Koban',
	L1: 'A',
	L2: 'K',
	L3: 'Q',
	L4: 'J',
	W: 'WILD',
	FIRE: 'VOLLEY',
	VS: 'DUEL',
	KILL: 'SLASH',
	S: 'Bounty — Scatter',
};

export const gameRulesText = (_lang: RulesLang, T: Terms, _social: boolean): GameText => {
	const R = FEATURE_RULES;
	const mults = R.multipliers;
	const wild5 = (config.symbols.W.paytable?.[0] as Record<string, number> | undefined)?.['5'] ?? 10;
	return {
		wild: `WILD substitutes for every symbol except the bounty scatter; five WILDs on a line pay ${wild5}× the ${T.bet}. WILD never lands by itself: a VOLLEY throws it, and every expanded VOLLEY, DUEL or SLASH reel counts as five WILD cells carrying its multiplier.`,
		lightTitle: 'VOLLEY',
		light: [
			`A VOLLEY always expands to its whole reel, takes a multiplier from ×${mults[0]} to ×${mults[mults.length - 1]} and throws 1 to ${R.maxThrows} knives at cells on other reels; every cell hit turns WILD.`,
			`A winning line is multiplied by the SUM of the multipliers of the expanded reels inside its winning run (×1 when it crosses none). Example: ×10 on reel 1 and ×5 on reel 4 give ×15 to a line of four or five, ×10 to a line of three.`,
		],
		beamsTitle: 'DUEL',
		beams: `A DUEL expands only when a winning line reaches its reel: two swordsmen face off, one strikes, and the reel becomes WILD with the winner's multiplier. The other multiplier shown is for show only. A DUEL no winning line reaches stays a single symbol.`,
		scatter: () =>
			`${R.triggerScatters} bounty scatters award BOUNTY HUNT, ${R.superTriggerScatters} award SUPER BOUNTY HUNT, each with ${R.freeSpins} free spins. Scatters pay nothing themselves.`,
		tiers: [
			`On a free spin ${2} scatters add ${R.retrigger[2]} spins and ${3} scatters add ${R.retrigger[3]}.`,
			`No DUELs and no scatters. Every WILD a VOLLEY lands fills the meter; every ${R.slashStep} unlock a SLASH SPIN and add ${R.slashSpins} spins.`,
		],
		ladderTitle: 'SLASH SPIN',
		retrigger: `A SLASH SPIN is one extra spin that costs no free spin and lands only SLASH symbols: ${R.firstSlashKills} on the first, one more on each next one. A SLASH expands like a DUEL when a winning line reaches it and adds its multiplier. At most ${R.maxSlashSpins} SLASH SPINS per feature; later WILDs still fill the meter.`,
		symbols: SYMBOL_NAMES,
		ptSpecial: '',
		ptFoot: (max) => `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`,
	};
};
