/**
 * The painted bursts of the paying cells, one slot per board cell. The cell's own win (SymbolWinAnim) drives its slot; they
 * are drawn together by WinBursts.svelte UNDER every paying card. Drawn inside each cell, the burst of the cell on the
 * right lay across the card on its left (film 12-22, two K side by side).
 */
export type Burst = { size: number; alpha: number; turn: number };
export const winBursts = $state<{ cells: Record<string, Burst> }>({ cells: {} });
export const burstId = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;
