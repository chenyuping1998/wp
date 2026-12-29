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
 * A drawn act stands at its peak until the board falls, and nothing that is lit stands still: from there on the picture goes
 * on with this, small, for as long as it takes. Each the way the thing is: what hangs swings, what lives wriggles, what is full
 * slops. Fractions of the cell, radians; `hz`: how often.
 */
type Afterglow = { hz: number; turn: number; dx: number; dy: number; squash: number };
// used only once a symbol has its drawn act
const AFTERGLOW: Record<string, Afterglow> = {
	H1: { hz: 2.6, turn: 0.05, dx: 0, dy: 0.028, squash: 0 },
	H2: { hz: 1.7, turn: 0.085, dx: 0.02, dy: 0, squash: 0.02 },
	H3: { hz: 3.1, turn: 0.02, dx: 0, dy: 0.02, squash: 0.05 },
	// as tight as it goes: it strains, and does not swing
	H4: { hz: 3.6, turn: 0.02, dx: 0, dy: 0.012, squash: 0.045 },
	H5: { hz: 2.9, turn: 0.04, dx: 0, dy: 0.035, squash: 0.03 },
	L1: { hz: 2.1, turn: 0.05, dx: 0, dy: 0.028, squash: 0 },
	L2: { hz: 2.4, turn: 0.085, dx: 0.02, dy: 0, squash: 0.02 },
	L3: { hz: 2.6, turn: 0.02, dx: 0, dy: 0.02, squash: 0.05 },
	L4: { hz: 1.7, turn: 0.075, dx: 0.025, dy: 0, squash: 0.02 },
	L5: { hz: 3.1, turn: 0.04, dx: 0, dy: 0.035, squash: 0.03 },
	B: { hz: 3.6, turn: 0.05, dx: 0, dy: 0.028, squash: 0 },
	J: { hz: 2.9, turn: 0.085, dx: 0.02, dy: 0, squash: 0.02 },
	S: { hz: 2.1, turn: 0.02, dx: 0, dy: 0.02, squash: 0.05 },
};
/** s it takes to come in, from the peak on */
const COMES_IN = 0.14;
/** `since`: s since the act was at its peak */
export const afterglow = (symbolName: string, since: number) => {
	const { hz, turn, dx, dy, squash } = AFTERGLOW[symbolName] ?? AFTERGLOW.H1;
	const amount = smooth(since / COMES_IN);
	const wave = Math.sin(since * hz * Math.PI * 2);
	const bounce = Math.abs(Math.sin(since * hz * Math.PI));
	return { rotation: turn * wave * amount, x: dx * wave * amount, y: -dy * bounce * amount, scale: { x: 1 + squash * wave * amount, y: 1 - squash * wave * amount } };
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

// ── the table ────────────────────────────────────────────────────────────────

/**
 * What pays without a drawn act (the letters, and everything else until its drawings have come). Most of them differ by the numbers of one
 * plain move; the bolt, the A, the bag and the instructions make their own (new-games/lake-thing/art/ORDERS.md 2.2).
 */
type Wins = { hit: number; /** turns about a point `at` cells over the middle, so many times */ turn?: readonly [amount: number, halves: number, at: number]; /** jumps, so many times */ hop?: readonly [amount: number, times: number]; /** squeezed and let go, so many times */ squash?: readonly [amount: number, times: number]; /** held at one side for the middle of it */ lean?: number };
const wins = ({ hit, turn = [0, 1, 0], hop = [0, 1], squash = [0, 1], lean = 0 }: Wins): SymbolWinMotion => ({
	hitScale: hit,
	frame: (t) => {
		const u = clamp(t / ACT_MS);
		const swing = turn[0] * (1 - u) * Math.sin(Math.PI * turn[1] * u);
		const tip = lean * hold(u, 0.24, 0.72);
		const up = hop[0] * Math.abs(Math.sin(Math.PI * hop[1] * u)) * (1 - u) ** 0.5;
		const flat = squash[0] * Math.sin(Math.PI * 2 * squash[1] * u) * (1 - u) ** 0.5;
		const at = about(swing, turn[2]);
		return rest({ rotation: at.rotation + tip, dx: at.dx + 0.2 * tip, dy: at.dy - up, scaleX: 1 + flat, scaleY: 1 - flat });
	},
});
/**
 * The bolt stands upright and is seen from the side: it turns once round its own long axis (narrow, wide, narrow, wide) and goes in,
 * faster and faster, until it is tight: the head is squashed, the whole thing jerks on by a few degrees, and springs back to its place.
 */
const TIGHT = 0.56;
const bolt: SymbolWinMotion = {
	hitScale: 0.95,
	frame: (t) => {
		const u = clamp(t / ACT_MS);
		const turned = Math.sin(Math.PI * 2 * clamp(u / TIGHT) ** 1.4) ** 2;
		const since = u - TIGHT;
		const shock = since < 0 ? 0 : Math.exp(-9 * since) * Math.cos(26 * since) * (1 - since / (1 - TIGHT));
		const deep = 0.1 * clamp(u / TIGHT) ** 1.4 * (1 - smooth((u - 0.74) / 0.26));
		return rest({ dy: deep, scaleX: 1 - 0.3 * turned + 0.12 * shock, scaleY: 1 - 0.14 * shock, rotation: 0.09 * shock * smooth(since / 0.03) });
	},
};
/** the A: it stretches as high as its cell, thin, and lets go */
const tall: SymbolWinMotion = {
	hitScale: 0.8,
	frame: (t) => {
		const u = clamp(t / ACT_MS);
		const s = 0.16 * hold(u, 0.22, 0.6);
		return rest({ scaleY: 1 + s, scaleX: 1 - 0.5 * s, dy: -0.5 * s });
	},
};
/** the bag: fuller in three pushes, trembling, and flat again */
const bursting: SymbolWinMotion = {
	hitScale: 1,
	frame: (t) => {
		const u = clamp(t / ACT_MS);
		const s = 0.06 * smooth(u / 0.14) + 0.06 * smooth((u - 0.24) / 0.14) + 0.08 * smooth((u - 0.48) / 0.14);
		const k = s * (1 - smooth((u - 0.76) / 0.24));
		return rest({ scaleX: 1 + 1.15 * k, scaleY: 1 + 0.8 * k, rotation: 0.05 * Math.sin(Math.PI * 14 * u) * (1 - u) });
	},
};
/** the instructions: up from the cell, turned to one side and to the other like a sheet being read */
const page: SymbolWinMotion = {
	hitScale: 1.1,
	frame: (t) => {
		const u = clamp(t / ACT_MS);
		return rest({ rotation: 0.26 * Math.sin(Math.PI * 2 * u) * (1 - u) ** 0.5, dy: -0.12 * hump(u, 1) });
	},
};
const BASE_WIN_MOTION: Record<string, SymbolWinMotion> = {
	H1: wins({ hit: 1.05, turn: [0.24, 5, 0.42] }),
	H2: wins({ hit: 1, hop: [0.13, 3] }),
	H3: wins({ hit: 1, squash: [0.14, 3] }),
	H4: bolt,
	H5: wins({ hit: 0.95, turn: [0.3, 4, -0.42] }),
	L1: tall,
	L2: wins({ hit: 0.8, squash: [0.12, 2] }),
	L3: wins({ hit: 0.8, turn: [0.2, 6, 0] }),
	L4: wins({ hit: 0.8, lean: -0.2 }),
	L5: wins({ hit: 0.8, hop: [0.08, 4], squash: [0.05, 4] }),
	B: wins({ hit: 1, squash: [0.16, 1.5], hop: [0.05, 1.5] }),
	J: bursting,
	S: page,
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
 * a dozen bold motions on one board from becoming noise.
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
