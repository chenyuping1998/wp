/**
 * Circus cards under the symbols (12-09 overhaul, style frame A approved by Stone): every totem sits on a
 * card in its cell, the Scatter (on its own sunburst plate) and a watch cell do not. H1–H5 share the cream
 * card with the red band; L1–L4 each have their own field colour (gold, red, teal, violet) and a cream suit
 * shape on it. A winner shows the lit card (D8: painted parts, no code-drawn frame).
 *
 * The card belongs to the cell, not to the totem's motion: it follows the landing drop and squash and the
 * spin stretch, but not the idle sway or the drawn act, so a totem acting on it reads as a thing on a card.
 * Every place a totem texture is drawn on the board takes its card from here (SymbolSprite, SymbolWinAnim).
 */
import { SYMBOL_SIZE } from './constants';

/** card side in board units (the cell is SYMBOL_SIZE): a thin gap shows the backing between cards */
export const CARD_SIZE = SYMBOL_SIZE * 0.96;

const CARD_KEYS: Record<string, readonly [string, string]> = {
	H1: ['mgCardHigh', 'mgCardHighLit'],
	H2: ['mgCardHigh', 'mgCardHighLit'],
	H3: ['mgCardHigh', 'mgCardHighLit'],
	H4: ['mgCardHigh', 'mgCardHighLit'],
	H5: ['mgCardHigh', 'mgCardHighLit'],
	L1: ['mgCardL1', 'mgCardL1Lit'],
	L2: ['mgCardL2', 'mgCardL2Lit'],
	L3: ['mgCardL3', 'mgCardL3Lit'],
	L4: ['mgCardL4', 'mgCardL4Lit'],
};

/** the card texture key for a symbol name, or null (Scatter, anything unknown) */
export const cardKey = (name: string | undefined, lit = false): string | null => {
	const keys = name ? CARD_KEYS[name] : undefined;
	return keys ? keys[lit ? 1 : 0] : null;
};

/** the board backing between the cards */
export const BOARD_BACKING = 0x2e1c2e;
