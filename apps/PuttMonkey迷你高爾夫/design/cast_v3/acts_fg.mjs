// What the caddie does, with the flag in his left hand. Times in seconds; the free games' music is 140 a minute, so a
// beat is 0.4286. Channels are in flow.mjs; the hand's `Lh` is the pole's own lean, + towards the board.
// The bag, the towel, the clubs and the cloth of the flag are not here: they hang, and game/castActor.ts swings them.
const B = 60 / 140;
const { sin, cos, PI, min, max, abs, pow } = Math;
const u01 = (x) => min(1, max(0, x));
const ease = (x) => { const u = u01(x); return u * u * (3 - 2 * u); };
const pulse = (p) => (p < 0.18 ? sin((p / 0.18) * (PI / 2)) : pow(max(0, cos(((p - 0.18) / 0.82) * (PI / 2))), 1.6));
const beat = (t, t0, w = B) => { const p = (t - t0) / w; return p <= 0 || p >= 1 ? 0 : pulse(p); };
const HIP = [20, -84, -58, -22], BELLY = [-12, -58, -66, -18];
const own = [0, null, null];

const CLIPS = {
	idle: { duration: 4, loop: true, poses: [[0, {}]], face: [own] },

	// a crouch, up on his toes with the flag, and he waves it: one to the beat
	cheer: { duration: 2.9, poses: [
		[0.24, { hip: [2, -14, 0], sq: -0.04, torso: 5, he: 5, ne: 2, face: [0, -10], shrug: -4, L: [8, 14, -8], R: [-6, -22, -20, -16], br: -2 }],
		[0.46, { hip: [-2, 7, 1], sq: 0.045, torso: -4, he: -6, ne: -3, face: [-3, 6], shrug: 7, L: [-13, -19, 17], R: [14, -46, -14, -20], br: 9, Lt: -11, Rt: -11 }],
		[0.68, { L: [-10, -16, -9], Lt: 0, Rt: 0 }], [0.89, { L: [-14, -19, 18] }], [1.1, { L: [-10, -16, -8] }], [1.32, { L: [-14, -19, 17] }], [1.53, { L: [-9, -14, -7] }], [1.75, { L: [-11, -18, 12] }], [2.0, { L: [-6, -8, -3] }],
		[0.8, { hip: [-4, -5, 1.5], torso: 1, he: -2 }], [1.3, { hip: [5, -4, -1.6], torso: -2, he: -5, face: [2, 4], R: [16, -52, -16, -22] }], [1.8, { hip: [-3, -3, 1], torso: 0, he: -2, face: [-2, 2], shrug: 3 }], [2.3, { hip: [2, 1, -0.6], torso: -2, he: -4, shrug: 0, R: [6, -20, -6, -10], br: 3, face: [3, 1] }]],
		add: { hy: (t) => -8 * [0.89, 1.32, 1.75].reduce((s, b) => s + beat(t, b - 0.05), 0), sq: (t) => -0.02 * [0.89, 1.32, 1.75].reduce((s, b) => s + beat(t, b - 0.05), 0), fy: (t) => -6 * [0.89, 1.32, 1.75].reduce((s, b) => s + beat(t, b - 0.05), 0), Lt: (t) => 9 * beat(t, 1.32, 0.3), Rt: (t) => 9 * beat(t, 1.75, 0.3) },
		face: [own, [0.3, 'keen', 'grin'], [0.85, 'joy', 'ha3'], [1.75, 'happy', 'grin'], [2.35, null, 'soft'], [2.7, null, null]] },
	// the race is on: the flag goes up, and down on the ball (upgradeMotion.SIGNAL_HIT_MS = 420)
	signal: { duration: 1.35, snap: 0.7, lead: 0.03, poses: [
		[0.24, { hip: [6, 6, -2], sq: 0.035, torso: -7, he: -3, ne: -2, face: [-3, 5], shrug: 8, L: [-20, -17, -17], R: [12, -34, -6, -16], br: 8, Lt: 9 }], [0.31, { hip: [6, 7, -2.2], torso: -8, L: [-21, -18, -20] }],
		[0.42, { hip: [-9, -14, 2], sq: -0.04, torso: 12, he: 5, ne: 3, face: [-6, -8], shrug: -4, L: [10, 18, 26], R: [-8, -20, -20, -8], br: -2, Lt: 0 }],
		[0.56, { L: [11, 21, 34], hip: [-9, -11, 2] }], [0.84, { hip: [-6, -7, 1.4], torso: 8, he: 0, L: [8, 14, 24], face: [-6, -4], sq: 0 }]],
		face: [own, [0.12, 'keen', 'o'], [0.4, 'keen', 'grin'], [1.12, null, null]] },
	// the caddie's putt is a wave of the flag to the line: this is what the spins open with
	throwit: { duration: 1.6, poses: [
		[0.2, { hip: [5, -5, -1.4], torso: -3, L: [6, 8, -11], face: [3, 0], he: -3, shrug: 3 }],
		[0.42, { hip: [-8, -5, 2], torso: 8, L: [-9, -12, 21], he: 3, ne: 2, face: [-6, -2], br: 5, shrug: 0, R: [-6, -10, -12, -6], Rt: -12 }], [0.66, { L: [-7, -8, 9] }], [0.85, { L: [-8, -10, 17], hip: [-7, -4, 1.8] }],
		[1.15, { hip: [1, -2, 0], torso: 0, L: [1, 2, -5], Rt: 0, he: -2, face: [1, 1] }]],
		face: [own, [0.3, null, 'grin'], [1.2, null, null]] },

	// ── looking about ──
	glance: { duration: 1.8, poses: [
		[0.12, { gaze: [7, 1] }], [0.18, { he: 2, face: [0, -3] }], [0.46, { face: [11, 3], he: -7, ne: -3, torso: -3, hip: [5, 0, -1], br: 6, gaze: [7, 1], R: [4, -5, 2, -4], L: [2, 3, -3] }],
		[0.78, { face: [10, 0], he: -4 }], [1.0, { face: [9, -7], he: 3, ne: 2, br: -2, hip: [5, -4, -1], li: 0 }], [1.2, { face: [10, 2], he: -6, br: 5, gaze: [7, 1] }], [1.42, { gaze: [0, 0] }]],
		face: [own, [0.9, 'happy', 'grin'], [1.35, null, null]] },
	// up on his toes to see how the ball lies
	lookout: { duration: 3.4, poses: [
		[0.16, { hip: [3, -7, -1], sq: -0.02, torso: 2 }], [0.6, { hip: [-10, 6, 2], sq: 0.035, torso: 8, ne: 2, he: -6, face: [-6, 5], gaze: [-1, 3], R: HIP, L: [-7, -10, -6], Lt: -13, Rt: -13, br: 6, sR: 5 }],
		[1.2, { hip: [-11, 6, 2.2], he: -8, face: [-6, 7], torso: 9 }], [1.62, { he: 0, face: [-4, -5], gaze: [0, -4] }], [2.1, { he: 4, face: [3, -8], gaze: [5, -3], hip: [-8, 4, 1.6] }],
		[2.42, { hip: [4, -9, -1.5], sq: -0.02, torso: 1, he: -2, face: [2, -4], Lt: 0, Rt: 0, L: [2, 4, 3] }], [2.7, { hip: [2, 0, -0.5], torso: -2, he: -5, face: [4, 1], sq: 0, br: 4, R: [6, -22, -10, -8] }], [2.95, { he: 2, face: [1, -6] }]],
		face: [own, [0.5, 'keen', null], [2.3, null, 'soft'], [2.72, 'happy', 'soft'], [3.05, null, null]] },
	peek: { duration: 1.6, poses: [
		[0.1, { hip: [5, 1, -1], torso: -2.5 }], [0.42, { hip: [-12, -7, 2.5], torso: 10, he: 3, ne: 3, face: [-6, -1], br: 7, Rt: -13, R: [-8, -7, -12, -6], L: [2, 4, 7] }],
		[0.72, { hip: [-13, -9, 2.7], torso: 11, he: -4, face: [-6, 4], gaze: [-1, 2], Rt: -12 }], [1.02, { hip: [-11, -7, 2], torso: 8, he: 2, Rt: -8 }], [1.22, { gaze: [0, 0] }]], face: [own, [0.4, null, 'soft'], [1.2, null, null]] },
	alert: { duration: 1.3, poses: [
		[0.12, { hip: [0, -9, 0], sq: -0.03, he: 3, face: [0, -8], shrug: -3 }], [0.34, { hip: [-4, 8, 1], sq: 0.04, torso: 3, he: -4, ne: -2, face: [-5, 7], br: 10, shrug: 8, Rt: -14, Lt: -12, R: [12, 4, 14, 8], ea: 7, L: [-9, -14, -9] }],
		[0.6, { hip: [-6, 2, 1.4], sq: 0.01, torso: 6, he: 1, face: [-6, 0], shrug: 2, Rt: -4, Lt: 0, br: 7, L: [-5, -8, 7] }], [0.9, { hip: [-5, -2, 1], torso: 5, Rt: 0, face: [-5, -2], R: [3, 2, 3, 2], ea: 0, L: [-1, -2, 0] }]],
		face: [own, [0.22, 'wide', 'o'], [0.72, null, 'grin'], [1.12, null, null]] },
	flinch: { duration: 1.0, snap: 0.75, poses: [
		[0.13, { hip: [12, -7, -4], torso: -8, he: 5, ne: 4, face: [6, -4], shrug: 12, br: 9, R: [14, -30, -8, -24], L: [8, 12, -13], Lt: 9, sq: -0.03 }], [0.34, { hip: [10, -5, -3], torso: -6, he: 1, face: [2, 0], shrug: 9, Lt: 5, L: [6, 9, -8] }],
		[0.62, { hip: [2, -2, 0], torso: 1, he: -2, face: [-4, 0], shrug: 0, br: 4, Lt: 0, R: [2, -4, 0, -4], L: [-1, -2, 4] }]], face: [own, [0.08, 'wide', 'o'], [0.6, null, 'soft'], [0.86, null, null]] },

	// ── saying yes and no ──
	nod: { duration: 1.3, poses: [
		[0.12, { he: -6, ne: -3, face: [0, 7], hip: [0, 2, 0], br: 5, L: [-2, -4, -4] }], [0.34, { he: 7, ne: 5, face: [-2, -14], hip: [0, -9, 0], torso: 4, br: -3, sq: -0.02, L: [3, 5, 9] }],
		[0.58, { he: -4, ne: -1, face: [0, 5], hip: [0, 1, 0], torso: 0, br: 4, sq: 0, L: [-1, -2, -3] }], [0.8, { he: 4, ne: 2, face: [-2, -9], hip: [0, -4, 0], torso: 2, L: [1, 2, 4] }], [1.02, { he: -1, face: [0, 1], hip: [0, 0, 0], br: 1 }]],
		face: [own, [0.26, 'happy', 'soft'], [1.0, null, null]] },
	yes: { duration: 1.7, poses: [
		[0.14, { hip: [1, -12, 0], torso: 6, he: 3, ne: 1, sq: -0.04, shrug: -4, br: -2, R: [-8, -40, -30, -24], face: [-3, -10], L: [6, 9, -6] }],
		[0.34, { hip: [3, 7, -2], torso: -8, he: -6, ne: -3, face: [4, 5], sq: 0.045, shrug: 8, br: 8, R: [24, -84, -34, -28], Rt: -14, Lt: -9, gi: -0.8, L: [-10, -16, 12] }], [0.54, { hip: [3, -10, -1], torso: 0, he: 0, shrug: 0, sq: -0.02, R: [13, -70, -36, -28], Rt: 0, Lt: 0, face: [4, -4], L: [-6, -8, -5] }],
		[0.76, { hip: [3, 1, -2.4], torso: -5, he: -6, ne: -2, face: [6, 4], R: [21, -82, -36, -28], br: 6, gi: -0.6, sq: 0.015, L: [-8, -12, 9] }], [1.1, { hip: [2, -1, -1], torso: -2, he: -3, R: [14, -60, -28, -22], face: [5, 1], L: [-2, -3, 1] }]],
		face: [own, [0.2, 'joy', 'ha3'], [0.8, 'happy', 'grin'], [1.36, null, null]] },
	shakeHead: { duration: 1.9, poses: [
		[0.12, { hip: [2, -3, 0], face: [4, -3], gaze: [3, -2] }], [0.36, { face: [-6, -7], he: 4, ne: 3, gaze: [-1, -5], torso: 3, li: 22 }], [0.64, { face: [11, -8], he: -5, ne: 0, gaze: [6, -5], torso: -2, li: 26, shrug: 4 }], [0.92, { face: [-6, -8], he: 4, gaze: [-1, -5], torso: 2 }],
		[1.18, { face: [7, -8], he: -3, gaze: [3, -4], torso: -1, li: 22, shrug: 7, R: [12, 5, 18, 12], L: [4, 7, 9] }], [1.42, { face: [-1, -2], he: 1, li: 0, shrug: -1, gaze: [0, 0] }]], face: [own] },
	sigh: { duration: 2.7, poses: [
		[0.55, { hip: [1, 4, -1], sq: 0.05, torso: -5, shrug: 10, he: -6, ne: -4, face: [-2, 7], gaze: [0, 5], br: 6, L: [-3, -4, -3] }], [0.72, { sq: 0.05, shrug: 11 }],
		[1.15, { hip: [6, -8, -1], sq: -0.03, torso: 9, shrug: -9, he: 10, ne: 7, face: [-3, -14], gaze: [0, -6], br: -4, li: 50, R: [-5, -7, -6, 5], L: [8, 16, 18] }], [1.65, { hip: [4, -10, -1.5], torso: 8, he: 5, li: 46, shrug: -8, face: [0, -13], L: [8, 16, 20] }],
		[2.05, { hip: [2, -3, -0.5], torso: 1, he: -5, ne: 0, face: [5, -2], gaze: [4, 1], li: 0, shrug: 5, br: 5, sq: 0.01, L: [2, 3, 2] }], [2.3, { shrug: 0, face: [3, -1], gaze: [2, 0] }]], face: [own, [0.8, null, 'o'], [1.5, null, null]] },

	// ── on his own ──
	weightShift: { duration: 3.4, poses: [
		[0.16, { hip: [-4, 0, 0.5] }], [0.75, { hip: [15, -5, -4], torso: 5, he: -5, ne: -2, face: [4, 0], sR: -4, sL: 5, Lt: -13, Lk: -7, R: [4, -4, 0, -6], gaze: [3, 0], L: [2, 3, 5] }], [1.4, { hip: [16, -6, -4.2], torso: 5.5, he: -3, Lt: -12 }],
		[1.62, { Lt: 0, Lk: 0 }], [2.1, { hip: [-12, -4, 3.3], torso: -5, he: 5, ne: 2, face: [-5, -1], sL: -3, sR: 5, Rt: -11, Rk: -5, gaze: [-1, 0], L: [-2, -3, -4] }], [2.7, { hip: [-12, -5, 3.4], torso: -5, he: 3, Rt: -10 }], [2.95, { Rt: 0, Rk: 0 }]], face: [own] },
	// four beats of the music, from the knees up, the flag on the off side
	headBob: { duration: 2.6, poses: [[0.25, { face: [-1, 0], hip: [3, -3, -0.5] }], [2.15, { face: [2, 0], hip: [-2, -3, 0.5], R: [2, -6, 0, -10] }]],
		add: (() => { const on = [1, 2, 3, 4].map((k) => k * B), all = (t, w, k = 0) => on.reduce((s, b) => s + beat(t, b + k, w), 0), in_ = (t) => ease((t - 0.25) / 0.3) * ease((2.3 - t) / 0.35), sway = (t) => sin(((t - B) / B) * PI) * in_(t);
			return { hy: (t) => -10 * all(t, B), he: (t) => 6 * sway(t), fy: (t) => -9 * all(t, B), hx: (t) => 9 * sway(t + 0.1), ch: (t) => -3.5 * sway(t), Rt: (t) => 12 * all(t, 0.22, B / 2), Lh: (t) => 9 * sin(((t - B) / B) * PI + 0.6) * in_(t), La: (t) => -5 * all(t, B), Le: (t) => -8 * all(t, B), Re: (t) => -20 * all(t, B) }; })(),
		face: [own, [0.43, 'happy', 'soft'], [1.3, 'happy', 'grin'], [2.15, null, null]] },
	stretch: { duration: 4.0, poses: [
		[0.45, { hip: [4, 2, -1], R: HIP, torso: -2, he: -2, sR: 5 }], [1.15, { hip: [-14, -5, 4], torso: -11, he: -9, ne: -5, face: [4, 5], li: 30, sL: 9, sR: -3, sq: 0.03, Rt: -8, L: [-8, -12, 5] }], [1.55, { hip: [-15, -5, 4.2], torso: -12, he: -11, sq: 0.035 }],
		[2.3, { hip: [13, -4, -4], torso: 11, he: 9, ne: 5, face: [-3, -5], sR: 9, sL: -3, Rt: 0, li: 30, R: HIP, L: [4, 6, 10] }], [2.62, { torso: 12, he: 10 }],
		[3.0, { hip: [0, 3, 0], torso: -4, he: -4, ne: -3, shrug: 12, sq: 0.03, li: 0, face: [0, 5], R: [16, -56, -36, -18], L: [-3, -4, -4] }], [3.3, { shrug: -4, hip: [0, -4, 0], torso: 1, sq: -0.01, he: 2, face: [0, -3], R: [4, -10, -4, -6] }]],
		face: [own, [0.95, 'happy', 'soft'], [2.72, 'happy', 'o'], [3.25, null, null]] },
	nodOff: { duration: 5.6, poses: [
		[0.5, { li: 34, hip: [-4, -3, 1], torso: 4 }], [0.85, { li: 24, he: -2 }], [1.4, { li: 62, he: 6, ne: 4, face: [-3, -9], hip: [-7, -7, 2], torso: 7, br: -2, L: [3, 6, 8] }], [1.7, { li: 44, he: 3, face: [-3, -6] }],
		[2.4, { li: 100, he: 13, ne: 8, face: [-3, -14], hip: [-5, -7, 2], torso: 9, shrug: -6, R: [-7, -8, -10, 5], sq: -0.02, L: [6, 12, 16] }], [3.15, { li: 100, he: 15, ne: 9, hip: [-6, -8, 2.2], torso: 10 }], [3.42, { li: 100, he: 17, ne: 10, hip: [-6, -10, 2.4], torso: 11, L: [7, 14, 20] }],
		[3.62, { li: 0, hip: [6, 9, -2], torso: -7, he: -6, ne: -4, face: [5, 7], gaze: [5, 3], shrug: 13, br: 10, sq: 0.04, Rt: -13, Lt: -10, R: [14, -16, 6, 6], ea: 8, L: [-12, -18, -10] }],
		[3.85, { hip: [3, -7, -1], torso: 1, shrug: 6, Rt: 0, Lt: 0, sq: -0.02, face: [-5, 0], gaze: [0, 0], he: 2, ne: 0, L: [-5, -7, 6] }], [4.2, { face: [10, 0], gaze: [7, 0], he: -5, hip: [3, 0, -1], shrug: 4, br: 8, R: [6, -8, 0, 0], ea: 0 }], [4.6, { face: [8, -4], gaze: [6, 1], he: -2, shrug: 8, br: 3 }], [4.95, { shrug: 0, he: 0, face: [2, 0], gaze: [0, 0], br: 0 }]],
		face: [own, [3.5, 'wide', 'o'], [4.45, null, 'grin'], [5.1, null, null]] },
	// the bag has slipped: he hitches it up on his shoulder
	heft: { duration: 2.1, poses: [
		[0.3, { hip: [6, -4, -2], torso: 6, sR: -7, he: -5, ne: -2, face: [8, -5], gaze: [6, -4], R: [-3, -14, -8, -14] }], [0.62, { hip: [5, -14, -1], sq: -0.035, torso: 8, sR: -8, he: 0, face: [6, -9], R: [2, -32, -10, -20], br: -3 }],
		[0.84, { hip: [2, 8, -1], sq: 0.04, torso: -4, sR: 13, sL: 6, he: 4, ne: 2, face: [2, 4], gaze: [0, 0], R: [12, -46, -10, -16], Rt: -13, Lt: -10, br: 6, L: [-6, -9, -6] }], [1.06, { hip: [3, -7, -1], sq: -0.02, torso: 2, sR: 2, sL: 0, he: -2, Rt: 0, Lt: 0, R: [6, -24, -6, -12], L: [2, 3, 5] }], [1.4, { hip: [0, 0, 0], sq: 0, torso: -1, he: -4, face: [4, 2], br: 3, R: [3, -8, -2, -6] }]],
		face: [own, [0.55, 'keen', null], [0.95, null, 'soft'], [1.3, 'happy', 'soft'], [1.8, null, null]] },
	// rolls the pole in his fingers and watches the cloth
	twirl: { duration: 3.0, poses: [
		[0.3, { L: [-7, -13, -9], gaze: [0, 0], face: [-4, 2], he: -3, hip: [-4, -2, 1], br: 4, R: HIP }], [0.62, { L: [-9, -17, 17], he: 2, face: [-6, 4] }], [0.94, { L: [-8, -14, -11], he: -4, hip: [-3, -4, 0.6] }], [1.26, { L: [-10, -18, 19], he: 3 }], [1.6, { L: [-8, -14, -12], he: -4 }],
		[1.95, { L: [-6, -9, 12], he: 0, hip: [-4, -1, 1] }], [2.3, { L: [-2, -3, -3], hip: [2, -3, -0.5], face: [4, 0], gaze: [4, 0], R: [6, -24, -14, -10], he: -4 }]],
		face: [own, [0.9, null, 'soft'], [2.2, 'happy', 'soft'], [2.65, null, null]] },
	// a tune, and his toes keep time
	whistle: { duration: 4.2, poses: [
		[0.5, { hip: [13, -5, -3.6], torso: 5, he: -7, ne: -3, face: [5, 5], gaze: [3, 5], R: HIP, sR: 4, Lk: -6, br: 5, L: [2, 3, 4] }], [1.4, { he: -4, face: [-4, 5], gaze: [0, 5], hip: [13, -6, -3.6] }], [2.3, { he: -9, face: [8, 4], gaze: [6, 5] }], [3.1, { he: -5, face: [0, 3], gaze: [0, 3], hip: [12, -5, -3.4], torso: 5, R: HIP, Lk: -6 }], [3.6, { Lk: 0, R: [5, -14, -6, -8], L: [0, 0, 0] }]],
		add: { Lt: (t) => 13 * [2, 2.5, 3, 4, 4.5, 5, 6, 6.5, 7].reduce((s, k) => s + beat(t, k * B, 0.2), 0), fy: (t) => -4 * [3, 4, 5, 6, 7].reduce((s, k) => s + beat(t, k * B, 0.4), 0), Lh: (t) => 5 * sin((t / B) * PI) * ease((t - 0.5) / 0.4) * ease((3.4 - t) / 0.4) },
		face: [own, [0.62, null, 'o'], [3.2, 'happy', 'soft'], [3.7, null, null]] },
	// knocks the grass off a shoe
	tapShoe: { duration: 2.4, poses: [
		[0.4, { hip: [14, -5, -3.4], torso: 8, he: 5, ne: 3, face: [-5, -12], gaze: [0, -5], footL: [3, 13, 0], Lt: 12, R: [12, 2, 10, 4], L: [3, 5, 7] }], [0.72, { footL: [-6, 17, 0], Lt: 20 }], [0.86, { footL: [5, 9, 0], Lt: 4 }], [1.06, { footL: [-6, 17, 0], Lt: 20 }], [1.29, { footL: [5, 9, 0], Lt: 4 }], [1.45, { footL: [0, 14, 0], Lt: 12, hip: [14, -5, -3.4], torso: 8 }],
		[1.78, { footL: [0, 0, 0], Lt: 0, hip: [2, -7, 0], torso: 2, he: -2, face: [0, -5], gaze: [0, -2], R: [3, -2, 0, 0], L: [0, 0, 0] }], [2.0, { hip: [0, 1, 0], he: -3, ne: -1, face: [4, 2], gaze: [3, 0], br: 4 }]],
		face: [own, [1.85, 'happy', 'grin'], [2.2, null, null]] },

	// ── wins ──
	hopHop: { duration: 1.9, poses: [
		[0.24, { hip: [0, -18, 0], sq: -0.05, torso: 4, he: 4, shrug: -4, R: [-6, -10, -10, -14], J: 0, L: [7, 12, -6] }], [0.33, { J: 0, Lt: -6, Rt: -6 }], [0.36, { hip: [0, 5, 0], sq: 0.05 }], [0.5, { J: 32, R: [18, -34, 4, -14], shrug: 9, torso: -4, he: -6, face: [0, 6], br: 8, footL: [6, 4, 0], footR: [-5, 4, 0], L: [-14, -22, 13], Lt: -13, Rt: -13 }], [0.67, { J: 0, Lt: 0, Rt: 0, footL: [0, 0, 0], footR: [0, 0, 0], hip: [0, 0, 0] }],
		[0.76, { hip: [0, -16, 0], sq: -0.055, J: 0, R: [-2, -14, -12, -14], shrug: -3, he: 5, face: [0, -9], torso: 3, L: [5, 9, -6] }], [0.84, { J: 0, Lt: -6, Rt: -6 }], [0.87, { hip: [0, 5, 0], sq: 0.05 }], [1.0, { J: 26, R: [16, -36, 2, -14], shrug: 9, torso: -5, he: 5, face: [4, 6], footL: [6, 4, 0], footR: [-5, 4, 0], L: [-14, -22, 15], Lt: -13, Rt: -13 }], [1.16, { J: 0, Lt: 0, Rt: 0, footL: [0, 0, 0], footR: [0, 0, 0] }],
		[1.26, { hip: [0, -14, 0], sq: -0.045, J: 0, L: [3, 5, -3], R: [-3, -8, -8, -8], shrug: -3, he: 4, torso: 2, face: [3, -6] }], [1.46, { hip: [0, 3, 0], sq: 0.015, he: -4, torso: -1, face: [4, 2], br: 4 }]],
		face: [own, [0.3, 'joy', 'ha3'], [1.3, 'happy', 'grin'], [1.68, null, null]] },
	wiggle: { duration: 2.6, poses: [[0.25, { hip: [0, -9, 0], R: [14, -48, -14, -20], shrug: 3, br: 4, L: [-6, -10, 0] }], [2.1, { hip: [0, -9, 0], R: [14, -48, -14, -20], shrug: 3, L: [-6, -10, 0] }]],
		add: (() => { const w = (t) => ease((t - 0.18) / 0.2) * ease((2.3 - t) / 0.3), s = (t, k = 0) => sin(((t - 0.21) / B) * 2 * PI - k) * w(t), v = (t) => abs(sin(((t - 0.21) / B) * 2 * PI)) * w(t);
			return { hx: (t) => 12 * s(t), hr: (t) => -5 * s(t), be: (t) => 4 * s(t), ch: (t) => 3.5 * s(t, 0.2), he: (t) => -5 * s(t, 0.5), fx: (t) => -5 * s(t, 0.4), hy: (t) => 6 * v(t), sL: (t) => 5 * s(t), sR: (t) => -5 * s(t), Rt: (t) => -11 * max(0, -s(t)), Lt: (t) => -11 * max(0, s(t)), Lh: (t) => 11 * s(t, 0.7), tl: (t) => 9 * s(t, 0.8) }; })(),
		face: [own, [0.25, 'happy', 'grin'], [1.25, 'joy', 'ha3'], [2.2, null, null]] },
	// the flag out and high, one foot forward: there it is
	taDa: { duration: 2.3, poses: [
		[0.28, { hip: [4, -14, -1], sq: -0.045, torso: 6, he: 5, ne: 3, face: [2, -10], L: [9, 16, -10], R: [-10, -30, -30, -20], shrug: -4, br: -3 }],
		[0.52, { hip: [-7, 6, 2], sq: 0.04, torso: -6, he: -7, ne: -3, face: [-4, 7], L: [-15, -19, 10], R: [16, 10, 24, 14], shrug: 6, br: 9, footL: [-10, 0, 0], Lt: 13 }], [0.74, { hip: [-6, 1, 1.6], sq: 0, torso: -3, he: -3, Lt: 5, L: [-13, -19, 3] }], [1.25, { hip: [-6, 2, 1.8], torso: -4, he: -5, face: [-4, 4], L: [-14, -20, 7], R: [15, 8, 20, 12], shrug: 4, Lt: 7, footL: [-10, 0, 0] }],
		[1.62, { hip: [-1, -6, 0], torso: 1, he: 1, footL: [0, 0, 0], Lt: 0, L: [-3, -4, -2], R: [4, 0, 4, 2], shrug: 0, face: [1, -3] }], [1.86, { hip: [0, 1, 0], he: -3, face: [3, 1], br: 3 }]],
		face: [own, [0.4, 'keen', 'grin'], [1.0, 'happy', 'ha3'], [1.65, 'happy', 'grin'], [2.0, null, null]] },
	bow: { duration: 2.9, poses: [
		[0.3, { hip: [-2, 4, 1], torso: -5, he: -4, face: [3, 5], R: [14, 5, 16, 10], shrug: 5, sq: 0.02, L: [-6, -9, -5] }], [0.85, { hip: [14, -2, -4], torso: 15, he: 12, ne: 8, face: [-4, -14], gaze: [0, -5], R: BELLY, li: 30, shrug: -3, sq: -0.02, L: [4, 8, 17] }], [1.3, { hip: [15, -3, -4.2], torso: 16, he: 14, ne: 9, R: BELLY, L: [4, 9, 19] }],
		[1.85, { hip: [-1, 4, 0], torso: -4, he: -7, ne: -3, face: [5, 5], gaze: [4, 1], li: 0, R: [6, -12, 4, 0], br: 7, shrug: 3, sq: 0.02, L: [-3, -5, -4] }], [2.25, { hip: [0, -3, 0], torso: 1, he: 1, face: [4, -5], shrug: 0, sq: 0 }]],
		face: [own, [0.6, 'happy', 'soft'], [1.95, 'happy', 'grin'], [2.55, null, null]] },

	// ── held while something goes on ──
	anticipation: { duration: 7 * B, loop: true, poses: [
		[0, { hip: [-8, -10, 2], torso: 11, he: -2, ne: 2, face: [-6, -2], br: 6, R: [-10, -14, -18, -16], shrug: 3, gi: 0.5, L: [-3, -5, 3] }], [0.9, { hip: [-8, -9, 2.4], torso: 12, he: -6, face: [-6, 2], gaze: [-1, 2], shrug: 6, L: [-6, -9, -4] }], [1.55, { hip: [-9, -9, 2.1], torso: 11, he: 2, shrug: 4, gaze: [0, -2], L: [-4, -6, 5] }], [2.3, { hip: [-9, -10, 2.6], torso: 13, he: -3, face: [-6, -4], shrug: 7, L: [-6, -9, -3] }]],
		add: { Rt: (t) => -11 * [0.5, 1, 1.5, 2, 3.5, 4, 4.5, 5].reduce((s, k) => s + beat(t, k * B, 0.2), 0), tl: (t) => 6 * sin((t / (3.5 * B)) * 2 * PI) },
		face: [[0, null, null], [0.9, 'wide', 'o'], [1.6, null, 'soft'], [2.3, 'wide', 'o'], [2.8, null, null]] },
	dance: { duration: 8 * B, loop: true, poses: [[0, { shrug: 2 }]],
		add: (() => { const s = (t, k = 0) => sin((t / (2 * B)) * PI * 2 - k), bounce = (t) => { const p = (t % B) / B; return pulse(p < 0.02 ? 0.02 : p); };
			return { hx: (t) => 13 * s(t, 0.2), hr: (t) => -4.2 * s(t, 0.2), hy: (t) => -12 * bounce(t) + 2, be: (t) => 3.4 * s(t, 0.4), ch: (t) => 4 * s(t, 0.6), he: (t) => -6 * s(t, 0.9), fx: (t) => -6 * s(t, 0.8) + 1, fy: (t) => -9 * bounce(t) + 3, sq: (t) => -0.025 * bounce(t) + 0.01,
				Lt: (t) => -14 * max(0, s(t, 0.2)) ** 1.5, Rt: (t) => -14 * max(0, -s(t, 0.2)) ** 1.5, Ra: (t) => 6 - 10 * s(t, 1), Re: (t) => -44 - 14 * s(t, 1.4), Rh: (t) => -20 - 18 * s(t, 1.5), Rf: () => -18, La: (t) => -7 - 5 * s(t, 0.6), Le: (t) => -10 - 8 * s(t, 0.9), Lh: (t) => 14 * s(t, 1.1), tl: (t) => 10 * s(t, 1.2), sL: (t) => 5 * s(t, 0.5), sR: (t) => -5 * s(t, 0.5) }; })(),
		face: [[0, 'happy', 'grin'], [3 * B, null, 'grin'], [4 * B, 'joy', 'ha3'], [7 * B, null, 'grin']] },
};

