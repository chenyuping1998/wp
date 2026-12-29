import type { SymbolName } from './types';

/**
 * The painted cell a symbol stands on. Flat colour, no rim (house rule C7). Every symbol shares its colour with the beast
 * that is afraid of it, so the ground of a group and the health bar it is thrown at say the same thing.
 */
export const cardKey = (name: string | undefined): string | null => (name ? `maCell_${name === 'W' ? 'wild' : (name as SymbolName).toLowerCase()}` : null);

/** share of the cell: the ground between two of them is the bare page */
export const CARD_SHARE = 0.965;
