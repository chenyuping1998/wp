// Buy-tile glyph for this game (2026-11-11, v3 bar port), drawn by the bar (ui/MummyBar.svelte)
// and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is the black
// stamp, 'tile' is cut back out in the tile's yellow. Shapes: d = filled path,
// c = circle [cx, cy, r], s = round-capped stroke of width w.
// the H1 boombox: handle, two speaker cones, cassette slot. Never a lightning bolt: the Turbo button wears one. Source of truth: wp/tools/ui-bar-v4/buy-icons/icons.mjs (neon).
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ s: 'M-22 -19 L-22 -29 Q-22 -33 -18 -33 L18 -33 Q22 -33 22 -29 L22 -19', w: 6, fill: 'ink' },
	{ d: 'M-34 -19 L34 -19 Q40 -19 40 -13 L40 27 Q40 33 34 33 L-34 33 Q-40 33 -40 27 L-40 -13 Q-40 -19 -34 -19 Z', fill: 'ink' },
	{ c: [-21, 13, 13], fill: 'tile' }, { c: [21, 13, 13], fill: 'tile' },
	{ c: [-21, 13, 5.5], fill: 'ink' }, { c: [21, 13, 5.5], fill: 'ink' },
	{ d: 'M-12 -13 L12 -13 L12 -5 L-12 -5 Z', fill: 'tile' },
	{ c: [-31, -10, 3], fill: 'tile' }, { c: [31, -10, 3], fill: 'tile' },
];
