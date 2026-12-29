// Buy-tile glyph for Hairpin Heat: the placeholder sign's chequered flag. Since 12-06 only the bet bar can draw it
// (ui/MummyBar.svelte, when slices.json buy_btn.drawsIcon is true; the painted sign draws its own car); the rules
// page shows the painted sign (ui/BarIcon.svelte). viewBox
// -50..50; 'ink' is the stamp, 'tile' is cut back out in the tile's own colour,
// 'accent' is the second colour. Shapes: d = filled path (M/L only), c = circle
// [cx, cy, r], s = round-capped stroke of width w. House rule D2 item 10: every
// game has a buy icon of its own theme, readable at 64 px (this one at 40).
//
// The chequered flag on its pole (brief 1123C §3): a 4 x 3 check (ink squares on
// the tile's cream) in an ink border, the pole with a gold knob. Never a
// lightning bolt (the Turbo button wears one).
export type BuyIconFill = 'ink' | 'tile' | 'accent';
export type BuyIconShape =
	| { d: string; fill: BuyIconFill }
	| { c: [number, number, number]; fill: BuyIconFill }
	| { s: string; w: number; fill: BuyIconFill };

export const BUY_ICON: BuyIconShape[] = [
	// the cloth, cream, then its ink squares and border
	{ d: 'M-24 -42 L44 -42 L44 4 L-24 4 Z', fill: 'tile' },
	{ d: 'M-24.0 -42.0 L-7.0 -42.0 L-7.0 -26.7 L-24.0 -26.7 Z', fill: 'ink' },
	{ d: 'M10.0 -42.0 L27.0 -42.0 L27.0 -26.7 L10.0 -26.7 Z', fill: 'ink' },
	{ d: 'M-7.0 -26.7 L10.0 -26.7 L10.0 -11.3 L-7.0 -11.3 Z', fill: 'ink' },
	{ d: 'M27.0 -26.7 L44.0 -26.7 L44.0 -11.3 L27.0 -11.3 Z', fill: 'ink' },
	{ d: 'M-24.0 -11.3 L-7.0 -11.3 L-7.0 4.0 L-24.0 4.0 Z', fill: 'ink' },
	{ d: 'M10.0 -11.3 L27.0 -11.3 L27.0 4.0 L10.0 4.0 Z', fill: 'ink' },
	{ s: 'M-24 -42 L44 -42 L44 4 L-24 4 L-24 -42', w: 4, fill: 'ink' },
	// the pole and its knob
	{ s: 'M-30 -44 L-30 46', w: 7, fill: 'ink' },
	{ c: [-30, -44, 7], fill: 'accent' },
];
