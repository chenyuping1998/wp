/**
 * The lake over the board, as numbers: which reels belong together and what they pay (SPEC 4.2.5).
 *
 * One number for each reel: 0 = nothing has come up there. Reels side by side that are up belong to one segment; a reel
 * that is not up cuts it. Alone, a segment is a log and pays a tenth of its number; two or more are one creature and pay
 * the product. In LEAVE IT UP a reel that came up earlier and has no bread now counts 1 and still joins its neighbours, but
 * a segment without any bread in this spin pays nothing at all.
 *
 * Whole numbers only: `amount` is in the books' units, 100 = 1x the bet. The game never pays by this file: what is paid
 * comes from the book (`lakePay`), and design/check_segments.mjs holds the two against each other. No imports: plain node
 * loads it.
 */
export type Segment = { from: number; to: number; values: number[]; product: number; amount: number };
/** what floats over one reel. A creature is read from the left: tail, back, head */
export type LakePart = 'none' | 'log' | 'tail' | 'back' | 'head';

/** book units a log's number is worth: 0.1x the bet */
export const LOG_UNIT = 10;
/** book units a product is worth: 1x the bet */
export const PRODUCT_UNIT = 100;

/** the runs of reels that are up, left to right */
export const runsOf = (numbers: readonly number[]) => {
	const runs: { from: number; to: number }[] = [];
	numbers.forEach((number, reel) => {
		if (number <= 0) return;
		const last = runs.at(-1);
		if (last && last.to === reel - 1) last.to = reel;
		else runs.push({ from: reel, to: reel });
	});
	return runs;
};

/** `bread[reel]`: bread lies there in THIS spin. Left out: wherever there is a number (the main game, TALLER THAN THE DOOR) */
export const segmentsOf = (numbers: readonly number[], bread: readonly boolean[] = numbers.map((number) => number > 0)): Segment[] =>
	runsOf(numbers).map(({ from, to }) => {
		const values = numbers.slice(from, to + 1);
		const product = values.reduce((all, value) => all * value, 1);
		const fed = bread.slice(from, to + 1).some(Boolean);
		return { from, to, values, product, amount: !fed ? 0 : from === to ? product * LOG_UNIT : product * PRODUCT_UNIT };
	});

export const partsOf = (numbers: readonly number[]): LakePart[] => {
	const parts: LakePart[] = numbers.map(() => 'none');
	for (const { from, to } of runsOf(numbers)) {
		for (let reel = from; reel <= to; reel++) parts[reel] = from === to ? 'log' : reel === from ? 'tail' : reel === to ? 'head' : 'back';
	}
	return parts;
};

/** reels that are down with both neighbours up: where the lake moves */
export const gapsOf = (numbers: readonly number[]) =>
	numbers.flatMap((number, reel) => (number <= 0 && reel > 0 && reel < numbers.length - 1 && numbers[reel - 1] > 0 && numbers[reel + 1] > 0 ? [reel] : []));
