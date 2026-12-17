/**
 * Flat painted cards under the symbols that are not cards themselves (Tan Lines 12-17, house-rules C7; ported from
 * Fishnet Fatale 12-15 / Hypno Monkey 12-09). The person cards and the WILD cards are whole opaque paintings (the
 * woman painted on her own muted card), so they carry their own card. The four lows are bare letters and the Scatter is
 * a starburst: they sit on the dark low card Codex painted (new-games/tan-lines/art/2026-12-17-batch1, cell_low).
 *
 * The card belongs to the cell, not to the symbol's motion: it follows the landing drop and the spin, never the idle
 * sway or an act, so a low's idle moves the letter alone (C7). A winner shows the lit card (the same painting lifted,
 * D8: painted, no code-drawn frame). Always drawn at the person card's footprint (CARD_RATIOS) so the grid lines up
 * whatever size the symbol on it is drawn at (the Scatter is 1.0).
 */
const LOW: readonly [string, string] = ['tlCardLow', 'tlCardLowLit'];
const CARD_KEYS: Record<string, readonly [string, string]> = { L1: LOW, L2: LOW, L3: LOW, L4: LOW, S: LOW };

/** the card texture key for a symbol name, or null (persons, WILD: they are cards) */
export const cardKey = (name: string | undefined, lit = false): string | null => {
	const keys = name ? CARD_KEYS[name] : undefined;
	return keys ? keys[lit ? 1 : 0] : null;
};

/** the card's size as a share of SYMBOL_SIZE: the person card's (constants.ts CARD_RATIOS) */
export const CARD_SHARE = 0.94;
