/**
 * Board cells whose hand-drawn frame act (symbolFrameAct.ts) is playing right now — reactive, so ReelSymbol can lift
 * such a cell out of the masked board layer for the act (SymbolWrap's `animating`, the layer wins use). H1's lid pops
 * 166 tile px (0.32 of a cell) above its tile: in a top-row cell the board mask would cut it flat at the window edge
 * (the same defect Pickle Panic filmed on 11-19). Symbol.svelte adds a cell when its act starts and removes it when the
 * act ends or is cleared. Copied from Pickle Panic.
 */
import { SvelteSet } from 'svelte/reactivity';

export const liveActCells = new SvelteSet<object>();
