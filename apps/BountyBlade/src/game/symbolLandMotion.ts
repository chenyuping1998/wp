/**
 * Per-symbol LANDING motion.
 *
 * The companion of `symbolWinMotion.ts`, and the same bug one beat earlier.
 * Three reviewers rejected this game writing "poor animation". The win state was
 * fixed on 2026-08-19 by giving each symbol its own motion; landing was left
 * running ONE shared squash — `SymbolSprite` hammered every tile to 1.12/0.82,
 * rebounded, and settled, with nothing varying but the amplitude. So a
 * briefcase dropping onto the grid and a card-suit chip dropping onto the grid
 * were the same 240ms of motion at two sizes.
 *
 * ── And the same reskin trap as the win table ────────────────────────────────
 *
 * On 2026-09-07 four of these blocks were still byte-identical to Hot Miami's,
 * describing a flamingo alighting and a boombox being dropped on a board that
 * now draws a briefcase and a whiskey glass. `check_symbol_motion.mjs` compares
 * each symbol's block against the sibling app's block for the SAME symbol key,
 * so that cannot pass again.
 *
 * Landing is seen far more often than winning: every symbol lands on every spin
 * and only a few of them ever win. If "all twelve move the same" is the thing
 * that reads as cheap, this is where a reviewer meets it first.
 *
 * ── Same contract as the win table ───────────────────────────────────────────
 *
 * Pure functions of `t` (ms since the symbol touched down), fractions of the
 * cell for offsets, no imports beyond the shared frame types — so
 * `design/check_symbol_motion.mjs` can load it in plain node and MEASURE that no
 * two of them are alike, rather than the repo asserting it.
 *
 * ── Landing is one-shot, and it must end ─────────────────────────────────────
 *
 * A win motion loops for as long as the cell is lit. A landing motion has to
 * arrive at rest by LAND_MS, because `ReelSymbol` flips the symbol to 'static'
 * on completion and any residual offset would snap away in one frame. Every
 * motion here therefore decays; `check_symbol_motion.mjs` asserts the last
 * sampled frame is at rest, which caught two of these mid-lean.
 *
 * ── Amplitude is not this table's job ────────────────────────────────────────
 *
 * `ReelSymbol` grades symbols by tier (Scatter 1.25 … the lows 0.7) and
 * `SymbolSprite` multiplies every deviation from rest by it. These functions are
 * written at tier 1 and describe SHAPE only, which is also what the checker
 * compares. Weight and character are two different questions and they stay in
 * two different places.
 */

import type { SymbolWinFrame, SymbolWinOverlay } from './symbolWinMotion';

export type SymbolLandOverlay = SymbolWinOverlay;
export type SymbolLandFrame = SymbolWinFrame;

export type SymbolLandMotion = {
	/**
	 * This symbol turns through a large angle on arrival by design (the Scatter
	 * lands still spinning). Declared for the same reason as in the win table:
	 * the checker rejects big rotations as accidental tumbling, which is right
	 * for eleven of the twelve.
	 */
	spins?: boolean;
	/** `t` is milliseconds since touchdown. */
	frame: (t: number) => SymbolLandFrame;
};

/**
 * How long a landing takes. The old shared squash was 70+90+80 = 240ms of
 * tweens, and that budget is kept: reels stop in a cascade, so lengthening the
 * settle would push each reel's arrival into the next one's.
 */
export const LAND_MS = 240;

// ── helpers ──────────────────────────────────────────────────────────────────

/** Progress 0→1 across the landing, clamped so t past the end is at rest. */
const p = (t: number) => Math.max(0, Math.min(1, t / LAND_MS));

/** Decaying oscillation: a struck thing ringing down. `n` = half-cycles. */
const ring = (u: number, n: number, damp = 4.2) => Math.exp(-damp * u) * Math.sin(Math.PI * n * u);

/** One 0→1→0 hump over the first `width` of the landing, flat after. */
const hump = (u: number, width: number) => (u >= width ? 0 : Math.sin((Math.PI * u) / width));

/** Falls from 1 to 0 over the first `width`, flat after. */
const fade = (u: number, width: number) => (u >= width ? 0 : 1 - u / width);

/** Ramps 0→1 between `at` and `at + width`, flat either side. */
const step = (u: number, at: number, width: number) =>
	u <= at ? 0 : u >= at + width ? 1 : (u - at) / width;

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

