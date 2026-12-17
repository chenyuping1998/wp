// Buy-tile glyph for Tanuki Tally (2026-12-05): the fox shopkeeper Oine's head in her dotted tenugui, drawn by the bar
// (ui/MummyBar.svelte) as an ink stamp on the vermilion tile, the way bar v3 draws every game's buy glyph.
// viewBox -50..50; 'ink' is the stamp, 'tile' is cut back out in the tile's colour. Shapes: d = filled path,
// c = circle [cx, cy, r], s = round-capped stroke of width w. Never a lightning bolt (Turbo wears one) and
// never the refresh arrows (Spin / Autoplay).
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	// head: two tall pointed ears, broad cheeks, a short muzzle to a point
	{ d: 'M-40 -4 L-35 -46 L-13 -25 Q0 -29 13 -25 L35 -46 L40 -4 Q46 12 30 22 L7 39 Q0 43 -7 39 L-30 22 Q-46 12 -40 -4 Z', fill: 'ink' },
	// inner ears
	{ d: 'M-31 -35 L-28 -15 L-18 -22 Z', fill: 'tile' },
	{ d: 'M31 -35 L28 -15 L18 -22 Z', fill: 'tile' },
	// the tenugui across the brow, with its dots stamped back in
	{ s: 'M-29 -6 Q0 -18 29 -6', w: 6.5, fill: 'tile' },
	{ c: [-14, -10, 2], fill: 'ink' },
	{ c: [0, -12, 2], fill: 'ink' },
	{ c: [14, -10, 2], fill: 'ink' },
	// eyes: friendly slits
	{ s: 'M-23 7 Q-16 2 -9 7', w: 4.5, fill: 'tile' },
	{ s: 'M9 7 Q16 2 23 7', w: 4.5, fill: 'tile' },
	// cream muzzle and the nose on it
	{ d: 'M-15 14 Q0 8 15 14 L4 33 Q0 36 -4 33 Z', fill: 'tile' },
	{ c: [0, 27, 4.2], fill: 'ink' },
];
