import type { Graphics } from 'pixi.js';

type Point = { x: number; y: number };
const SHADE = 0x825331;
const EMBER = 0xe6a64b;
const GOLD = 0xffce73;
const IVORY = 0xfff0d2;
const STEEL = 0xa3b7c9;

const dot = (g: Graphics, x: number, y: number, px: number, color: number, w = 1, h = 1) => {
	g.rect(Math.round(x / px) * px, Math.round(y / px) * px, w * px, h * px).fill(color);
};

/** A stepped blade edge. The moving head is bright, the tail breaks into short bronze cuts. */
export function drawKnightCut(g: Graphics, from: Point, to: Point, px: number, phase: number, reach = 1) {
	if (phase < 0 || phase >= 1) return;
	const dx = to.x - from.x;
	const dy = to.y - from.y;
	const length = Math.hypot(dx, dy);
	if (length < px) return;
	const nx = -dy / length;
	const ny = dx / length;
	const pixels = Math.ceil(Math.min(32, length / px + 3) * reach);
	const head = Math.min(1, phase * 1.55);
	for (let i = 0; i < pixels; i++) {
		const along = head - i * px / length;
		if (along < 0 || (phase > 0.64 && i % 3 === 1)) continue;
		const bend = Math.floor((i * i) / (pixels * 3));
		const x = from.x + dx * along + nx * bend * px;
		const y = from.y + dy * along + ny * bend * px;
		const thick = i < pixels / 2 && phase < 0.68;
		if (thick) dot(g, x - nx * px, y - ny * px, px, EMBER, 2);
		dot(g, x, y, px, i < 4 && phase < 0.72 ? IVORY : i < pixels * 0.62 ? GOLD : SHADE, 2, thick ? 2 : 1);
	}
}

/** Light catches the upper and outer lip of the shield before breaking into chips. */
export function drawKnightGuard(g: Graphics, x: number, y: number, px: number, phase: number, facing = 1) {
	if (phase < 0 || phase >= 1) return;
	const rim = [[-3, -4], [-1, -5], [1, -5], [3, -4], [4, -2], [5, 0], [4, 2], [3, 4]] as const;
	const head = Math.floor(phase * (rim.length + 3));
	for (let i = Math.max(0, head - 3); i <= Math.min(head, rim.length - 1); i++) {
		const [u, v] = rim[i];
		dot(g, x + facing * u * px, y + v * px, px, i === head ? IVORY : i === head - 1 ? GOLD : EMBER, 2);
	}
}

/** A brief contact tick and hand-placed chips thrown along the edge of the struck surface. */
export function drawKnightImpact(g: Graphics, x: number, y: number, px: number, phase: number, stone = false) {
	if (phase < 0 || phase >= 1) return;
	if (phase < 0.2) {
		dot(g, x - px * 2, y, px, GOLD, 5);
		dot(g, x, y - px * 2, px, IVORY, 1, 4);
	}
	const chips = [[-11, -5], [-7, -9], [8, -8], [12, -3], [-9, 3], [7, 5], [3, -12]] as const;
	for (let i = 0; i < chips.length; i++) {
		if (phase > 0.62 && i % 2 === 0) continue;
		const [dx, dy] = chips[i];
		const reach = 0.21 + 0.79 * phase;
		dot(g, x + dx * reach * px, y + (dy * reach + 6 * phase ** 2) * px, px,
			i % 3 === 0 ? (stone ? STEEL : IVORY) : phase < 0.53 ? GOLD : SHADE,
			i % 2 === 0 && phase < 0.53 ? 2 : 1);
	}
}
