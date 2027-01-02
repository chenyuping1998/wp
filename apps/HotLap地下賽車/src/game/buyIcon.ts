// Buy-tile glyph for this game (2026-11-08), drawn by the bar (ui/BloomBar.svelte)
// and the rules page (ui/BarIcon.svelte). viewBox -50..50; 'ink' is the black
// stamp, 'tile' is cut back out in the tile's yellow. Shapes: d = filled path,
// c = circle [cx, cy, r], s = round-capped stroke of width w.
// chequered flag on its pole, rippling: alternate squares cut back out (2026-12-22). Never a lightning bolt: Turbo wears one.
export type BuyIconShape =
	| { d: string; fill: 'ink' | 'tile' }
	| { c: [number, number, number]; fill: 'ink' | 'tile' }
	| { s: string; w: number; fill: 'ink' | 'tile' };

const EDGE = (u: number) => [-30 + u * 72, 6 * Math.sin(u * Math.PI * 2)] as const;
const square = (c: number, r: number) => {
	const [x0, y0] = EDGE(c / 4), [x1, y1] = EDGE((c + 1) / 4), top = -40 + r * 14, n = (v: number) => v.toFixed(1);
	return `M${n(x0)} ${n(y0 + top)} L${n(x1)} ${n(y1 + top)} L${n(x1)} ${n(y1 + top + 14)} L${n(x0)} ${n(y0 + top + 14)} Z`;
};
const cells = Array.from({ length: 16 }, (_, i) => [i % 4, Math.floor(i / 4)] as const);
export const BUY_ICON: BuyIconShape[] = [
	{ s: 'M-35 -44 L-35 48', w: 8, fill: 'ink' },
	...cells.map(([c, r]): BuyIconShape => ({ d: square(c, r), fill: 'ink' })),
	...cells.filter(([c, r]) => (c + r) % 2).map(([c, r]): BuyIconShape => ({ d: square(c, r), fill: 'tile' })),
];
