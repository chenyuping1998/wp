/**
 * Per-symbol win motion.
 *
 * Three reviewers rejected this game writing "poor animation", and the specific
 * failure is not that nothing moves — it is that ALL TWELVE SYMBOLS MOVE
 * IDENTICALLY. `SymbolWinAnim` ran one shared scale-overshoot plus one shared
 * sine wobble for every symbol on the board, so a winning car, a winning glass
 * of whiskey and a winning card suit were the same animation with different art
 * inside it. A reviewer watching a few hundred spins sees that immediately.
 *
 * This table is the fix: one motion per symbol, chosen to read as the thing
 * itself. In Hairpin Heat (rewritten 2026-11-25, HANDOFF 1125H) the helmet ducks
 * into its goggles, the steering wheel self-centres, the stopwatch ticks, the
 * fuel can hops and sloshes, the spark plug jolts with a blue flash, the trophy
 * badge swells and rocks, and the four royals are pit-board letters moved by
 * the wind, each mounted its own way. Nothing here needs new art — it is all
 * transforms of the existing PNG.
 *
 * ── This table survived a reskin once, and must not again ────────────────────
 *
 * Capo Nostra is a reskin of Hot Miami, and on 2026-09-07 the H1-H5 and L1-L4
 * blocks here were still BYTE-IDENTICAL to Hot Miami's — including their design
 * comments, which described objects this game does not contain. H1 was leaning
 * like a man in a Hawaiian shirt while drawing a gold signet ring; H3 was
 * pecking like a flamingo while drawing a briefcase; H4 was thumping like a
 * boombox while drawing a glass of spirit. Every one of them measured as
 * "distinct" the whole time, because the gate only ever compared these twelve
 * against EACH OTHER. `design/check_symbol_motion.mjs` now also compares each
 * symbol's own source block against the same symbol's block in the sibling app,
 * so inheriting a motion designed for a different object fails the build.
 *
 * ── Why a table of functions rather than twelve components ───────────────────
 *
 * Twelve Svelte components would be twelve copies of the same `<Sprite>`
 * boilerplate differing by a few numbers, and the thing that actually needs
 * reviewing — is symbol A's motion genuinely different from symbol B's? — would
 * be spread across twelve files where nobody can compare them. As pure
 * functions they sit side by side, and they can be MEASURED: see
 * `design/check_symbol_motion.mjs`, which samples all twelve over the same
 * window and fails the build if any two traces are too similar. That check is
 * the actual defence against the thing that got the game rejected, and it is
 * only possible because these are pure.
 *
 * If a symbol ever needs something a transform cannot express — real EQ bars on
 * the whiskey, wheels rotating independently — add a component branch in
 * `SymbolWinAnim` for that one symbol. Do not widen this type until something
 * needs it.
 *
 * ── Every beat must fit inside the win hold ─────────────────────────────────
 *
 * `SymbolWinAnim` holds a cell in the `win` state for WIN_HOLD_MS (480ms) and
 * `Board.svelte` then flips it to `postWinStatic`. So a motion built on a 1100ms
 * cycle shows the player its first 44% and nothing else, ever — the "rest" of
 * the animation is written, measured, and never seen.
 *
 * The first draft of this table had exactly that bug in four symbols. Every
 * characteristic beat now completes within HOLD_MS, and the checker samples the
 * visible window rather than an arbitrary 1400ms, so a beat that does not fit is
 * a beat the score reflects.
 *
 * ── Units ────────────────────────────────────────────────────────────────────
 *
 * `dx`/`dy` and overlay geometry are FRACTIONS OF THE CELL, not pixels (the cell
 * HEIGHT, 147 px), and this file imports nothing but `symbolFrameAct.ts`, which
 * imports nothing itself — written with its `.ts` extension so a bare node can
 * resolve it, as symbolIdleMotion.ts does. That is deliberate: it keeps the
 * table renderer-agnostic and, more usefully, keeps it loadable by a plain node
 * script. Importing `constants.ts` would pull in `types.ts`, `utils-slots` and
 * the app config, and the verification script could not run at all.
 */

