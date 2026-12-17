// Buy-tile glyph for Bounty Blade, drawn by the bet bar (ui/MummyBar.svelte,
// bar v3) and by the rules page's controls guide (ui/BarIcon.svelte). viewBox
// -50..50; 'ink' is the stamp, 'tile' is cut back out in the tile's own colour,
// 'accent' is the second colour. Shapes: d = filled path (M/L only), c = circle
// [cx, cy, r], s = round-capped stroke of width w. House rule D2 item 10: every
// game has a buy icon of its own theme, readable at 64 px.
//
// A kunai, point up, with its ring and a tassel: the knife the VOLLEY throws.
// Never a lightning bolt (the Turbo button wears one).
export type BuyIconFill = 'ink' | 'tile' | 'accent';
export type BuyIconShape =
	| { d: string; fill: BuyIconFill }
	| { c: [number, number, number]; fill: BuyIconFill }
	| { s: string; w: number; fill: BuyIconFill };

export const BUY_ICON: BuyIconShape[] = [
	// blade
	{ d: 'M0 -46 L15 -6 L0 4 L-15 -6 Z', fill: 'ink' },
	// fuller, cut back to the tile
	{ s: 'M0 -38 L0 -4', w: 4, fill: 'tile' },
	// grip
	{ d: 'M-6 3 L6 3 L6 26 L-6 26 Z', fill: 'ink' },
	{ s: 'M-6 10 L6 10', w: 2.5, fill: 'tile' },
	{ s: 'M-6 18 L6 18', w: 2.5, fill: 'tile' },
	// ring
	{ c: [0, 35, 10], fill: 'ink' },
	{ c: [0, 35, 5], fill: 'tile' },
	// tassel
	{ d: 'M3 43 L22 50 L12 38 Z', fill: 'accent' },
	{ d: 'M-3 43 L-14 50 L-6 39 Z', fill: 'accent' },
];
