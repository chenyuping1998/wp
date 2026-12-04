import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
import { stateBet } from 'state-shared';

// Money is always formatted against this locale, never the interface language.
// See numberToCurrencyString for why.
const CURRENCY_LOCALE = 'en-US';

// Every currency is displayed the way Stake's RGS documentation lists it
// (stake-engine.com/docs/rgs, "Supported Currencies"): its own display symbol,
// before or after the amount as the table says.
//
// Stake review, 2026-10-04 (Deadwood Express): "Please ensure that either
// currency abbreviations are displayed for all currencies or currency symbols
// are displayed for all currencies, rather than mixing the two formats" —
// Intl at en-US had a symbol for USD/EUR but fell back to the ISO code for RUB,
// UGX, XOF and many others, so one game showed "$1.00" and "RUB 1.00". The
// table below is the platform's own, so every currency now shows its symbol.
// "XEC, XSC, XGC must have their Display Currency, regardless if the
// abbreviation is used by other": XGC → GC, XSC → SC, XEC → SC (yes, both SC).
//
// `decimals` is the currency's standard precision. It is NOT what the game
// displays: Stake review, 2026-10-14 (Capo Nostra): "The Balance and Bet values
// should always be displayed with two decimal places" — so ¥/₩/Rp/USh no longer
// drop to whole numbers and KD/JD/BD no longer show three. Every amount is shown
// to 2 (see numberToCurrencyString); the field is kept as the platform's table.
// Copied row for row from the docs' table (studio.engine.io/docs/rgs, "Supported
// currencies", read 2026-11-17): symbol exactly as the Symbol column, position
// as the Example column. Stake review of Wild Alchemy, 2026-11-17: "make sure
// every currency in the game is displayed using the abbreviation or currency
// display provided" — the old table showed EGP as the Arabic "ج.م" (docs: EGP,
// after the amount), DKK as "KR" (docs: kr), and lacked AUD … XCD, the crypto
// rows, XRC and WRW. Re-read the docs and replace the table whole; never patch
// single rows from memory.
//
// `crypto` rows keep their own precision (BTC 0.000123 must not read 0.00);
// fiat Balance/Bet stay at exactly 2 (Capo Nostra review 2026-10-14).
type CurrencyMeta = { symbol: string; decimals: number; symbolAfter?: boolean; crypto?: boolean };
const CURRENCY_META: Record<string, CurrencyMeta> = {
	USD: { symbol: '$', decimals: 2 },
	CAD: { symbol: 'CA$', decimals: 2 },
	JPY: { symbol: '¥', decimals: 0 },
	EUR: { symbol: '€', decimals: 2 },
	RUB: { symbol: '₽', decimals: 2 },
	CNY: { symbol: 'CN¥', decimals: 2 },
	PHP: { symbol: '₱', decimals: 2 },
	INR: { symbol: '₹', decimals: 2 },
	IDR: { symbol: 'Rp', decimals: 0 },
	KRW: { symbol: '₩', decimals: 0 },
	BRL: { symbol: 'R$', decimals: 2 },
	MXN: { symbol: 'MX$', decimals: 2 },
	DKK: { symbol: 'kr', decimals: 2, symbolAfter: true },
	PLN: { symbol: 'zł', decimals: 2, symbolAfter: true },
	VND: { symbol: '₫', decimals: 0, symbolAfter: true },
	TRY: { symbol: '₺', decimals: 2 },
	CLP: { symbol: 'CLP', decimals: 0, symbolAfter: true },
	ARS: { symbol: 'ARS', decimals: 2, symbolAfter: true },
	PEN: { symbol: 'S/', decimals: 2 },
	NGN: { symbol: '₦', decimals: 2 },
	SAR: { symbol: 'SAR', decimals: 2, symbolAfter: true },
	ILS: { symbol: '₪', decimals: 2 },
	AED: { symbol: 'AED', decimals: 2, symbolAfter: true },
	TWD: { symbol: 'NT$', decimals: 2 },
	NOK: { symbol: 'kr', decimals: 2, symbolAfter: true },
	KWD: { symbol: 'KD', decimals: 3 },
	JOD: { symbol: 'JD', decimals: 3 },
	CRC: { symbol: '₡', decimals: 2 },
	TND: { symbol: 'TND', decimals: 3, symbolAfter: true },
	SGD: { symbol: 'SG$', decimals: 2 },
	MYR: { symbol: 'RM', decimals: 2 },
	OMR: { symbol: 'OMR', decimals: 3, symbolAfter: true },
	QAR: { symbol: 'QAR', decimals: 2, symbolAfter: true },
	BHD: { symbol: 'BD', decimals: 3 },
	PKR: { symbol: '₨', decimals: 2 },
	EGP: { symbol: 'EGP', decimals: 2, symbolAfter: true },
	NZD: { symbol: 'NZ$', decimals: 2 },
	BOB: { symbol: 'Bs', decimals: 2 },
	GHS: { symbol: 'GH₵', decimals: 2 },
	KES: { symbol: 'KSh', decimals: 2 },
	MAD: { symbol: 'MAD', decimals: 2, symbolAfter: true },
	BAM: { symbol: 'KM', decimals: 2 },
	ISK: { symbol: 'kr', decimals: 0, symbolAfter: true },
	TZS: { symbol: 'TSh', decimals: 2 },
	UGX: { symbol: 'USh', decimals: 0 },
	XOF: { symbol: 'CFA', decimals: 0, symbolAfter: true },
	AUD: { symbol: 'A$', decimals: 2 },
	BWP: { symbol: 'P', decimals: 2 },
	GEL: { symbol: '₾', decimals: 2 },
	HNL: { symbol: 'L', decimals: 2 },
	JMD: { symbol: 'J$', decimals: 2 },
	KGS: { symbol: 'KGS', decimals: 2, symbolAfter: true },
	MZN: { symbol: 'MZN', decimals: 2, symbolAfter: true },
	PGK: { symbol: 'K', decimals: 2 },
	TMT: { symbol: 'TMT', decimals: 2, symbolAfter: true },
	TTD: { symbol: 'TT$', decimals: 2 },
	UAH: { symbol: '₴', decimals: 2 },
	XCD: { symbol: 'EC$', decimals: 2 },
	APE: { symbol: 'APE', decimals: 4, symbolAfter: true, crypto: true },
	BCH: { symbol: 'BCH', decimals: 6, symbolAfter: true, crypto: true },
	BNB: { symbol: 'BNB', decimals: 6, symbolAfter: true, crypto: true },
	BTC: { symbol: 'BTC', decimals: 6, symbolAfter: true, crypto: true },
	BUSD: { symbol: 'BUSD', decimals: 2, symbolAfter: true, crypto: true },
	CRO: { symbol: 'CRO', decimals: 4, symbolAfter: true, crypto: true },
	DAI: { symbol: 'DAI', decimals: 2, symbolAfter: true, crypto: true },
	DOGE: { symbol: 'DOGE', decimals: 4, symbolAfter: true, crypto: true },
	EOS: { symbol: 'EOS', decimals: 4, symbolAfter: true, crypto: true },
	ETH: { symbol: 'ETH', decimals: 6, symbolAfter: true, crypto: true },
	LINK: { symbol: 'LINK', decimals: 4, symbolAfter: true, crypto: true },
	LTC: { symbol: 'LTC', decimals: 6, symbolAfter: true, crypto: true },
	POL: { symbol: 'POL', decimals: 4, symbolAfter: true, crypto: true },
	SAND: { symbol: 'SAND', decimals: 4, symbolAfter: true, crypto: true },
	SHIB: { symbol: 'SHIB', decimals: 0, symbolAfter: true, crypto: true },
	SOL: { symbol: 'SOL', decimals: 6, symbolAfter: true, crypto: true },
	TRUMP: { symbol: 'TRUMP', decimals: 4, symbolAfter: true, crypto: true },
	TRX: { symbol: 'TRX', decimals: 4, symbolAfter: true, crypto: true },
	UNI: { symbol: 'UNI', decimals: 4, symbolAfter: true, crypto: true },
	USDC: { symbol: 'USDC', decimals: 2, symbolAfter: true, crypto: true },
	USDT: { symbol: 'USDT', decimals: 2, symbolAfter: true, crypto: true },
	XRP: { symbol: 'XRP', decimals: 4, symbolAfter: true, crypto: true },
	XGC: { symbol: 'GC', decimals: 2, symbolAfter: true },
	XSC: { symbol: 'SC', decimals: 2, symbolAfter: true },
	XEC: { symbol: 'SC', decimals: 2, symbolAfter: true },
	XRC: { symbol: 'SC', decimals: 2, symbolAfter: true },
	WRW: { symbol: 'SC', decimals: 2, symbolAfter: true },
};

