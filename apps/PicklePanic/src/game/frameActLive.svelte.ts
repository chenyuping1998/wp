/**
 * Board cells whose hand-drawn frame act (symbolFrameAct.ts) is playing right now — reactive, so ReelSymbol can lift
 * such a cell out of the masked board layer for the act (SymbolWrap's `animating`, the layer wins use). Several acts
 * leave the 512 px art square (H1's burger pops 112 px up, H3's rings 224 px, P's lid 58 px): in a top-row cell the
 * board mask cut them flat at the window edge (filmed 11-19). Symbol.svelte adds a cell when its act starts and
 * removes it when the act ends or is cleared.
 */
import { SvelteSet } from 'svelte/reactivity';

export const liveActCells = new SvelteSet<object>();
