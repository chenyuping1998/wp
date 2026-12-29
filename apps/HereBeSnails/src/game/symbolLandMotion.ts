/**
 * How each symbol comes down. Every symbol lands on every spin and few ever pay, so this is where a player first sees
 * whether the things on the board are things.
 *
 * Same contract as symbolWinMotion.ts: pure functions of `t` (ms since touchdown), fractions of the cell, no value imports,
 * measured by design/check_symbol_motion.mjs. A landing is over at LAND_MS and must be at rest there: the cell goes static.
 * How heavy a symbol is, is ReelSymbol's business; this table is shape only.
 */
import type { SymbolWinFrame, SymbolWinOverlay } from './symbolWinMotion';

export type SymbolLandOverlay = SymbolWinOverlay;
export type SymbolLandFrame = SymbolWinFrame;

export type SymbolLandMotion = {
	/** goes all the way round: the check does not take it for a symbol that has come loose */
	spins?: boolean;
	/** `t` is milliseconds since touchdown */
	frame: (t: number) => SymbolLandFrame;
};

/** The reels do not wait for it: a landing runs in its own cell, and a win cuts in when it starts. */
export const LAND_MS = 420;
/** turbo keeps the landing, faster (house rule A7) */
export const LAND_TURBO_PACE = 1.6;
/** the first moments ease into the move instead of starting at its widest */
const ATTACK_MS = 50;

// ── helpers ──────────────────────────────────────────────────────────────────

const p = (t: number) => Math.max(0, Math.min(1, t / LAND_MS));
/** a struck thing ringing down; `n` = half-swings, over by the end */
const ring = (u: number, n: number, damp: number) => Math.exp(-damp * u) * Math.sin(Math.PI * n * u) * (1 - u);
/** 0 -> 1 -> 0 over the first `width`, flat after */
const hump = (u: number, width: number) => (u <= 0 || u >= width ? 0 : Math.sin((Math.PI * u) / width));
/** a knock at `at`: there at once, gone at the pace of `decay` */
const knock = (u: number, at: number, decay: number) => (u < at ? 0 : Math.exp(-decay * (u - at)) * (1 - u));

const rest = (over: Partial<SymbolLandFrame> = {}): SymbolLandFrame => ({
	scaleX: 1,
	scaleY: 1,
	rotation: 0,
	dx: 0,
	dy: 0,
	bloomAlpha: 0,
	bloomTint: 0xffffff,
	overlays: [],
	...over,
});

// ── the table ────────────────────────────────────────────────────────────────

const BASE_LAND_MOTION: Record<string, SymbolLandMotion> = {
	// WILD is never dealt: this is a cell turning into one. The leaf is laid on too large, pressed down, and rubbed until it shines.
	W: {
		frame: (t) => {
			const u = p(t);
			const press = 0.26 * knock(u, 0, 7) - 0.09 * hump(u - 0.26, 0.3);
			return rest({ scaleX: 1 + press, scaleY: 1 + press, dx: 0.045 * Math.sin(Math.PI * 6 * u) * hump(u - 0.3, 0.6), bloomAlpha: 0.65 * hump(u - 0.24, 0.62), bloomTint: 0xffd978 });
		},
	},
	// SWORD: stuck into the page by its point, and the blade hums.
	H1: {
		frame: (t) => {
			const u = p(t);
			const hum = ring(u, 11, 1.9);
			return rest({ dx: 0.075 * hum, rotation: 0.055 * hum, dy: 0.07 * knock(u, 0, 8.5) });
		},
	},
	// LANTERN: its ring catches, the rest swings out and back.
	H2: {
		frame: (t) => {
			const u = p(t);
			const swing = ring(u, 3, 2.4);
			return rest({ rotation: 0.13 * swing, dx: -0.05 * swing, scaleY: 1 - 0.13 * knock(u, 0, 7) });
		},
	},
	// SALT CELLAR: heavy. The pot takes the drop, then the lid comes down on top of it.
	M1: {
		frame: (t) => {
			const u = p(t);
			const pot = hump(u, 0.3);
			const lid = hump(u - 0.24, 0.34);
			return rest({ scaleX: 1 + 0.12 * pot - 0.07 * lid, scaleY: 1 - 0.16 * pot + 0.12 * lid, dy: 0.05 * pot });
		},
	},
	// HERRING: a wet slap, then it lies there.
	M2: {
		frame: (t) => {
			const u = p(t);
			const hit = knock(u, 0, 9) + 0.55 * knock(u, 0.4, 12);
			return rest({ scaleX: 1 + 0.1 * hit, scaleY: 1 - 0.17 * hit, dy: 0.05 * hit });
		},
	},
	// CARROT: arrives rolling and rolls to a stop.
	L1: {
		frame: (t) => {
			const u = p(t);
			const left = (1 - u) ** 2 * Math.cos(Math.PI * 1.6 * u);
			return rest({ rotation: -0.3 * left, dx: -0.1 * left });
		},
	},
	// BUCKET: set down on the edge of its foot, and it wobbles.
	L2: {
		frame: (t) => {
			const u = p(t);
			const lean = ring(u, 4.6, 1.1);
			return rest({ rotation: 0.21 * lean, dx: 0.095 * lean, scaleY: 1 - 0.06 * hump(u, 0.22) });
		},
	},
};

