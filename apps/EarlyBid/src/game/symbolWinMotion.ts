/**
 * What each symbol does when it pays: its own move, once, on top of the spring every paying card shares (cardBeat.ts) and
 * around the drawn act of the big ones (symbolFrameAct.ts).
 *
 * The rule the table is held to (design/check_symbol_motion.mjs samples it): the move is what THIS thing would do, no two
 * are alike, each is big enough to see, and none is another game's. "They all move the same" has been the reason for more
 * returned reviews than any other.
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
	/** leans the picture over from its foot, in widths at the top: the letters are not made of wood */
	bend: number;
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

/** how long a paying cell is held (SymbolWinAnim) */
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
	bend: 0,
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
	return v <= 0 || v >= 1 ? [] : [{ key: 'fxStreak', x: -0.42 + v * 0.84, y: -0.04, width: 0.22, height: 0.68, rotation: -0.5, alpha: 0.5 * hump(v, 1), tint }];
};

// ── the table ────────────────────────────────────────────────────────────────

const BASE_WIN_MOTION: Record<string, SymbolWinMotion> = {
	// WILD, the paddle turned gold: thrust up, waved at the auctioneer from the wrist, taken down.
	W: {
		hitScale: 1.1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const up = hold(u, 0.2, 0.74);
			return rest({ ...about(0.2 * up * Math.sin(Math.PI * 6 * u), -0.4), dy: -0.13 * up, bend: 0.07 * up * Math.sin(Math.PI * 6 * u - 1), bloomAlpha: 0.08 * up, bloomTint: 0xffe2a0 });
		},
	},
	// SCATTER, the catalogue: its pages flap open three times, each wider.
	S: {
		hitScale: 1.05,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const beat = Math.min(2, Math.floor(u * 3));
			const flap = Math.sin(Math.PI * (u * 3 - beat)) * [0.6, 0.8, 1][beat];
			return rest({ scaleX: 1 + 0.17 * flap, scaleY: 1 - 0.07 * flap, bloomAlpha: 0.14 * flap, bloomTint: 0xfff0c8, overlays: glint(u, 0.62, 0.34, 0xffe9b0) });
		},
	},
	// GOLDEN EGG: a tumbler. Pushed over to one side, it rolls back past the middle, less and less.
	H1: {
		hitScale: 1.05,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const theta = 0.3 * (1 - u) ** 1.4 * Math.sin(Math.PI * 4 * u);
			return rest({ rotation: theta, dx: 0.42 * theta, overlays: [...glint(u, 0.04, 0.3, 0xfff3c4), ...glint(u, 0.5, 0.3, 0xfff3c4)] });
		},
	},
	// CUCKOO CLOCK: tick, tock, tick, held at each end, and the bird: the whole house jumps.
	H2: {
		hitScale: 1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const step = u * 6;
			const side = (n: number) => (n <= 0 || n >= 4 ? 0 : n % 2 ? 1 : -1);
			const n = Math.floor(step);
			const tick = side(n) + (side(n + 1) - side(n)) * smooth((step - n) / 0.35);
			const cuckoo = hump(u - 0.7, 0.28);
			return rest({ rotation: 0.13 * tick, scaleY: 1 + 0.24 * cuckoo, scaleX: 1 - 0.08 * cuckoo, dy: -0.07 * cuckoo });
		},
	},
	// GRAMOPHONE: the music goes through it, four beats in the bar, the horn swelling, the box dipping on the off-beat.
	H3: {
		hitScale: 1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const fade = 1 - smooth((u - 0.8) / 0.2);
			const beat = Math.sin(Math.PI * 8 * u) * fade * Math.min(1, u / 0.06);
			return rest({ scaleX: 1 + 0.12 * beat, scaleY: 1 + 0.12 * beat, dy: -0.02 * beat, bloomAlpha: 0.1 * Math.max(0, beat), bloomTint: 0xffd978 });
		},
	},
	// PORCELAIN VASE: knocked. Tips on the edge of its foot, hangs there trembling, thinks better of it.
	H4: {
		hitScale: 1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const tip = hold(u, 0.3, 0.68);
			const fear = u > 0.3 && u < 0.7 ? 0.022 * Math.sin(Math.PI * 22 * u) : 0;
			return rest({ ...about(-0.24 * tip + fear, -0.45) });
		},
	},
	// ROOSTER PORTRAIT: swings from its nail, wide and slow.
	H5: {
		hitScale: 1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const swing = (1 - u) * Math.sin(Math.PI * 5 * u);
			return rest({ ...about(0.22 * swing, 0.42), scaleX: 1 - 0.05 * Math.abs(swing) });
		},
	},
	// A stamps its foot: up on tiptoe, held, down flat, with the board feeling it.
	L1: {
		hitScale: 0.7,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const tall = hold(clamp(u / 0.55), 0.45, 0.88);
			const v = clamp((u - 0.52) / 0.48);
			const flat = v <= 0 ? 0 : Math.exp(-6 * v) * Math.cos(Math.PI * 4 * v) * (1 - v) * Math.min(1, v / 0.05);
			const sway = v <= 0 ? 0 : Math.exp(-3 * v) * Math.sin(Math.PI * 5 * v) * (1 - v);
			return rest({ scaleX: 1 - 0.1 * tall + 0.26 * flat, scaleY: 1 + 0.18 * tall - 0.28 * flat, dy: -0.11 * tall + 0.07 * flat, bend: -0.1 * tall + 0.24 * sway });
		},
	},
	// K bows: a deep one, slowly, from the waist, and a short one after it.
	L2: {
		hitScale: 0.7,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const bow = hump(u, 0.62) ** 0.7 + 0.45 * hump(u - 0.64, 0.34);
			return rest({ rotation: 0.17 * bow, dx: 0.03 * bow, dy: 0.05 * bow, scaleY: 1 - 0.06 * bow, bend: 0.3 * bow });
		},
	},
	// Q twirls: once round, holding its skirt out, and sways to a stop.
	L3: {
		hitScale: 0.7,
		spins: true,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const turn = smooth((u - 0.08) / 0.72);
			const dip = hump(u, 0.12) + 0.6 * hump(u - 0.8, 0.2);
			return rest({ rotation: turn >= 1 ? 0 : Math.PI * 2 * turn, dy: -0.1 * Math.sin(Math.PI * turn), scaleX: 1 + 0.1 * dip, scaleY: 1 - 0.13 * dip, bend: u < 0.66 ? 0 : 0.2 * Math.sin((Math.PI * 3 * (u - 0.66)) / 0.34) * (1 - (u - 0.66) / 0.34) });
		},
	},
	// J skips along on its hook: right, right, and back in one jump.
	L4: {
		hitScale: 0.7,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			const at = 0.09 * smooth(u / 0.26) + 0.09 * smooth((u - 0.3) / 0.26) - 0.18 * smooth((u - 0.6) / 0.38);
			const air = 0.6 * hump(u, 0.28) + 0.6 * hump(u - 0.3, 0.28) + hump(u - 0.6, 0.38);
			const tilt = 0.14 * (hump(u, 0.28) + hump(u - 0.3, 0.28)) - 0.24 * hump(u - 0.6, 0.38);
			const whip = 0.22 * (hump(u - 0.04, 0.28) + hump(u - 0.34, 0.28)) - 0.3 * hump(u - 0.64, 0.36);
			return rest({ dx: at, dy: -0.13 * air, rotation: tilt, bend: -whip });
		},
	},
	// PADDLE never pays under its own name (its cell is WILD by then); here so the table is complete.
	P: {
		hitScale: 1,
		frame: (t) => {
			const u = clamp(t / ACT_MS);
			return rest({ dy: -0.12 * Math.sin(Math.PI * u), scaleX: 1 - 0.14 * hump(u, 0.5) + 0.1 * hump(u - 0.5, 0.5) });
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