import { frameActDrawMs, frameActPeakMs } from './symbolFrameAct.ts'; // .ts: the node gates load this file directly

export type SymbolWinOverlay = {
	/** asset registry key — must exist in game/assets.ts */
	key: string;
	/** cell fractions, relative to the symbol's centre */
	x: number;
	y: number;
	/** cell fractions */
	width: number;
	height: number;
	rotation: number;
	alpha: number;
	tint: number;
	/** drawn behind the symbol sprite rather than over it */
	behind?: boolean;
};

export type SymbolWinFrame = {
	scaleX: number;
	scaleY: number;
	rotation: number;
	/** cell fractions */
	dx: number;
	dy: number;
	/** additive copy of the symbol's own sprite — a specular bloom on metal */
	bloomAlpha: number;
	bloomTint: number;
	overlays: SymbolWinOverlay[];
};

export type SymbolWinMotion = {
	/**
	 * Multiplies the shared arrival overshoot. The hit itself stays common to
	 * every symbol — every win should punch — but Wild, Scatter and Tommy Gun
	 * punch harder because they are what the player is hunting.
	 */
	hitScale: number;
	/**
	 * This symbol turns continuously rather than leaning. Declared, not
	 * inferred, because `check_symbol_motion.mjs` rejects large rotations as
	 * accidental tumbling — which is the right rule for eleven of the twelve
	 * symbols and exactly wrong for the one whose identity is that it spins.
	 */
	spins?: boolean;
	/** `t` is milliseconds since the win started. */
	frame: (t: number) => SymbolWinFrame;
};

/**
 * The window a winning cell is actually on screen (SymbolWinAnim's WIN_HOLD_MS).
 * Cycle lengths are expressed against this so they cannot drift apart from it.
 */
// 2026-08-25: 620 -> 970, from the Hacksaw spec (The Luxe's symbol win spines
// are all 0.97s; the wild is 1.00s). It is also the floor their own win-tier
// table applies to the no-count-up tier — the small win takes no extra time,
// but the symbol still gets a full second to do something.
//
// It costs nothing in session time now that levels 1-5 present for 0ms: what
// used to be 620ms of symbol plus 600-2000ms of ticking count-up is now 970ms
// of symbol and no count-up at all.
// 12-19 KO: 1150 (was 970) — the scenes leap half a cell and land; they need the extra beat to come home
export const HOLD_MS = 1150;

// ── helpers ──────────────────────────────────────────────────────────────────
//
// Every shape below is 0 before its own start, so a motion begins exactly at rest when the cell lights, and
// every entry is back at rest by HOLD_MS, when `Board` hands the cell back as postWinStatic. A cell that is
// lit again (the next line, the idle replay) mounts a fresh SymbolWinAnim and starts from t = 0.

const TAU = Math.PI * 2;

/** 0 → 1 with zero slope at both ends; clamped. */
const smooth = (x: number) => {
	const c = Math.max(0, Math.min(1, x));
	return c * c * (3 - 2 * c);
};

/** 0 outside [start, start + len]; a sin² hump inside it, so it leaves rest and returns without a jolt. */
const swell = (t: number, start: number, len: number) => {
	const x = (t - start) / len;
	return x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x) ** 2;
};

/** `n` full swings under a sine envelope over [start, start + len]; 0 outside it, both ends included. */
const sway = (t: number, start: number, len: number, n: number) => {
	const x = (t - start) / len;
	return x <= 0 || x >= 1 ? 0 : Math.sin(TAU * n * x) * Math.sin(Math.PI * x);
};

/** A damped swing from `start` (0 before it); `period` and `decay` in ms. */
const ringFrom = (t: number, start: number, period: number, decay: number) =>
	t <= start ? 0 : Math.exp(-(t - start) / decay) * Math.sin((TAU * (t - start)) / period);

