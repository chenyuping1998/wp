/**
 * What is on the table after any part of a book: the board, the five digits, the feature's counters, the money.
 *
 * One pure function, `applyEvent`, and everything that has to know the table uses it: the handlers (through
 * stateGame.view), a resumed round (its events before the recorded one are folded into the snapshot, game/utils.ts), a
 * finished round shown again on the way in (actor.ts), and the check that compares the screen with the book after every
 * event (?hmdebug=1, game/tableCheck.ts). So a round that is resumed or replayed settles on the same board and the same
 * digits as one that is played from its first event. design/check_replay_order.mjs proves that for every cut of real
 * books, and that it notices when this file is wrong.
 *
 * No runtime imports: plain node loads this file. Book facts used here (math: game_calculations.py):
 *   - row 0 is the top row, no padding rows;
 *   - a PADDLE raises its bidder as soon as it is on the table and its cell is WILD from then on;
 *   - rowPush: the bottom row leaves, everything moves down one, `newRow` enters at row 0;
 *   - a reveal closes all five seats, except in WHITE GLOVE SALE, whose one reveal comes after saleStart opened two;
 *   - scatter positions are those of the opening board: after n pushes they are n rows further down.
 */
type Cell = { name: string; [key: string]: unknown };
type Event = { index: number; type: string; [key: string]: any };

export type Feature = 'none' | 'reserve' | 'glove';
export type RoundView = {
	/** null before the first reveal and after a feature has closed (the main game's own opening board is shown then) */
	board: Cell[][] | null;
	/** 0 = that bidder's paddle is not up */
	digits: number[];
	gameType: 'basegame' | 'freegame';
	feature: Feature;
	/** how far the opening board has moved down */
	pushes: number;
	/** cells of the opening board that hold a scatter */
	scatters: { reel: number; row: number }[];
	/** the lowest digit a paddle can still show, what it started from, and the paddles counted towards the next one */
	reserve: number;
	reserveStart: number;
	reserveCount: number;
	reserveTarget: number;
	/** winning lines counted in WHITE GLOVE SALE */
	saleCount: number;
	saleTarget: number;
	/** 1-based free spin on the table, and how many there are */
	spin: number;
	spins: number;
	/** line wins of the spin (or the sale) so far, before the multiplier */
	tumble: number;
	/** the round's total as last settled */
	total: number;
	/** the last event was a win: a push that follows it is a paid one */
	justWon: boolean;
	capped: boolean;
};

const REELS = 5;
const closed = () => Array.from({ length: REELS }, () => 0);

export const emptyView = (): RoundView => ({
	board: null, digits: closed(), gameType: 'basegame', feature: 'none', pushes: 0, scatters: [],
	reserve: 1, reserveStart: 1, reserveCount: 0, reserveTarget: 5, saleCount: 0, saleTarget: 20,
	spin: 0, spins: 0, tumble: 0, total: 0, justWon: false, capped: false,
});

/** The multiplier: the open digits from reel 1 up to the first closed seat. Length 0 = there is none. */
export const readBid = (digits: readonly number[]) => {
	let length = 0;
	let value = 0;
	while (length < digits.length && digits[length] > 0) value = value * 10 + digits[length++];
	return { length, value };
};

export const applyEvent = (view: RoundView, event: Event): RoundView => {
	switch (event.type) {
		case 'reveal': {
			const board: Cell[][] = event.board.map((reel: Cell[]) => reel.map((cell) => ({ ...cell })));
			return {
				...view,
				board,
				gameType: event.gameType,
				digits: view.feature === 'glove' ? view.digits : closed(),
				pushes: 0,
				scatters: board.flatMap((reel, r) => reel.flatMap((cell, row) => (cell.name === 'S' ? [{ reel: r, row }] : []))),
				tumble: 0,
				justWon: false,
			};
		}
		case 'paddleRaise': {
			const board = view.board?.map((reel) => [...reel]) ?? null;
			if (board) for (const paddle of event.paddles) board[paddle.reel][paddle.row] = { name: 'W', wild: true };
			return { ...view, board, digits: [...event.digits] };
		}
		case 'winInfo':
			return { ...view, justWon: true };
		case 'updateTumbleWin':
			return { ...view, tumble: event.amount };
		case 'rowPush':
			return {
				...view,
				board: view.board?.map((reel, r) => [{ ...event.newRow[r] }, ...reel.slice(0, -1)]) ?? null,
				pushes: view.pushes + 1,
				justWon: false,
			};
		case 'swanCall':
			return { ...view, digits: [...event.digits] };
		case 'setTotalWin':
			return { ...view, total: event.amount, tumble: 0 };
		case 'wincap':
			return { ...view, capped: true };
		case 'freeSpinTrigger':
			return {
				...view,
				feature: event.feature === 'glove' ? 'glove' : 'reserve',
				gameType: 'freegame',
				digits: closed(), // the bidders of the spin that started it have been paid and sat down
				reserve: event.reserveStart ?? 1,
				reserveStart: event.reserveStart ?? 1,
				reserveCount: 0,
				saleCount: 0,
				spin: 0,
				spins: event.totalFs,
			};
		case 'updateFreeSpin':
			return { ...view, spin: event.amount + 1, spins: event.total };
		case 'freeSpinRetrigger':
			return { ...view, spins: event.totalFs };
		case 'reserveCount':
			return { ...view, reserveCount: event.count, reserveTarget: event.target };
		case 'reserveUp':
			return { ...view, reserve: event.reserve, reserveCount: event.count, reserveTarget: event.target };
		case 'saleStart':
			return { ...view, digits: [...event.digits], saleCount: 0, saleTarget: event.target, reserveStart: event.reserveStart };
		case 'saleCount':
			return { ...view, saleCount: event.count, saleTarget: event.target };
		case 'freeSpinEnd':
			// the result card has closed: the main game's table, everybody's paddle down
			return { ...view, board: null, feature: 'none', gameType: 'basegame', digits: closed(), scatters: [], pushes: 0 };
		case 'createBonusSnapshot':
			return event.view;
		default:
			return view;
	}
};

export const foldEvents = (events: readonly Event[], from: RoundView = emptyView()): RoundView => events.reduce(applyEvent, from);

/** where the opening board's cells are now; cells that have left the board are dropped */
export const cellsNow = (cells: readonly { reel: number; row: number }[], pushes: number, rows = 4) =>
	cells.map((cell) => ({ reel: cell.reel, row: cell.row + pushes })).filter((cell) => cell.row < rows);
