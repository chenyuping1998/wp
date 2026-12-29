/**
 * What a symbol does when it pays and its drawn act (components/SymbolWarp.svelte) has not arrived: its own move, once, on top
 * of the spring every paying card shares (cardBeat.ts).
 *
 * The rule the table is held to (design/check_symbol_motion.mjs samples it): the move is what THIS thing would do, no two
 * are alike, and each is big enough to see.
 *
 * Pure functions, no value imports: plain node can load the file and measure it. `t` = ms since the win began; offsets and
 * overlays are fractions of the cell; every move is back at rest at ACT_MS, so the cut to the resting symbol shows nothing.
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
	/** share of the common spring: what the player hunts for springs higher */
	hitScale: number;
	/** goes all the way round: the check does not take it for a symbol that has come loose */
	spins?: boolean;
	/** `t` is milliseconds since the win started */
	frame: (t: number) => SymbolWinFrame;
};

/**
 * A drawn act stands at its peak until the group is thrown, and nothing that is lit stands still: from there on the picture goes
 * on with this, small, for as long as it takes. Each the way the thing is: what hangs swings, what lives wriggles, what is full
 * slops. Fractions of the cell, radians; `hz`: how often.
 */
type Afterglow = { hz: number; turn: number; dx: number; dy: number; squash: number };
const AFTERGLOW: Record<string, Afterglow> = {
	H1: { hz: 2.6, turn: 0.05, dx: 0, dy: 0.028, squash: 0 },
	H2: { hz: 1.7, turn: 0.085, dx: 0.02, dy: 0, squash: 0 },
	M1: { hz: 3.1, turn: 0.02, dx: 0, dy: 0.02, squash: 0.05 },
	M2: { hz: 3.6, turn: 0.075, dx: 0.025, dy: 0, squash: 0.02 },
	L1: { hz: 2.9, turn: 0.04, dx: 0, dy: 0.035, squash: 0.03 },
	L2: { hz: 2.1, turn: 0.06, dx: 0.028, dy: 0, squash: 0.025 },
	W: { hz: 2.4, turn: 0, dx: 0, dy: 0, squash: 0.04 },
};
/** s it takes to come in, from the peak on */
const COMES_IN = 0.14;
/** `since`: s since the act was at its peak */
export const afterglow = (symbolName: string, since: number) => {
	const { hz, turn, dx, dy, squash } = AFTERGLOW[symbolName] ?? AFTERGLOW.W;
	const amount = smooth(since / COMES_IN);
	const wave = Math.sin(since * hz * Math.PI * 2);
	const bounce = Math.abs(Math.sin(since * hz * Math.PI));
	// a panel that fills its cell breathes both ways at once, the others flatten as they widen
	const flat = symbolName in AFTERGLOW && symbolName !== 'W' ? -1 : 1;
	return { rotation: turn * wave * amount, x: dx * wave * amount, y: -dy * bounce * amount, scale: { x: 1 + squash * wave * amount, y: 1 + flat * squash * wave * amount } };
};

/** how long the moves were made; SymbolWinAnim runs them in the time the group is lit (CLEAR.light) */
export const HOLD_MS = 970;
/** the moves are over, and at rest, a little before the hold is */
const ACT_MS = 880;

// ── helpers ──────────────────────────────────────────────────────────────────

const clamp = (u: number) => Math.max(0, Math.min(1, u));
const smooth = (u: number) => clamp(u) ** 2 * (3 - 2 * clamp(u));
/** 0 -> 1 -> 0 over the first `width`, flat after */
const hump = (u: number, width: number) => (u <= 0 || u >= width ? 0 : Math.sin((Math.PI * u) / width));
/** up during `rise`, held, down again by the end */
const hold = (u: number, rise: number, fall: number) => smooth(u / rise) * (1 - smooth((u - fall) / (1 - fall)));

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

/** turns about a point `h` cells above the centre (negative = below it) */
const about = (theta: number, h: number) => ({ rotation: theta, dx: -h * Math.sin(theta), dy: h * (Math.cos(theta) - 1) });

/** a light that crosses the drawing once */
const glint = (u: number, from: number, width: number, tint: number): SymbolWinOverlay[] => {
	const v = (u - from) / width;
	return v <= 0 || v >= 1 ? [] : [{ key: 'maTrail', x: -0.42 + v * 0.84, y: -0.04, width: 0.22, height: 0.68, rotation: -0.5, alpha: 0.5 * hump(v, 1), tint }];
};

// ── the table ────────────────────────────────────────────────────────────────

