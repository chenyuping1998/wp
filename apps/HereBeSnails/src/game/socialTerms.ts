import { stateUrlDerived } from 'state-shared';

// Social play forbids betting terminology in player-facing copy. The rules page
// and the pay table are where it concentrates, and they describe the same game —
// so the words that differ are named once here and referenced from both, rather
// than each panel keeping its own copy to drift out of sync.
//
// Fix the class, not the instance: certification reads every panel.
//
// Built on demand rather than at module scope: social() reads the page URL,
// which is not available while this module is being evaluated.
//
// The authoritative word list is Stake's own, at
// stake-engine.com/docs/approval-guidelines/jurisdiction-requirements — the page
// is client-rendered, so it has to be read in a browser, not fetched.
// `design/check_social_words.mjs` carries a copy of the table and guards the
// social branch of every pick() below.
export const getSocialTerms = () => {
	const social = stateUrlDerived.social();
	const pick = (normal: string, socialText: string) => (social ? socialText : normal);

	return {
		bet: pick('bet', 'amount'), // "your bet" / "your amount"
		// Max win is a multiple of the BASE bet, not of a feature's entry cost —
		// "total bet" read as the 100x-1000x buy price there.
		baseBet: pick('base bet', 'base amount'),
		betLevels: pick('bet levels', 'amount levels'),
		betMenu: pick('bet menu', 'play menu'),
		bought: pick('bought', 'started'),
		entryVerb: pick('Buy', 'Play'), // sentence-initial, e.g. "Buy for 100x"
		// "cost" is restricted in social play alongside "bet" and "buy"
		cost: pick('cost', 'total'),
		// Must match what the bar button actually says — components-ui-pixi's
		// i18nDerived renders "PLAY BONUS" in social play, so the rules page
		// cannot go on calling it Buy Bonus.
		buyBonusName: pick('Buy Bonus', 'Play Bonus'),

		// The feature-buy menu's own copy. "buy" is restricted, and Stake's named
		// replacement for "buy bonus" is "get bonus" rather than the mechanical
		// "play bonus", so the heading follows that.
		featureMenuTitle: pick('BUY A FEATURE', 'GET A FEATURE'),
		featureMenuLede: pick(
			// no RTP here: the exact figure of every mode is in the rules panel's table, read from the maths config
			'Enter a feature directly, for the multiple of your bet shown on its card.',
			'Enter a feature directly, for the multiple of your amount shown on its card.',
		),
		insufficientForMode: pick('Balance too low for this feature.', 'Balance too low for this feature.'),
		// "WIN TABLE", not "PLAY TABLE". This is one of the two terms Stake names
		// explicitly rather than leaving to the pay→play substitution, and Wild
		// Party shipped the derived guess, passed its own restricted-word guard on
		// it, and had it come back as an open review issue.
		payTableCaps: pick('Pay table', 'Win table'),
		payTableUpper: pick('PAY TABLE', 'WIN TABLE'),
		pays: pick('pays', 'awards'),
		paid: pick('paid', 'awarded'),

		// Stake's approval checklist requires a disclaimer equivalent to
		// "Malfunction voids all pays and plays." — but "pays" is itself
		// restricted, so the exact wording ships in the real-money build and the
		// compliant substitution ships in social.
		disclaimerOpening: pick(
			'Malfunction voids all pays and plays.',
			'Malfunction voids all wins and plays.',
		),
	};
};
