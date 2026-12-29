import type { Scene } from './pageLayout';

/**
 * TALLER THAN THE DOOR: how far the wall behind the cabinet has scrolled down, in heights of the page, by what the six numbers really
 * make together. The ceiling comes nearer three times, cracks, and breaks; from there on the sky, a piece for every time the product
 * doubles. A round that does not get there never looks as if it nearly had.
 */
const NEARER = [
	[4, 0.045],
	[12, 0.09],
	[25, 0.135],
	/** the crack is there as well */
	[50, 0.18],
] as const;
export const CRACKS = 50;
export const BREAKS = 100;
/** the roof is open: there is nothing but sky behind the upper half of the page */
export const OUT = 0.92;
const DOUBLED = 0.2;
/** as low as the ceiling comes while it is whole: there it stands before it breaks */
export const PRESSED = NEARER[NEARER.length - 1][1];

export const wallAt = (product: number) => {
	if (product >= BREAKS) return OUT + DOUBLED * Math.floor(Math.log2(product / BREAKS) + 1e-9);
	return NEARER.findLast(([from]) => product >= from)?.[1] ?? 0;
};
/** the pictures over the wall, from below; the last one goes on into itself */
export const TALL_PARTS = ['roof', 'crack', 'sky', 'floor'] as const;
/** the share of the page the floor in front of them has (design/slots/slots.py FLOOR) */
export const FLOOR = 0.22;
export const wallKeys = (scene: Scene, tall: boolean) => {
	const way = tall ? 'tall' : 'wide';
	return [`lkBg_${scene}_${way}`, ...(scene === 'big' ? TALL_PARTS.map((part) => `lkBg_big_${part}_${way}`) : [])];
};
