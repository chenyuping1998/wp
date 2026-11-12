// Buy-tile glyph for Obsidian Sun (2026-11-12), drawn by the bet bar
// (ui/MummyBar.svelte, bar v3). viewBox -50..50; 'ink' is the dark stamp, 'tile' is
// cut back out in the tile's own colour. Shapes: d = filled path, c = circle
// [cx, cy, r], s = round-capped stroke of width w. Rules: game-reskin house-rules D2
// (每款要有自己題材的購買按鈕圖示，64 px 看得懂).
//
// The stepped sun temple with the sun disc over its shrine: what the buy buys is the free
// game in the temple hall. Four tiers, a central stair, a shrine door. Never a lightning
// bolt: the Turbo button wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

export const BUY_ICON: BuyIconShape[] = [
	// sun disc over the shrine, with eight short rays
	{ s: 'M0 -48 L0 -43 M0 -25 L0 -20 M-14 -34 L-9 -34 M9 -34 L14 -34 M-10 -44 L-6.5 -40.5 M6.5 -40.5 L10 -44 M-10 -24 L-6.5 -27.5 M6.5 -27.5 L10 -24', w: 3.2, fill: 'ink' },
	{ c: [0, -34, 7.5], fill: 'ink' },
	{ c: [0, -34, 3.2], fill: 'tile' },
	// shrine with its door
	{ d: 'M-12 -19 L12 -19 L12 -8 L-12 -8 Z', fill: 'ink' },
	{ d: 'M-4 -15 L4 -15 L4 -8 L-4 -8 Z', fill: 'tile' },
	// four tiers, each wider
	{ d: 'M-20 -8 L20 -8 L20 3 L-20 3 Z', fill: 'ink' },
	{ d: 'M-30 3 L30 3 L30 15 L-30 15 Z', fill: 'ink' },
	{ d: 'M-40 15 L40 15 L40 27 L-40 27 Z', fill: 'ink' },
	{ d: 'M-49 27 L49 27 L49 40 L-49 40 Z', fill: 'ink' },
	// the central stair cut back, with its steps
	{ d: 'M-5 -8 L5 -8 L9 40 L-9 40 Z', fill: 'tile' },
	{ s: 'M-6 3 L6 3 M-7 15 L7 15 M-8 27 L8 27', w: 2.6, fill: 'ink' },
];
