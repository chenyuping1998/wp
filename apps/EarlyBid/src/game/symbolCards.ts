/**
 * The painted cell a symbol stands on. Flat colour, no rim (house rule C7): the letters step back into the dark of the board,
 * every premium has a muted ground of its own, and WILD, PADDLE and the catalogue the strongest three.
 */
const LOW = 'swCellLow';
const CELLS: Record<string, string> = {
	L1: LOW, L2: LOW, L3: LOW, L4: LOW,
	H1: 'swCellH1', H2: 'swCellH2', H3: 'swCellH3', H4: 'swCellH4', H5: 'swCellH5',
	W: 'swCellWild', P: 'swCellPaddle', S: 'swCellScatter',
};
export const cardKey = (name: string | undefined): string | null => (name ? (CELLS[name] ?? null) : null);

/** share of the cell: the ground between two of them is the board's backing */
export const CARD_SHARE = 0.965;
