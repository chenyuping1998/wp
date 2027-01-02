// What the golfer does. Times in seconds; the base game's music is 120 a minute, so a beat is 0.5.
// Channels are in flow.mjs. +x is his right-hand side of the picture; the board is on the left. His hands stay low.
const B = 0.5;
const { sin, cos, PI, min, max, abs, pow } = Math;
const u01 = (x) => min(1, max(0, x));
const ease = (x) => { const u = u01(x); return u * u * (3 - 2 * u); };
const pulse = (p) => (p < 0.18 ? sin((p / 0.18) * (PI / 2)) : pow(max(0, cos(((p - 0.18) / 0.82) * (PI / 2))), 1.6));
/** a push that rises quickly and dies away, at t0, `w` long */
const beat = (t, t0, w = B) => { const p = (t - t0) / w; return p <= 0 || p >= 1 ? 0 : pulse(p); };
/** a shiver: `n` turns between t0 and t1, fading in and out */
const shiver = (t, t0, t1, hz) => { const u = (t - t0) / (t1 - t0); return u <= 0 || u >= 1 ? 0 : sin((t - t0) * hz * 2 * PI) * sin(u * PI); };

// ── the putt ─────────────────────────────────────────────────────────────────
const BALL = [-104, 25], CUP = [-254, 12];
/** standing over the ball: d is how far the sole is from it, + away from the cup */
const over = (d = 0, more = {}) => ({
	hip: [12 + d * 0.03, -12, -1 - d * 0.012], torso: 15 - d * (d < 0 ? 0.012 : 0.035), gi: 1.35 - d * 0.006, tip: [160 + d, -10 + abs(d) * 0.045, 8 + d * 0.1], sl: -30, ...more,
});
const LOOK_BALL = { face: [-12, -21], gaze: [-8, -9], ne: 2, he: 3 };
const LOOK_CUP = { face: [-17, -8], gaze: [-10, -4], ne: 1, he: -5 };

/** the ball falls out of the right hand at t0, bounces twice and lies still */
const dropped = (t, probe, t0, at = BALL) => {
	const g = 2500, from = probe('fingersR', t0), h = from.y - at[1], fall = Math.sqrt((2 * h) / g);
	const b1 = 0.23, b2 = 0.12, T = fall + b1 + b2, u = u01((t - t0) / T);
	const x = from.x + (at[0] - from.x) * (1 - pow(1 - u, 3)), s = t - t0;
	const y = s < fall ? h - 0.5 * g * s * s : s < fall + b1 ? hop(s - fall, b1, g) : s < T ? hop(s - fall - b1, b2, g) : 0;
	return { at: [x, at[1] + max(0, y)], r: (from.x - x) * 3 };
};
const hop = (s, T, g) => 0.5 * g * s * (T - s);
/** rolls from `a` to `b` in T, struck: leaves fast and slows */
const rolled = (s, T, a, b, k = 2.2) => { const u = u01(s / T), e = 1 - pow(1 - u, k); return { at: [a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e], r: ((a[0] - b[0]) * e / 18) * (180 / PI) }; };
const opens = (t, a, b, z = 0.8) => { const s = t < a ? 0 : t < a + 0.26 ? z * (1 - pow(1 - (t - a) / 0.26, 2) * (1 - 1.9 * ((t - a) / 0.26))) : t < b ? z : z * (1 - ease((t - b) / 0.2)); return s < 0.01 ? null : { s: min(z * 1.1, s) }; };

function putt({ T, hit, drop, back = 74, through = -34, roll = 0.86, ballAt = 0.19, miss = false, look = [], tail, face, cupIn = 0.35, cupOut }) {
	const sunk = hit + roll;
	return {
		duration: T,
		poses: [
			// eyes first, then the weight goes to the back leg
			[0.02, { gaze: [0, 0] }], [0.12, { gaze: [-6, -9], hip: [5, 2, -1.5], torso: -2, gi: -0.15, he: -1.5, R: [3, 4, 4] }],
			[0.2, { drive: 0, grip: 0, sl: 0, tip: [0, 0, 0] }],
			[0.42, { tip: [92, 30, -3], R: [-20, -22, -34, -14] }],
			[0.62, { ...over(0), ...LOOK_BALL, drive: 1, grip: 1, br: -2 }],
			[0.72, over(0, { hip: [13, -17, -1] })],
			...look,
			[hit - 0.5, { ...over(0), ...LOOK_BALL }],
			// back, and through: a pendulum from the shoulders, the head stays where it is
			[hit - 0.24, { ...over(back), ...LOOK_BALL }],
			[hit, { ...over(6), ...LOOK_BALL }],
			[hit + 0.2, { ...over(through), ...LOOK_BALL }],
			...tail(hit, sunk),
		],
		face,
		snap: 0.9,
		props: {
			ball: (t, probe) => {
				if (t < ballAt) return null;
				if (t < hit) return dropped(t, probe, ballAt);
				if (miss) return miss(t - hit);
				if (t < sunk) return rolled(t - hit, roll, BALL, [CUP[0] + 9, CUP[1] + 13]);
				const s = (t - sunk) / 0.14;
				return s >= 1 ? null : { ...rolled(9, 1, BALL, [CUP[0] + 9 - 9 * s, CUP[1] + 13 - 17 * s * s]), s: 1 - 0.55 * s * s };
			},
			cup: (t) => opens(t, cupIn, cupOut),
			pin: (t) => { const o = opens(t, cupIn + 0.07, cupOut, 1); return o && { s: o.s, r: 9 * beat(t, sunk, 0.7) * sin((t - sunk) * 26) * (miss ? 0 : 1) }; },
		},
	};
}
const NEAR = { face: [-15, -14], gaze: [-10, -8] };
/** waiting for it to drop: he leans with the ball */
const leaning = (hit, sunk) => [
	[hit + 0.3, { ...LOOK_BALL }],
	[hit + 0.5, { ...over(-33, { hip: [6, -9, 0.5], torso: 14 }), ...NEAR, ne: 0, he: -2, br: 4 }],
	[sunk - 0.1, { ...over(-33, { hip: [0, -5, 1.4], torso: 12 }), face: [-18, -12], gaze: [-10, -5], ne: 2, he: -5, br: 6, Rt: -9, drive: 1, grip: 1 }],
];

