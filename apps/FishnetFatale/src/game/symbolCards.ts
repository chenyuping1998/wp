/**
 * Flat painted cards under the symbols (Fishnet Fatale 12-15, house-rules C7; Stone picked 「照 C7 改」, mock
 * new-games/fishnet-fatale/qa/1215-optimize/盤面簡潔_示意.jpg). The symbols used to be whole tiles: a chrome frame with
 * four rhinestone screws, a coloured panel and the subject, so the idle sway rocked the frame with them and 30 chrome
 * frames competed on the board. Now the subject is drawn alone (art/2026-12-15-board-c7/tools/bare_tiles.py) on a card
 * Codex painted: the four premiums on their own muted colour, the suits and the horseshoe on the dark slate card. The
 * chips and the Scatter (on its own hot-pink plate) have no card.
 *
 * The card belongs to the cell, not to the symbol's motion (ported from Hypno Monkey 12-09 symbolCards.ts): it follows
 * the landing drop and squash and the spin stretch, never the idle sway or a hand-drawn act. A winner shows the lit card
 * (the same painting brighter, D8: painted, no code-drawn frame). Same footprint as the old tile (the symbol's
 * sizeRatios), so the board layout does not move.
 */
const CARD_KEYS: Record<string, readonly [string, string]> = {
	H1: ['fnCardH1', 'fnCardH1Lit'],
	H2: ['fnCardH2', 'fnCardH2Lit'],
	H3: ['fnCardH3', 'fnCardH3Lit'],
	H4: ['fnCardH4', 'fnCardH4Lit'],
	L1: ['fnCardLow', 'fnCardLowLit'],
	L2: ['fnCardLow', 'fnCardLowLit'],
	L3: ['fnCardLow', 'fnCardLowLit'],
	L4: ['fnCardLow', 'fnCardLowLit'],
	L5: ['fnCardLow', 'fnCardLowLit'],
};

/** the card texture key for a symbol name, or null (Scatter, chips, anything unknown) */
export const cardKey = (name: string | undefined, lit = false): string | null => {
	const keys = name ? CARD_KEYS[name] : undefined;
	return keys ? keys[lit ? 1 : 0] : null;
};