const BASE_WIN_MOTION: Record<string, SymbolWinMotion> = {
	// WILD, a leaf of gold: it turns on its long side twice, and flares each time it faces the light again.
	W: {
		hitScale: 1.1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const turn = Math.sin(Math.PI * 2 * smooth(u / 0.86)) ** 2;
			return rest({ scaleX: 1 - 0.42 * turn, dx: 0.06 * Math.sin(Math.PI * 4 * smooth(u / 0.86)), bloomAlpha: 0.45 * (1 - turn) * hump(u, 0.94), bloomTint: 0xffe2a0, overlays: glint(u, 0.4, 0.34, 0xfff3c4) });
		},
	},
	// SWORD: drawn back, a cut across the cell, and home.
	H1: {
		hitScale: 1.05,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const back = hold(clamp(u / 0.5), 0.5, 0.86);
			const cut = hump(u - 0.44, 0.4);
			return rest({ ...about(-0.24 * back + 0.34 * cut, -0.42), overlays: glint(u, 0.46, 0.26, 0xffffff) });
		},
	},
	// LANTERN: swings from its ring, and flares each time it passes the middle.
	H2: {
		hitScale: 1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const swing = (1 - u) * Math.sin(Math.PI * 5 * u);
			return rest({ ...about(0.22 * swing, 0.42), bloomAlpha: 0.4 * (1 - u) * (1 - Math.abs(Math.sin(Math.PI * 5 * u))), bloomTint: 0xffd978 });
		},
	},
	// SALT CELLAR: tipped over and shaken out, three times.
	M1: {
		hitScale: 0.95,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const tip = hold(u, 0.24, 0.72);
			const shake = u > 0.22 && u < 0.74 ? Math.sin(Math.PI * 6 * ((u - 0.22) / 0.52)) : 0;
			return rest({ rotation: 0.26 * tip, dy: 0.07 * shake * tip, dx: 0.05 * tip });
		},
	},
	// HERRING: flaps, tail and head by turns, and jumps on the last one.
	M2: {
		hitScale: 0.95,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const flap = Math.sin(Math.PI * 7 * u) * (1 - u) ** 0.5;
			return rest({ scaleX: 1 - 0.12 * Math.abs(flap), scaleY: 1 + 0.15 * flap, dy: -0.12 * hump(u - 0.5, 0.4) });
		},
	},
	// CARROT: tugged by its leaves. Once, harder, and the third time it is out, leaning.
	L1: {
		hitScale: 0.8,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const n = Math.min(2, Math.floor(u / 0.22));
			const tug = n < 2 ? hump(u - n * 0.22, 0.22) * [0.45, 0.75][n] : hold((u - 0.44) / 0.56, 0.3, 0.55);
			return rest({ scaleY: 1 + (n < 2 ? 0.16 : 0.05) * tug, dy: -(n < 2 ? 0.05 : 0.17) * tug, rotation: n < 2 ? 0 : 0.16 * tug });
		},
	},
	// BUCKET: slops. Over to one side, back past the middle, less and less.
	L2: {
		hitScale: 0.8,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const theta = 0.3 * (1 - u) ** 1.4 * Math.sin(Math.PI * 4 * u);
			return rest({ rotation: theta, dx: 0.42 * theta });
		},
	},
};

/**
 * Every move is raised until its own loudest channel reaches this floor, and never shrunk: big enough to see, or not there.
 * Applied here, so the numbers the check reads are the numbers that ship.
 */
export const VISIBLE_FLOOR = { rotation: 0.12, offset: 0.05, scale: 0.08 };

/** The gate's own limits, restated so a boost stops short of them. */
export const MOTION_BOUNDS = { rotation: 0.55, offset: 0.22, scale: 0.5 };

/** No motion is multiplied past this, whatever the floor asks for. */
const MAX_GAIN = 4;

/**
 * A channel this quiet is incidental, not part of the gesture, and is ignored
 * when deciding the gain.
 *
 * Without it one stray pixel drives everything: a 1.4px bob asked to reach a 12px floor wants 8x, and takes the rest
 * of the move with it. A channel under 15% of its floor rides along at whatever gain the real channels ask for.
 */
const RELEVANT = 0.15;

/**
 * Nothing ends up more than twice the floor either.
 *
 * The band this produces, every symbol between one and two times the floor on the channels it uses, is what keeps
 * twelve bold motions on one board from becoming noise.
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

	// the largest gain a channel that is part of the gesture asks for, held back by the bounds and the ceiling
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