const CLIPS = {
	idle: { duration: 4, loop: true, poses: [[0, {}]], face: [[0, null, 'smile']] },

	// drops a ball, looks the line over, strokes it in, and is pleased with himself
	cheer: putt({
		T: 4.1, hit: 2.0, cupOut: 3.12,
		look: [
			[0.98, { ...LOOK_CUP, hip: [17, -13, -2.6], br: 3 }], [1.18, { hip: [6, -13, 1.4], ...LOOK_CUP }], [1.34, { hip: [15, -14, -2], ...LOOK_BALL, br: -3 }],
		],
		tail: (hit, sunk) => [...leaning(hit, sunk), ...pleased(sunk)],
		face: [[0, null, 'smile'], [0.62, 'keen', 'smile'], [2.25, 'wide', 'o'], [2.84, 'joy', 'grin'], [3.42, 'wink', 'grin'], [3.86, null, 'smile']],
	}),
	// the ball is there already: over it, and in
	tapIn: putt({
		T: 3.1, hit: 1.25, cupOut: 2.3, cupIn: 0.05, ballAt: 0.12, roll: 0.68, back: 52, through: -56,
		tail: (hit, sunk) => [[hit + 0.28, { ...over(-60), ...NEAR, he: -2 }], [hit + 0.5, { ...over(-62, { hip: [4, -10, 1] }), face: [-17, -12], gaze: [-10, -6], he: -4, br: 5 }], [sunk + 0.02, { drive: 1, grip: 1 }],
			[sunk + 0.2, { hip: [6, 3, -2], torso: -3, he: -9, ne: -3, face: [8, 1], gaze: [5, 1], br: 8, grip: 0.2, drive: 0.7, sq: 0.02 }],
			[sunk + 0.42, { hip: [4, -3, -1], torso: 0, he: 5, ne: 2, face: [7, -7], gaze: [5, 2], drive: 0, grip: 0, tip: [0, 0, 0], sl: 0, R: [8, -20, -14, -16], sq: 0 }],
			[sunk + 0.66, { he: -4, ne: -1, face: [8, 2], gaze: [5, 1], R: [5, -10, -6, -10] }]],
		face: [[0, null, 'smile'], [0.6, 'keen', 'smile'], [1.95, 'happy', 'grin'], [2.32, 'wink', 'grin'], [2.8, null, 'smile']],
	}),
	// long, and it curls round the lip: he leans with it, and cannot believe it. Only ever played when nothing was won
	puttMiss: putt({
		T: 4.7, hit: 1.75, cupOut: 3.5, back: 84,
		look: [[0.95, { ...LOOK_CUP, hip: [16, -13, -2.4], br: 3 }], [1.12, { ...LOOK_CUP, hip: [8, -13, 1] }]],
		miss: (s) => {
			if (s < 0.72) return rolled(s, 0.8, BALL, [CUP[0] + 34, CUP[1] + 16], 1.7);
			const from = rolled(0.72, 0.8, BALL, [CUP[0] + 34, CUP[1] + 16], 1.7), u = (s - 0.72) / 0.5;
			if (u < 1) { const a = u * PI * 1.25, m = ease(u * 6); const q = [CUP[0] + 34 * cos(a), CUP[1] + 14 - 12 * sin(a)]; return { at: [from.at[0] + (q[0] - from.at[0]) * m, from.at[1] + (q[1] - from.at[1]) * m], r: from.r + 300 * u }; }
			const v = (s - 1.22) / 0.5, a = PI * 1.25;
			return v >= 1 ? null : { at: [CUP[0] + 34 * cos(a) - 75 * v, CUP[1] + 14 - 12 * sin(a) + 4 * v], r: from.r + 300 + 230 * v };
		},
		tail: (hit) => [
			[hit + 0.3, LOOK_BALL], [hit + 0.55, { ...over(-66, { hip: [-2, -8, 1.6], torso: 13 }), face: [-18, -12], gaze: [-10, -6], he: -4, br: 6 }],
			[hit + 0.86, { ...over(-68, { hip: [-8, -8, 3], torso: 16 }), he: 3, ne: 4, face: [-18, -14], Rt: -14, br: 8 }],
			[hit + 1.18, { ...over(-66, { hip: [-10, -8, 3.4], torso: 17 }), he: 7, ne: 5, face: [-18, -10], gaze: [-10, -4], Rt: -15 }],
			[hit + 1.45, { ...over(-24, { hip: [-2, -4, 0], torso: 4 }), he: -8, ne: -3, face: [-12, 4], br: 9, Rt: 0, shrug: 9, drive: 1, grip: 1 }],
			[hit + 1.85, { hip: [4, -17, -1], torso: 10, he: 12, ne: 8, face: [-6, -22], gaze: [-3, -9], br: -4, shrug: -7, drive: 0, grip: 0, tip: [0, 0, 0], sl: 0, li: 45, R: [-4, -6, -4, 4] }],
			[hit + 2.3, { hip: [5, -15, -2], torso: 8, he: 3, ne: 5, face: [4, -20], li: 40, shrug: -6 }],
			[hit + 2.55, { he: -7, ne: 2, face: [9, -8], gaze: [6, 1], li: 0, br: 4, hip: [3, -5, -1], torso: 2, shrug: 6 }]],
		face: [[0, null, 'smile'], [0.62, 'keen', 'smile'], [2.1, 'wide', 'o'], [4.12, null, 'smile']],
	}),

	// ── looking about ──
	glance: { duration: 1.8, poses: [
		[0.06, { gaze: [0, 0] }], [0.14, { gaze: [6, 1] }], [0.18, { he: 2, face: [0, -3] }],
		[0.46, { face: [13, 3], he: -8, ne: -3, torso: -3, hip: [5, 0, -1], br: 7, gi: -0.4, gaze: [5, 1], R: [4, -4, 2] }],
		[0.78, { face: [12, 0], he: -5, ne: -2, br: 4 }], [1.0, { face: [11, -7], he: 3, ne: 2, br: -2, hip: [5, -3, -1] }], [1.2, { face: [12, 2], he: -7, br: 5, hip: [4, 0, -1], torso: -2, gaze: [5, 1] }],
		[1.42, { gaze: [-2, 0] }]], face: [[0, null, 'smile'], [0.92, 'wink', 'grin'], [1.4, null, 'smile']] },
	lookout: { duration: 3.4, poses: [
		[0.14, { gaze: [-7, -1], hip: [4, 1, -1], torso: -2 }],
		[0.6, { hip: [-13, -9, 2], torso: 9, ne: 3, he: -3, face: [-17, -3], gaze: [-10, -2], R: [24, -92, -56, -24], gi: 0.4, br: 3, Rt: -8, sR: 6 }],
		[1.15, { hip: [-14, -10, 2.4], torso: 10, he: -6, face: [-18, 3], gaze: [-10, 3], R: [26, -97, -60, -24] }],
		[1.6, { he: 0, face: [-15, -8], gaze: [-9, -6], torso: 11, hip: [-13, -12, 2] }],
		[2.1, { he: 5, face: [-10, -14], gaze: [-5, -9], torso: 9, R: [25, -95, -58, -24] }],
		[2.5, { hip: [4, 0, -1.5], torso: -2, he: -5, face: [4, 0], gaze: [2, 0], br: 6, Rt: 0 }], [2.72, { he: 4, face: [2, -7], hip: [3, -4, -0.5] }],
		[2.95, { he: -1, R: [6, -20, -10, -8] }]], face: [[0, null, 'smile'], [0.45, 'keen', 'smile'], [2.4, null, 'smile'], [2.6, 'happy', 'grin'], [3.05, null, 'smile']] },
	peek: { duration: 1.6, poses: [
		[0.1, { hip: [5, 1, -1], torso: -2.5, gaze: [-8, 0] }],
		[0.42, { hip: [-14, -7, 2.5], torso: 11, he: 3, ne: 3, face: [-18, -2], gaze: [-10, 0], br: 7, Rt: -14, R: [-9, -6, -12, -6], gi: 0.5 }],
		[0.72, { hip: [-15, -9, 2.7], torso: 12, he: -4, face: [-18, 3], gaze: [-10, 2], Rt: -13 }], [1.02, { hip: [-13, -7, 2], torso: 9, he: 2, Rt: -8 }],
		[1.22, { gaze: [-3, 0] }]], face: [[0, null, 'smile']] },
	alert: { duration: 1.3, poses: [
		[0.12, { hip: [0, -9, 0], sq: -0.03, he: 3, face: [0, -8], shrug: -3 }],
		[0.34, { hip: [-4, 8, 1], sq: 0.04, torso: 3, he: -4, ne: -2, face: [-13, 7], gaze: [-9, 2], br: 10, shrug: 8, Rt: -15, Lt: -12, R: [12, 6, 16, 8], ea: 7 }],
		[0.6, { hip: [-6, 2, 1.4], sq: 0.01, torso: 6, he: 1, face: [-15, 0], gaze: [-10, 0], shrug: 2, Rt: -4, Lt: 0, br: 7 }],
		[0.9, { hip: [-5, -2, 1], torso: 5, Rt: 0, face: [-12, -2], R: [3, 2, 3, 2], ea: 0 }]], face: [[0, null, 'smile'], [0.24, 'wide', 'o'], [0.72, null, 'grin'], [1.12, null, 'smile']] },
	flinch: { duration: 1.0, snap: 0.75, poses: [
		[0.13, { hip: [13, -7, -4], torso: -8, he: 5, ne: 4, face: [8, -4], gaze: [-9, 2], shrug: 12, br: 10, R: [16, -30, -8, -26], Lt: 9, sq: -0.03 }],
		[0.34, { hip: [11, -5, -3], torso: -6, he: 1, face: [2, 0], shrug: 9, Lt: 5 }], [0.62, { hip: [2, -2, 0], torso: 1, he: -2, face: [-5, 0], shrug: 0, br: 4, Lt: 0, R: [2, -4, 0, -4] }]],
		face: [[0, null, 'smile'], [0.08, 'wide', 'o'], [0.6, null, 'grin'], [0.86, null, 'smile']] },

	// ── saying yes and no ──
	nod: { duration: 1.3, poses: [
		[0.12, { he: -6, ne: -3, face: [0, 8], hip: [0, 2, 0], br: 5 }], [0.34, { he: 7, ne: 5, face: [-3, -20], hip: [0, -9, 0], torso: 4, br: -3, sq: -0.02 }],
		[0.58, { he: -4, ne: -1, face: [0, 5], hip: [0, 1, 0], torso: 0, br: 4, sq: 0 }], [0.8, { he: 4, ne: 2, face: [-2, -12], hip: [0, -4, 0], torso: 2 }], [1.02, { he: -1, face: [0, 1], hip: [0, 0, 0], br: 1 }]],
		face: [[0, null, 'smile'], [0.26, 'happy', 'grin'], [1.0, null, 'smile']] },
	yes: { duration: 1.6, poses: [[0.02, { drive: 0, grip: 0 }], ...pump(0.32)], face: [[0, null, 'smile'], [0.2, 'joy', 'grin'], [1.02, 'wink', 'grin'], [1.36, null, 'smile']] },
	shakeHead: { duration: 1.9, poses: [
		[0.12, { hip: [2, -3, 0], face: [5, -3], gaze: [3, -2] }], [0.36, { face: [-17, -7], he: 4, ne: 3, gaze: [-7, -5], torso: 3, gi: 0.3, li: 20 }], [0.64, { face: [15, -8], he: -5, ne: 0, gaze: [6, -5], torso: -2, gi: -0.4, li: 24, shrug: 4 }],
		[0.92, { face: [-13, -9], he: 4, gaze: [-6, -5], torso: 2, gi: 0.2 }], [1.18, { face: [8, -8], he: -3, gaze: [3, -4], torso: -1, li: 20, shrug: 7, R: [13, 9, 22, 14] }], [1.42, { face: [-2, -2], he: 1, li: 0, shrug: -1, gaze: [0, 0] }]],
		face: [[0, null, 'smile']] },
	sigh: { duration: 2.7, poses: [
		[0.55, { hip: [1, 4, -1], sq: 0.05, torso: -5, shrug: 10, he: -6, ne: -4, face: [-3, 9], gaze: [-5, 5], br: 6 }], [0.72, { sq: 0.05, shrug: 11 }],
		[1.15, { hip: [7, -7, -1], sq: -0.03, torso: 9, shrug: -9, he: 10, ne: 7, face: [-5, -20], gaze: [-3, -8], br: -4, li: 50, R: [-5, -7, -6, 5] }],
		[1.65, { hip: [4, -13, -1.5], sq: -0.03, torso: 8, he: 5, li: 46, shrug: -8, face: [0, -19] }], [2.05, { hip: [2, -3, -0.5], torso: 1, he: -5, ne: 0, face: [7, -3], gaze: [5, 1], li: 0, shrug: 5, br: 5, sq: 0.01 }], [2.3, { shrug: 0, face: [4, -1], gaze: [2, 0] }]],
		face: [[0, null, 'smile'], [0.8, null, 'o'], [1.5, null, 'smile']] },

	// ── on his own ──
	weightShift: { duration: 3.4, poses: [
		[0.16, { hip: [-4, 0, 0.5] }],
		[0.75, { hip: [17, -5, -4.5], torso: 6, he: -5, ne: -2, face: [4, 0], sR: -4, sL: 5, Lt: -14, Lk: -7, R: [4, -3, 0, -6], gaze: [3, 0] }], [1.4, { hip: [18, -6, -4.8], torso: 6.5, he: -3, Lt: -13 }],
		[1.62, { Lt: 0, Lk: 0 }], [2.1, { hip: [-13, -4, 3.5], torso: -5, he: 5, ne: 2, face: [-8, -1], sL: -3, sR: 5, Rt: -12, Rk: -6, gaze: [-7, 0] }], [2.7, { hip: [-13, -5, 3.6], torso: -5, he: 3, Rt: -11 }], [2.95, { Rt: 0, Rk: 0 }]],
		face: [[0, null, 'smile']] },
	// four beats of the music, from the knees up
	headBob: { duration: 3.0, poses: [[0.3, { face: [-3, 0], hip: [3, -3, -0.5] }], [2.5, { face: [3, 0], hip: [-2, -3, 0.5], R: [2, -6, 0, -10] }]],
		add: {
			hy: (t) => -10 * [0.5, 1, 1.5, 2].reduce((s, b) => s + beat(t, b), 0), he: (t) => [[0.5, 6], [1, -6], [1.5, 7], [2, -5]].reduce((s, [b, a]) => s + a * beat(t, b, 0.62), 0),
			fy: (t) => -11 * [0.5, 1, 1.5, 2].reduce((s, b) => s + beat(t, b), 0), hx: (t) => 9 * sin((t - 0.5) * PI * 2) * ease((t - 0.3) / 0.3) * ease((2.7 - t) / 0.4),
			Rt: (t) => 13 * [0.75, 1.25, 1.75, 2.25].reduce((s, b) => s + beat(t, b, 0.26), 0), ch: (t) => -3.5 * sin((t - 0.5) * PI * 2) * ease((t - 0.3) / 0.3) * ease((2.7 - t) / 0.4),
			Rf: (t) => -22 * [1, 2].reduce((s, b) => s + beat(t, b, 0.4), 0), Re: (t) => -26 * [0.5, 1, 1.5, 2].reduce((s, b) => s + beat(t, b, 0.5), 0),
		}, face: [[0, null, 'smile'], [0.5, 'happy', 'smile'], [1.5, 'happy', 'grin'], [2.5, null, 'smile']] },
	// hand on his hip, a long lean to one side and the other, shoulders rolled back
	stretch: { duration: 4.0, poses: [
		[0.45, { hip: [4, 2, -1], R: [26, -98, -60, -24], torso: -2, he: -2, sR: 5 }],
		[1.15, { hip: [-17, -5, 4], torso: -13, he: -9, ne: -5, face: [4, 6], li: 30, sL: 10, sR: -3, sq: 0.03, R: [25, -96, -58, -24], Rt: -8 }], [1.55, { hip: [-18, -5, 4.2], torso: -14, he: -11, sq: 0.035 }],
		[2.3, { hip: [15, -4, -4], torso: 12, he: 9, ne: 5, face: [-4, -6], sR: 11, sL: -3, Rt: 0, li: 30, R: [27, -99, -60, -24] }], [2.62, { torso: 13, he: 10 }],
		[3.0, { hip: [0, 3, 0], torso: -4, he: -4, ne: -3, shrug: 12, sq: 0.03, li: 0, face: [0, 5], R: [20, -70, -40, -20] }], [3.3, { shrug: -4, hip: [0, -4, 0], torso: 1, sq: -0.01, he: 2, face: [0, -3], R: [4, -10, -4, -6] }]],
		face: [[0, null, 'smile'], [0.95, 'happy', 'smile'], [2.72, 'happy', 'o'], [3.25, null, 'smile']] },
	nodOff: { duration: 5.6, poses: [
		[0.5, { li: 34, hip: [-5, -3, 1], torso: 4 }], [0.85, { li: 24, he: -2 }], [1.4, { li: 62, he: 6, ne: 4, face: [-3, -12], hip: [-9, -8, 2], torso: 8, br: -2 }], [1.7, { li: 44, he: 3, face: [-3, -8] }],
		[2.4, { li: 100, he: 14, ne: 9, face: [-5, -22], hip: [-6, -8, 2], torso: 10, shrug: -7, R: [-7, -8, -10, 5], sq: -0.02 }], [3.15, { li: 100, he: 16, ne: 10, hip: [-6, -7, 2.1], torso: 10 }], [3.42, { li: 100, he: 19, ne: 11, hip: [-6, -9, 2.2], torso: 11 }],
		[3.62, { li: 0, hip: [6, 9, -2], torso: -7, he: -6, ne: -4, face: [6, 8], gaze: [6, 3], shrug: 13, br: 11, sq: 0.04, Rt: -14, Lt: -10, R: [17, -16, 6, 6], ea: 8 }],
		[3.85, { hip: [3, -7, -1], torso: 1, shrug: 6, Rt: 0, Lt: 0, sq: -0.02, face: [-15, 0], gaze: [-9, 0], he: 2, ne: 0 }], [4.2, { face: [13, 0], gaze: [6, 0], he: -5, hip: [3, 0, -1], shrug: 4, br: 8, R: [6, -8, 0, 0], ea: 0 }], [4.6, { face: [10, -4], gaze: [5, 1], he: -2, shrug: 9, br: 3 }], [4.95, { shrug: 0, he: 0, face: [2, 0], gaze: [0, 0], br: 0 }]],
		face: [[0, null, 'smile'], [3.5, 'wide', 'o'], [4.45, null, 'grin'], [5.1, null, 'smile']] },
	// tosses a ball in the free hand, twice
	toss: { duration: 3.3, poses: [
		[0.3, { R: [2, -34, 4, -20], gaze: [5, -6], face: [9, -8], he: -4, hip: [6, -2, -1.5] }], [0.52, { R: [-1, -24, 0, -16], hip: [6, -7, -1.5], sR: -3 }],
		[0.72, { R: [4, -47, 26, 6], hip: [6, 1, -1.5], sR: 5, gaze: [6, 4], face: [10, 4], he: -8, br: 5 }], [1.02, { R: [2, -38, 14, 0] }], [1.3, { R: [0, -27, 2, -18], hip: [6, -6, -1.5], sR: -3, gaze: [5, -6], face: [9, -6], he: -4, br: 0 }],
		[1.52, { R: [4, -47, 26, 6], hip: [6, 2, -1.5], sR: 6, gaze: [6, 6], face: [10, 8], he: -11, br: 7 }], [1.95, { R: [2, -38, 14, 0] }], [2.26, { R: [0, -25, 0, -20], hip: [6, -7, -1.5], sR: -4, gaze: [5, -6], face: [9, -6], he: -3, br: 0 }],
		[2.55, { R: [3, -20, 0, -20], gaze: [5, 1], face: [10, 0], he: -6, hip: [4, 0, -1], sR: 0 }]],
		props: { ball: (t, probe) => tossed(t, probe, [[0.42, 0.72, 1.24], [1.24, 1.52, 2.2]], 2.92) },
		face: [[0, null, 'smile'], [1.6, null, 'grin'], [2.45, 'wink', 'grin'], [2.95, null, 'smile']] },
	// the hand to the towel, wiped down twice
	wipe: { duration: 2.8, poses: [
		[0.14, { gaze: [4, -7], face: [6, -8] }], [0.46, { R: [-22, -16, -30, -16], torso: 4, he: 6, ne: 2, face: [8, -17], gaze: [3, -10], hip: [6, -5, -2], gi: 0.3 }],
		[0.7, { R: [-25, -4, -14, -12], hip: [6, -9, -2], w1: -4, w2: -5, w3: 5 }], [0.94, { R: [-20, -36, -52, -18], hip: [6, -4, -2], w1: 3, w2: 5, w3: -7 }], [1.2, { R: [-26, -3, -12, -12], hip: [6, -9, -2], w1: -4, w2: -5, w3: 5 }], [1.44, { R: [-20, -36, -52, -18], hip: [6, -4, -2], w1: 3, w2: 5, w3: -7 }], [1.68, { R: [-25, -4, -14, -12], w1: -3, w2: -4 }],
		[2.0, { R: [8, -26, 6, 8], torso: -1, hip: [3, 0, -1], he: -3, ne: 0, face: [10, -10], gaze: [5, -6], w1: 0, w2: 0, w3: 0, gi: 0 }], [2.3, { R: [6, -22, 16, 12], he: -5, face: [7, 0], gaze: [4, 1], br: 4 }]],
		face: [[0, null, 'smile'], [1.95, 'happy', 'smile'], [2.5, null, 'smile']] },
	// knocks the grass off his spikes with the putter
	tapShoe: { duration: 2.6, poses: [
		[0.12, { gaze: [-6, -9], hip: [4, 1, -1] }], [0.45, { hip: [19, -5, -4], torso: 11, he: 5, ne: 3, face: [-10, -20], gaze: [-6, -10], footL: [4, 16, 0], Lt: 13, plant: 0, tip: [-14, 20, -5], sl: 0, drive: 0.98, Rt: 0, R: [15, 6, 14, 4] }],
		[0.74, { tip: [-38, 30, -9] }], [0.86, { tip: [31, 21, 3], footL: [4, 16, 0], hip: [19, -5, -4] }], [0.93, { footL: [9, 18, 0], hip: [20, -6, -4.2] }], [1.06, { tip: [-24, 26, -7], footL: [4, 16, 0] }], [1.24, { tip: [-38, 30, -9] }], [1.36, { tip: [31, 21, 3], footL: [4, 16, 0] }], [1.43, { footL: [10, 18, 0] }], [1.56, { tip: [-16, 24, -5], footL: [4, 15, 0] }],
		[1.78, { hip: [17, -5, -3.5], torso: 9, drive: 0.98 }], [1.98, { footL: [0, 0, 0], Lt: 0, hip: [2, -7, 0], torso: 2, tip: [0, 0, 0], he: -2, face: [0, -6], gaze: [0, -3], plant: 1, drive: 0, R: [3, -2, 0, 0] }], [2.18, { hip: [0, 1, 0], he: -3, ne: -1, face: [4, 2], gaze: [3, 0], br: 4 }]],
		face: [[0, null, 'smile'], [2.05, 'happy', 'grin'], [2.4, null, 'smile']] },
	// the putter swings from his hand like a clock's
	pendulum: { duration: 3.2, poses: [
		[0.1, { hip: [3, 0, -1] }], [0.34, { plant: 0, L: [-2, -2, -9], sL: 4, hip: [6, -2, -2], torso: 2, gaze: [-7, -7], face: [-8, -9], he: 2 }], [0.72, { L: [3, 4, 18], hip: [3, -4, 0], he: 5, gaze: [-4, -9] }], [1.12, { L: [-2, -2, -14], hip: [8, -1, -2.6], he: -1, gaze: [-8, -7] }],
		[1.56, { L: [4, 4, 20], hip: [2, -4, 0.4], he: 6, gaze: [-4, -9] }], [2.0, { L: [-2, -2, -9], hip: [6, -2, -2], he: 0 }], [2.34, { L: [0, 0, 5], sL: 4, plant: 0 }], [2.56, { L: [0, 0, 0], plant: 1, sL: -2, hip: [0, -6, 0], torso: 1, face: [2, -4], gaze: [2, 0], he: -3 }], [2.8, { hip: [0, 0, 0], sL: 0, br: 4 }]],
		face: [[0, null, 'smile']] },
	// hand on his hip, a leg at ease, a tune
	whistle: { duration: 4.2, poses: [
		[0.5, { hip: [15, -5, -4], torso: 5, he: -7, ne: -3, face: [6, 5], gaze: [3, 5], R: [26, -98, -60, -24], sR: 4, Lk: -6, br: 5 }], [1.4, { he: -4, face: [-5, 5], gaze: [-5, 5], hip: [15, -6, -4] }], [2.3, { he: -9, face: [9, 4], gaze: [5, 5] }], [3.1, { he: -5, face: [0, 3], gaze: [0, 3], hip: [14, -5, -3.6], torso: 5, R: [26, -97, -60, -24], Lk: -6 }], [3.6, { Lk: 0, R: [5, -14, -6, -8] }]],
		add: { Lt: (t) => 13 * [0.75, 1, 1.25, 1.75, 2, 2.25, 2.75, 3].reduce((s, b) => s + beat(t, b, 0.24), 0), fy: (t) => -5 * [1, 1.5, 2, 2.5, 3].reduce((s, b) => s + beat(t, b, 0.45), 0) },
		face: [[0, null, 'smile'], [0.62, null, 'o'], [3.2, 'happy', 'smile'], [3.7, null, 'smile']] },
	// down on his haunches to read the line
	readLine: { duration: 3.6, poses: [
		[0.14, { hip: [2, 4, -1], sq: 0.02, gaze: [-6, -6] }], [0.62, { hip: [8, -10, -2], torso: 10, he: -9, ne: -4, face: [-17, -8], gaze: [-10, -5], R: [-14, -22, -30, -12], Rt: -12, sq: -0.03, shrug: -4, gi: 0.6 }],
		[1.1, { hip: [1, -13, 1], torso: 12, he: -3, face: [-18, -4], gaze: [-10, -2] }], [1.65, { hip: [14, -14, -4], torso: 10, he: -13, face: [-16, -6], gaze: [-10, -4], Rt: -8 }], [2.2, { hip: [4, -13, -1], torso: 13, he: -7, face: [-17, -9], gaze: [-9, -8], Rt: -12, R: [-14, -22, -30, -12] }], [2.4, { he: 0, face: [-14, -19] }],
		[2.85, { hip: [0, 5, 0], sq: 0.03, torso: -2, he: -5, ne: 0, face: [3, 3], gaze: [2, 1], Rt: 0, br: 5, shrug: 4, gi: 0, R: [3, 2, 4, 0] }], [3.12, { hip: [0, -3, 0], sq: 0, shrug: 0, he: 2, face: [2, -5] }]],
		face: [[0, null, 'smile'], [0.45, 'keen', 'smile'], [2.7, null, 'grin'], [3.25, null, 'smile']] },

	// ── wins ──
	hopHop: { duration: 1.9, poses: [
		[0.02, { plant: 1 }], [0.24, { hip: [0, -20, 0], sq: -0.05, torso: 4, he: 4, shrug: -4, R: [-6, -8, -10, -14], plant: 0, J: 0 }], [0.33, { J: 0, Lt: -6, Rt: -6 }], [0.36, { hip: [0, 5, 0], sq: 0.05 }], [0.5, { J: 32, R: [22, -34, 4, -14], shrug: 9, torso: -4, he: -6, face: [0, 7], br: 8, footL: [6, 4, 0], footR: [-6, 4, 0], L: [-9, -4, -9], Lt: -14, Rt: -14 }], [0.67, { J: 0, Lt: 0, Rt: 0, footL: [0, 0, 0], footR: [0, 0, 0], hip: [0, 0, 0] }],
		[0.76, { hip: [0, -18, 0], sq: -0.055, J: 0, R: [-2, -14, -12, -14], shrug: -3, he: 5, face: [0, -9], torso: 3, L: [0, 0, 2] }], [0.84, { J: 0, Lt: -6, Rt: -6 }], [0.87, { hip: [0, 5, 0], sq: 0.05 }], [1.0, { J: 26, R: [20, -36, 2, -14], shrug: 9, torso: -5, he: 5, face: [4, 7], footL: [6, 4, 0], footR: [-6, 4, 0], L: [-9, -4, -9], Lt: -14, Rt: -14 }], [1.16, { J: 0, Lt: 0, Rt: 0, footL: [0, 0, 0], footR: [0, 0, 0], plant: 0 }],
		[1.26, { hip: [0, -15, 0], sq: -0.045, J: 0, plant: 1, L: [0, 0, 0], R: [-3, -8, -8, -8], shrug: -3, he: 4, torso: 2, face: [3, -6] }], [1.46, { hip: [0, 3, 0], sq: 0.015, he: -4, torso: -1, face: [4, 2], br: 4 }]],
		face: [[0, null, 'smile'], [0.3, 'joy', 'grin'], [1.3, 'happy', 'grin'], [1.68, null, 'smile']] },
	// the hips have it, two to the beat
	wiggle: { duration: 2.6, poses: [[0.25, { hip: [0, -9, 0], R: [16, -52, -14, -20], shrug: 3, br: 4 }], [2.1, { hip: [0, -9, 0], R: [16, -52, -14, -20], shrug: 3 }]],
		add: (() => { const w = (t) => ease((t - 0.18) / 0.2) * ease((2.3 - t) / 0.3), s = (t, k = 0) => sin((t - 0.25) * 2 * PI * 2 - k) * w(t), v = (t) => abs(sin((t - 0.25) * 2 * PI * 2)) * w(t);
			return { hx: (t) => 14 * s(t), hr: (t) => -5.5 * s(t), be: (t) => 4 * s(t), ch: (t) => 4 * s(t, 0.2), he: (t) => -5 * s(t, 0.5), fx: (t) => -8 * s(t, 0.4), hy: (t) => 7 * v(t), sL: (t) => 5 * s(t), sR: (t) => -5 * s(t), Rt: (t) => -12 * max(0, -s(t)), Lt: (t) => -12 * max(0, s(t)), Ra: (t) => -7 * s(t, 0.6), tl: (t) => 9 * s(t, 0.8) }; })(),
		face: [[0, null, 'smile'], [0.25, 'happy', 'grin'], [1.25, 'joy', 'grin'], [2.2, null, 'smile']] },
	// shows it off: chest out, the free hand opens low to the side
	taDa: { duration: 2.7, poses: [
		[0.24, { hip: [6, -16, -2], torso: 9, he: 7, ne: 3, face: [-6, -15], R: [-26, -38, -58, -20], sq: -0.04, shrug: -3, gi: 0.8 }],
		[0.52, { hip: [-9, 6, 2.4], torso: -9, he: -6, ne: -3, face: [7, 8], gaze: [4, 2], R: [23, 8, 34, 18], sq: 0.05, shrug: 7, gi: -0.8, br: 9, Rt: -17, Rk: -6, ea: 6 }], [0.76, { hip: [-8, 1, 2.2], torso: -7, he: -8, R: [19, 4, 24, 16], sq: 0.015, shrug: 2, face: [8, 3], gaze: [5, 1], br: 6 }], [1.5, { hip: [-8, 0, 2.2], torso: -7, he: -6, R: [20, 5, 26, 16], face: [8, 2], Rt: -16, Rk: -6, gi: -0.7, ea: 0 }], [1.72, { he: 1, face: [8, -6] }], [1.94, { he: -5, face: [7, 1], R: [14, 0, 14, 8], Rt: -10 }], [2.2, { Rt: 0, Rk: 0, hip: [0, -4, 0], torso: 1, he: 1, gaze: [1, 0] }]],
		face: [[0, null, 'smile'], [0.4, null, 'grin'], [1.5, 'wink', 'grin'], [2.2, null, 'smile']] },
	bow: { duration: 2.9, poses: [
		[0.3, { hip: [-2, 4, 1], torso: -5, he: -4, face: [4, 5], R: [17, 5, 18, 10], shrug: 5, sq: 0.02 }],
		[0.85, { hip: [19, -2, -5], torso: 20, he: 13, ne: 9, face: [-9, -24], gaze: [-3, -8], R: [-26, -44, -64, -18], li: 30, shrug: -3, gi: 0.9, sq: -0.02 }], [1.3, { hip: [20, -3, -5.4], torso: 22, he: 15, ne: 10, R: [-27, -46, -66, -18] }],
		[1.85, { hip: [-1, 4, 0], torso: -4, he: -7, ne: -3, face: [7, 5], gaze: [5, 1], li: 0, R: [6, -10, 4, 0], gi: -0.3, br: 7, shrug: 3, sq: 0.02 }], [2.25, { hip: [0, -3, 0], torso: 1, he: 1, face: [6, -5], shrug: 0, sq: 0 }]],
		face: [[0, null, 'smile'], [0.6, 'happy', 'smile'], [1.7, 'happy', 'grin'], [2.05, 'wink', 'grin'], [2.6, null, 'smile']] },

	// ── held while something goes on ──
	// the reel hangs: over towards the board, a hand on his thigh, a foot that cannot keep still
	anticipation: { duration: 3, loop: true, poses: [
		[0, { hip: [-9, -11, 2], torso: 12, he: -2, ne: 2, face: [-18, -3], gaze: [-10, 0], br: 6, R: [-10, -10, -18, -16], shrug: 3, gi: 0.6 }], [0.9, { hip: [-9, -10, 2.4], torso: 13, he: -6, face: [-18, 1], gaze: [-10, 2], shrug: 6 }], [1.55, { hip: [-10, -10, 2.1], torso: 12, he: 2, shrug: 4, gaze: [-10, -2] }], [2.3, { hip: [-10, -11, 2.6], torso: 14, he: -3, face: [-18, -5], shrug: 7 }]],
		add: { Rt: (t) => -11 * [0.25, 0.5, 0.75, 1, 1.75, 2, 2.25, 2.5].reduce((s, b) => s + beat(t, b, 0.23), 0), tl: (t) => 6 * sin((t / 1.5) * 2 * PI), Rf: (t) => -12 * [1.25, 1.5, 2.75].reduce((s, b) => s + beat(t, b, 0.25), 0) },
		face: [[0, null, 'smile'], [0.9, 'wide', 'o'], [1.6, null, 'grin'], [2.3, 'wide', 'o'], [2.8, null, 'smile']] },
	// the groove: a step to each side, one to the beat, the putter taps the off-beats
	dance: { duration: 4, loop: true, poses: [[0, { shrug: 2 }]],
		add: (() => { const s = (t, k = 0) => sin((t / 1) * PI * 2 * 0.5 * 2 - k), d = (t) => abs(cos((t / 0.5) * PI * 0.5 * 2)), big = (t) => (t % 4 < 2 ? 1 : 1.15); void big;
			const bounce = (t) => { const p = (t % B) / B; return pulse(p < 0.02 ? 0.02 : p); };
			return { hx: (t) => 15 * s(t, 0.2), hr: (t) => -4.6 * s(t, 0.2), hy: (t) => -13 * bounce(t) + 2, be: (t) => 3.6 * s(t, 0.4), ch: (t) => 4.4 * s(t, 0.6), gi: (t) => 0.7 * s(t, 0.5), he: (t) => -6 * s(t, 0.9), fx: (t) => -9 * s(t, 0.8), fy: (t) => -10 * bounce(t) + 3, sq: (t) => -0.025 * bounce(t) + 0.01,
				Lt: (t) => -15 * max(0, s(t, 0.2)) ** 1.5, Rt: (t) => -15 * max(0, -s(t, 0.2)) ** 1.5, Ra: (t) => 9 - 13 * s(t, 1), Re: (t) => -46 - 16 * s(t, 1.4), Rh: (t) => -20 - 20 * s(t, 1.5), Rf: () => -18, tl: (t) => 10 * s(t, 1.2), sL: (t) => 5 * s(t, 0.5), sR: (t) => -6 * s(t, 0.5) + (void d, 0) }; })(),
		face: [[0, 'happy', 'grin'], [1.5, null, 'grin'], [2, 'joy', 'grin'], [3.5, 'wink', 'grin']] },
};

