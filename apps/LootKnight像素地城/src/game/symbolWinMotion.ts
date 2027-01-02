/**
 * What a paying symbol does, as one picture; its drawings (symbolFrameAct.ts, `win`) tell the rest.
 *
 * In beats of the music, the crescent striking the cell on 0 (SymbolWinAnim.svelte runs the clock at the music's tempo):
 *
 *     0       1/2                          2         2 1/2
 *     hit     UP: the payoff, at its       DOWN      at rest
 *             biggest, held for a beat
 *
 * so the cells of a line go up one after the other, the last of them as its amount drops (winPhrase.ts), and come down
 * one after the other, the last as the total lands in the WIN field.
 *
 * Two parts are added up: `winSwell`, the same for all (every win punches, the drawing grows to a third over its size
 * and comes back), and the table, one motion for each object. Rewritten for this game's objects on 12-25; it was a
 * steering wheel, a stopwatch and a spark plug before.
 */
import { WIN_FRAMES } from './symbolFrameAct.ts'; // .ts: the node gates load this file directly
import { about, arc, FOOT, hump, pose, press, ramp, ring, shake, thud, type SymbolMotion } from './symbolPose.ts';

const FRAME_MS = 1000 / 60;
/** the payoff, half a beat after the hit; back down, on the second beat (ms at the base game's tempo) */
export const UP = WIN_FRAMES.up * FRAME_MS;
export const DOWN = WIN_FRAMES.down * FRAME_MS;
/** how long a paying cell is in its win state, ms at the base game's tempo */
export const HOLD_MS = WIN_FRAMES.all * FRAME_MS;

/** the drawing's size: knocked in by the hit, a third bigger on the payoff, eased back, down with the last drawings */
export const winSwell = (t: number) =>
	1 - 0.12 * hump(t, 0, 0.55 * UP) + 0.27 * (ramp(t, 0.3 * UP, UP) - ramp(t, DOWN - 90, DOWN + 30)) + 0.11 * hump(t, 0.55 * UP, UP + 190);

