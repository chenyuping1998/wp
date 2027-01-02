import type { Graphics } from 'pixi.js';
import { cap } from './heistFx';
import { TRANSITION_MS } from './transitionFlag';

const ink = 0x0f0212, night = 0x211441, shade = 0x384361, steel = 0x4a6185;
const rim = 0x7582a0, silver = 0xbdc2d9, gold = 0xfedd23, orange = 0xfdab05, ice = 0x49e7fb;
const shut = TRANSITION_MS.in;
const release = shut + TRANSITION_MS.hold;

export function liftFrame(ms: number) {
	const closing = cap(ms / shut);
	const opening = cap((ms - release) / TRANSITION_MS.out);
	const travel = cap((ms - shut) / TRANSITION_MS.hold);
	return {
		gap: (1 - closing) ** 2 + opening ** 2,
		turn: Math.round(8 * travel * (2 - travel)),
		unlocked: travel > 0.72,
	};
}

// One half of the dial belongs to each door. At the swap both edges meet on
// exactly the same screen pixel, including on odd-width canvases.
export function drawLift(g: Graphics, width: number, height: number, ms: number, down: boolean) {
	const { gap, turn, unlocked } = liftFrame(ms);
	if (gap >= 1) return;
	const dot = Math.max(1, Math.round(Math.min(width, height) / 232));
	const cx = Math.round(width / 2);
	const half = Math.ceil(width / (2 * dot));
	const seam = Math.round(half * gap);
	const h = Math.ceil(height / dot);
	const mid = Math.floor(h / 2);
	const lit = unlocked ? ice : gold;
	for (const dir of [-1, 1]) {
		const b = (x: number, y: number, w: number, hh: number, color: number) => {
			if (w <= 0 || hh <= 0) return;
			const left = dir < 0 ? -(seam + x + w) : seam + x;
			g.rect(cx + left * dot, (mid + y) * dot, w * dot, hh * dot).fill(color);
		};
		b(0, -mid, half, h, ink);
		b(2, -mid, half, h, shade);
		b(3, -mid, 2, h, silver);
		b(6, -mid, 3, h, steel);
		b(10, -mid, 5, h, night);
		b(16, -mid, 1, h, rim);
		for (let y = -mid; y < h - mid; y += 48) {
			b(20, y, half - 20, 45, ink);
			b(20, y + 1, half - 20, 43, steel);
			b(21, y + 1, half - 21, 2, rim);
			b(28, y + 8, half - 28, 30, shade);
			b(28, y + 8, half - 28, 2, night);
			for (let i = 0; i < 4; i++) b(35, y + 14 + 5 * i, half - 41, 2, 0x322e6c);
			b(22, y + 19, 4, 5, ink);
			b(22, y + 19, 4, 3, silver);
		}
		// Passing floor lights and the brass rails that slide clear of the wheel.
		for (let y = -mid - 42; y < h - mid; y += 42) {
			const dy = Math.floor(ms * 0.16) % 42;
			b(11, y + (down ? 42 - dy : dy), 3, 21, lit);
		}
		for (const sign of [-1, 1]) {
			const y = sign * 64;
			b(0, y - 9, half, 19, ink);
			b(1, y - 7, half, 15, night);
			for (let x = 7; x < half; x += 21) {
				for (let i = 0; i < 5; i++) b(x + i * 2, y - 5 + 2 * i, 10, 2, i === 0 ? gold : orange);
			}
			b(0, y - 10, half, 1, silver);
			b(0, y + 10, half, 2, rim);
		}
		const bolt = 34 + turn * 2;
		b(24, -12, half, 25, ink);
		b(bolt, -8, half, 16, rim);
		b(bolt, -7, half, 3, silver);
		b(bolt, 5, half, 3, steel);
		for (let x = bolt + 10; x < half; x += 32) {
			b(x, -10, 9, 20, night);
			b(x + 2, -8, 5, 16, steel);
			b(x + 2, -8, 5, 3, lit);
		}
		// Stepped metal bezel, bevel highlights and a rotating index.
		const disc = (r: number, color: number) => {
			const cut = Math.round(r * 0.34);
			b(0, -r + cut, r, 2 * (r - cut), color);
			for (let i = 0; i < cut; i += 2) {
				const step = Math.min(2, cut - i);
				b(0, -r + i, r - cut + i, step, color);
				b(0, r - i - step, r - cut + i, step, color);
			}
		};
		disc(45, ink);
		disc(43, silver);
		disc(41, steel);
		disc(38, night);
		disc(30, ink);
		disc(28, unlocked ? 0x1b7b8c : 0x983e1c);
		disc(25, lit);
		disc(22, ink);
		for (let i = 0; i < 16; i++) {
			const angle = (i + 0.5) * Math.PI / 16;
			const x = Math.round(34 * Math.sin(angle));
			const y = Math.round(34 * Math.cos(angle));
			const hot = (i + dir * turn + 32) % 8 < 2;
			b(x - 1, y - 2, 3, 4, hot ? lit : rim);
		}
		// Three chevrons indicate direction without additional localized text.
		for (let j = -1; j <= 1; j++) {
			const bright = (Math.floor(ms / 80) % 3) === j + 1;
			for (let i = 0; i < 5; i++) {
				const y = (down ? 1 : -1) * (j * 10 + 4 - i * 2);
				b(i * 2, y - 2, 2, 4, bright ? 0xfdfdfd : lit);
			}
		}
	}
}
