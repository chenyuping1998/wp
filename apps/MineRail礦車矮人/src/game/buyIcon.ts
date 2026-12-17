// Side-on ore cart used by MummyBar and BarIcon on a -50..50 grid.
// Tile-colour cutouts define the tub and the two wheel hubs.
export type BuyIconFill = 'ink' | 'tile' | 'accent';
export type BuyIconShape =
	| { d: string; fill: BuyIconFill }
	| { c: [number, number, number]; fill: BuyIconFill }
	| { s: string; w: number; fill: BuyIconFill };

export const BUY_ICON: BuyIconShape[] = [
	{ d: 'M-46 -21 L-35 -21 L-26 -34 L-12 -34 L-4 -41 L13 -41 L22 -32 L32 -32 L40 -21 L46 -21 L46 -9 L37 -9 L29 17 L-29 17 L-37 -9 L-46 -9 Z', fill: 'ink' },
	{ d: 'M-31 -8 L30 -8 L24 9 L-24 9 Z', fill: 'tile' },
	{ d: 'M-27 -23 L-21 -29 L-14 -29 L-8 -23 Z', fill: 'tile' },
	{ d: 'M2 -27 L8 -35 L14 -35 L22 -27 Z', fill: 'tile' },
	{ d: 'M-26 14 L-10 14 L-6 21 L-6 30 L-12 36 L-25 36 L-31 30 L-31 21 Z', fill: 'ink' },
	{ d: 'M10 14 L26 14 L31 21 L31 30 L25 36 L12 36 L6 30 L6 21 Z', fill: 'ink' },
	{ d: 'M-22 22 L-15 22 L-15 28 L-22 28 Z', fill: 'tile' },
	{ d: 'M15 22 L22 22 L22 28 L15 28 Z', fill: 'tile' },
	{ d: 'M-40 36 L40 36 L40 42 L-40 42 Z', fill: 'ink' },
];
