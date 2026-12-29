/**
 * The shadow of a tree outside, on the wall of every room (components/TreeShade.svelte), in canvas px: boughs that come in over the page's edges and go with the
 * wind. One pure function of the time; plain node loads this file. It is there because the rooms are large and flat: without it nothing but a few small
 * things moved behind the board (house rule C2).
 *
 * One shape for all of it, an almond that is 1 long and lies along x from its stalk: a leaf, and drawn out thin a piece of the bough.
 */
type Size = { width: number; height: number };
export type Blade = { x: number; y: number; rotation: number; long: number; thick: number };
/** where a bough comes in (shares of the page), which way it grows (degrees, clockwise from the right), how much it turns on its way, how long it is, px of a 1920 x 1080 page */
type Bough = { x: number; y: number; to: number; turns: number; long: number; pieces: number };

const WIDE: Bough[] = [
	{ x: 1.03, y: 0.02, to: 168, turns: -30, long: 620, pieces: 7 },
	{ x: 1.04, y: 0.34, to: 200, turns: -46, long: 560, pieces: 6 },
	{ x: 1.04, y: 0.72, to: 205, turns: -20, long: 520, pieces: 6 },
	{ x: -0.03, y: 0.1, to: 6, turns: 26, long: 560, pieces: 6 },
	{ x: 0.34, y: -0.07, to: 14, turns: -16, long: 700, pieces: 7 },
	{ x: -0.03, y: 0.62, to: -58, turns: 18, long: 420, pieces: 5 },
];
/** an upright page: what is free is over the board */
const TALL: Bough[] = [
	{ x: 1.04, y: 0.02, to: 178, turns: -14, long: 600, pieces: 6 },
	{ x: -0.04, y: 0.03, to: 14, turns: 24, long: 400, pieces: 5 },
	{ x: 1.04, y: 0.19, to: 194, turns: -34, long: 440, pieces: 5 },
];
/** px of a 1920 x 1080 page */
const LEAF = { long: 150, thick: 62 };
const STEM = 9;
const [TAU, DEG] = [Math.PI * 2, Math.PI / 180];
/** the wind, -1 to 1: a slow push that is never twice the same, and a flutter on it */
const push = (t: number) => 0.72 * Math.sin((TAU * t) / 3.4) + 0.28 * Math.sin((TAU * t) / 5.3 + 1);

export const shadeAt = ({ width: W, height: H }: Size, t: number): Blade[] => {
	const tall = H > W;
	const k = tall ? Math.max(W / 1080, H / 1920) : Math.max(W / 1920, H / 1080);
	return (tall ? TALL : WIDE).flatMap(({ x: from, y: top, to, turns, long, pieces }, n) => {
		const blades: Blade[] = [];
		const step = (long * k) / pieces;
		let [x, y] = [from * W, top * H];
		for (let i = 0; i < pieces; i++) {
			const u = (i + 1) / pieces;
			// it bends the more the further out, and the end is a little behind
			const blown = push(t - u * 0.35 - n * 0.6);
			const angle = to + turns * u + blown * 7 * u;
			blades.push({ x, y, rotation: angle * DEG, long: step * 1.12, thick: STEM * k * (1.25 - u * 0.6) });
			[x, y] = [x + Math.cos(angle * DEG) * step, y + Math.sin(angle * DEG) * step];
			const size = k * (0.72 + 0.5 * Math.sin(Math.PI * (0.25 + 0.65 * u)));
			for (const side of i === pieces - 1 ? [-1, 0, 1] : [i % 2 ? 1 : -1, ...(i % 2 ? [-1] : [])]) {
				const own = push(t * 1.25 - u * 0.6 - n * 0.9 - side * 0.4) * 11 + 2.5 * Math.sin((TAU * t) / 0.9 + i * 2 + side + n);
				blades.push({ x, y, rotation: (angle + side * (52 - 12 * u) + own) * DEG, long: LEAF.long * size * (side ? 1 : 1.08), thick: LEAF.thick * size });
			}
		}
		return blades;
	});
};
