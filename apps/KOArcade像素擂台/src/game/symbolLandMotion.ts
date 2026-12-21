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
 * A win motion has the whole HOLD_MS the cell is lit. A landing motion has to
 * arrive at rest by LAND_MS, because `ReelSymbol` flips the symbol to 'static'
 * on completion and any residual offset would snap away in one frame. Every
 * motion here is therefore built from shapes that are exactly zero at LAND_MS
 * (and at touchdown); `check_symbol_motion.mjs` asserts the last sampled frame
 * is at rest, which once caught two of these mid-lean. The table itself was
 * rewritten for Hairpin Heat on 2026-11-25 (HANDOFF.md 1125H).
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
import { pixelSnap, ART_PX } from './symbolWinMotion.ts'; // .ts: the node gates load this file directly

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
// 12-19 KO (Fang Frenzy's direction): 600 ms, every symbol its own little arrival on every stop, big enough to see
// (a tenth of a cell and more), and it still ends at rest before the next spin can start.
export const LAND_MS = 600;

// ── helpers ──────────────────────────────────────────────────────────────────
//
// `u` is the landing's progress, 0 at touchdown and 1 at LAND_MS. Every shape here is 0 at u = 0 and at u = 1, so
// a landing leaves the spinning strip's pose without a jump and is exactly at rest when ReelSymbol goes static.

const TAU = Math.PI * 2;

/** Progress 0→1 across the landing, clamped so t past the end is at rest. */
const p = (t: number) => Math.max(0, Math.min(1, t / LAND_MS));

/** 0 outside [a, a + w] (fractions of the landing); a sin² hump inside it. */
const lump = (u: number, a: number, w: number) => {
	const x = (u - a) / w;
	return x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x) ** 2;
};

/** `n` swings under a sine envelope across the whole landing. */
const sway = (u: number, n: number) => Math.sin(TAU * n * u) * Math.sin(Math.PI * u);

/** `n` swings that die away towards the end, faster than `sway` does: heavy first, settling after. */
const settle = (u: number, n: number, power: number) => Math.sin(TAU * n * u) * (1 - u) ** power;

/**
 * A turn of `r` about a point `py` cells below the art's centre (negative: above it) — a hook, a clip, a
 * flagpole's foot — instead of about the middle: the offsets that keep that point where it was.
 */
const about = (r: number, py: number) => ({ rotation: r, dx: py * Math.sin(r), dy: py * (1 - Math.cos(r)) });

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

// ── the table (KO Arcade 12-19) ──────────────────────────────────────────────
// Shape at tier 1 (ReelSymbol's LANDING_IMPACT weights it). Smaller than the win scene — the win stays the main
// show — but every symbol does its own thing each time it stops: a hop, a punch, a ring, a fizz. Whole art pixels,
// no rotation (pixelSnap); a turn is a horizontal mirror, as in the win table.

/** a hop of `h` cells over [a, a + w] of the landing (negative dy = up) */
const hopU = (u: number, a: number, w: number, h: number) => {
	const x = (u - a) / w;
	return x <= 0 || x >= 1 ? 0 : -h * 4 * x * (1 - x);
};
/** a turn about the vertical axis as a horizontal mirror over [a, a + w] */
const turnU = (u: number, a: number, w: number, turns: number) => {
	const x = (u - a) / w;
	return x <= 0 || x >= 1 ? 1 : Math.cos(TAU * turns * x);
};