// ── the table (Bounty Blade) ─────────────────────────────────────────────────
// Shape only, at tier 1; every motion decays to rest by LAND_MS. One idea per symbol, taken from
// the drawn object, and no two symbols lead with the same channel in the same way.
const BASE_LAND_MOTION: Record<string, SymbolLandMotion> = {
	// oni mask: hung on cords, so it arrives swinging from the top and rings down
	H1: { frame: (t) => { const u = p(t); return rest({ rotation: 0.16 * ring(u, 3, 3.2), dx: 0.05 * ring(u, 3, 3.2), scaleY: 1 - 0.03 * Math.exp(-9 * u) }); } },
	// straw hat: light and wide, it floats the last bit and the brim flexes
	H2: { frame: (t) => { const u = p(t); return rest({ dy: -0.07 * hump(u, 0.8), rotation: 0.13 * ring(u, 2, 3), dx: 0.03 * ring(u, 2, 3) }); } },
	// sake flask: heavy base, lands and rocks once to the side
	H3: { frame: (t) => { const u = p(t); const tip = u < 0.3 ? Math.sin((Math.PI / 2) * (u / 0.3)) : Math.cos((Math.PI / 2) * ((u - 0.3) / 0.7)); return rest({ rotation: 0.13 * tip, dx: 0.03 * tip, scaleY: 1 - 0.04 * Math.exp(-10 * u) }); } },
	// rice balls: soft, the squashiest arrival on the board
	H4: { frame: (t) => { const u = p(t); const d = Math.exp(-4.5 * u) * Math.cos(Math.PI * 3 * u); return rest({ scaleX: 1 + 0.16 * d, scaleY: 1 - 0.18 * d, dy: 0.03 * Math.max(0, d) }); } },
	// koban: metal, no squash; a short sideways chatter and a glint
	H5: { frame: (t) => { const u = p(t); return rest({ dx: 0.13 * ring(u, 4, 4), dy: -0.02 * hump(u, 0.35), bloomAlpha: 0.5 * hump(u, 0.7), bloomTint: 0xffe9b0 }); } },
	// WILD sign: drops on its rope and swings wide
	W: { frame: (t) => { const u = p(t); return rest({ rotation: -0.2 * ring(u, 2, 2.6), dx: -0.07 * ring(u, 2, 2.6), dy: 0.03 * fade(u, 0.3) }); } },
	// VOLLEY: spins in the last quarter turn and snaps square
	FIRE: { frame: (t) => { const u = p(t); const e = 1 - step(u, 0, 0.6); return rest({ rotation: -0.5 * e * e, dy: -0.03 * hump(u, 0.5) }); } },
	// DUEL: slams in and shudders like two blades meeting
	VS: { frame: (t) => { const u = p(t); return rest({ scaleX: 1 + 0.18 * Math.exp(-7 * u), scaleY: 1 + 0.1 * Math.exp(-7 * u), dx: 0.05 * ring(u, 8, 6) }); } },
	// SLASH: arrives along the cut, overshoots and returns
	KILL: { frame: (t) => { const u = p(t); const o = Math.exp(-5 * u) * Math.sin(Math.PI * 1.5 * u); return rest({ dx: 0.15 * o, dy: -0.1 * o }); } },
	// wanted poster: slapped onto the board, the paper ripples
	S: { frame: (t) => { const u = p(t); return rest({ scaleX: 1 + 0.17 * Math.exp(-8 * u), scaleY: 1 - 0.1 * Math.exp(-8 * u) + 0.08 * ring(u, 5, 4), rotation: 0.09 * ring(u, 4, 4) }); } },
	// the lettered tags: four small, different taps
	L1: { frame: (t) => rest({ dx: -0.1 * Math.exp(-7 * p(t)) * (1 - p(t)) }) },
	L2: { frame: (t) => rest({ rotation: 0.17 * ring(p(t), 2, 4.5) }) },
	L3: { frame: (t) => { const h = hump(p(t), 0.55); return rest({ scaleY: 1 + 0.15 * h, scaleX: 1 - 0.05 * h }); } },
	L4: { frame: (t) => { const u = p(t); return rest({ scaleX: 1 - 0.12 * hump(u, 0.7), dx: 0.03 * ring(u, 3, 5) }); } },
};

/**
 * The landing floor. Same idea as the win table's — see `VISIBLE_FLOOR` in
 * symbolWinMotion.ts for the argument — and a little lower on every channel,
 * because a landing has 240ms to happen in AND to be back at rest by the end of
 * it. At the win table's floor H1's lean reaches 26 degrees and has to unwind
 * inside a quarter of a second, which reads as a snap rather than as weight.
 */
export const LAND_FLOOR = {
	/** ~11.5 degrees */
	rotation: 0.2,
	/** cell fractions: 0.085 is ~10px */
	offset: 0.085,
	scale: 0.14,
};

/**
 * A local copy of `boostToFloor` from symbolWinMotion.ts, deliberately
 * duplicated.
 *
 * A VALUE import would have to be written `'./symbolWinMotion.ts'` with the
 * extension for a bare `node --experimental-strip-types` to resolve it, and
 * being loadable by bare node is the whole reason this file imports nothing
 * (see the header): it is what lets `design/check_symbol_motion.mjs` measure the
 * shipped table rather than a re-implementation of it. Twenty lines of
 * duplication is cheaper than making the gate unable to run.
 */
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
		// MARGIN, not decoration: the peak here is found on a 5ms grid and the
		// gate samples on a 10ms one, so a motion boosted to land exactly ON the
		// floor measures a hair under it there and fails. Aim 3% over.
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

export const SYMBOL_LAND_MOTION: Record<string, SymbolLandMotion> = Object.fromEntries(
	Object.entries(BASE_LAND_MOTION).map(([name, motion]) => [name, boostToFloor(motion, LAND_MS)]),
);

export const getSymbolLandMotion = (name: string): SymbolLandMotion =>
	SYMBOL_LAND_MOTION[name] ?? {
		frame: (t) => {
			const drop = Math.exp(-6 * p(t));
			return rest({ scaleX: 1 + 0.1 * drop, scaleY: 1 - 0.11 * drop });
		},
	};
