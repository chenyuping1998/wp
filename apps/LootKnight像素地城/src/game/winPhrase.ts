/**
 * A line win as one phrase of the music (12-25, 使用者：「音效節奏更對上節拍、有力吸引人」).
 *
 * It is laid out backwards from the amount. In beats, the last reel landing on 0:
 *
 *     0            1.5        2.5    3    3.5    4
 *     slab         CUT ─────▶ hit   hit   hit    AMOUNT (chord, the tags drop)
 *                  the blade  the crescent takes the cells on the eighths (four or five cells: on sixteenths)
 *
 * One bar from the reels to the money, every blow on the grid, the pitch climbing a step a cell. A second paying
 * symbol says the same thing one beat later. Turbo is the same phrase in half the time.
 *
 * The beat comes from musicClock, so the free games and the slash spin get their own tempo; without music the phrase
 * runs at the same pace from wherever it is asked for. Pure: design/check_win_phrase.mjs plays it in plain node.
 */
import { musicClock } from './musicClock.ts';

export type WinPhrase = {
	/** one beat of the phrase, ms: the music's, or half of it in turbo */
	beat: number;
	/** the stroke: the first group's crescents leave the figure's hand. None: nobody strikes, they come in from the left */
	cut?: number;
	/** by paying symbol, in the order they are shown: when each cell is hit, when the amounts drop (performance.now()) */
	groups: { hits: number[]; stamp: number }[];
	/** the last amount */
	end: number;
};

/** the paying symbols in the order they are shown, and the longest line of each (in cells) */
export const lineGroups = (wins: readonly { symbol: string; positions: readonly unknown[] }[]) => {
	const order = [...new Set(wins.map((win) => win.symbol))];
	return { order, cells: order.map((symbol) => Math.max(2, ...wins.filter((win) => win.symbol === symbol).map((win) => win.positions.length))) };
};

/** beats from the stroke to the first amount, and from the last hit to its amount */
const CUT_TO_STAMP = 2.5;
const HIT_TO_STAMP = 0.5;
/** the crescents' way in when nobody threw them, ms */
export const ENTRY_MS = 110;

/** beats from one cell to the next: three cells on eighths, a longer line on sixteenths */
const hopOf = (cells: number) => (cells <= 3 ? 0.5 : 0.25);

export const planWinPhrase = ({
	cells,
	turbo,
	strikeMs,
	stampMs = 0,
}: {
	/** the longest line of each paying symbol, in cells */
	cells: number[];
	turbo: boolean;
	/** the figure's wind-up from the pose it is in now; undefined when nobody strikes */
	strikeMs?: number;
	/** the first amount no sooner than this (a leap that has to land on it) */
	stampMs?: number;
}): WinPhrase => {
	const beat = musicClock.beatMs() * (turbo ? 0.5 : 1);
	const run = (count: number) => ((count - 1) * hopOf(count) + HIT_TO_STAMP) * beat;
	const lead = strikeMs === undefined ? ENTRY_MS + run(cells[0] ?? 3) : strikeMs + CUT_TO_STAMP * beat;
	const first = musicClock.next(Math.max(lead, stampMs), turbo ? 2 : 1);
	// many symbols paying at once follow each other twice as close, or the money would be a long time coming
	const gap = (cells.length > 3 ? 0.5 : 1) * beat;
	const groups = cells.map((count, i) => {
		const stamp = first + i * gap;
		const hop = hopOf(count) * beat;
		return { stamp, hits: Array.from({ length: count }, (_, k) => stamp - HIT_TO_STAMP * beat - (count - 1 - k) * hop) };
	});
	return { beat, cut: strikeMs === undefined ? undefined : first - CUT_TO_STAMP * beat, groups, end: groups.at(-1)?.stamp ?? first };
};