/** as VISIBLE_FLOOR in symbolWinMotion.ts, a little lower: a landing has less time to get there and back */
export const LAND_FLOOR = {
	/** ~11.5 degrees */
	rotation: 0.2,
	/** cell fractions: 0.085 is ~10px */
	offset: 0.085,
	scale: 0.14,
};

// the same raise as symbolWinMotion.ts makes: written out again because this file may import no values (plain node loads it)
const MAX_GAIN = 4;
const RELEVANT = 0.15;
const CEILING = 2;
const MARGIN = 1.03;
const BOUNDS = { rotation: 0.55, offset: 0.22, scale: 0.5 };

const boostToFloor = (motion: SymbolLandMotion, windowMs: number): SymbolLandMotion => {
	let peakRotation = 0;
	let peakOffset = 0;
	let peakScale = 0;
	for (let t = 0; t <= windowMs; t += 5) {
		const f = motion.frame(t);
		peakRotation = Math.max(peakRotation, Math.abs(f.rotation));
		peakOffset = Math.max(peakOffset, Math.abs(f.dx), Math.abs(f.dy));
		peakScale = Math.max(peakScale, Math.abs(f.scaleX - 1), Math.abs(f.scaleY - 1));
	}
	const wanted: number[] = [];
	const allowed: number[] = [MAX_GAIN];
	const consider = (peak: number, floorValue: number, bound: number) => {
		if (peak <= 1e-6) return;
		// 3% over: the check samples on another grid
		if (peak >= floorValue * RELEVANT) wanted.push((floorValue * MARGIN) / peak);
		allowed.push(Math.min(bound / peak, (floorValue * CEILING) / peak));
	};
	if (!motion.spins) consider(peakRotation, LAND_FLOOR.rotation, BOUNDS.rotation);
	consider(peakOffset, LAND_FLOOR.offset, BOUNDS.offset);
	consider(peakScale, LAND_FLOOR.scale, BOUNDS.scale);
	if (!wanted.length) return motion;

	const gain = Math.max(1, Math.min(Math.max(...wanted), ...allowed));
	if (gain === 1) return motion;

	return {
		...motion,
		frame: (t: number) => {
			const f = motion.frame(t);
			return {
				...f,
				scaleX: 1 + (f.scaleX - 1) * gain,
				scaleY: 1 + (f.scaleY - 1) * gain,
				rotation: motion.spins ? f.rotation : f.rotation * gain,
				dx: f.dx * gain,
				dy: f.dy * gain,
			};
		},
	};
};

const attack = (motion: SymbolLandMotion): SymbolLandMotion => ({
	...motion,
	frame: (t: number) => {
		const f = motion.frame(t);
		const k = Math.max(0, Math.min(1, t / ATTACK_MS));
		return {
			...f,
			scaleX: 1 + (f.scaleX - 1) * k,
			scaleY: 1 + (f.scaleY - 1) * k,
			rotation: f.rotation * k,
			dx: f.dx * k,
			dy: f.dy * k,
		};
	},
});

export const SYMBOL_LAND_MOTION: Record<string, SymbolLandMotion> = Object.fromEntries(
	Object.entries(BASE_LAND_MOTION).map(([name, motion]) => [name, boostToFloor(attack(motion), LAND_MS)]),
);

export const getSymbolLandMotion = (name: string): SymbolLandMotion =>
	SYMBOL_LAND_MOTION[name] ?? {
		frame: (t) => {
			const drop = Math.exp(-6 * p(t));
			return rest({ scaleX: 1 + 0.1 * drop, scaleY: 1 - 0.11 * drop });
		},
	};
