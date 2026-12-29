/**
 * The painted bursts and the lit cards of the paying cells, one slot per board cell. The cell's own win (SymbolWinAnim)
 * drives its slot; the bursts are drawn together by WinBursts.svelte UNDER every paying card, the cards by WinCards.svelte
 * under the pay lines. Drawn inside each cell, the burst of the cell on the
 * right lay across the card on its left (film 12-22, two K side by side).
 */
export type Burst = {
	size: number;
	alpha: number;
	turn: number;
	/** the cell's painted ground, and how far the ground and its light frame swell with the hit */
	card: string | null;
	swell: number;
	/** the light frame, 0..1 */
	lit: number;
};
export const winBursts = $state<{ cells: Record<string, Burst> }>({ cells: {} });
export const burstId = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;
