/**
 * Board cells whose hand-drawn frame act (symbolFrameAct.ts) is playing right now. Reactive, so ReelSymbol can lift
 * such a cell out of the masked board layer for the act (SymbolWrap `animating`, the layer wins use). Two acts leave the
 * 512 px art square (H1's crown springs up 30 art px, H5's banana stretches up 38): in a top-row
 * cell the board mask would cut them flat at the window edge (Pickle Panic, filmed 11-19). Symbol.svelte adds a cell
 * when its act starts and removes it when the act ends or is cleared; clearAllActs() callers clear the whole set.
 */
import { SvelteSet } from 'svelte/reactivity';

export const liveActCells = new SvelteSet<object>();
