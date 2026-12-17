// 2026-11-27 (user: the whole show should be livelier and more fun): the board dances.
//
// At the moments that matter — a big win's slam, a free-game trigger, a haul of 3+ WILDs — and
// now and then when the figure gestures at rest (it conducts the board), every symbol on the board
// moves together in a choreographed wave. Each game has its own dance (no two alike, the user's rule):
//   spray    a hop wave sweeping left to right and down: crouch (squash), jump (stretch), land
//            (squash), a little cartoon wobble — rubbery, like the comic it is
//   gallery  the frames on the wall swing: every cell rocks on a nail at its top like a hung
//            picture, rippling out from the middle column, each side swinging outward first
//   fjord    the shield wall stomps: odd and even columns brace and slam down in turn, twice,
//            like a war drum — each stomp also thumps the whole board (boardShake)
// ReelSymbol and Blocks read wavePose(); the clock runs only while a wave is live.
import symbolManifest from './artBriefSymbols.json';
import { BOARD_DIMENSIONS, SYMBOL_SIZE } from './constants';
import { shakeBoard } from './boardShake.svelte';

const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
const S = SYMBOL_SIZE;
const COLS = BOARD_DIMENSIONS.x;
const ROWS = BOARD_DIMENSIONS.y;

export type WavePose = { x: number; y: number; r: number; sx: number; sy: number };
const REST: WavePose = { x: 0, y: 0, r: 0, sx: 1, sy: 1 };

/** ms from the start of a wave to the last cell at rest */
const DUR = THEME === 'gallery' ? 1700 : THEME === 'fjord' ? 1400 : 1150;

export const boardWave = $state({ now: 0, at: -1e9, power: 0 });

let raf = 0;
const tick = (t: number) => {
	if (t - boardWave.at >= DUR) {
		boardWave.now = boardWave.at + DUR;
		raf = 0;
		return;
	}
	boardWave.now = t;
	raf = requestAnimationFrame(tick);
};
let stomps: ReturnType<typeof setTimeout>[] = [];

/** 0.4 a little shimmy … 1 the full dance; a weaker wave never cuts a stronger one short */
export const waveBoard = (power = 1) => {
	const t = performance.now();
	if (t - boardWave.at < DUR * 0.7 && power < boardWave.power) return;
	boardWave.at = t;
	boardWave.power = power;
	boardWave.now = t;
	if (!raf) raf = requestAnimationFrame(tick);
	if (THEME === 'fjord') {
		stomps.forEach(clearTimeout);
		stomps = STOMPS.map((at) => setTimeout(() => shakeBoard(0.22 * power), (at + 0.06) * 1000));
	}
};

export const waveClear = () => {
	boardWave.at = -1e9;
	stomps.forEach(clearTimeout);
	stomps = [];
};

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const smooth = (u: number) => u * u * (3 - 2 * u);
/** between keys [time, value] with smoothstep */
const keyed = (keys: number[][], s: number) => {
	if (s <= keys[0][0]) return keys[0][1];
	for (let i = 1; i < keys.length; i++) {
		const [a, x] = keys[i - 1];
		const [b, y] = keys[i];
		if (s <= b) return x + (y - x) * smooth((s - a) / (b - a));
	}
	return keys[keys.length - 1][1];
};

// spray: crouch → jump → land squash → rest (seconds)
const HOP_Y = [[0, 0], [0.08, 0.02], [0.19, -1], [0.3, 0], [0.36, 0.015], [0.46, 0]];
const HOP_SY = [[0, 1], [0.08, 0.84], [0.14, 1.12], [0.26, 1.02], [0.31, 0.86], [0.38, 1.04], [0.46, 1]];

// fjord: each column group stomps at these times (s), group 1 a beat after group 0
const STOMPS = [0, 0.2, 0.48, 0.68];
const STOMP_Y = [[0, 0], [0.06, -0.35], [0.11, 1], [0.2, -0.2], [0.32, 0]];
const STOMP_SY = [[0, 1], [0.06, 1.06], [0.11, 0.86], [0.2, 1.03], [0.32, 1]];

/** the pose of a cell (or a size×size block whose top-left is reel/row), in px / radians */
export const wavePose = (reel: number, row: number, size = 1): WavePose => {
	const t = (boardWave.now - boardWave.at) / 1000;
	if (t < 0 || t * 1000 >= DUR) return REST;
	const p = boardWave.power;
	const cx = reel + size / 2;
	const cy = row + size / 2;
	if (THEME === 'gallery') {
		const mid = COLS / 2;
		const off = cx - mid;
		const s = t - Math.abs(off) * 0.11 - (cy / ROWS) * 0.06;
		if (s <= 0) return REST;
		// a damped pendulum, outward first; a block swings slower and less (it is heavier)
		const side = off < 0 ? -1 : 1;
		const heavy = 1 / Math.sqrt(size);
		const r = side * 0.11 * p * heavy * Math.exp(-3.4 * s) * Math.sin(Math.PI * 2 * 1.5 * heavy * s);
		const py = -S * size * 0.5;
		return { x: py * Math.sin(r), y: py * (1 - Math.cos(r)) - S * 0.03 * p * Math.exp(-5 * s) * clamp01(s * 8), r, sx: 1, sy: 1 };
	}
	if (THEME === 'fjord') {
		const group = Math.floor(reel) % 2;
		let y = 0;
		let sy = 1;
		for (let k = group; k < STOMPS.length; k += 2) {
			const s = t - STOMPS[k] - (cy / ROWS) * 0.02;
			if (s < 0 || s > 0.32) continue;
			y = keyed(STOMP_Y, s) * S * 0.08 * p;
			sy = 1 + (keyed(STOMP_SY, s) - 1) * p;
		}
		// squashed from the floor, not the middle
		return { x: 0, y: y + (1 - sy) * S * size * 0.5, r: 0, sx: 1 + (1 - sy) * 0.6, sy };
	}
	// spray: the wave runs left to right and a little down
	const s = t - cx * 0.075 - cy * 0.035;
	if (s <= 0 || s >= 0.46) return REST;
	const sy = 1 + (keyed(HOP_SY, s) - 1) * p;
	const flip = (Math.floor(reel) + Math.floor(row)) % 2 ? 1 : -1;
	const r = flip * 0.07 * p * Math.sin(Math.PI * clamp01((s - 0.08) / 0.24)) * (1 / size);
	return { x: 0, y: keyed(HOP_Y, s) * S * 0.22 * p * (1 / Math.sqrt(size)) + (1 - sy) * S * size * 0.5, r, sx: 1 + (1 - sy) * 0.7, sy };
};
