import { frameActMs } from './symbolFrameAct.ts'; // .ts: the node gates load this file directly
import { about, arc, hump, pose, REST_POSE, shake, type Pose } from './symbolPose.ts';

/**
 * What a symbol does on a settled board: stands still, and every few seconds plays its drawn idle once
 * (symbolFrameAct.ts, `idle`: 30 drawings in a second, the feature symbols' 10 in 1.2 s). The cells take turns (idlePhase), so about five of the 25 are at it
 * at any time. The WILD lettering and the knight have no drawn idle: theirs is a small motion.
 *
 * Until 12-25 everything also swelled by 1 % and drifted by a third of a dot the whole time. On pixel art that is not
 * breathing but shimmer: rows of dots doubling and undoubling all over the board.
 */
type Spec = {
	/** ms from one start to the next, and how long it takes. A cycle divides the shared 520 s clock (idleSway.ts) */
	cycleMs: number;
	actMs: number;
	/** the motion of the two without drawings, ms into the act */
	frame?: (t: number) => Pose;
};
const drawn = (name: string, cycleMs: number): Spec => ({ cycleMs, actMs: frameActMs(name, 'idle') });

export const IDLE_SPECS: Record<string, Spec> = {
	H1: drawn('H1', 6500),
	H2: drawn('H2', 8000),
	H3: drawn('H3', 6500),
	H4: drawn('H4', 5200),
	H5: drawn('H5', 6500),
	L1: drawn('L1', 6500),
	L2: drawn('L2', 8000),
	L3: drawn('L3', 5200),
	L4: drawn('L4', 6500),
	VS: drawn('VS', 6500),
	KILL: drawn('KILL', 8000),
	S: drawn('S', 5200),
	// the lettering stretches out wide and lets go
	W: { cycleMs: 5200, actMs: 900, frame: (t) => pose({ scaleX: 1 + 0.08 * hump(t, 0, 900), scaleY: 1 - 0.04 * hump(t, 0, 900) }) },
	// the knight shifts from one foot to the other
	CAR: {
		cycleMs: 5200,
		actMs: 1000,
		frame: (t) => {
			const step = about(0.07 * shake(t, 0, 1000, 660), 0.5);
			return pose({ ...step, dy: step.dy - 0.035 * (arc(t, 60, 330) + arc(t, 420, 690)) });
		},
	},
};

/** ms into the idle act (below 0: standing still), and the pose that goes with it */
export type IdleFrame = { actT: number; pose: Pose };
const REST: IdleFrame = { actT: -1, pose: REST_POSE };
/** `t`: the shared idle clock, `phase`: the cell's place in it (0..2 pi) */
export const symbolIdleFrame = (name: string, t: number, phase: number): IdleFrame => {
	const spec = IDLE_SPECS[name];
	if (!spec) return REST;
	const at = (((t + (phase / (2 * Math.PI)) * spec.cycleMs) % spec.cycleMs) + spec.cycleMs) % spec.cycleMs;
	return at < spec.actMs ? { actT: at, pose: spec.frame?.(at) ?? REST_POSE } : REST;
};