const BASE_LAND_MOTION: Record<string, SymbolLandMotion> = {
	// belt: heavy leather, it drops and sags — the strap spreads wide and slowly draws back in, a lazy ripple
	H1: {
		frame: (t) => {
			const u = p(t);
			const sag = lump(u, 0, 0.75);
			return rest({ scaleX: 1 + 0.2 * sag + 0.05 * sway(u, 3), scaleY: 1 - 0.1 * sag });
		},
	},
	// trophy: top-heavy, it lands and totters side to side twice before it stands
	H2: { frame: (t) => { const u = p(t); return rest({ dx: 0.12 * settle(u, 2, 1.2), scaleY: 1 - 0.12 * lump(u, 0, 0.2) }); } },
	// gloves: they land and throw a quick one-two to the right
	H3: {
		frame: (t) => {
			const u = p(t);
			const one = lump(u, 0.1, 0.25);
			const two = lump(u, 0.45, 0.25);
			return rest({ dx: 0.16 * one + 0.11 * two, scaleX: 1 + 0.18 * one + 0.12 * two, scaleY: 1 - 0.08 * (one + two) });
		},
	},
	// poster: paper — it lands, a corner catches the air and it flips over once and slaps flat
	H4: {
		frame: (t) => {
			const u = p(t);
			const slap = lump(u, 0.7, 0.25);
			return rest({ scaleX: turnU(u, 0.1, 0.55, 1) * (1 + 0.18 * slap), scaleY: 1 - 0.18 * slap, dy: hopU(u, 0.1, 0.55, 0.12) });
		},
	},
	// soda can: it lands fizzing — a buzz side to side — and the pressure lifts it once
	H5: {
		frame: (t) => {
			const u = p(t);
			const buzz = Math.sign(Math.sin((TAU * t) / 50)) * lump(u, 0, 0.55);
			return rest({ dx: 0.04 * buzz, dy: hopU(u, 0.5, 0.4, 0.13), scaleY: 1 + 0.1 * lump(u, 0.45, 0.25) });
		},
	},
	// W floor tile: stamped down hard, then a small rebound
	W: {
		frame: (t) => {
			const u = p(t);
			const stamp = lump(u, 0, 0.3) + 0.4 * lump(u, 0.6, 0.25);
			return rest({ scaleX: 1 + 0.24 * stamp, scaleY: 1 - 0.22 * stamp, dy: hopU(u, 0.3, 0.3, 0.08) });
		},
	},
	// ring bell: it lands ringing — knocked sideways, ringing out — and flashes gold
	S: {
		frame: (t) => {
			const u = p(t);
			return rest({ dx: 0.1 * settle(u, 4, 1.6), scaleY: 1 - 0.12 * lump(u, 0, 0.2), bloomAlpha: 0.6 * lump(u, 0, 0.5), bloomTint: 0xffe27a });
		},
	},
	// the buttons. Red: it boings — a high bounce and a little one
	L1: {
		frame: (t) => {
			const u = p(t);
			const press = lump(u, 0, 0.18);
			return rest({ dy: 0.04 * press + hopU(u, 0.12, 0.42, 0.18) + hopU(u, 0.6, 0.25, 0.06), scaleX: 1 + 0.18 * press, scaleY: 1 - 0.22 * press });
		},
	},
	// blue: it lands and is pressed twice, quick
	L2: {
		frame: (t) => {
			const u = p(t);
			const press = Math.max(lump(u, 0.05, 0.22), lump(u, 0.35, 0.22));
			return rest({ scaleX: 1 + 0.18 * press, scaleY: 1 - 0.26 * press, dy: 0.04 * press, bloomAlpha: 0.45 * lump(u, 0.55, 0.4), bloomTint: 0x9fd8ff });
		},
	},
	// green: it lands skidding — slides off to one side, squashed, and scoots back into its collar
	L3: {
		frame: (t) => {
			const u = p(t);
			const skid = lump(u, 0, 0.6);
			return rest({ dx: 0.14 * skid - 0.05 * lump(u, 0.6, 0.3), scaleX: 1 + 0.14 * lump(u, 0.05, 0.3), scaleY: 1 - 0.12 * lump(u, 0.05, 0.3) });
		},
	},
	// yellow: it lands, trembles with charge and snaps up tall, then short
	L4: {
		frame: (t) => {
			const u = p(t);
			const zap = lump(u, 0.45, 0.2) - 0.6 * lump(u, 0.65, 0.2);
			return rest({ dx: 0.025 * Math.sign(Math.sin((TAU * t) / 40)) * lump(u, 0, 0.45), scaleY: 1 + 0.24 * zap, scaleX: 1 - 0.12 * zap, bloomAlpha: 0.6 * lump(u, 0.4, 0.3), bloomTint: 0xfff07a });
		},
	},
	// (HERO: Hero Squad's badge, not on a KO board)
	HERO: { frame: (t) => { const u = p(t); return rest({ scaleX: 1 + 0.12 * lump(u, 0.2, 0.5), scaleY: 1 + 0.12 * lump(u, 0.2, 0.5) }); } },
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
	Object.entries(BASE_LAND_MOTION).map(([name, motion]) => [name, pixelSnap(boostToFloor(motion, LAND_MS), ART_PX[name] ?? 1 / 42)]),
);

export const getSymbolLandMotion = (name: string): SymbolLandMotion =>
	SYMBOL_LAND_MOTION[name] ?? {
		frame: (t) => {
			const drop = Math.exp(-6 * p(t));
			return rest({ scaleX: 1 + 0.1 * drop, scaleY: 1 - 0.11 * drop });
		},
	};