// ── the laugh: five beats, on the voice (game/laughTiming.json) ──
{
	const t0 = 0.26, gap = 0.21, n = 5, hits = Array.from({ length: n }, (_, i) => t0 + i * gap), j = (t, k = 0.21) => hits.reduce((s, b, i) => s + (1 - i * 0.08) * beat(t, b, k), 0);
	CLIPS.chestbeat = { duration: 2.0, snap: 0.75, poses: [
		[0.16, { hip: [1, 5, -1], torso: -6, he: -7, ne: -4, face: [2, 9], sq: 0.045, shrug: 8, R: [6, -30, -20, -16], br: 7 }],
		[0.4, { hip: [5, -8, -2], torso: 3, he: -5, ne: 0, R: [4, -76, -64, -20], shrug: 3, sq: 0 }], [1.05, { hip: [3, -13, -1], torso: 11, he: 4, ne: 4, face: [-3, -6], R: [3, -78, -66, -20], gi: 0.4 }],
		[1.42, { hip: [3, -9, -1], torso: 6, he: 0, ne: 1, shrug: 2 }], [1.66, { hip: [1, 3, -1], torso: -4, he: -5, face: [6, 3], R: [6, -30, -16, -12], shrug: 5, br: 5 }]],
		add: { hy: (t) => -9 * j(t), ch: (t) => 5 * j(t), he: (t) => -6 * j(t), sL: (t) => 9 * j(t), sR: (t) => 9 * j(t), fy: (t) => 7 * j(t), sq: (t) => -0.028 * j(t), Ra: (t) => 4 * j(t), tl: (t) => 8 * j(t, 0.3) },
		face: [[0, null, 'smile'], [0.12, 'wide', 'o'], ...hits.flatMap((b, i) => [[b, i % 2 ? 'happy' : 'joy', i % 2 ? 'ha2' : 'ha3'], [b + 0.12, i % 2 ? 'happy' : 'joy', 'ha1']]), [1.36, 'joy', 'grin'], [1.7, 'wink', 'grin'], [1.9, null, 'smile']] };
}

