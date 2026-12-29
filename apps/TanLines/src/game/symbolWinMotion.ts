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
 * itself. The ring turns and catches the light, the skyline lights its windows,
 * the briefcase opens, the whiskey sloshes, the car lunges, the chips take a
 * travelling glint, the scatter spins. Nothing here needs new art — it is all
 * transforms of the existing PNG plus the fx sprites already in the registry.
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
 * `dx`/`dy` and overlay geometry are FRACTIONS OF THE CELL, not pixels, and this
 * file imports nothing. That is deliberate: it keeps the table renderer-agnostic
 * and, more usefully, keeps it loadable by a plain node script. Importing
 * `constants.ts` would pull in `types.ts`, `utils-slots` and the app config, and
 * the verification script could not run at all.
 */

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
/** the letters' own moves (L1-L4) are over, and at rest, a little before the hold is */
const LETTER_MS = 880;

// ── helpers ──────────────────────────────────────────────────────────────────

/** Sharp attack, exponential decay — a struck thing, not a breathing thing. */
const strike = (u: number, sharpness: number) => Math.exp(-sharpness * u);

/** One smooth 0→1→0 hump over the first `width` of a cycle, flat after. */
const hump = (u: number, width: number) => (u >= width ? 0 : Math.sin((Math.PI * u) / width));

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

// ── the table ────────────────────────────────────────────────────────────────

// ── Hard Time (2026-09-27) ───────────────────────────────────────────────────
//
// Until this date H1-H5, W, S and SW here were Capo Nostra's table verbatim —
// a signet ring, a skyline, a briefcase, whiskey, a sedan, a fedora doff, a
// vault wheel cranked round (which spun the cell gate ~100°) and a Tommy Gun.
// Deadwood Express was rejected for "Poor animations" with exactly that kind of
// inherited table, so every entry below is what THIS symbol's object does.
const STEEL = 0xdfe6ea; // cold metal glint

/** Rotation about a point `h` cell-heights above the centre (negative = below). */
const hang = (theta: number, h: number) => ({
	rotation: theta,
	dx: -h * Math.sin(theta),
	dy: h * (Math.cos(theta) - 1),
});

/** One glint travelling across the art over `window` ms (nothing outside it). */
const glint = (t: number, window: number, tint = STEEL, y = -0.05): SymbolWinOverlay[] => {
	const u = t / window;
	if (u < 0 || u >= 1) return [];
	return [{ key: 'fxStreak', x: -0.45 + u * 0.9, y, width: 0.24, height: 0.7, rotation: -0.5, alpha: 0.55 * hump(u, 1), tint }];
};

