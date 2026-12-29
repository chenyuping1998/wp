/**
 * The painted ground a symbol stands on. Flat colour, no rim (house rule C7). Five of them: the five high ones share one, the
 * five low ones another, quieter one; the part, the bag of screws and the scatter each have their own.
 */
const GROUND: Record<string, string> = { B: 'lkCell_part', J: 'lkCell_bag', S: 'lkCell_scatter' };
export const cardKey = (name: string | undefined): string | null => (name ? (GROUND[name] ?? (name.startsWith('H') ? 'lkCell_high' : 'lkCell_low')) : null);

/** share of the cell: a hair of the bare board between two of them */
export const CARD_SHARE = 0.995;
