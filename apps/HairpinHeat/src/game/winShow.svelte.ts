/**
 * One win show (12-03 review: "The line and symbol win animations lack polish").
 *
 * Front v10 lit a winning cell when the line's runner crossed its reel and let it go 970 ms later, on its own
 * clock. Board.svelte also REPLACED `winningCells` with each reel's cells as the runner reached that reel, so a
 * cell lit on reel 1 that finished its hold was no longer in the list: it stood down (opaque dark tint) while
 * reels 3-5 were still lit, and the whole board only came back when the last reel finished — winners went dark
 * one by one, then everything snapped back at once, with the lines and plates left on the bright board
 * (filmed: new-games/hairpin-heat/qa/review-1203/診斷_1203.jpg row 2).
 *
 * Now a show owns its cells together: WinLines registers every winning cell of the show up front, lights each in
 * the runner's wake, and sets ONE release time once every cell is lit. Every cell of the show eases out at that
 * moment (SymbolWinAnim), the board's dim comes off as the last one resolves (Board.svelte), and the lines and
 * plates fade out with them (WinLines).
 */
export const cellKeyOf = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;

export const winShow = $state({
	/** bumped by every show (a fresh volley or an idle replay) and when a show's fade-out ends */
	id: 0,
	/** cells of the current show; emptied by a hide and when the show ends, so a later win outside a show (the
	 *  scatter celebration) never inherits a past release time */
	cells: new Set<string>(),
	/** performance.now() at which every cell of the show lets go; Infinity until all are lit */
	releaseAt: Infinity,
	/** performance.now() until which the show is known to hold (its lines growing, its amounts read): a lit cell
	 *  only starts a beat hop that ends before this, so no cell is caught mid-hop by the release (12-21) */
	holdUntil: 0,
});

/** release ease of a lit cell: scale back to rest, the gold frame and the lit card fade out */
export const WIN_RELEASE_MS = 220;
/** a cell lit last still plays its drawn act to the end (633 ms) before the show lets go */
export const WIN_MIN_LIT_MS = 760;
