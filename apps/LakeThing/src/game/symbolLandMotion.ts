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

/**
 * What a thing is decides how it lands. The handle and the letters differ only by the numbers of one plain landing; the others make the
 * landing that thing would make, on an axis of its own (new-games/lake-thing/art/ORDERS.md 2.2). No drawn act here: a landing is code.
 */
type Lands = { /** rings down, turning */ sway?: readonly [turn: number, halves: number, damp: number]; /** gives way under its own weight, and once more at `again` */ press?: readonly [amount: number, again: number]; /** jumps up once more */ hop?: number; /** slides to its place from the side */ slide?: number };
const lands = ({ sway = [0, 1, 1], press = [0, 0], hop = 0, slide = 0 }: Lands): SymbolLandMotion => ({
	frame: (t) => {
		const u = p(t);
		const swing = sway[0] * ring(u, sway[1], sway[2]);
		const down = press[0] * (hump(u, 0.32) + (press[1] ? 0.55 * hump(u - press[1], 0.3) : 0));
		return rest({ rotation: swing, dx: 0.35 * swing + slide * (1 - u) ** 3, dy: 0.3 * down - hop * hump(u - 0.18, 0.5), scaleX: 1 + 0.7 * down, scaleY: 1 - down });
	},
});
/** the bolt comes down turning round its own long axis, once, and is in: it does not bounce */
const bolt: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		return rest({ scaleX: 1 - 0.2 * Math.sin(Math.PI * 2 * Math.min(1, u / 0.8)) ** 2, dy: 0.06 * hump(u, 1) });
	},
};
/** the hinge: its two leaves clap together three times, each time less */
const flap: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		return rest({ scaleX: 1 - 0.2 * Math.abs(Math.sin(Math.PI * 3 * u)) * (1 - u) ** 0.7 });
	},
};
/** the hex key: it tips over its short arm, once, and stands up again */
const topple: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		const a = 0.24 * hump(u - 0.12, 0.78);
		return rest({ rotation: a, dx: 0.3 * a });
	},
};
/** the dowels: they clatter, turned to one side and to the other */
const clatter: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		const s = Math.sin(Math.PI * 4 * u ** 0.8) * (1 - u);
		return rest({ dy: -0.1 * Math.abs(s), rotation: 0.09 * s });
	},
};
/** the part is a door: it falls shut round the side its hinges are on, and springs open a hair */
const slam: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		const w = 0.3 * (1 - Math.min(1, u / 0.45)) ** 2 - 0.05 * hump(u - 0.45, 0.4);
		return rest({ scaleX: 1 - w, dx: -0.5 * w });
	},
};
/** the bag: it blows itself up once, and the screws in it shake until they lie */
const settle: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		const w = 0.13 * hump(u, 0.7);
		return rest({ scaleX: 1 + w, scaleY: 1 + 0.75 * w, dx: 0.045 * Math.sin(Math.PI * 9 * u) * (1 - u) });
	},
};
/** the instructions: the star turns to its place, a little past it, and back */
const wheel: SymbolLandMotion = {
	frame: (t) => {
		const u = p(t);
		const g = 0.05 * hump(u, 0.5);
		return rest({ rotation: -0.34 * (1 - u) ** 2 * Math.cos(Math.PI * 1.5 * u), scaleX: 1 + g, scaleY: 1 + g });
	},
};
const BASE_LAND_MOTION: Record<string, SymbolLandMotion> = {
	H1: lands({ sway: [0.13, 3, 2.4] }),
	H2: flap,
	H3: topple,
	H4: bolt,
	H5: clatter,
	L1: lands({ press: [0.14, 0] }),
	L2: lands({ sway: [-0.16, 2, 1.8] }),
	L3: lands({ hop: 0.1 }),
	L4: lands({ slide: 0.12, press: [0.05, 0] }),
	L5: lands({ sway: [0.1, 7, 1.6] }),
	B: slam,
	J: settle,
	S: wheel,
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
