// Buy-tile glyph for KO Arcade (12-18), drawn by the rules page's controls guide (ui/BarIcon.svelte); the bar
// itself shows the same glove as pixel art (koArcade/ui/buy_fist.png, design/build_ko_ui.py GLOVE). viewBox
// -50..50, one art pixel = 6 units: 'ink' is the outline, 'accent' the red glove, 'tile' the white cuff.
// House rule D2 item 10: every game has a buy icon of its own theme, readable at 64 px. Generated from GLOVE:
// edit the pixel map there, not these rectangles.
export type BuyIconFill = 'ink' | 'tile' | 'accent';
export type BuyIconShape =
	| { d: string; fill: BuyIconFill }
	| { c: [number, number, number]; fill: BuyIconFill }
	| { s: string; w: number; fill: BuyIconFill };

export const BUY_ICON: BuyIconShape[] = [
	{ d: 'M-18 -42 L18 -42 L18 -36 L-18 -36 Z', fill: 'ink' },
	{ d: 'M-24 -36 L-18 -36 L-18 -30 L-24 -30 Z', fill: 'ink' },
	{ d: 'M18 -36 L30 -36 L30 -30 L18 -30 Z', fill: 'ink' },
	{ d: 'M-30 -30 L-24 -30 L-24 -24 L-30 -24 Z', fill: 'ink' },
	{ d: 'M30 -30 L36 -30 L36 -24 L30 -24 Z', fill: 'ink' },
	{ d: 'M-36 -24 L-30 -24 L-30 -18 L-36 -18 Z', fill: 'ink' },
	{ d: 'M36 -24 L42 -24 L42 -18 L36 -18 Z', fill: 'ink' },
	{ d: 'M-36 -18 L-30 -18 L-30 -12 L-36 -12 Z', fill: 'ink' },
	{ d: 'M0 -18 L12 -18 L12 -12 L0 -12 Z', fill: 'ink' },
	{ d: 'M36 -18 L42 -18 L42 -12 L36 -12 Z', fill: 'ink' },
	{ d: 'M-42 -12 L-30 -12 L-30 -6 L-42 -6 Z', fill: 'ink' },
	{ d: 'M-6 -12 L0 -12 L0 -6 L-6 -6 Z', fill: 'ink' },
	{ d: 'M36 -12 L42 -12 L42 -6 L36 -6 Z', fill: 'ink' },
	{ d: 'M-42 -6 L-36 -6 L-36 0 L-42 0 Z', fill: 'ink' },
	{ d: 'M-30 -6 L-24 -6 L-24 0 L-30 0 Z', fill: 'ink' },
	{ d: 'M36 -6 L42 -6 L42 0 L36 0 Z', fill: 'ink' },
	{ d: 'M-42 0 L-36 0 L-36 6 L-42 6 Z', fill: 'ink' },
	{ d: 'M-24 0 L-18 0 L-18 6 L-24 6 Z', fill: 'ink' },
	{ d: 'M36 0 L42 0 L42 6 L36 6 Z', fill: 'ink' },
	{ d: 'M-42 6 L-36 6 L-36 12 L-42 12 Z', fill: 'ink' },
	{ d: 'M36 6 L42 6 L42 12 L36 12 Z', fill: 'ink' },
	{ d: 'M-36 12 L-30 12 L-30 18 L-36 18 Z', fill: 'ink' },
	{ d: 'M30 12 L36 12 L36 18 L30 18 Z', fill: 'ink' },
	{ d: 'M-30 18 L30 18 L30 24 L-30 24 Z', fill: 'ink' },
	{ d: 'M-30 24 L-24 24 L-24 30 L-30 30 Z', fill: 'ink' },
	{ d: 'M24 24 L30 24 L30 30 L24 30 Z', fill: 'ink' },
	{ d: 'M-30 30 L-24 30 L-24 36 L-30 36 Z', fill: 'ink' },
	{ d: 'M30 30 L36 30 L36 36 L30 36 Z', fill: 'ink' },
	{ d: 'M-30 36 L36 36 L36 42 L-30 42 Z', fill: 'ink' },
	{ d: 'M-18 -36 L18 -36 L18 -30 L-18 -30 Z', fill: 'accent' },
	{ d: 'M-24 -30 L30 -30 L30 -24 L-24 -24 Z', fill: 'accent' },
	{ d: 'M-30 -24 L36 -24 L36 -18 L-30 -18 Z', fill: 'accent' },
	{ d: 'M-30 -18 L0 -18 L0 -12 L-30 -12 Z', fill: 'accent' },
	{ d: 'M12 -18 L36 -18 L36 -12 L12 -12 Z', fill: 'accent' },
	{ d: 'M-30 -12 L-6 -12 L-6 -6 L-30 -6 Z', fill: 'accent' },
	{ d: 'M0 -12 L36 -12 L36 -6 L0 -6 Z', fill: 'accent' },
	{ d: 'M-36 -6 L-30 -6 L-30 0 L-36 0 Z', fill: 'accent' },
	{ d: 'M-24 -6 L36 -6 L36 0 L-24 0 Z', fill: 'accent' },
	{ d: 'M-36 0 L-24 0 L-24 6 L-36 6 Z', fill: 'accent' },
	{ d: 'M-18 0 L36 0 L36 6 L-18 6 Z', fill: 'accent' },
	{ d: 'M-36 6 L36 6 L36 12 L-36 12 Z', fill: 'accent' },
	{ d: 'M-30 12 L30 12 L30 18 L-30 18 Z', fill: 'accent' },
	{ d: 'M-24 24 L24 24 L24 30 L-24 30 Z', fill: 'tile' },
	{ d: 'M-24 30 L30 30 L30 36 L-24 36 Z', fill: 'tile' },
];