// A currency the table does not list shows its code after the amount — the
// docs' own fallback.
const currencyMeta = (currency: string): CurrencyMeta =>
	CURRENCY_META[currency.toUpperCase()] ?? { symbol: currency, decimals: 2, symbolAfter: true };

// bookEventAmount: is the amount or win numbers in the events of books, e.g. the amount in setTotalWin bookEvent
// {
// 	"index": 3,
// 	"type": "setTotalWin",
// 	"amount": 100
// },
// if betting on $1,   100 bookEventAmount equals to $1.    betAmountMultiplier is (100 / BOOK_AMOUNT_MULTIPLIER =) 1
// if betting on $1,    50 bookEventAmount equals to $0.5.  betAmountMultiplier is ( 50 / BOOK_AMOUNT_MULTIPLIER =) 0.5
// if betting on $0.5, 100 bookEventAmount equals to $0.5.  betAmountMultiplier is (100 / BOOK_AMOUNT_MULTIPLIER =) 1
// if betting on $0.5,  50 bookEventAmount equals to $0.25. betAmountMultiplier is ( 50 / BOOK_AMOUNT_MULTIPLIER =) 0.5

export const bookEventAmountToBetAmountMultiplier = (bookEventAmount: number) =>
	bookEventAmount / BOOK_AMOUNT_MULTIPLIER;