/** 1, easing to 0 over the last `len` ms of the hold: what puts a damped swing exactly at rest at HOLD_MS. */
const closing = (t: number, len = 180) => smooth((HOLD_MS - t) / len);

/**
 * A turn of `r` about a point `py` cells below the art's centre (negative: above it) — a hook, a clip, a
 * flagpole's foot — instead of about the middle: the offsets that keep that point where it was.
 */
const about = (r: number, py: number) => ({ rotation: r, dx: py * Math.sin(r), dy: py * (1 - Math.cos(r)) });

const rest = (over: Partial<SymbolWinFrame> = {}): SymbolWinFrame => ({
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

/**
 * The symbols with a hand-drawn act (symbolFrameAct.ts) play it at the start of every win: SymbolArt swaps the
 * drawing INSIDE the container this table moves, and the drawings run on the same `t`. So their beats are placed
 * on the drawing's own clock — `peak` is when the peak drawing comes up and `end` when the last one goes — and add
 * to the drawn gesture instead of fighting it.
 */
const DRAWN: Record<string, { peak: number; end: number }> = Object.fromEntries(
	[['H1', 'H1'], ['H2', 'H2'], ['H3', 'H3'], ['H4', 'H4'], ['H5', 'H5'], ['S', 'S'], ['L1', 'L1'], ['L2', 'L2'], ['L3', 'L3'], ['L4', 'L4'], ['HERO', 'HERO_win']].map(([name, act]) => [
		name,
		{ peak: frameActPeakMs(act), end: frameActDrawMs(act) },
	]),
);

/**
 * One art pixel as a share of the cell, per symbol (the art is 42 px on CARD 0.86 / LOW 0.74 / SPECIAL 1.04 of the
 * cell; HERO's badge 56 px on 1.2). Hero Squad is pixel art drawn with nearest sampling: a symbol that slides by
 * 1.4 art pixels shimmers, so every offset and every change of size is snapped to whole art pixels (pixelSnap
 * below) and nothing turns — a rotated pixel sprite is a jagged one.
 */
export const ART_PX: Record<string, number> = {
	H1: 0.86 / 42, H2: 0.86 / 42, H3: 0.86 / 42, H4: 0.86 / 42, H5: 0.86 / 42,
	L1: 0.74 / 42, L2: 0.74 / 42, L3: 0.74 / 42, L4: 0.74 / 42,
	W: 1.04 / 42, S: 1.04 / 42, HERO: 1.2 / 56,
};

// ── the table (KO Arcade 12-19, Fang Frenzy's direction: big, funny, every symbol its own little scene) ──────
// The drawn act (symbolFrameAct.ts) carries the detail inside the art; this carries the whole object out of its
// cell and back: leaps of a third to half a cell, squash and stretch on every take-off and landing, and pixel-safe
// turns — a horizontal mirror stepped through whole art pixels (scaleX 1 → 0 → -1 → 1), never a rotation, so the
// sprite stays crisp. The card under it (SymbolCard) stays put. Every scene starts and ends exactly at rest.

/** a jump of height `h` cells over [start, start + len]: 0 outside, a parabola inside (negative dy = up) */
const hop = (t: number, start: number, len: number, h: number) => {
	const x = (t - start) / len;
	return x <= 0 || x >= 1 ? 0 : -h * 4 * x * (1 - x);
};
/** a squash on a landing (or a crouch before a take-off): wide and low at `at`, back over `len` */
const squashAt = (t: number, at: number, len: number, amount: number) => {
	const s = swell(t, at - len * 0.2, len);
	return { scaleX: 1 + amount * s, scaleY: 1 - amount * s };
};
/** stretched tall while it flies (the take-off and the fall), from the slope of the jump */
const stretchIn = (t: number, start: number, len: number, amount: number) => {
	const x = (t - start) / len;
	if (x <= 0 || x >= 1) return { scaleX: 1, scaleY: 1 };
	const v = Math.abs(1 - 2 * x); // fastest at take-off and touch-down
	return { scaleX: 1 - amount * 0.5 * v, scaleY: 1 + amount * v };
};
/** `turns` full turns about the vertical axis over [start, start + len], drawn as a horizontal mirror */
const turnX = (t: number, start: number, len: number, turns: number) => {
	const x = (t - start) / len;
	return x <= 0 || x >= 1 ? 1 : Math.cos(TAU * turns * smooth(x));
};
/** a hard chatter side to side, `period` ms, square-ish (a shaken can, a charging button) */
const chatter = (t: number, period: number) => (Math.sin((TAU * t) / period) >= 0 ? 1 : -1);
const mul = (...parts: { scaleX: number; scaleY: number }[]) =>
	parts.reduce((acc, p) => ({ scaleX: acc.scaleX * p.scaleX, scaleY: acc.scaleY * p.scaleY }), { scaleX: 1, scaleY: 1 });

const BASE_WIN_MOTION: Record<string, SymbolWinMotion> = {
	// championship belt: crouches, is hoisted high overhead and shaken there in triumph — three hard shakes — then
	// slams back into its cell with a heavy squash and a gold flash
	H1: {
		hitScale: 1.15,
		frame: (t) => {
			const up = smooth((t - 140) / 200) * smooth((860 - t) / 150);
			const shake = t > 360 && t < 700 ? 0.045 * chatter(t - 360, 110) : 0;
			const sc = mul(squashAt(t, 90, 150, 0.16), stretchIn(t, 140, 220, 0.18), squashAt(t, 900, 220, 0.24));
			return rest({ ...sc, dy: -0.44 * up, dx: shake, bloomAlpha: 0.6 * swell(t, 860, 260), bloomTint: 0xffd36a });
		},
	},
	// trophy: three hops, each higher; on the third it turns a full circle in the air (the streamers burst at the
	// top in the drawing) and lands with a squash that wobbles twice
	H2: {
		hitScale: 1.1,
		frame: (t) => {
			const dy = hop(t, 40, 200, 0.1) + hop(t, 270, 230, 0.2) + hop(t, 530, 330, 0.42);
			const sc = mul(
				squashAt(t, 250, 120, 0.14), squashAt(t, 510, 120, 0.18), squashAt(t, 880, 160, 0.24),
				{ scaleX: 1 + 0.08 * ringFrom(t, 960, 160, 90) * closing(t), scaleY: 1 },
			);
			return rest({ ...sc, scaleX: sc.scaleX * turnX(t, 560, 280, 1), dy });
		},
	},
	// boxing gloves: wind back (crouched, leaning away), then a straight right — the gloves fly a third of a cell
	// out of the cell stretched long, hold on the contact, bounce back past rest and throw a quick second jab
	H3: {
		hitScale: 1.05,
		frame: (t) => {
			const wind = smooth(t / 200) * (1 - smooth((t - 220) / 50));
			const punch = smooth((t - 220) / 70) * (1 - smooth((t - 470) / 160));
			const jab = swell(t, 700, 180);
			const recoil = swell(t, 520, 200);
			const dx = -0.12 * wind + 0.34 * punch - 0.07 * recoil + 0.16 * jab;
			const sc = mul(
				{ scaleX: 1 - 0.1 * wind + 0.32 * swell(t, 220, 120) + 0.12 * swell(t, 700, 120), scaleY: 1 + 0.06 * wind - 0.14 * swell(t, 220, 120) },
				squashAt(t, 300, 120, 0.1),
			);
			return rest({ ...sc, dx, bloomAlpha: 0.65 * swell(t, 270, 140) + 0.4 * swell(t, 760, 120), bloomTint: 0xff8a4a });
		},
	},
	// fight poster: a gust tears it loose — it lifts off, flips over and back twice like a flyer in the wind,
	// drifting side to side, then slaps flat onto its cell (squashed wide)
	H4: {
		hitScale: 1,
		frame: (t) => {
			const air = smooth((t - 80) / 220) * smooth((820 - t) / 180);
			const drift = 0.14 * Math.sin((TAU * (t - 80)) / 620) * air;
			const sc = mul(squashAt(t, 860, 200, 0.26), stretchIn(t, 80, 160, 0.12));
			return rest({ ...sc, scaleX: sc.scaleX * turnX(t, 160, 620, 2), dy: -0.3 * air, dx: drift });
		},
	},
	// soda can: shaken harder and harder (it swells with the pressure), then the ring-pull pops and the can rockets
	// up half a cell, stretched thin, falls back, squashes and wobbles
	H5: {
		hitScale: 1,
		frame: (t) => {
			const shaking = t < 420 ? smooth(t / 420) : 0;
			const swellP = 0.1 * smooth(t / 420) * (1 - smooth((t - 420) / 60));
			const dy = hop(t, 430, 420, 0.5);
			const sc = mul(
				{ scaleX: 1 + swellP, scaleY: 1 + swellP },
				stretchIn(t, 430, 420, 0.3),
				squashAt(t, 860, 180, 0.26),
				{ scaleX: 1, scaleY: 1 + 0.08 * ringFrom(t, 950, 150, 80) * closing(t) },
			);
			return rest({ ...sc, dx: 0.06 * shaking * chatter(t, 50), dy, bloomAlpha: 0.55 * swell(t, 420, 180), bloomTint: 0xbff4ff });
		},
	},
	// the four arcade buttons, four different jokes.
	// red: pressed flat, it springs — BOING — high out of its cell and bounces twice, smaller each time
	L1: {
		hitScale: 0.95,
		frame: (t) => {
			const press = swell(t, 0, 240);
			const dy = 0.06 * press + hop(t, 200, 380, 0.4) + hop(t, 580, 200, 0.12) + hop(t, 780, 140, 0.05);
			const sc = mul({ scaleX: 1 + 0.2 * press, scaleY: 1 - 0.3 * press }, stretchIn(t, 200, 380, 0.24), squashAt(t, 590, 100, 0.2), squashAt(t, 790, 90, 0.12));
			return rest({ ...sc, dy, bloomAlpha: 0.5 * swell(t, 240, 260), bloomTint: 0xff8a7a });
		},
	},
	// blue: button mash — six rapid presses, jittering, the last one slams and it pops up lit
	L2: {
		hitScale: 0.95,
		frame: (t) => {
			let press = 0;
			for (let i = 0; i < 6; i++) press = Math.max(press, swell(t, 40 + i * 95, 85));
			const pop = swell(t, 650, 260);
			const jitter = t > 40 && t < 620 ? 0.035 * chatter(t, 95) : 0;
			return rest({ scaleX: 1 + 0.16 * press + 0.14 * pop, scaleY: 1 - 0.26 * press + 0.18 * pop, dx: jitter, dy: 0.04 * press - 0.12 * pop, bloomAlpha: 0.6 * pop, bloomTint: 0x9fd8ff });
		},
	},
	// green: pressed, it shoots out of its collar like a pinball — ricocheting off the cell's left and right walls
	// on the way up, a last bounce, and it drops back in with a clunk
	L3: {
		hitScale: 0.95,
		frame: (t) => {
			const press = swell(t, 0, 180);
			const up = smooth((t - 160) / 200) * smooth((800 - t) / 160);
			const x = Math.max(0, (t - 160) / 620);
			const tri = x >= 1 ? 0 : (2 / Math.PI) * Math.asin(Math.sin(TAU * 1.5 * x));
			const wall = Math.abs(tri) > 0.97 ? 1 : 0;
			const sc = mul({ scaleX: 1 + 0.18 * press - 0.12 * wall, scaleY: 1 - 0.24 * press + 0.08 * wall }, squashAt(t, 830, 160, 0.22));
			return rest({ ...sc, dx: 0.2 * tri * up, dy: 0.05 * press - 0.26 * up, bloomAlpha: 0.5 * wall + 0.4 * swell(t, 820, 220), bloomTint: 0xb6ff9a });
		},
	},
	// yellow: held down, it charges — trembling, swelling with light — then rockets up half a cell stretched thin
	// and lands hard
	L4: {
		hitScale: 0.95,
		frame: (t) => {
			const hold = smooth(t / 120) * (1 - smooth((t - 440) / 40));
			const dy = 0.05 * hold + hop(t, 460, 400, 0.5);
			const sc = mul({ scaleX: 1 + 0.14 * hold, scaleY: 1 - 0.2 * hold }, stretchIn(t, 460, 400, 0.38), squashAt(t, 870, 180, 0.28));
			return rest({ ...sc, dy, dx: t < 440 ? 0.03 * hold * chatter(t, 60) : 0, bloomAlpha: 0.8 * hold * smooth(t / 440), bloomTint: 0xfff07a });
		},
	},
	// ring bell: struck twice — each strike knocks it sideways ringing hard (a fast damped swing), the second
	// strike lifts it off the cell and it lands on the last ring
	S: {
		hitScale: 1.3,
		frame: (t) => {
			const ring = 0.12 * ringFrom(t, 60, 70, 150) + 0.15 * ringFrom(t, 480, 70, 170);
			const dy = hop(t, 480, 360, 0.24);
			const sc = mul(squashAt(t, 70, 120, 0.14), squashAt(t, 860, 160, 0.2));
			return rest({ ...sc, dx: ring * closing(t), dy, bloomAlpha: 0.7 * swell(t, 60, 160) + 0.8 * swell(t, 480, 200), bloomTint: 0xffe27a });
		},
	},
	// W floor tile: it rises and STOMPS twice, the second time from higher, flattening hard both times
	W: {
		hitScale: 1.3,
		frame: (t) => {
			const dy = hop(t, 40, 300, 0.18) + hop(t, 420, 400, 0.34);
			const sc = mul(squashAt(t, 340, 150, 0.26), squashAt(t, 820, 200, 0.34), stretchIn(t, 420, 400, 0.18));
			return rest({ ...sc, dy, bloomAlpha: 0.45 * swell(t, 340, 160) + 0.6 * swell(t, 820, 220), bloomTint: 0xfff1c4 });
		},
	},
	// (HERO: Hero Squad's badge, not on a KO board; kept so a stale book cannot crash the table)
	HERO: {
		hitScale: 1.2,
		frame: (t) => rest({ dy: hop(t, 60, 400, 0.3), ...squashAt(t, 470, 160, 0.2) }),
	},
};

/**
 * Raise everything to a floor of BOLDNESS, and never shrink anything.
 *
 * ── Why this replaced a flat multiplier ─────────────────────────────────────
 *
 * The tables were written to be DISTINGUISHABLE from each other, and
 * `check_symbol_motion.mjs` measures exactly that — correlation distance on
 * z-scored traces, deliberately blind to amplitude. Nothing measured whether a
 * motion was big enough to SEE, and most were not: H2 moved 1.6px on a 118px
 * cell, H1 3.9px. That went out as a flat x3, which made them visible (H2 12
 * degrees, H1 11.8px) and scored the same `poor animation` tag a third time.
 *
 * The instruction after that round was 大破大立 — either make it big or take it
 * out. A flat multiplier cannot deliver that, because it preserves the ratio
 * between the loudest and the quietest: at any gain that makes H2 bold, W and S
 * are through the roof. So each symbol is now raised until its OWN loudest
 * channel reaches the floor below, and a symbol already past the floor is left
 * exactly where it is. The hierarchy survives at the top; the bottom is gone.
 *
 * Applied here rather than in the component so the numbers the gate checks are
 * the numbers that ship — including the floor itself, which
 * `check_symbol_motion.mjs` now asserts as a failure rather than a report.
 *
 * Rotation is not touched on a spinner: S's identity is that it turns, and a
 * different rate is a different symbol, not a louder one. bloomAlpha and overlay
 * alphas are left alone as well — they are already at 0.75 and cannot get
 * brighter, and clamping them would flatten the tops of the medallion glints,
 * which is a shape change.
 */
// 2026-09-27: halved, as Deadwood's was. The old 15°/12px/15% floor turned
// every symbol into a big wobble; the motions above are specific instead.

export const VISIBLE_FLOOR = {
	rotation: 0.12,
	offset: 0.05,
	scale: 0.08,
};

/** The gate's own limits, restated so a boost stops short of them. */
export const MOTION_BOUNDS = { rotation: 0.55, offset: 0.22, scale: 0.5 };

/** No motion is multiplied past this, whatever the floor asks for. */
const MAX_GAIN = 4;

/**
 * A channel this quiet is incidental, not part of the gesture, and is ignored
 * when deciding the gain.
 *
 * Without it one stray pixel drives everything: when H4's win was still a
 * speaker thump (scale) with a 1.4px bob on it, asking that 1.4px to reach a
 * 12px floor demanded 8x, which took the whole symbol to +-50% scale. A channel under 15%
 * of its floor is a detail of the shape, so it rides along at whatever gain the
 * real channels ask for.
 */
const RELEVANT = 0.15;

/**
 * Nothing ends up more than twice the floor either.
 *
 * 大破大立 is a floor, not licence for a symbol to swing 40 degrees because its
 * quietest relevant channel happened to need 6x. The band this produces —
 * every symbol between one and two times the floor on the channels it actually
 * uses — is what keeps twelve bold motions on one board from becoming noise.
 */
const CEILING = 2;
const MARGIN = 1.03;

export const boostToFloor = <T extends SymbolWinMotion>(
	motion: T,
	windowMs: number,
	floor = VISIBLE_FLOOR,
): T => {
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
	if (!motion.spins) consider(peakRotation, floor.rotation, MOTION_BOUNDS.rotation);
	consider(peakOffset, floor.offset, MOTION_BOUNDS.offset);
	consider(peakScale, floor.scale, MOTION_BOUNDS.scale);
	if (!wanted.length) return motion;

	// The LARGEST gain any channel that is part of the gesture asks for, held
	// back by the smallest the bounds and the ceiling allow.
	//
	// Taking the smallest wanted — the first draft — stops boosting the moment
	// any one channel reaches the floor, which quietly SHRANK the symbols that
	// move on two axes: H3 went from 18.9 degrees under the old flat x3 to 12.6.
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

/**
 * Whole art pixels (see ART_PX): offsets round to the nearest art pixel and a change of size to the nearest whole
 * pixel of the art's 42 (so an edge steps out a pixel at a time instead of resampling every frame).
 */
export const pixelSnap = <T extends { frame: (t: number) => SymbolWinFrame }>(motion: T, artPx: number): T => {
	const q = (v: number) => Math.round(v / artPx) * artPx;
	return {
		...motion,
		frame: (t: number) => {
			const f = motion.frame(t);
			return { ...f, dx: q(f.dx), dy: q(f.dy), scaleX: 1 + q(f.scaleX - 1), scaleY: 1 + q(f.scaleY - 1), rotation: 0 };
		},
	};
};

export const SYMBOL_WIN_MOTION: Record<string, SymbolWinMotion> = Object.fromEntries(
	Object.entries(BASE_WIN_MOTION).map(([name, motion]) => [
		name,
		pixelSnap(boostToFloor(motion, HOLD_MS), ART_PX[name] ?? 1 / 42),
	]),
);

/**
 * Motion for a symbol name. Falls back to a neutral breathe rather than
 * throwing: an unknown symbol should animate blandly, not crash the board.
 */
export const getSymbolWinMotion = (name: string): SymbolWinMotion =>
	SYMBOL_WIN_MOTION[name] ?? {
		hitScale: 1,
		frame: (t) => rest({ rotation: 0.05 * Math.sin(t / 360) }),
	};
