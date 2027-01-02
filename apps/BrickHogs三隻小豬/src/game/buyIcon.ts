// Buy-tile glyph, drawn by the bar (ui/GlassBar.svelte) and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is
// the white shape, 'tile' its dark cut-outs. Shapes: d = filled path, c = circle [cx, cy, r], s = round-capped stroke of
// width w. A brick house: roof, chimney, walls with courses, a round door. Never a lightning bolt: the Turbo button wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ d: 'M15 -40 L29 -40 L29 -18 L15 -18 Z', fill: 'ink' },
	{ d: 'M0 -42 L44 -4 L36 6 L0 -24 L-36 6 L-44 -4 Z', fill: 'ink' },
	{ d: 'M0 -16 L32 10 L32 42 L-32 42 L-32 10 Z', fill: 'ink' },
	{ d: 'M-10 42 L-10 24 C-10 10 10 10 10 24 L10 42 Z', fill: 'tile' },
	{ s: 'M-26 20 L-17 20 M-26 32 L-17 32 M17 20 L26 20 M17 32 L26 32', w: 4, fill: 'tile' },
];