/** the elbow pulled back at the hip, on `t` */
function pump(t) {
	return [
		[t - 0.2, { hip: [1, -12, 0], torso: 6, he: 3, ne: 1, sq: -0.04, shrug: -4, br: -2, R: [-6, -44, -30, -26], face: [-5, -14], gaze: [-2, -5] }],
		[t, { hip: [3, 7, -2], torso: -8, he: -6, ne: -3, face: [4, 6], gaze: [2, 0], sq: 0.045, shrug: 8, br: 8, R: [31, -92, -34, -30], Rt: -16, Lt: -9, gi: -0.8 }],
		[t + 0.2, { hip: [3, -10, -1], torso: 0, he: 0, shrug: 0, sq: -0.02, R: [17, -76, -36, -30], Rt: 0, Lt: 0, face: [5, -4] }],
		[t + 0.4, { hip: [3, 1, -2.4], torso: -5, he: -6, ne: -2, face: [7, 4], gaze: [4, 1], R: [27, -90, -36, -30], br: 6, gi: -0.6, sq: 0.015 }],
		[t + 0.74, { hip: [2, -1, -1], torso: -2, he: -3, R: [20, -72, -28, -24], face: [6, 1] }],
	];
}
function pleased(sunk) {
	return [
		[sunk + 0.06, { drive: 1, grip: 1, tip: [92, -4, -2] }], ...pump(sunk + 0.28), [sunk + 0.22, { grip: 0 }], [sunk + 0.42, { drive: 0.6, tip: [66, 30, -5], Rt: 0 }], [sunk + 0.7, { drive: 0, tip: [0, 0, 0], sl: 0 }],
	];
}
/** a ball thrown up from the right hand and caught, [[from, leaves, caught]...]; put away at `end` */
function tossed(t, probe, throws, end) {
	if (t < 0.24 || t > end) return null;
	const hand = (q) => { const f = probe('fingersR', q), w = probe('handR', q); return [f.x - 13 + (f.x - w.x) * 0.25, f.y - 8 + (f.y - w.y) * 0.25]; };
	for (const [, a, b] of throws) if (t > a && t < b) {
		const p = hand(a), q = hand(b), T = b - a, s = t - a, u = s / T;
		return { at: [p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u + 0.5 * 1900 * s * (T - s)], r: 420 * u };
	}
	return { at: hand(t), s: ease((t - 0.24) / 0.1) * ease((end - t) / 0.1) || 0.01 };
}

// where in a clip its hit is: src/game/castFigures.ts, `accents`
export default CLIPS;
