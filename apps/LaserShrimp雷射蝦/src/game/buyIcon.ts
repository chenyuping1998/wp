// Buy-tile glyph (bar v4), drawn by ui/SplitBar.svelte and ui/BarIcon.svelte.
// viewBox -50..50; 'ink' is the black stamp, 'tile' is cut back out in the
// tile colour. Shapes: d = filled path, c = circle [cx, cy, r], s = stroke.
// The shrimp's ray pistol: domed barrel, flared muzzle with its bore, lens,
// vents and grip. Never a lightning bolt: the Turbo button wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	{ c: [-11, -27, 8], fill: 'ink' },
	{ d: 'M-40 -20 Q-40 -26 -34 -26 L12 -26 Q18 -26 18 -20 L18 0 Q18 6 12 6 L-34 6 Q-40 6 -40 0 Z', fill: 'ink' },
	{ d: 'M16 -19 L28 -19 L28 -1 L16 -1 Z', fill: 'ink' },
	{ c: [33, -10, 12], fill: 'ink' },
	{ c: [33, -10, 5], fill: 'tile' },
	{ d: 'M-32 3 L-11 3 L-17 38 Q-18 43 -23 43 L-35 43 Q-40 43 -39 38 Z', fill: 'ink' },
	{ s: 'M-11 7 Q-2 7 -2 16 Q-2 25 -13 25', w: 4.5, fill: 'ink' },
	{ c: [-21, -10, 7.5], fill: 'tile' },
	{ c: [-21, -10, 3.2], fill: 'ink' },
	{ s: 'M-4 -19 L-4 -2 M4 -19 L4 -2', w: 3.4, fill: 'tile' },
];
