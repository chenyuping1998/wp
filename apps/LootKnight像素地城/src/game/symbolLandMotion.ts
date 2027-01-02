/**
 * How a feature symbol, the WILD lettering or the knight moves as one picture as it lands, under its drawings
 * (symbolFrameAct.ts, `act`), both on one clock from touchdown to the last drawing: `at(n)` is the moment drawing n comes
 * up. The nine paying symbols have no entry here since 2027-01-01: their leaps are in their drawings, on the dot grid
 * (design/build_symbol_stops.py). design/check_symbol_motion.mjs looks after both.
 */
import { ACTS, drawingMs, frameActMs, type ActKind } from './symbolFrameAct.ts'; // .ts: the node gates load this file directly
import { about, arc, FOOT, hump, pose, press, ramp, REST_POSE, ring, shake, thud, type SymbolMotion } from './symbolPose.ts';

/** how a symbol lands: on its stop act, the feature symbols on their whole act */
const kindOf = (name: string) => (name in ACTS.act ? 'act' : 'stop');
export const landMotionMs = (name: string) => frameActMs(name, kindOf(name));
/** the longest of them */
export const LAND_MS = Math.max(...Object.keys({ ...ACTS.stop, ...ACTS.act }).map(landMotionMs));

const drawings = (name: string) => (drawing: number | string) => drawingMs(name, kindOf(name), drawing);
const [S, KILL, VS] = ['S', 'KILL', 'VS'].map(drawings);

export const SYMBOL_LAND_MOTION: Record<string, SymbolMotion> = {
	// the skull gate: comes down like masonry, rumbles as the jaw opens and the fires go up, and looms
	S: {
		frame: (t) => {
			const loom = 0.2 * hump(t, S(4), S(12));
			const down = press(0.2 * thud(t, 0, 280), FOOT.feature);
			return pose({ scaleX: down.scaleX + loom, scaleY: down.scaleY + loom, dy: down.dy - loom * 0.25, dx: 0.035 * shake(t, S(3), S(10), 80) });
		},
	},
	// the chest: something rattles it from side to side, it jumps as the lid flies up, and slams
	KILL: {
		frame: (t) => {
			const rattle = about(0.12 * shake(t, 50, KILL(6), 150), FOOT.feature);
			const down = press(0.12 * thud(t, 0, 180) + 0.2 * thud(t, KILL(11), 150), FOOT.feature);
			return pose({ ...down, rotation: rattle.rotation, dx: rattle.dx, dy: down.dy + rattle.dy - 0.2 * arc(t, KILL(5) - 20, KILL(9)) });
		},
	},
	// staff and sword: forced apart, then they clash and the blow runs through both
	VS: {
		frame: (t) => pose({
			dy: -0.1 * arc(t, VS(3), VS(7) + 10),
			scaleX: 1 + 0.2 * hump(t, VS(2), VS(7)),
			scaleY: 1 - 0.1 * hump(t, VS(2), VS(7)) + 0.12 * thud(t, VS(7), 200),
			dx: 0.085 * ring(t, VS(7), VS(12), 95),
		}),
	},
	// the WILD lettering, stamped in twice (it has a quarter of a second)
	W: { frame: (t) => { const stamp = 0.16 * hump(t, 0, 110) + 0.1 * hump(t, 110, 230); return pose({ scaleX: 1 + stamp, scaleY: 1 + stamp }); } },
	// the knight: down on his feet, knees giving
	CAR: { frame: (t) => pose({ scaleY: 1 - 0.2 * thud(t, 0, 240), dy: 0.2 * 0.5 * thud(t, 0, 240) }) },
};

/** The pose `ms` into a landing whose drawings run on `kind`'s timing (turbo: the same motion in the short act's time). */
export const landPose = (name: string, ms: number, kind: ActKind) => {
	const total = frameActMs(name, kind);
	return SYMBOL_LAND_MOTION[name] && ms >= 0 && ms < total ? SYMBOL_LAND_MOTION[name].frame((ms / total) * landMotionMs(name)) : REST_POSE;
};

/** ms after touchdown at which the reel symbol goes from 'land' to 'static'; its act runs on across that */
export const SETTLE_MS = 240;