export const bookEventAmountToNormalisedAmount = (bookEventAmount: number) => {
	const betAmountMultiplier = bookEventAmountToBetAmountMultiplier(bookEventAmount);
	return stateBet.wageredBetAmount * betAmountMultiplier;
};

export const numberToFloat = (value: number) => Number.parseFloat(`${value}`);

// Stakes and balances are money the player handed over or holds, and those are
// always shown to 2 decimals. Win amounts are not: a payout of 2000 book units on
// a $0.01 stake is $0.002, and at 2 decimals that renders as "$0.00" — the win
// vanishes from the UI and no longer matches the JSON the server sent. Wins
// therefore allow up to 4 decimals.
//
// `maximumFractionDigits` is a maximum, not a fixed width: with a minimum of 2 a
// small win reads "$0.002" and a large one still reads "$331.60", rather than
// padding everything to "$331.6000".
// Smallest number of decimals (never below `minimum`) that still represents
// the value exactly at `maximumFractionDigits`.
const decimalsNeeded = (value: number, maximumFractionDigits: number, minimum = 2) => {
	const target = Number(value.toFixed(maximumFractionDigits));
	for (let digits = minimum; digits < maximumFractionDigits; digits++) {
		if (Number(value.toFixed(digits)) === target) return digits;
	}
	return Math.max(minimum, maximumFractionDigits);
};

export const numberToCurrencyString = (value: number, maximumFractionDigits = 2) => {
	const meta = currencyMeta(stateBet.currency);
	const amount = numberToFloat(value);

	// Two decimals is the floor for every currency, and for a stake or balance
	// (`maximumFractionDigits` = 2) it is also the ceiling, so Balance and Bet
	// always read exactly two places — Stake review 2026-10-14, see CURRENCY_META.
	// A win may run past it up to `maximumFractionDigits` so a sub-cent payout
	// still matches the server's JSON.
	const digits = decimalsNeeded(
		amount,
		Math.max(2, maximumFractionDigits, meta.crypto ? meta.decimals : 0),
		2,
	);

	// Grouping only — formatted against a fixed locale, NOT the interface
	// language, so switching the game to French does not turn "$1,000.00" into
	// "1 000,00 $US". The symbol is placed by hand from the table above.
	const number = new Intl.NumberFormat(CURRENCY_LOCALE, {
		minimumFractionDigits: digits,
		maximumFractionDigits: digits,
	}).format(Math.abs(amount));
	const sign = amount < 0 && number.replace(/[^1-9]/g, '') !== '' ? '-' : '';

	return meta.symbolAfter ? `${sign}${number} ${meta.symbol}` : `${sign}${meta.symbol}${number}`;
};

// Book-event amounts are win figures — setTotalWin, prize values, the count-up on
// the win plaques — so these get the 4-decimal treatment. Stakes and balances go
// through numberToCurrencyString directly and stay at 2.
export const WIN_MAX_FRACTION_DIGITS = 4;

export const bookEventAmountToCurrencyString = (bookEventAmount: number) => {
	const normalisedAmount = bookEventAmountToNormalisedAmount(bookEventAmount);
	return numberToCurrencyString(normalisedAmount, WIN_MAX_FRACTION_DIGITS);
};

/**
 * One frame of a count-up, given the amount it is counting TO.
 *
 * The 4-decimal allowance exists so a tiny win still matches the server's JSON
 * instead of collapsing to "$0.00". Applied per frame it does something nobody
 * wants: a big-win plaque counting to $33.00 passes through values like 1.299
 * and 7.4213, so the headline number grows and loses decimal places as it
 * climbs. Observed on the BIG WIN plaque reading "$1.299".
 *
 * The precision a win needs is a property of the win, not of whatever the tween
 * happens to be showing — so it is decided once from the final amount and held
 * for every frame. A $33.00 win counts in 2 decimals throughout; a $0.002 win
 * still gets its 4, so nothing certification asked for is given up.
 *
 * A separate function rather than a change to the one above: that one is used by
 * the other games in this repo, and a shared change has to default to the old
 * behaviour.
 */
export const bookEventAmountToCountUpString = (
	bookEventAmount: number,
	finalBookEventAmount: number,
) => {
	const finalAmount = bookEventAmountToNormalisedAmount(finalBookEventAmount);
	const digits = decimalsNeeded(finalAmount, WIN_MAX_FRACTION_DIGITS);
	return numberToCurrencyString(bookEventAmountToNormalisedAmount(bookEventAmount), digits);
};
