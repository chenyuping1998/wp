// Buy-tile glyph, drawn by the bar (ui/GlassBar.svelte) and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is
// the white shape, 'tile' its dark cut-outs. Shapes: d = filled path, c = circle [cx, cy, r], s = round-capped stroke of
// width w. A rotating alarm light: dome, lamp, base and five rays. Never a lightning bolt: the Turbo button wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ d: 'M-23 22 L-23 2 C-23 -28 23 -28 23 2 L23 22 Z', fill: 'ink' },
	{ d: 'M-6 22 L-6 8 C-6 -2 6 -2 6 8 L6 22 Z', fill: 'tile' },
	{ s: 'M-14 4 C-14 -4 -11 -9 -5 -12', w: 4, fill: 'tile' },
	{ d: 'M-32 27 L32 27 L36 42 L-36 42 Z', fill: 'ink' },
	{ s: 'M0 -44 L0 -33', w: 7, fill: 'ink' },
	{ s: 'M-26 -35 L-20 -26', w: 7, fill: 'ink' },
	{ s: 'M26 -35 L20 -26', w: 7, fill: 'ink' },
	{ s: 'M-44 -12 L-34 -8', w: 7, fill: 'ink' },
	{ s: 'M44 -12 L34 -8', w: 7, fill: 'ink' },
];