// ── the laugh: five beats, on the voice (game/laughTiming.json) ──
{
	const hits = Array.from({ length: 5 }, (_, i) => 0.26 + i * 0.21), j = (t, k = 0.21) => hits.reduce((s, b, i) => s + (1 - i * 0.08) * beat(t, b, k), 0);
	CLIPS.chestbeat = { duration: 2.0, snap: 0.75, poses: [
		[0.16, { hip: [1, 5, -1], torso: -6, he: -7, ne: -4, face: [2, 8], sq: 0.045, shrug: 8, R: [4, -26, -20, -14], br: 7, L: [-5, -8, -5] }], [0.4, { hip: [5, -8, -2], torso: 3, he: -5, ne: 0, R: BELLY, shrug: 3, sq: 0, L: [3, 5, 5] }], [1.05, { hip: [3, -12, -1], torso: 10, he: 4, ne: 4, face: [-2, -5], R: BELLY, gi: 0.4, L: [4, 7, 11] }],
		[1.42, { hip: [3, -9, -1], torso: 6, he: 0, ne: 1, shrug: 2 }], [1.66, { hip: [1, 3, -1], torso: -4, he: -5, face: [5, 3], R: [6, -26, -16, -12], shrug: 5, br: 5, L: [-2, -3, -3] }]],
		add: { hy: (t) => -9 * j(t), ch: (t) => 5 * j(t), he: (t) => -6 * j(t), sL: (t) => 9 * j(t), sR: (t) => 9 * j(t), fy: (t) => 6 * j(t), sq: (t) => -0.028 * j(t), Ra: (t) => 3 * j(t), Lh: (t) => 7 * j(t), tl: (t) => 8 * j(t, 0.3) },
		face: [own, [0.12, 'wide', 'o'], ...hits.flatMap((b, i) => [[b, i % 2 ? 'happy' : 'joy', i % 2 ? 'ha2' : 'ha3'], [b + 0.12, i % 2 ? 'happy' : 'joy', 'ha1']]), [1.36, 'joy', 'grin'], [1.7, null, 'soft'], [1.9, null, null]] };
}

// where in a clip its hit is: src/game/castFigures.ts, `accents`
export default CLIPS;
