import { stateUrlDerived } from 'state-shared';
import { copy } from './copy';

/**
 * Social play (?social=true) forbids betting words in anything the player can
 * read (house rule E5, design/check_social_words.mjs). The words that differ
 * between the two builds are named once here and referenced by the rules page,
 * the pay table and the buy menu, so the two builds cannot drift apart.
 *
 * Built on demand: social() reads the page URL, which does not exist while this
 * module is evaluated.
 */
export const pick = (normal: string, socialText: string) => (stateUrlDerived.social() ? socialText : normal);

/** the three buys' player-facing names (Stone 2026-11-27) */
export const MODE_NAMES = {
	BUY_COIN: 'Assay Spin',
	BONUS: 'Vault Bonus',
	BONUS_PLUS: 'Grand Vault',
} as const;

export const getSocialTerms = () => ({
	bet: pick(copy('bet'), copy('amount')),
	totalBet: pick(copy('totalBet'), copy('totalAmount')),
	buy: pick(copy('buy'), copy('play')),
	entryVerb: pick(copy('buyAction'), copy('playAction')),
	cost: pick(copy('cost'), copy('total')),
	buyBonusName: pick(copy('buyBonus'), copy('playBonus')),
	payTableUpper: pick(copy('payTable'), copy('winTable')),
	pays: pick(copy('pays'), copy('awards')),
	paysStart: pick(copy('paysStart'), copy('awardsStart')),
	/** a lines game: the lines are "lines" in both builds ("payline" is restricted) */
	lines: copy('lines'),
	linesDirection: pick(
		copy('lineDirection'),
		copy('lineDirectionSocial'),
	),
});
