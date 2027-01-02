// Buy-tile glyph, drawn by the bar (ui/GlassBar.svelte) and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is
// the white shape, 'tile' its dark cut-outs. Shapes: d = filled path, c = circle [cx, cy, r], s = round-capped stroke of
// width w. A revolver's cylinder end-on: six chambers, fluted rim, the same one the free spins load.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ d: 'M15.4 -40.1 A7.5 7.5 0 0 0 27.1 -33.4 A43 43 0 0 1 42.5 -6.7 A7.5 7.5 0 0 0 42.5 6.7 A43 43 0 0 1 27.1 33.4 A7.5 7.5 0 0 0 15.4 40.1 A43 43 0 0 1 -15.4 40.1 A7.5 7.5 0 0 0 -27.1 33.4 A43 43 0 0 1 -42.5 6.7 A7.5 7.5 0 0 0 -42.5 -6.7 A43 43 0 0 1 -27.1 -33.4 A7.5 7.5 0 0 0 -15.4 -40.1 A43 43 0 0 1 15.4 -40.1 Z', fill: 'ink' },
	{ c: [0.0, -25.0, 10.5], fill: 'tile' },
	{ c: [21.7, -12.5, 10.5], fill: 'tile' },
	{ c: [21.7, 12.5, 10.5], fill: 'tile' },
	{ c: [0.0, 25.0, 10.5], fill: 'tile' },
	{ c: [-21.7, 12.5, 10.5], fill: 'tile' },
	{ c: [-21.7, -12.5, 10.5], fill: 'tile' },
	{ c: [0, 0, 5.5], fill: 'tile' },
];
