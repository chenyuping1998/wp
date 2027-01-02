import type { Graphics } from 'pixi.js';

import { BOARD_ART_DOT } from './constants';
import { BONE, GOLD, GOLD_DARK, GOLD_LIGHT, INK_DEEP } from './palette';

/**
 * The warning frame round a rectangle: a thin band of metal on the art's dots, and two lights that run round it
 * clockwise, half a lap apart, each with a tail that cools behind it. Round a reel that is teased or spins for a chest
 * (Anticipations), round the board before a big win (BoardFrame), under the board as a chest spin begins (SlashMeter:
 * a rectangle without height is one line, its light at the right end) and, in red, round the cell a knight is about to
 * dash from (CarRun).
 */
type Rect = { x: number; y: number; width: number; height: number };
/** the band's own colour, and the light from its head backwards: dots, colour */
type Heat = { metal: number; tail: readonly (readonly [length: number, color: number])[] };
const HEATS = {
	gold: { metal: GOLD_DARK, tail: [[6, BONE], [22, GOLD_LIGHT], [40, GOLD]] },
	red: { metal: 0x9c263d, tail: [[5, BONE], [13, 0xed713e], [22, 0xd34242]] },
} satisfies Record<string, Heat>;

/** a lap: a bar of the base game's music, the time a teased reel takes */
const LAP = 1.82;

export const drawRunningLight = (
	g: Graphics,
	rect: Rect,
	t: number,
	alpha: number,
	/** `thick`: the band in dots, an even number; `dot`: an art dot in the rectangle's units */
	{ thick = 2, heat = 'gold', dot = BOARD_ART_DOT, lap = LAP }: { thick?: number; heat?: keyof typeof HEATS; dot?: number; lap?: number } = {},
) => {
	g.clear();
	if (alpha <= 0.01) return;
	const { metal, tail }: Heat = HEATS[heat];
	const W = Math.max(1, Math.round(rect.width / dot));
	const H = Math.round(rect.height / dot);
	const around = H ? 2 * (W + H) : W;
	/** the sides clockwise from the top left corner, and where `along` dots down one lies */
	const sides = [
		{ from: 0, length: W, box: (a: number, b: number, half: number) => [a, -half, b - a, 2 * half] },
		{ from: W, length: H, box: (a: number, b: number, half: number) => [W - half, a, 2 * half, b - a] },
		{ from: W + H, length: W, box: (a: number, b: number, half: number) => [W - b, H - half, b - a, 2 * half] },
		{ from: 2 * W + H, length: H, box: (a: number, b: number, half: number) => [-half, H - b, 2 * half, b - a] },
	].slice(0, H ? 4 : 1);
	const stretch = (start: number, end: number, wide: number, color: number) => {
		for (const { from, length, box } of sides) {
			// (a tail that crosses the top left corner begins in the lap before)
			for (const turn of [-around, 0]) {
				const a = Math.max(0, start - from - turn);
				const b = Math.min(length, end - from - turn);
				if (b <= a) continue;
				// (round the corners as well)
				const [x, y, w, h] = box(a === 0 ? -wide / 2 : a, b === length ? length + wide / 2 : b, wide / 2);
				g.rect(rect.x + x * dot, rect.y + y * dot, w * dot, h * dot).fill({ color, alpha });
			}
		}
	};
	stretch(0, around, thick + 2, INK_DEEP);
	stretch(0, around, thick, metal);
	const grown = Math.min(2.5, Math.max(0.7, around / 500));
	for (const phase of H ? [0, 0.5] : [1]) {
		let head = H ? Math.floor((t / lap + phase) * around) % around : W;
		for (const [length, color] of tail) {
			const back = head - Math.round(length * grown);
			stretch(H ? back : Math.max(0, back), head, thick, color);
			head = back;
		}
	}
};
