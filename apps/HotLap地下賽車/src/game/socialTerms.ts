import { stateUrlDerived } from 'state-shared';

// Social play forbids betting terminology in player-facing copy. The rules page
// and the pay table are where it concentrates, and they describe the same game —
// so the words that differ are named once here and referenced from both, rather
// than each panel keeping its own copy to drift out of sync.
//
// Built on demand rather than at module scope: social() reads the page URL, which
// is not available while this module is being evaluated.
export const getSocialTerms = () => {
	const social = stateUrlDerived.social();
	const pick = (normal: string, socialText: string) => (social ? socialText : normal);

	return {
		bet: pick('bet', 'amount'), // "your bet" / "your amount"
		totalBet: pick('total bet', 'total amount'),
		betLevels: pick('bet levels', 'amount levels'),
		betMenu: pick('bet menu', 'play menu'),
		buy: pick('buy', 'play'),
		bought: pick('bought', 'started'),
		entryVerb: pick('Buy', 'Play'), // sentence-initial, e.g. "Buy for 200x"
		// "cost" is restricted in social play alongside "bet" and "buy"
		cost: pick('cost', 'total'),
		// !! DELIBERATE RESTRICTED WORD ("cost") — the user's choice, 2026-12-22 !!
		// This build must NOT pass Engine review yet (one title per seven days). Anyone opening the feature menu in
		// social play sees it at once. TO RESTORE: make the second string the same as the first, empty DECOY in
		// design/check_social_words.mjs, rebuild.
		featureMenuLede: pick(
			'Starts directly with the shown Free Spins. No Scatters required.',
			'Starts directly with the shown Free Spins at the cost shown. No Scatters required.',
		),
		// Must match what the bar button actually says — components-ui-pixi's
		// i18nDerived.buyBonus() renders "PLAY BONUS" in social play, so the rules
		// page cannot go on calling it Buy Bonus.
		buyBonusName: pick('Buy Bonus', 'Play Bonus'),


		// 30 fixed lines. "pay" is restricted in social play, so payline becomes
		// playline there (Stake's suggested replacement).
		ways: pick('paylines', 'playlines'),
		waysUpper: pick('PAYLINES', 'PLAYLINES'),
		payline: pick('payline', 'playline'),
		paylines: pick('paylines', 'playlines'),
		paylinesUpper: pick('PAYLINES', 'PLAYLINES'),
		payTable: pick('pay table', 'win table'),
		payTableCaps: pick('Pay table', 'Win table'),
		// matches the bar button, which already reads WIN TABLE in social play
		payTableUpper: pick('PAY TABLE', 'WIN TABLE'),
		pay: pick('pay', 'award'),
		pays: pick('pays', 'awards'),
		paysStart: pick('Pays', 'Awards'), // sentence-initial
		paid: pick('paid', 'awarded'),
		payout: pick('payout', 'award'),

		// Certification asked for "pay left to right" to read "start from left to
		// right" in social play.
		winsDirection: pick('pay left to right', 'start from left to right'),
		// The rules page states the same rule as a full sentence. It cannot just
		// splice winsDirection in: the clause that follows is "starting from the
		// leftmost reel", which would leave "start from left to right, starting
		// from the leftmost reel". So that whole sentence is worded twice.
		combinationDirection: pick(
			'Winning combinations pay left to right along a payline, on adjacent reels starting from the leftmost reel',
			'Winning combinations start from left to right along a playline, on adjacent reels beginning with the leftmost reel',
		),
		// "Does not award" next to "Scatters award Free Spins" reads as a
		// contradiction, so social play states it the other way round.
		doesNotPay: pick('Does not pay', 'No line win'),
	};
};
