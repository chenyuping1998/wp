/**
 * The body spring under the hand-drawn moves (12-20, v37 rejected again for Poor animations; Stone: 「人物逐格還是沒有
 * bounty順 她有用程式動畫彌補逐格不順感」, research in new-games/tunnel-teller/review-1220-cast-smooth).
 *
 * The drawings hold one picture for most frames (as Bounty's do); Bounty keeps the figure moving through the holds with
 * code: a lean and a squash that wind up, overshoot and settle. Here each drawing names where the body wants to be
 * (a lean about the feet and a squash), and a slightly under-damped spring chases it, so the figure keeps moving
 * through a held drawing and settles with a small rebound after it. Keyed by drawing, not by clip: the tease's and the
 * teller's quick reach reuse the point's drawings and get the same motion.
 *
 * lean: degrees, never toward the board (<= 0; the pointing hand already stops at the housing's edge); the figure turns
 * about its feet, its head and raised hand away from the board. squash: a fraction of the height (- shorter, + taller).
 * The values for the point are the ones in review-1220-cast-smooth/gaze_compare.mp4 panel B.
 */

export type BodyPose = readonly [lean: number, squash: number];
const REST: BodyPose = [0, 0];

/** the point (miner gaze, the tease) and the teller's collect: wind up away from the board, then reach and settle */
const POINT: Record<string, BodyPose> = {
	m_rest_f2: [-0.2, -0.006],
	f2: [-0.5, -0.012],
	m_f2_f3: [-0.5, -0.012],
	f3: [-0.5, -0.012],
	m_f3_f4: [-0.15, 0.01],
	f4: [-0.15, 0.01],
	m_f4_f5: [-0.05, 0.006],
	f5: [-0.05, 0.006],
	m_f5_f6: [-0.3, 0],
	f6: [-0.3, 0],
	m_f6_f7: [-0.1, -0.006],
	f7: [-0.1, -0.006],
	m_f7_rest: [-0.05, -0.004],
};
/** the big win (the stick, or her bag, thrust up twice; its loop pumps f6 / f5 / f4): dip, stretch up laughing, pump */
const RAISE: Record<string, BodyPose> = {
	m_rest_f2: [-0.1, -0.006],
	f2: [-0.2, -0.012],
	m_f2_f3: [-0.2, -0.01],
	f3: [-0.15, -0.004],
	m_f3_f4: [-0.3, 0.008],
	f4: [-0.6, 0.014],
	m_f4_f5: [-0.4, 0.004],
	f5: [-0.2, -0.008],
	m_f5_f6: [-0.4, 0.004],
	f6: [-0.6, 0.014],
	m_f6_f7: [-0.3, 0],
	f7: [-0.1, -0.006],
	m_f7_rest: [-0.05, -0.004],
};
/** the shrug: the shoulders come up with the palms, then the body sags */
const SHRUG: Record<string, BodyPose> = {
	m_rest_f2: [-0.05, -0.004],
	f2: [-0.1, -0.008],
	m_f2_f3: [-0.15, -0.004],
	f3: [-0.2, 0.004],
	m_f3_f4: [-0.25, 0.008],
	f4: [-0.3, 0.01],
	m_f4_f5: [-0.25, 0.006],
	f5: [-0.2, 0.008],
	m_f5_f6: [-0.15, 0.002],
	f6: [-0.1, -0.006],
	m_f6_f7: [-0.05, -0.008],
	f7: [-0.05, -0.006],
	m_f7_rest: [0, -0.003],
};
/** the hat tip (every hand's small reaction and the idle fidget): a small bob, kept quiet. Both casts' tip clips go
 * rest f2 f3 m_f3_f4 f4 m_f4_f5 f5 m_f5_f6 f6 f7 rest (12-21 export: the teller's m_rest_f2 / m_f2_f3 are gone) */
const TIP: Record<string, BodyPose> = {
	f2: [-0.05, -0.008],
	f3: [-0.15, 0.004],
	m_f3_f4: [-0.15, 0.006],
	f4: [-0.1, 0.002],
	m_f4_f5: [0, -0.006],
	f5: [0, -0.008],
	m_f5_f6: [-0.05, -0.004],
	f6: [-0.1, 0.004],
	f7: [0, -0.004],
};
const MOVES: Record<string, Record<string, BodyPose>> = { point: POINT, collect: POINT, raise: RAISE, shrug: SHRUG, tip: TIP };

/** where the body wants to be on drawing `key` (tt43d_<who>_<move>_<pose>, or tt43d_<who>_rest); the rig's own clips: at rest */
export const bodyTarget = (key: string | null): BodyPose => {
	if (!key) return REST;
	const m = /^tt43d_[a-z]+_([a-z]+)_(.+)$/.exec(key);
	return (m && MOVES[m[1]]?.[m[2]]) || REST;
};

/** 2.6 Hz, damping 0.5: a hold of 0.2 s carries it most of the way, and it rebounds about a sixth past a target */
const HZ = 2.6;
const ZETA = 0.5;
const W = 2 * Math.PI * HZ;

export class BodySpring {
	lean = 0;
	squash = 0;
	private leanV = 0;
	private squashV = 0;
	private last: number | null = null;

	/** chase `target` up to `nowMs` (wall clock); a long gap (a hidden tab) steps at most 0.05 s */
	step(target: BodyPose, nowMs: number) {
		const dt = this.last === null ? 0 : Math.min(0.05, Math.max(0, (nowMs - this.last) / 1000));
		this.last = nowMs;
		const h = dt / 4;
		for (let i = 0; i < 4; i++) {
			this.leanV += (W * W * (target[0] - this.lean) - 2 * ZETA * W * this.leanV) * h;
			this.lean += this.leanV * h;
			this.squashV += (W * W * (target[1] - this.squash) - 2 * ZETA * W * this.squashV) * h;
			this.squash += this.squashV * h;
		}
	}

	reset() {
		this.lean = this.squash = this.leanV = this.squashV = 0;
		this.last = null;
	}
}
