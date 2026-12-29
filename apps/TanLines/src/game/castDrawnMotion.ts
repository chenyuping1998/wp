/**
 * The program's half of the hand-drawn spike set (Tan Lines 12-20, Stone 「動畫會不夠順的話修一波 用程式修或是重畫都
 * 可以」; house-rules G6a: drawings may hold, position / scale / rotation must move every frame).
 *
 * castDrawnData.ts says which drawing shows when; this says where it stands on every frame between the swaps:
 *
 *   trans_in    the toss: a dip, the reach (stretched up from the feet), the drop into the crouch (squashed)
 *   trans_loop  the crouch, one drawing: a small knee bounce (2 Hz) and a slower sway; loops on 1.0 s
 *   trans_out   the take-off: a last dip, then up and out over the top of the screen, faster and faster (the
 *               ball goes with her; CastAlchemy brings it back down into the board once it is out of view)
 *   trans_back  she drops back in from above the screen onto her feet, squashes on landing, settles
 *   win_* / any other act   alive: a breath and a slow sway under the drawings, eased in and out so the hand-over to
 *               the rig is still (12-20 film: the win acts stood dead still between swaps on 40% of the frames)
 *
 * Planted drawings never move off their feet (the drawings are aligned on the ground line): their motion is scale
 * and rotation about the feet. Only the airborne ones (the take-off, the drop) move vertically.
 *
 * Units: dx / dy in rig units (y down), rot in radians, sx / sy multiply the drawing's scale about its anchor (the
 * rig origin between the feet).
 */
import type { WarpAt } from './flowWarp';

export type DrawnPose = { dx: number; dy: number; rot: number; sx: number; sy: number };

export const POSE_REST: DrawnPose = { dx: 0, dy: 0, rot: 0, sx: 1, sy: 1 };

/** what the motion needs to know: how far up (rig units, positive) clears the top edge, and the act's length (s) */
export type MotionContext = { exitRise: number; length: number };

type Channel = 'dx' | 'dy' | 'rot' | 'sx' | 'sy';
type Key = { t: number } & Partial<DrawnPose>;

/** a cardinal (Catmull-Rom) curve through the keys of one channel: the motion keeps its speed through a key */
function track(keys: Key[], channel: Channel, t: number): number {
	const rest = POSE_REST[channel];
	const pts = keys.map((k) => ({ t: k.t, v: k[channel] ?? rest }));
	if (t <= pts[0].t) return pts[0].v;
	const last = pts[pts.length - 1];
	if (t >= last.t) return last.v;
	let i = 0;
	while (i < pts.length - 2 && t > pts[i + 1].t) i++;
	const p0 = pts[Math.max(0, i - 1)];
	const p1 = pts[i];
	const p2 = pts[i + 1];
	const p3 = pts[Math.min(pts.length - 1, i + 2)];
	const h = p2.t - p1.t;
	// tangents in value per second; the ends stop (the first and last key are at rest, the hand-over is still)
	const m1 = i === 0 ? 0 : (p2.v - p0.v) / (p2.t - p0.t);
	const m2 = i + 1 === pts.length - 1 ? 0 : (p3.v - p1.v) / (p3.t - p1.t);
	const s = (t - p1.t) / h;
	const s2 = s * s;
	const s3 = s2 * s;
	return (2 * s3 - 3 * s2 + 1) * p1.v + (s3 - 2 * s2 + s) * h * m1 + (-2 * s3 + 3 * s2) * p2.v + (s3 - s2) * h * m2;
}

const poseOf = (keys: Key[], t: number): DrawnPose => ({
	dx: track(keys, 'dx', t),
	dy: track(keys, 'dy', t),
	rot: track(keys, 'rot', t),
	sx: track(keys, 'sx', t),
	sy: track(keys, 'sy', t),
});

/** volume kept roughly: a squash widens, a stretch narrows */
const squash = (sy: number) => ({ sy, sx: 1 + (1 - sy) * 0.55 });

// trans_in, 0.783 s: rest 0-.033, m12 -.083, f2 -.133, m23 -.183, f3 -.25, m34 -.3, f4 -.433, m45 -.5, f5 -.6,
// m56 -.683, f6 -.783 (castDrawnData)
const TRANS_IN: Key[] = [
	{ t: 0 },
	{ t: 0.1, ...squash(0.982), rot: 0.006 }, // the dip before the toss
	{ t: 0.25, ...squash(1.016) }, // the reach
	{ t: 0.38, ...squash(1.024), rot: -0.004 }, // the ball leaves the hands, up on her toes
	{ t: 0.5, ...squash(1.004) },
	{ t: 0.62, ...squash(0.972), rot: 0.008 }, // down into the crouch
	{ t: 0.71, ...squash(0.992) },
	{ t: 0.783 },
];

/** trans_loop: one drawing, so all of it is program — a knee bounce on 0.5 s and a sway on 1.0 s (both close on the loop) */
function loopPose(t: number): DrawnPose {
	const bounce = 0.5 - 0.5 * Math.cos((2 * Math.PI * t) / 0.5);
	const sway = Math.sin((2 * Math.PI * t) / 1.0);
	return { dx: 0, dy: 0, rot: 0.005 * sway, ...squash(1 - 0.014 * bounce) };
}

