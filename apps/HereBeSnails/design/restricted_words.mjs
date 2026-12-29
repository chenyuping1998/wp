// restricted phrase -> what to write instead (the reader's help, not the check). Whole words only, so every inflection is
// listed: "pays" is not found by "pay".
export const RESTRICTED = {
	'win feature': 'play feature',
	'pay out': 'win / won',
	'paid out': 'won',
	'pays out': 'won',
	'place your bets': 'come and play',
	'at the cost of': 'for',
	'cost of': 'can be played for',
	'buy bonus': 'get bonus',
	'bonus buy': 'bonus / feature',
	'total bet': 'total play',
	stake: 'play amount',
	betting: 'playing',
	bet: 'play',
	bets: 'plays',
	rebet: 'respin',
	cash: 'coins',
	payer: 'winner',
	pay: 'win',
	pays: 'wins',
	paid: 'won',
	money: 'coins',
	buy: 'play',
	bought: 'instantly triggered',
	purchase: 'play',
	credit: 'balance',
	gamble: 'play',
	wager: 'play',
	deposit: 'get coins',
	withdraw: 'redeem',
	currency: 'token',
	fund: 'balance',
	funds: 'balance',
	// not in the published table, but the same family and already flagged in
	// review prose
	cost: 'total',
	payout: 'win',
	payline: 'playline',
	paylines: 'playlines',
	paytable: 'play table',
	// THE OTHER FORMS OF THE SAME WORDS (2026-10-04). The match is whole-word, so
	// the table above never saw "buys": Boat's rules said "what a dearer round
	// buys is more crates" in both modes and certification flagged it with this
	// guard green. Every restricted verb/noun needs its inflections listed.
	buys: 'plays',
	buying: 'playing',
	purchases: 'plays',
	purchased: 'played',
	purchasing: 'playing',
	costs: 'totals',
	costing: 'totalling',
	paying: 'winning',
	payouts: 'wins',
	bettor: 'player',
	stakes: 'play amounts',
	staked: 'played',
	wagers: 'plays',
	wagered: 'played',
	wagering: 'playing',
	gambling: 'playing',
	deposits: 'get coins',
	withdrawal: 'redemption',
	credits: 'balance',
	// same roots, never written on a card
	buyer: 'player',
	buyers: 'players',
	prepaid: 'ready',
	withdrawn: 'left',
	withdraws: 'leaves',
	cashier: 'shop',
	gambler: 'player',
	gamblers: 'players',
	deposited: 'added',
};

// longest first so "total bet" is reported rather than the bare "bet" inside it. A hyphen is a word boundary: the "pay" of
// "pay-anywhere" counts.
const terms = Object.keys(RESTRICTED).sort((a, b) => b.length - a.length);
export const restricted = new RegExp(`(?<!\\w)(${terms.map((term) => term.replace(/ /g, '\\s+')).join('|')})(?!\\w)`, 'gi');
