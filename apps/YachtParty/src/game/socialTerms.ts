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

/** the modes' player-facing names (SPEC: Buy FREE GAME, Buy BONUS, EXTRA BET) */
export const MODE_NAMES = {
	BUY_FG: 'Free Game',
	BUY_BONUS: 'Bonus',
	BUY_FG_DELUXE: 'Deluxe Free Game',
	ANTE: 'Extra Bet',
} as const;
/** a mode's name as the player reads it: social play never shows "bet" (EXTRA BET -> EXTRA PLAY) */
export const modeName = (key: keyof typeof MODE_NAMES) => (key === 'ANTE' ? pick('Extra Bet', 'Extra Play') : MODE_NAMES[key]);
/**
 * A mode's name in the player's language: the same words as the buy card's tag, the intro cards and the EXTRA BET
 * switch. 12-06: the buy card's title was the English MODE_NAMES under a translated tag (FREE GAME under
 * フリーゲーム, BONUS under БОНУС); the replay card, the rules' mode table and the bet bar's ticker were English too.
 */
export const modeLabel = (key: keyof typeof MODE_NAMES) =>
	key === 'ANTE' ? getSocialTerms().extraBet : copy(key === 'BUY_FG' ? 'freeGameTag' : key === 'BUY_FG_DELUXE' ? 'deluxeTag' : 'bonusTag');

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
	/** the EXTRA BET switch's title in the buy menu */
	extraBet: pick(copy('extraBet'), copy('extraPlay')),
	lines: copy('lines'),
	linesDirection: pick(
		copy('lineDirection'),
		copy('lineDirectionSocial'),
	),
});
