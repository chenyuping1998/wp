/**
 * What lies under the pictures of the paying cells, one slot per board cell: one outline round the whole group in the ink of
 * its beast, then the grounds. The cell's own win (SymbolWinAnim) fills its slot; WinBursts.svelte draws all of one kind
 * before the next. Drawn cell by cell, the ground on the right cut off a blade that swung over it.
 */
/** `lit` 0 to 1: the light on it, and how far the outline has opened */
export type Ground = { card: string; ink: number; lit: number };
export const winBursts = $state<{ grounds: Record<string, Ground> }>({ grounds: {} });
export const burstId = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;
