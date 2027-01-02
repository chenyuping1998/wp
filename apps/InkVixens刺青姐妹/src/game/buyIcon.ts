// Buy-tile glyph, drawn by the bar (ui/GlassBar.svelte) and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is
// the white shape, 'tile' its dark cut-outs. Shapes: d = filled path, c = circle [cx, cy, r], s = round-capped stroke of
// width w. A tattoo machine held at an angle: motor, grip with two rings, needle, and the line it has just drawn.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	// motor housing, then the grip and the cone that carries the needle
	{ d: 'M12 -34 L26 -45 A6 6 0 0 1 34 -44 L43 -33 A6 6 0 0 1 42 -25 L28 -13 Z', fill: 'ink' },
	{ d: 'M8 -31 L25 -10 L1 10 L-16 -11 Z', fill: 'ink' },
	{ d: 'M-19 -8 L-2 13 L-16 20 L-27 7 Z', fill: 'ink' },
	{ s: 'M-22 14 L-37 27', w: 4.2, fill: 'ink' },
	{ s: 'M1 -25 L18 -4', w: 3, fill: 'tile' },
	{ s: 'M-5 -20 L12 1', w: 3, fill: 'tile' },
	{ c: [30, -30, 5], fill: 'tile' },
	// the line
	{ s: 'M-38 29 C-32 46 -14 42 -6 34 S12 24 20 33 S34 42 43 34', w: 5.4, fill: 'ink' },
];