const BASE_WIN_MOTION: Record<string, SymbolWinMotion> = {
	// W, S, H1-H4 (12-22): the CARD moves as one object, on top of the shared spring (game/cardBeat.ts). The moves these
	// replace were still the ones written for the prison game this was cut from (a cap, a cell gate, a key ring, handcuffs,
	// a tin, a mug), each with its own code-drawn light. One axis each now, no extra lights, and every one is back at rest
	// at LETTER_MS, so the cut to the resting card at the end of the hold shows nothing.
	// W — the gold card swells twice, and shines on each.
	W: {
		hitScale: 1.0,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const beat = Math.sin(Math.PI * 2 * u) ** 2 * (u < 0.5 ? 1 : 0.7);
			return rest({
				scaleX: 1 + 0.09 * beat,
				scaleY: 1 + 0.09 * beat,
				bloomAlpha: 0.4 * beat,
				bloomTint: 0xffe2a0,
				overlays: glint(t - 120, 620),
			});
		},
	},

	// S — the starburst turns like a wheel let go: quick turns left and right, running down.
	S: {
		hitScale: 1.05,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			return rest({ rotation: 0.3 * (1 - u) * Math.sin(Math.PI * 7 * u), bloomAlpha: 0.3 * hump(u, 0.5), bloomTint: 0xffe2a0 });
		},
	},

	// H1 — rocks on her card's bottom edge, side to side, twice.
	H1: {
		hitScale: 1.05,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			return rest(hang(0.17 * (1 - u) * Math.sin(Math.PI * 4 * u), -0.42));
		},
	},

	// H2 — the ball's bounce goes through the card: tall, wide, tall, wide, still.
	H2: {
		hitScale: 1.0,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const wobble = (1 - u) * Math.sin(Math.PI * 6 * u);
			return rest({ scaleX: 1 - 0.12 * wobble, scaleY: 1 + 0.12 * wobble });
		},
	},

	// H3 — side-steps: slides right, then left, leaning back against each step.
	H3: {
		hitScale: 1.0,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const slide = Math.sin(Math.PI * 3 * u) * (1 - 0.6 * u);
			return rest({ dx: 0.1 * slide, rotation: -0.09 * slide });
		},
	},

	// H4 — one slow, sure lean, held, and back up.
	H4: {
		hitScale: 1.0,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const into = Math.min(1, u / 0.28);
			const out = Math.min(1, Math.max(0, (u - 0.62) / 0.38));
			const lean = into * into * (3 - 2 * into) - out * out * (3 - 2 * out);
			return rest({ rotation: -0.125 * lean, dx: -0.03 * lean });
		},
	},

	// L1-L4 — the letters A K Q J (12-22). Until v8 each floated a few px under a passing glint (a motion written for the
	// card suits of the game this came from) and a paying letter looked the same as a resting one. The letter now plays on
	// its still card, one beach move each, on a different axis, and is back at rest before the hold ends (LETTER_MS).
	// A — goes up for the ball, hangs, and slams down flat.
	L1: {
		hitScale: 0.7,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const crouch = hump(u, 0.16);
			const air = u < 0.14 || u > 0.58 ? 0 : Math.sin((Math.PI * (u - 0.14)) / 0.44) ** 0.7;
			const slam = u < 0.58 ? 0 : strike((u - 0.58) / 0.42, 4) * (1 - u) * 2.4 * Math.min(1, (u - 0.58) / 0.035);
			return rest({
				dy: 0.04 * crouch - 0.2 * air + 0.03 * slam,
				scaleX: 1 + 0.1 * crouch - 0.05 * air + 0.24 * slam,
				scaleY: 1 - 0.14 * crouch + 0.1 * air - 0.24 * slam,
			});
		},
	},
	// K — a cartwheel: once round, over the top, with a small rock as it finds its feet.
	L2: {
		hitScale: 0.7,
		spins: true,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const turn = u < 0.1 ? 0 : Math.min(1, (u - 0.1) / 0.5);
			const round = turn * turn * (3 - 2 * turn);
			const rock = u < 0.6 ? 0 : 0.2 * Math.sin(((u - 0.6) / 0.4) * Math.PI * 2) * (1 - u) * 2.5;
			// a whole turn is where it started: 2 pi and 0 draw the same, so the end is at rest
			return rest({ rotation: (turn >= 1 ? 0 : -0.22 * hump(u, 0.1) + Math.PI * 2 * round) + rock, dy: -0.12 * Math.sin(Math.PI * turn) });
		},
	},
	// Q — the round one rolls like the ball: right, back across, home.
	L3: {
		hitScale: 0.7,
		spins: true,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const x = 0.19 * Math.sin(Math.PI * 2 * u) * (1 - 0.35 * u);
			// rolling without slipping: the letter is about 0.3 of a cell in radius
			return rest({ dx: x, rotation: x / 0.3 });
		},
	},
	// J — bounces on its hook: three hops, each lower, leaning one way and then the other.
	L4: {
		hitScale: 0.7,
		frame: (t) => {
			const u = Math.min(1, t / LETTER_MS);
			const k = Math.min(2, Math.floor(u * 3));
			const v = u * 3 - k;
			const power = [1, 0.7, 0.4][k];
			const air = Math.sin(Math.PI * v);
			const press = u >= 1 ? 0 : Math.max(0, 1 - Math.min(v, 1 - v) / 0.16) * Math.min(1, u / 0.05, (1 - u) / 0.05);
			return rest({
				dy: -0.17 * power * air,
				rotation: 0.34 * power * air * (k % 2 ? -1 : 1),
				scaleX: 1 + 0.13 * power * press,
				scaleY: 1 - 0.16 * power * press,
			});
		},
	},
	B: {
		hitScale: 0.9,
		frame: (t) => {
			return rest({ dy: -0.04 * Math.sin(Math.PI * Math.min(1, t / HOLD_MS)) });
		},
	},

	// W — the fedora. Not a drawn explosion: this is a GESTURE, the doff. The
	// brim tips off fast, wobbles through two decaying overshoots the way a
	// caught object does rather than a rigid one, and comes back level. The
	// gold "WILD" band gets one glint as the brim rises back into the light —
	// the payout is on the band, not on rays flung off the silhouette.
	// 2026-09-07: this used to be Hot Miami's comic-burst rays, sized for a
	// drawn explosion. A hat does not explode; it tips.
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
