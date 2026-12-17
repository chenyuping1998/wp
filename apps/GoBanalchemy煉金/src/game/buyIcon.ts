// Buy-tile glyph for this game (2026-11-11, v3 bar port), drawn by the bar (ui/MummyBar.svelte)
// and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is the black
// stamp, 'tile' is cut back out in the tile's yellow. Shapes: d = filled path,
// c = circle [cx, cy, r], s = round-capped stroke of width w.
// a round-bottom flask: lipped neck, liquid line, rising bubbles. Source of truth: wp/tools/ui-bar-v4/buy-icons/icons.mjs (alchemy).
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ d: 'M-14 -40 L14 -40 Q16 -40 16 -38 L16 -34 Q16 -32 14 -32 L-14 -32 Q-16 -32 -16 -34 L-16 -38 Q-16 -40 -14 -40 Z', fill: 'ink' },
	{ d: 'M-8 -34 L8 -34 L8 -8 L-8 -8 Z', fill: 'ink' },
	{ c: [0, 12, 26], fill: 'ink' },
	{ s: 'M-19 4 Q-10 0 0 4 Q10 8 19 4', w: 3.4, fill: 'tile' },
	{ c: [-8, 19, 5], fill: 'tile' }, { c: [8, 25, 3.6], fill: 'tile' }, { c: [4, 13, 3], fill: 'tile' },
	{ c: [0, -20, 3], fill: 'tile' },
];
