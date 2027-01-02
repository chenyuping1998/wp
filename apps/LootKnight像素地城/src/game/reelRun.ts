import { BOARD_ART_DOT, SYMBOL_SIZE, SYMBOL_WIDTH } from './constants';

/**
 * A strip in motion is drawn, not blurred (design/build_reel_smear.py, fx/reel/reel_run): every symbol has two drawings of
 * itself falling. Which one follows the strip's real speed (ReelMotion.svelte), and a symbol gets it by context.
 */
export type RunLevel = 0 | 1 | 2;
export type ReelRun = { readonly level: RunLevel };
export const REEL_RUN = Symbol('reel run');

/** `sweep`: how far the strip falls while the shutter is open (utils-slots createSprayReelBlur), board units */
export const runLevel = (sweep: number): RunLevel => (sweep > SYMBOL_SIZE * 0.05 ? 2 : sweep > SYMBOL_SIZE * 0.017 ? 1 : 0);

export const runDrawing = (name: string, level: RunLevel) => `run${level}_${name}`;
/** its canvas: the cell, and 28 dots above and below it for the frayed ends */
export const RUN_SIZE = { width: SYMBOL_WIDTH, height: 98 * BOARD_ART_DOT };
