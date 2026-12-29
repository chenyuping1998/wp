/**
 * What lies under the pictures of the paying cells, one slot per board cell: the ground, the painted burst, the frame. The cell's own win (SymbolWinAnim) fills its slot; WinBursts.svelte draws all of one kind before
 * the next. Drawn cell by cell, the ground on the right cut off a blade that swung over it.
 */
export type Burst = { size: number; alpha: number; turn: number };
/** `lit` 0 to 1: the light on it, and how much of the frame is there */
export type Ground = { card: string; lit: number };
export const winBursts = $state<{ cells: Record<string, Burst>; grounds: Record<string, Ground> }>({ cells: {}, grounds: {} });
export const burstId = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;
