// Buy-tile glyph for this game (2026-11-08), drawn by the bar (ui/BloomBar.svelte)
// and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is the black
// stamp, 'tile' is cut back out in the tile's yellow. Shapes: d = filled path,
// c = circle [cx, cy, r], s = round-capped stroke of width w.
// night flower: five round petals, petal seams and a glowing heart cut out, a stem with one leaf (2026-12-20). Never a lightning bolt: the Turbo button wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ s: 'M0 14 Q-2 30 2 46', w: 7, fill: 'ink' },
	{ d: 'M1 36 C8 24 22 22 30 26 C24 34 12 38 1 36 Z', fill: 'ink' },
	{ c: [0.0, -30.0, 14], fill: 'ink' },
	{ c: [19.0, -16.2, 14], fill: 'ink' },
	{ c: [11.8, 6.2, 14], fill: 'ink' },
	{ c: [-11.8, 6.2, 14], fill: 'ink' },
	{ c: [-19.0, -16.2, 14], fill: 'ink' },
	{ c: [0, -10, 16], fill: 'ink' },
	{ s: 'M5.9 -18.1 L15.9 -31.8 M9.5 -6.9 L25.7 -1.7 M0.0 0.0 L0.0 17.0 M-9.5 -6.9 L-25.7 -1.7 M-5.9 -18.1 L-15.9 -31.8', w: 3.4, fill: 'tile' },
	{ c: [0, -10, 8.5], fill: 'tile' },
	{ c: [0, -10, 4.5], fill: 'ink' },
];
