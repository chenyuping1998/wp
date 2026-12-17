// Buy-tile glyph for Loot Knight, drawn by the bet bar (ui/MummyBar.svelte,
// bar v3) and by the rules page's controls guide (ui/BarIcon.svelte). viewBox
// -50..50; 'ink' is the stamp, 'tile' is cut back out in the tile's own colour,
// 'accent' is the second colour. Shapes: d = filled path (M/L only), c = circle
// [cx, cy, r], s = stroke of width w. House rule D2 item 10: every game has a
// buy icon of its own theme, readable at 64 px (this one at 40).
//
// A treasure chest, on a 4-unit pixel grid so it reads as the game's pixel art:
// a stepped lid over a box, two iron bands, a ruby lock with its keyhole. Only
// right angles (no round caps), so the bar draws it as crisp pixel steps. Never
// a lightning bolt (the Turbo button wears one).
export type BuyIconFill = 'ink' | 'tile' | 'accent';
export type BuyIconShape =
	| { d: string; fill: BuyIconFill }
	| { c: [number, number, number]; fill: BuyIconFill }
	| { s: string; w: number; fill: BuyIconFill };

export const BUY_ICON: BuyIconShape[] = [
	// the ink silhouette: a stepped (arched) lid over the box
	{ d: 'M-44 -16 L-40 -16 L-40 -26 L-32 -26 L-32 -32 L32 -32 L32 -26 L40 -26 L40 -16 L44 -16 L44 38 L-44 38 Z', fill: 'ink' },
	// the lid's planks and the box's front, cut back to the tile colour
	{ d: 'M-36 -6 L-36 -20 L-28 -20 L-28 -24 L28 -24 L28 -20 L36 -20 L36 -6 Z', fill: 'tile' },
	{ d: 'M-38 2 L38 2 L38 32 L-38 32 Z', fill: 'tile' },
	// the two iron bands
	{ d: 'M-26 -24 L-18 -24 L-18 -6 L-26 -6 Z', fill: 'ink' },
	{ d: 'M18 -24 L26 -24 L26 -6 L18 -6 Z', fill: 'ink' },
	{ d: 'M-26 2 L-18 2 L-18 32 L-26 32 Z', fill: 'ink' },
	{ d: 'M18 2 L26 2 L26 32 L18 32 Z', fill: 'ink' },
	// the lock plate across the seam, its ruby face and the keyhole
	{ d: 'M-10 -12 L10 -12 L10 16 L-10 16 Z', fill: 'ink' },
	{ d: 'M-6 -8 L6 -8 L6 12 L-6 12 Z', fill: 'accent' },
	{ d: 'M-2 -2 L2 -2 L2 8 L-2 8 Z', fill: 'ink' },
];
