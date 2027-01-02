import { BOARD_ART_DOT, SYMBOL_HEIGHT, SYMBOL_WIDTH } from './constants';

/**
 * What a robot's blow does to the symbols lying round it: they are thrown off their cards, the near ones first, and drop
 * back (SymbolSprite passes it to SymbolArt; the cards and the WILD plates stay). Cosmetic only. Art px, whole board px in.
 *
 *   floor  through the floor: along the blow's own row it runs far, other rows feel less of it
 *   gust   from above: they slide away from the blow and come back
 *   burst  round about, and short
 */
export type JoltKind = 'floor' | 'gust' | 'burst';
type Jolt = { kind: JoltKind; x: number; y: number; power: number; at: number };
/** ms the wave takes for one art px, by kind */
const PACE: Record<JoltKind, number> = { floor: 1.5, gust: 0.9, burst: 1.1 };
const HOP_MS = 250;
const LAST_MS = 900;

let jolts: Jolt[] = [];
const clock = $state({ now: 0 });
let raf = 0;
const tick = (now: number) => {
	jolts = jolts.filter((j) => now - j.at < LAST_MS);
	clock.now = jolts.length ? now : 0;
	raf = jolts.length ? requestAnimationFrame(tick) : 0;
};
/** x, y in board px; `power` the nearest symbol's height in art px */
export const joltBoard = (kind: JoltKind, x: number, y: number, power: number) => {
	jolts.push({ kind, x: x / BOARD_ART_DOT, y: y / BOARD_ART_DOT, power, at: performance.now() });
	if (!raf) raf = requestAnimationFrame(tick);
};

const REST = { x: 0, y: 0 };
/** where a cell's symbol is thrown to just now, art px */
export const joltOf = (reel: number, row: number) => {
	const now = clock.now;
	if (!now) return REST;
	const cx = ((reel + 0.5) * SYMBOL_WIDTH) / BOARD_ART_DOT;
	const cy = ((row - 0.5) * SYMBOL_HEIGHT) / BOARD_ART_DOT;
	let x = 0;
	let y = 0;
	for (const j of jolts) {
		const dx = cx - j.x;
		const dy = (cy - j.y) * (j.kind === 'floor' ? 2 : 1);
		const far = Math.hypot(dx, dy);
		const t = now - j.at - far * PACE[j.kind];
		if (t < 0) continue;
		const power = j.power * Math.max(0, 1 - far / (j.kind === 'burst' ? 150 : 330));
		// up and down, and one small bounce
		const u = t / HOP_MS;
		const up = u < 1 ? 4 * u * (1 - u) : u < 1.5 ? 0.28 * 4 * ((u - 1) * 2) * (1 - (u - 1) * 2) : 0;
		if (j.kind === 'gust') {
			x += Math.sign(dx) * power * up * 0.8;
			y -= power * up * 0.45;
		} else y -= power * up;
	}
	return { x: Math.round(x), y: Math.round(y) };
};