// trans_out, 1.0 s: f6 0-.05, m67 -.1, f7 -.15, m78 -.2, f8 (the strike, ball in hand) on until she is gone
/** when trans_out has carried her out over the top of the screen */
export const SPIKE_EXIT_T = 0.36;
const TAKE_OFF_T = 0.1;
function outPose(t: number, ctx: MotionContext): DrawnPose {
	if (t < TAKE_OFF_T) {
		// the last dip, then the spring off the feet
		return poseOf([{ t: 0 }, { t: 0.05, ...squash(0.962), rot: 0.006 }, { t: TAKE_OFF_T, ...squash(1.03) }], t);
	}
	// up and out, accelerating (rise ~ t^2), stretched along the rise; leaning into the strike toward the board
	const p = Math.min(1.2, (t - TAKE_OFF_T) / (SPIKE_EXIT_T - TAKE_OFF_T));
	const rise = ctx.exitRise * p * p;
	const stretch = 1.03 + 0.06 * Math.min(1, p);
	return { dx: 0, dy: -rise, rot: -0.035 * Math.min(1, p * 1.6), sx: 1 + (1 - stretch) * 0.55, sy: stretch };
}

// trans_back lasts 72 frames. Feet touch at 12, knees compress until 18. Each
// drawing now moves continuously into its neighbour, changing texture halfway.
export const LAND_T = 12 / 60;
const LANDING_POSES = [18, 27, 36, 44, 53, 64, 72];
export function landingWarpAt(t: number): WarpAt {
	const tick = t * 60;
	let pair = 0;
	while (pair < LANDING_POSES.length - 2 && tick > LANDING_POSES[pair + 1]) pair++;
	const start = LANDING_POSES[pair];
	const u = Math.min(1, Math.max(0, (tick - start) / (LANDING_POSES[pair + 1] - start)));
	// Ease out of the crouch and into rest. Keep some velocity through the middle poses.
	const v = u + (smooth01(u) - u) * (pair === 0 ? 1 - u : pair === LANDING_POSES.length - 2 ? u : 0.22);
	return v < 0.5
		? { index: pair, pair, side: 'fwd', amount: v }
		: { index: pair + 1, pair, side: 'back', amount: 1 - v };
}

// The rising drawings lift the chest by about 220 rig pixels. Include that
// travel in the spring input, so the follow-through continues as she stands.
export const crouchDepth = (t: number) => 220 * (1 - smooth01((t - 0.3) / 0.3));

const LANDING: Key[] = [
	{ t: 0.3, ...squash(0.925) },
	{ t: 0.46, ...squash(1.022) },
	{ t: 0.62, ...squash(0.996), rot: -0.004 },
	{ t: 0.81, ...squash(1.006), rot: 0.006 },
	{ t: 1.01, ...squash(0.998), rot: -0.003 },
	{ t: 1.2 },
];

function backPose(t: number, ctx: MotionContext): DrawnPose {
	if (t < LAND_T) {
		const p = t / LAND_T;
		// Match the upper body's speed at contact to the start of compression
		// (about 1000 rig units above the feet, scale rate -2.5/s).
		const speed = Math.min(ctx.exitRise, 2500 * LAND_T);
		const dy = -ctx.exitRise * (1 - smooth01(p)) - speed * p * p * (1 - p);
		return { dx: 0, dy, rot: 0, sx: 0.97, sy: 1.05 };
	}
	if (t < LANDING[0].t) {
		const remaining = (LANDING[0].t - t) / (LANDING[0].t - LAND_T);
		const sy = 0.925 + 0.125 * remaining ** 2;
		return { dx: 0, dy: 0, rot: 0, sy, sx: squash(sy).sx - 0.0025 * remaining ** 2 };
	}
	return poseOf(LANDING, t);
}

const smooth01 = (x: number) => {
	const u = Math.min(1, Math.max(0, x));
	return u * u * (3 - 2 * u);
};

/** every other act (the win reactions, the trigger): a breath (1.2 % on 0.8 s) and a sway (0.006 rad on 1.2 s) about
 * the feet, eased in and out over the first and last 0.18 s so it starts and ends on the drawing as painted */
function alivePose(t: number, length: number): DrawnPose {
	const edge = Math.max(0.05, Math.min(0.18, length / 4));
	const env = smooth01(t / edge) * smooth01((length - t) / edge);
	const sy = 1 + 0.012 * env * Math.sin((2 * Math.PI * t) / 0.8);
	return { dx: 0, dy: 0, rot: 0.006 * env * Math.sin((2 * Math.PI * t) / 1.2 + 0.6), ...squash(sy) };
}

/** the pose of a drawn act at `t` seconds */
export function drawnPose(clip: string, t: number, ctx: MotionContext): DrawnPose {
	const base = clip.replace(/_02$/, '');
	if (base === 'trans_in') return poseOf(TRANS_IN, t);
	if (base === 'trans_loop') return loopPose(t);
	if (base === 'trans_out') return outPose(t, ctx);
	if (base === 'trans_back') return backPose(t, ctx);
	return alivePose(t, ctx.length);
}

/** a pose carried over from the act before, fading out over `CARRY_S` so a cue never jumps the figure */
export const CARRY_S = 0.1;
export function blendCarry(pose: DrawnPose, carry: DrawnPose | null, t: number): DrawnPose {
	if (!carry || t >= CARRY_S) return pose;
	const k = 1 - t / CARRY_S;
	const w = k * k * (3 - 2 * k);
	return {
		dx: pose.dx + (carry.dx - POSE_REST.dx) * w,
		dy: pose.dy + (carry.dy - POSE_REST.dy) * w,
		rot: pose.rot + (carry.rot - POSE_REST.rot) * w,
		sx: pose.sx + (carry.sx - POSE_REST.sx) * w,
		sy: pose.sy + (carry.sy - POSE_REST.sy) * w,
	};
}
