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
export const HOLD_MS = 970;
/** the low letters' drawn win act (633 ms) plus a frame: their code motion starts after it (12-03) */
const LOW_DRAWN_MS = 640;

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
 * The eight symbols with a hand-drawn act (symbolFrameAct.ts) play it at the start of every win: SymbolArt swaps
 * the drawing INSIDE the container this table moves, and the drawings run on the same `t`. So their beats are
 * placed on the drawing's own clock — `peak` is when the peak drawing comes up (233 ms with the timing all eight
 * share) and `end` when the last one goes (633 ms) — and add to the drawn gesture instead of fighting it.
 */
const DRAWN: Record<string, { peak: number; end: number }> = Object.fromEntries(
	['H1', 'H2', 'H3', 'H4', 'H5', 'S', 'VS', 'KILL'].map((name) => [
		name,
		{ peak: frameActPeakMs(name), end: frameActDrawMs(name) },
	]),
);

// ── the table (Hairpin Heat) ─────────────────────────────────────────────────
// Only the OBJECT moves: the card under it (SymbolCard) stays put, so a royal is its letter on a grey pit-board
// plate and W is its WILD lettering on the road tile. W, CAR, VS and KILL are fallbacks the board never shows
// lit (see the note above each); they are this game's own all the same, and kept simple.
const BASE_WIN_MOTION: Record<string, SymbolWinMotion> = {
	// leather helmet: the drawing snaps the goggles down and flings the ear flaps out; the helmet ducks into that
	// snap and bobs back up once
	H1: {
		hitScale: 1.1,
		frame: (t) => {
			const { peak } = DRAWN.H1;
			return rest({ dy: 0.058 * swell(t, peak - 60, 220) - 0.03 * swell(t, peak + 200, 260) });
		},
	},
	// steering wheel: the drawing yanks it left and slams it right; when the drawings are done it self-centres,
	// swinging back left past straight ahead and settling
	H2: {
		hitScale: 1,
		frame: (t) => rest({ rotation: -0.185 * ringFrom(t, DRAWN.H2.end, 240, 170) * closing(t) }),
	},
	// stopwatch: the drawing presses the crown and sweeps the hand; the case ticks off four quick beats, the
	// first on the press
	H3: {
		hitScale: 1,
		frame: (t) => {
			const { peak } = DRAWN.H3;
			const tick = [0, 1, 2, 3].reduce((sum, k) => sum + swell(t, peak + 200 * k, 110), 0);
			return rest({ scaleX: 1 + 0.085 * tick, scaleY: 1 + 0.085 * tick });
		},
	},
	// fuel can: the drawing pops the cap; the pop kicks the can up off its card, it comes down heavy and the fuel
	// inside sloshes it wide and narrow
	H4: {
		hitScale: 0.95,
		frame: (t) => {
			const { peak } = DRAWN.H4;
			const slosh = ringFrom(t, peak + 200, 220, 150) * closing(t);
			return rest({ dy: -0.06 * swell(t, peak - 40, 240), scaleX: 1 + 0.12 * slosh, scaleY: 1 - 0.12 * slosh });
		},
	},
	// spark plug: the drawing fires sparks from its tip; each spark is a blue-white flash over the porcelain and a
	// short jolt upward
	H5: {
		hitScale: 0.95,
		frame: (t) => {
			const { peak } = DRAWN.H5;
			const second = peak + 260;
			return rest({
				dy: -0.055 * swell(t, peak - 20, 120) - 0.03 * swell(t, second, 110),
				bloomAlpha: 0.6 * swell(t, peak - 30, 160) + 0.45 * swell(t, second - 10, 140),
				bloomTint: 0xd8ecff,
			});
		},
	},
	// WILD lettering on its road tile. Fallback: W only exists where a car drove, and CarRun draws those cells
	// itself while the board copy sits at alpha 0. Heat off the tarmac lifts the lettering and makes it waver,
	// and the kerb flashes red, white, red through it
	W: {
		hitScale: 1.3,
		frame: (t) => {
			const haze = swell(t, 0, 900) * (0.8 + 0.2 * Math.sin((TAU * t) / 140));
			const kerb = swell(t, 120, 200) + swell(t, 400, 200) + swell(t, 680, 200);
			return rest({
				scaleX: 1 - 0.03 * haze,
				scaleY: 1 + 0.095 * haze,
				bloomAlpha: 0.5 * kerb,
				bloomTint: t >= 360 && t < 640 ? 0xfff4e6 : 0xe0402e,
			});
		},
	},
	// race car. Fallback: a car's cell is road by the time lines are drawn. The engine revs and shakes the car on
	// its springs, then it lurches forward, down the reel the way it drives, and rolls back
	CAR: {
		hitScale: 1.35,
		frame: (t) =>
			rest({
				rotation: 0.14 * Math.sin((TAU * t) / 110) * swell(t, 0, 460),
				dy: 0.06 * swell(t, 400, 320),
				scaleY: 1 - 0.085 * swell(t, 380, 180),
			}),
	},
	// WHEEL TO WHEEL badge. Fallback: VS only takes part in a line once its reel has expanded, and the duel's road
	// covers that reel. The two cars bump side by side and shove the badge right, left, right
	VS: {
		hitScale: 1.35,
		frame: (t) => rest({ dx: 0.06 * (swell(t, 120, 240) - swell(t, 360, 260) + 0.4 * swell(t, 620, 220)) }),
	},
	// EXTRA LAP flag badge. Fallback, as VS: under the expanded reel's road. The flagman keeps waving it, and the
	// badge rocks twice about the foot of the pole
	KILL: {
		hitScale: 1.35,
		frame: (t) => rest(about(0.14 * sway(t, 0, 900, 2), 0.45)),
	},
	// trophy on its starburst: the drawing lifts the cup high and rocks it; the badge swells with the crowd while
	// the cup is up, and rocks once on its own when it is back down
	S: {
		hitScale: 1.3,
		frame: (t) => {
			const lift = swell(t, 60, 640);
			return rest({ scaleX: 1 + 0.1 * lift, scaleY: 1 + 0.1 * lift, rotation: 0.165 * sway(t, DRAWN.S.end, 320, 1) });
		},
	},
	// The royals are slot-in letters on a pit board, each mounted its own way and each caught by the wind.
	// 12-03: each letter now has a DRAWN win act first (symbolFrameAct.ts WIN_ONLY_ACTS, 633 ms); the code motion
	// below waits for it to end (LOW_DRAWN_MS) so the two never move the letter at once
	// 12-21 (sixth review; Stone: 「中獎時放大」): the letters hit as hard as the premiums while they WIN (hitScale
	// 0.8 -> 1: overshoot 1.24 -> 1.3, settled 1.10 -> 1.12); idle and landing stay receded (C7)
	// A hangs from a hook at its top: it swings and settles
	L1: {
		hitScale: 1,
		frame: (t) => (t < LOW_DRAWN_MS ? rest({}) : rest(about(0.17 * ringFrom(t - LOW_DRAWN_MS, 0, 430, 380) * closing(t), -0.42))),
	},
	// K stands in a spring clip at its foot: a gust leans it over, it springs back past upright and settles
	L2: {
		hitScale: 1,
		frame: (t0) => {
			if (t0 < LOW_DRAWN_MS) return rest({});
			const t = t0 - LOW_DRAWN_MS;
			const lean = t < 380 ? smooth(t / 260) : Math.exp(-(t - 380) / 170) * Math.cos((TAU * (t - 380)) / 380);
			return rest(about(0.13 * lean * closing(t), 0.42));
		},
	},
	// Q turns on a pin to face the track, and flashes in the sun as it comes square again
	L3: {
		hitScale: 1,
		frame: (t) =>
			t < LOW_DRAWN_MS
				? rest({})
				: rest({ scaleX: 1 - 0.28 * swell(t - LOW_DRAWN_MS, 0, 560), bloomAlpha: 0.6 * swell(t - LOW_DRAWN_MS, 470, 300), bloomTint: 0xfff1d0 }),
	},
	// J is hinged along its top edge: the wind lifts its foot twice and lets it drop back, the top staying put
	L4: {
		hitScale: 1,
		frame: (t0) => {
			if (t0 < LOW_DRAWN_MS) return rest({});
			const t = t0 - LOW_DRAWN_MS;
			const lift = 0.17 * (swell(t, 0, 380) + 0.55 * swell(t, 400, 380));
			return rest({ scaleY: 1 - lift, dy: -0.37 * lift });
		},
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

export const SYMBOL_WIN_MOTION: Record<string, SymbolWinMotion> = Object.fromEntries(
	Object.entries(BASE_WIN_MOTION).map(([name, motion]) => [
		name,
		boostToFloor(motion, HOLD_MS),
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