export const SYMBOL_WIN_MOTION: Record<string, SymbolMotion> = {
	// the sword: wrenched, shoots up out of the stone and is held high, swaying a little; driven home
	H1: {
		frame: (t) => {
			const high = ramp(t, UP - 100, UP + 60) - ramp(t, DOWN - 120, DOWN) ** 2;
			const sway = about(0.08 * Math.sin((t - UP) / 95) * hump(t, UP, DOWN), FOOT.high);
			const k = press(-0.13 * hump(t, UP - 90, UP + 200) + 0.28 * thud(t, DOWN, 233), FOOT.high);
			return pose({ ...k, rotation: sway.rotation, dx: sway.dx + 0.045 * shake(t, 0, UP, 84), dy: k.dy + sway.dy - 0.07 * high });
		},
	},
	// the helmet: a high leap, lands, throws itself one way and the other, bangs the visor shut
	H2: {
		frame: (t) => {
			const beat = UP * 2;
			const look = -ramp(t, beat - 20, beat + 90) + 2 * ramp(t, beat + 170, beat + 300) - ramp(t, DOWN - 70, DOWN + 40);
			const tilt = about(0.2 * look, 0.3);
			const k = press(0.22 * thud(t, beat - 20) + 0.24 * thud(t, DOWN, 233), FOOT.high);
			return pose({ ...k, rotation: tilt.rotation, dx: tilt.dx, dy: k.dy + tilt.dy - 0.24 * arc(t, 40, beat - 20) });
		},
	},
	// the book: thrown open and up, rides there like a leaf on the wind, claps shut and falls
	H3: {
		frame: (t) => {
			const up = ramp(t, 30, UP + 130) - ramp(t, DOWN - 80, DOWN + 40) ** 2;
			const k = press(0.27 * thud(t, DOWN + 40, 193), 0.33);
			const ride = hump(t, UP - 100, DOWN + 20);
			return pose({ ...k, dy: k.dy - 0.12 * up, rotation: 0.19 * Math.sin((t - UP) / 80) * ride, dx: 0.1 * Math.cos((t - UP) / 80) * ride });
		},
	},
	// the flask: the cork's shot drives it down, it comes back up and wobbles like what is in it, twice more on the beat
	H4: {
		frame: (t) => {
			const wobble = 0.16 * ring(t, UP, DOWN - 60, UP);
			const k = press(0.26 * thud(t, UP * 0.45, 260) + wobble + 0.24 * thud(t, DOWN, 233), FOOT.high);
			return pose({ ...k, dy: k.dy - 0.05 * hump(t, UP + 60, UP * 2 + 100) });
		},
	},
	// the bag: up with everything it has, down on the beat and over to one side on its round bottom, up again, sits down
	H5: {
		frame: (t) => {
			const [first, second] = [UP * 2, UP * 3.2];
			const k = press(-0.12 * hump(t, 20, UP) + 0.28 * thud(t, first) + 0.2 * thud(t, second) + 0.26 * thud(t, DOWN, 233), FOOT.high);
			const rock = about(0.12 * ring(t, first - 10, DOWN + 60, 430), FOOT.high);
			return pose({ ...k, rotation: rock.rotation, dx: rock.dx, dy: k.dy + rock.dy - 0.18 * arc(t, 20, first) - 0.11 * arc(t, first + 90, second) });
		},
	},
	// the ruby: straight up and stays there, one pulse on the beat; falls and bounces
	L1: {
		frame: (t) => {
			const up = ramp(t, 20, UP + 40) - ramp(t, DOWN - 120, DOWN) ** 2;
			const size = 1 + 0.14 * hump(t, UP * 2 - 60, UP * 2 + 190);
			return pose({ scaleX: size, scaleY: size, dy: -0.2 * up - 0.08 * arc(t, DOWN + 40, DOWN + 160) - 0.03 * arc(t, DOWN + 160, DOWN + 230) });
		},
	},
	// the sapphire: thrown over in a wide arc to the right and back, and rocks to a stop on its point
	L2: {
		frame: (t) => {
			const rock = about(0.28 * ring(t, DOWN - 10, HOLD_MS, 190), FOOT.gem);
			return pose({ rotation: rock.rotation, dx: rock.dx - 0.06 * hump(t, 0, UP) + 0.2 * hump(t, UP * 0.5, DOWN), dy: rock.dy - 0.17 * arc(t, 40, DOWN - 10) });
		},
	},
	// the emerald: wrung one way, then the other, and its slabs snap together
	L3: {
		frame: (t) => {
			const k = press(-0.12 * hump(t, UP * 0.4, UP * 2) + 0.27 * thud(t, DOWN - 20, 210), FOOT.gem);
			return pose({ ...k, rotation: -0.3 * hump(t, 20, UP * 2) + 0.24 * hump(t, UP * 2 - 30, DOWN), dx: 0.06 * ring(t, DOWN - 20, HOLD_MS, 74) });
		},
	},
	// the amethyst: shudders, the crown breaks out, and it swells with it twice more, on the beat and after it
	L4: {
		frame: (t) => {
			const size = 0.24 * hump(t, UP * 0.5, UP * 1.7) + 0.17 * hump(t, UP * 1.8, UP * 2.7) + 0.1 * hump(t, UP * 2.8, UP * 3.6) - 0.1 * hump(t, DOWN - 60, HOLD_MS);
			return pose({ scaleX: 1 + size, scaleY: 1 + size, dx: 0.045 * shake(t, 0, UP * 0.8, 50) });
		},
	},
	// the skull gate: roars at the player, shaking, and grinds shut
	S: {
		frame: (t) => {
			const roar = 0.15 * (ramp(t, UP - 60, UP + 60) - ramp(t, DOWN - 160, DOWN));
			const k = press(0.24 * thud(t, DOWN, 233), FOOT.feature);
			return pose({ scaleX: k.scaleX + roar, scaleY: k.scaleY + roar, dy: k.dy, dx: 0.065 * shake(t, UP - 40, DOWN - 60, 96) });
		},
	},
	// the chest: bucks, throws its lid open and rears back from what is in it, slams
	KILL: {
		frame: (t) => {
			const rear = about(-0.17 * (ramp(t, UP - 40, UP + 90) - ramp(t, DOWN - 110, DOWN)), FOOT.feature);
			const k = press(0.25 * thud(t, DOWN, 233), FOOT.feature);
			return pose({ ...k, rotation: rear.rotation + 0.09 * shake(t, 0, UP, 110), dx: rear.dx, dy: k.dy + rear.dy - 0.24 * arc(t, 30, UP * 2) });
		},
	},
	// staff and sword: driven apart, crash together, and the shock runs out sideways
	VS: {
		frame: (t) => pose({
			scaleX: 1 + 0.22 * hump(t, 0, UP + 40) + 0.12 * hump(t, UP * 2, UP * 3.2),
			scaleY: 1 - 0.12 * hump(t, 0, UP + 40),
			dx: 0.145 * ring(t, UP, DOWN - 60, 182),
			rotation: 0.12 * hump(t, DOWN - 220, HOLD_MS - 20),
		}),
	},
	// the WILD lettering (the knight's ride draws those cells itself): heaves from the bottom up
	W: { frame: (t) => pose({ scaleY: 1 + 0.16 * hump(t, 0, UP * 2) + 0.12 * hump(t, UP * 2, DOWN), dy: -0.08 * hump(t, 0, UP * 2) - 0.06 * hump(t, UP * 2, DOWN) }) },
	// the knight on the reel (ditto): stamps, then leans into his charge
	CAR: { frame: (t) => pose({ rotation: 0.16 * hump(t, UP, DOWN), dy: -0.09 * arc(t, 0, UP) + 0.06 * thud(t, UP) }) },
};

export const getSymbolWinMotion = (name: string): SymbolMotion => SYMBOL_WIN_MOTION[name] ?? SYMBOL_WIN_MOTION.L1;
