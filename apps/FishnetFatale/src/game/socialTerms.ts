import { stateUrlDerived } from 'state-shared';

/**
 * Player-facing vocabulary, in the two registers the game has to speak.
 *
 * Social play forbids gambling terminology in copy: nothing may be called a
 * BET, and nothing may PAY. The rules and the pay table are where almost all of
 * it lives, and keeping two copies of that prose is how the two versions drift
 * — one gets an edit, the other does not, and the social build ships a sentence
 * that says "pays" three months later.
 *
 * So the words that differ are named once, here, and the prose is written
 * around them. The rules modal already did this for the bet nouns; this extends
 * it to the pay verbs, which were still hardcoded, and puts both in one place so
 * the pay table can use them too.
 *
 * Read as a function rather than exported as a constant: `social()` comes from
 * the URL, which is not known at module-evaluation time.
 */
export const socialTerms = () => {
	const social = stateUrlDerived.social();
	return {
		social,

		// ── the stake ──
		bet: social ? 'amount' : 'bet', // "your bet" / "your amount"
		totalBet: social ? 'total amount' : 'total bet',
		// what wins and the cap are multiples of: the stake chosen with − and +, before a FRONT ROW or show price
		// (12-13 self-check [24]/[25]: the bar's BET plate shows the price, so "total bet" over-stated them)
		baseBet: social ? 'base amount' : 'base bet',
		betLevel: social ? 'amount level' : 'bet level',
		betLevels: social ? 'amount levels' : 'bet levels',
		betMenu: social ? 'play menu' : 'bet menu',
		betPanel: social ? 'Amount' : 'Bet', // the readout's own label
		betBar: social ? 'control bar' : 'bet bar',
		buy: social ? 'play' : 'buy',
		bought: social ? 'started' : 'bought',

		// ── the return ──
		// "award" carries the same meaning without claiming a payment was made,
		// and it is already the word the free-spin panel uses ("12 AWARDED"), so
		// the social build stays internally consistent rather than inventing a
		// second euphemism.
		pay: social ? 'award' : 'pay',
		pays: social ? 'awards' : 'pays',
		paid: social ? 'awarded' : 'paid',
		paying: social ? 'awarding' : 'paying',
		payout: social ? 'award' : 'payout',
		payValue: social ? 'award value' : 'pay value',
		// The genre name. It needs a social variant like the verbs above: Stake
		// review 2026-11-18 (Dragon Tide) underlined the "pay" in "pay-anywhere" (a
		// hyphenated compound still contains the restricted word, and Stake's list
		// maps pay → win). `scatterPays` is deliberately not used: this game's
		// Scatter is the feature trigger, and calling the win type "scatter pays"
		// next to a symbol called Scatter is the one piece of industry vocabulary
		// players misread.
		payAnywhere: social ? 'win-anywhere' : 'pay-anywhere',
		paylines: social ? 'award lines' : 'paylines',

		// ── titles ──
		payTable: social ? 'win table' : 'pay table',
		payTableTitle: social ? 'WIN TABLE' : 'PAY TABLE',
		payTableLabel: social ? 'Win table' : 'Pay table',
		buyBonusName: social ? 'Play Bonus' : 'Buy Bonus',
		// the price label on a mode ("cost" is restricted in social play)
		costLabel: social ? 'Play for' : 'Cost',
		howSymbolsPay: social ? 'HOW SYMBOLS AWARD' : 'HOW SYMBOLS PAY',
	};
};
