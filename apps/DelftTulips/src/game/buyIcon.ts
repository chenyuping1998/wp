// Buy-tile glyph for Delft Tulips (2026-11-26, retheme), drawn by the bet bar
// (ui/MummyBar.svelte, bar v3). viewBox -50..50; 'ink' is the dark stamp, 'tile' is
// cut back out in the tile's own colour. Shapes: d = filled path, c = circle
// [cx, cy, r], s = round-capped stroke of width w. Rules: game-reskin house-rules D2
// (每款要有自己題材的購買按鈕圖示，64 px 看得懂).
//
// One tulip in bloom: a three-pointed cup on a stem with two long leaves (the game's tulip, the thing the
// tulip market sells). Never a lightning bolt: the Turbo button wears one. (Plumed Altar: a stepped sun temple.)
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	// the cup: two outer petals and the centre one, pointed tips, a round base
	{ d: 'M-21 -8 C-25 -24 -23 -36 -18 -44 L-7 -29 L0 -48 L7 -29 L18 -44 C23 -36 25 -24 21 -8 C17 3 -17 3 -21 -8 Z', fill: 'ink' },
	// where the centre petal overlaps the outer two
	{ s: 'M-7 -29 C-7 -18 -5 -8 -2 -1 M7 -29 C7 -18 5 -8 2 -1', w: 2.8, fill: 'tile' },
	// stem
	{ s: 'M0 2 L0 47', w: 5.5, fill: 'ink' },
	// two leaves from the foot of the stem
	{ d: 'M-1 44 C-14 38 -31 25 -35 6 C-20 12 -8 25 -1 35 Z', fill: 'ink' },
	{ d: 'M1 47 C14 41 29 29 33 13 C20 17 8 29 1 38 Z', fill: 'ink' },
];
