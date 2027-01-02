// Buy-tile glyph for this game (2026-12-22), drawn by the bar (ui/BloomBar.svelte)
// and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is the black
// stamp, 'tile' is cut back out in the tile's gold. Shapes: d = filled path,
// c = circle [cx, cy, r], s = round-capped stroke of width w.
// a winged helm, face on. Never a lightning bolt: Turbo wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

const wing = (m: number): BuyIconShape[] => [
	{ d: `M${m * 20} 6 C${m * 24} -20 ${m * 34} -36 ${m * 50} -46 C${m * 50} -34 ${m * 48} -26 ${m * 45} -20 L${m * 49} -18 C${m * 47} -8 ${m * 43} -1 ${m * 39} 3 L${m * 42} 6 C${m * 37} 16 ${m * 29} 20 ${m * 20} 20 Z`, fill: 'ink' },
	{ s: `M${m * 27} 4 L${m * 42} -21`, w: 3, fill: 'tile' },
	{ s: `M${m * 27} 12 L${m * 38} 3`, w: 3, fill: 'tile' },
];
export const BUY_ICON: BuyIconShape[] = [
	...wing(-1),
	...wing(1),
	{ d: 'M-23 4 C-23 -24 -12 -36 0 -40 C12 -36 23 -24 23 4 L23 40 L9 47 L9 18 L-9 18 L-9 47 L-23 40 Z', fill: 'ink' },
	{ s: 'M0 -34 L0 -6', w: 5, fill: 'tile' },
	{ s: 'M-21 1 L21 1', w: 5, fill: 'tile' },
	{ d: 'M-4 6 L4 6 L3 34 L0 39 L-3 34 Z', fill: 'ink' },
];
