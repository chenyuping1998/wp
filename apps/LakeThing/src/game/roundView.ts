/**
 * What is on the table after any part of a book: the board with the numbers on it, the lake over it, the feature's counters,
 * the money.
 *
 * One pure function, `applyEvent`, and everything that has to know the table uses it: the handlers (through
 * stateGame.view), a resumed round (its events before the recorded one are folded into the snapshot, game/utils.ts), a
 * finished round shown again on the way in (actor.ts), and the check that compares the screen with the book after every
 * event (?lakedebug=1, game/tableCheck.ts). So a round that is resumed or replayed settles on the same table as one that is
 * played from its first event. design/check_replay_order.mjs proves that for every cut of real books, and that it notices
 * when this file is wrong.
 *
 * No runtime imports: plain node loads this file. Book facts used here:
 *   - row 0 is the top row, no padding rows;
 *   - cleared cells leave, the rest of the reel falls, `newSymbols` enter on top, listed from the top down;
 *   - every event that can change the lake says what it is afterwards (`lake`); it is never added up from the board;
 *   - jam changes the numbers ON the board as well: the last hit on a slice says what it is worth in the end. A jar that has
 *     reached one is empty from then on (`spent`); one that has reached none stays as it is;
 *   - `updateTumbleWin` is capped; what comes up in LEAVE IT UP stays up from spin to spin.
 */
type Cell = { name: string; value?: number; spent?: boolean; [key: string]: unknown };
type Event = { index: number; type: string; [key: string]: any };

export type Feature = 'none' | 'hold' | 'big';
export const REELS = 6;
export type RoundView = {
	/** null before the first reveal and after a feature has closed (the main game's own opening board is shown then) */
	board: Cell[][] | null;
	gameType: 'basegame' | 'freegame';
	feature: Feature;
	/** the number over each reel; 0 = nothing up there */
	lake: number[];
	/** TALLER THAN THE DOOR: what the six numbers made after the last spin that is finished; 0 anywhere else */
	product: number;
	/** the lake has moved in this spin already */
	stirred: boolean;
	/** the free spin on the table, from 1 (0 = none yet), and how many there are */
	spin: number;
	spins: number;
	/** what this spin has won so far, never above the cap */
	tumble: number;
	/** the round's total as last settled */
	total: number;
	capped: boolean;
	/** the numbers over the reels make more than is left under the cap: WIN takes less than their tag says, and the tag says why.
	 *  The round ends there */
	over: boolean;
};

/** what one of TALLER THAN THE DOOR's product is worth, in hundredths of the bet (game/segments.ts) */
const PRODUCT_UNIT = 100;
/** 25,000 bets in hundredths; design/check_replay_order.mjs holds it against the maths config */
export const CAP_AMOUNT = 2_500_000;
/** what each of `amounts` still pays, one after the other, when no more than `room` is left under the cap. Together they are
 *  what goes into WIN; one that comes after the cap pays nothing */
export const underCap = (amounts: readonly number[], room: number) =>
	amounts.map((amount, n) => Math.max(0, Math.min(amount, room - amounts.slice(0, n).reduce((sum, before) => sum + before, 0))));

export const stillLake = (): number[] => Array.from({ length: REELS }, () => 0);
/** LEAVE IT UP: it came up earlier and has no bread in this spin (a slice is never worth less than 2) */
export const isQuiet = (view: Pick<RoundView, 'feature' | 'lake'>, reel: number) => view.feature === 'hold' && view.lake[reel] === 1;

export const emptyView = (): RoundView => ({
	board: null, gameType: 'basegame', feature: 'none', lake: stillLake(), product: 0, stirred: false, spin: 0, spins: 0, tumble: 0, total: 0, capped: false, over: false,
});

/** `amount` is more than the round can still pay */
const cut = ({ total, tumble }: RoundView, amount: number) => underCap([amount], CAP_AMOUNT - total - tumble)[0] < amount;

const refill = (view: RoundView, event: Event) => {
	const gone = new Set(event.explodingSymbols.map((cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`));
	return view.board?.map((reel, r) => [...event.newSymbols[r].map((cell: Cell) => ({ ...cell })), ...reel.filter((_, row) => !gone.has(`${r},${row}`))]) ?? null;
};

export const applyEvent = (view: RoundView, event: Event): RoundView => {
	switch (event.type) {
		case 'reveal':
			return { ...view, board: event.board.map((reel: Cell[]) => reel.map((cell) => ({ ...cell }))), gameType: event.gameType, lake: [...event.lake], stirred: false, tumble: 0 };
		case 'updateTumbleWin':
			return { ...view, tumble: event.amount };
		case 'tumbleBoard':
			return { ...view, board: refill(view, event), lake: [...event.lake] };
		case 'lakeStir':
			return { ...view, board: refill(view, event), lake: [...event.lake], stirred: true };
		case 'jamBurst': {
			const board = view.board?.map((reel) => reel.map((cell) => ({ ...cell }))) ?? null;
			// a slice between two jars is hit twice: each hit says what it is worth by then
			for (const jar of event.jars) for (const { reel, row, value } of jar.hits) if (board) board[reel][row].value = value;
			for (const jar of event.jars) if (board && jar.hits.length) board[jar.reel][jar.row].spent = true;
			return { ...view, board, lake: [...event.lake] };
		}
		case 'backsGrow':
			// TALLER THAN THE DOOR: the product is paid at the end of the feature, which comes at once when it reaches the cap
			return { ...view, lake: [...event.lake], product: event.product, over: cut(view, event.product * PRODUCT_UNIT) };
		case 'lakePay':
			return { ...view, over: cut(view, event.amount) };
		case 'wincap':
			return { ...view, capped: true };
		case 'setWin':
			return { ...view, tumble: event.amount };
		case 'setTotalWin':
			return { ...view, total: event.amount, tumble: 0 };
		case 'freeSpinTrigger':
			return { ...view, feature: event.feature, gameType: 'freegame', lake: [...event.lake], product: event.feature === 'big' ? 1 : 0, stirred: false, spin: 0, spins: event.totalFs };
		case 'updateFreeSpin':
			// the last board leaves and its bread with it: in LEAVE IT UP whatever is up stays up and counts 1
			return { ...view, spin: event.amount, spins: event.total, lake: view.feature === 'hold' ? view.lake.map((value) => Math.min(1, value)) : view.lake };
		case 'freeSpinEnd':
			// the result card has closed: the main game's table again
			return { ...emptyView(), total: view.total, capped: view.capped };
		case 'createBonusSnapshot':
			return event.view;
		default:
			return view;
	}
};

export const foldEvents = (events: readonly Event[], from: RoundView = emptyView()): RoundView => events.reduce(applyEvent, from);
