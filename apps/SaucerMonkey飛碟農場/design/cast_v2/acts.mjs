// The acting of both figures (2026-12-26): poses for flow.mjs.
//
// How a move is built: a small move the other way, then hips -> chest -> shoulder -> elbow -> wrist, the accent, what
// carries on past it, a held pose, and home. The accent of an answer falls 0.36 s after the cue. One act, then he
// stands still again. Loops are counted in beats: the base music is 112 bpm, the free game's 140.
import { smooth } from './flow.mjs';

const TAU = Math.PI * 2;
const hump = (t, a, n) => (t <= a || t >= a + n ? 0 : Math.sin((Math.PI * (t - a)) / n));
const env = (t, a, b, i = 0.18, o = 0.25) => smooth((t - a) / i) * (1 - smooth((t - b) / o));
/** a light: up fast, a short hold, down slower */
const flash = (...at) => (t) => Math.max(0, ...at.map(([a, hold = 0.08, peak = 1]) => (t < a ? 0 : t < a + 0.035 ? ((t - a) / 0.035) * peak : t < a + 0.035 + hold ? peak : Math.max(0, peak * (1 - (t - a - 0.035 - hold) / 0.18)))));
/** a jump: off the ground between a and b, h high */
const leap = (a, b, h) => (t) => (t <= a || t >= b ? 0 : 4 * h * ((t - a) / (b - a)) * (1 - (t - a) / (b - a)));
const blinks = (...ts) => [[0, null], ...ts.flatMap((t) => [[t, 'blink'], [t + 0.1, null]])];

export function acts(s, cast, LAUGH) {
	const mg = cast === 'mg', B = 60 / (mg ? 112 : 140), home = s.home, P = (o) => ({ full: s.pose(o) }), HOME = { full: home };
	const pick = (a, b) => (mg ? a : b);
	const r0 = [home.Ru, home.Rf, 0], l0 = [home.Lu, home.Lf, 0];
	const out = {};
	const one = (name, duration, poses, rest = {}) => { out[name] = { duration, poses: [[0, HOME], ...poses, [duration, HOME]], ...rest }; };
	const loop = (name, beats, base, add, rest = {}) => { const T = beats * B; out[name] = { duration: T, loop: true, poses: [[0, { full: s.pose(base) }]], add, ...rest }; };
	const w = (t, beats, ph = 0) => Math.sin((TAU * t) / (beats * B) + ph);
	/** down on every beat, floating up between */
	const bounce = (t) => Math.abs(Math.sin((Math.PI * t) / B));

	// where the hands go
	const HIPS = [50, -46, -14]; // knuckles on the belt
	const BROW = pick([98, 190, 34], [98, 196, 30]);
	const UP = pick([58, 128, -40], [62, 138, 18]); // remote / torch up beside the head
	const SKY = pick([124, 126, -44], [116, 146, 12]);
	const AIM = pick([38, 86, -46], [30, 80, 12]);

	// ── standing ─────────────────────────────────────────────────────────────
	out.idle = {
		duration: 8, loop: true,
		poses: [
			[0, HOME],
			[1.5, P({ hip: [-9, -4, 1.2], bend: [-1.2, -1.4], gird: 0.15, head: 1.2, R: [r0[0] - 4, r0[1] - 5, -3], L: [l0[0] + 2, l0[1] + 4, 2], tail: 3 })],
			[3.4, P({ hip: [-8, -4, 1.1], bend: [-1, -1.2], gird: 0.1, head: 0.6, R: [r0[0] - 3, r0[1] - 3, 0], L: [l0[0] + 2, l0[1] + 2, 0], tail: 2 })],
			[3.75, { look: [0.85, 0.15], turn: [0.1, 0] }],
			[4.3, P({ hip: [5, -3, -0.8], bend: [0.6, 0.8], gird: -0.1, head: -2.6, look: [0.9, 0.2], R: [r0[0] + 3, r0[1] + 4, 3], tail: -2 })],
			[5.3, { look: [0.8, 0.1] }],
			[5.6, { look: [0, 0], head: 0.4 }],
			[6.6, P({ hip: [6, -3, -0.8], bend: [0.8, 0.6], head: 0.8, tail: -3 })],
		],
		eyes: blinks(1.1, 3.62, 5.46, 7.1),
	};

	// ── small things he does by himself ──────────────────────────────────────
	// eyes, then head, then the shoulders: over to the reels, and he points the remote (the torch) at them
	one('glance', 2.1, [
		[0.12, { look: [0.5, -0.1], hip: [6, -5, -0.8], L: [l0[0] - 5, l0[1] - 6, 6] }],
		[0.42, P({ hip: [-16, -6, 2], bend: [2.5, 3], gird: 0.4, head: 6, look: [-0.1, 0], turn: [-0.7, 0], L: AIM, R: [r0[0] + 6, r0[1] - 10, -8], tail: -6 })],
		[0.8, { hip: [-18, -8, 2], L: [AIM[0] + 5, AIM[1] + 7, AIM[2]], head: 5 }],
		[1.3, { hip: [-14, -5, 1.6], head: 7, L: [AIM[0] - 2, AIM[1] - 5, AIM[2] + 8] }],
		[1.62, { look: [0.2, 0], L: [l0[0] + 6, l0[1] + 5, 6], hip: [3, -4, -0.4] }],
	], { eyes: blinks(0.3, 1.5), mouth: [[0, null], [0.4, 'laugh_settle'], [1.55, null]], lights: { lightL: flash([0.5, 0.1, 0.9], [0.86, 0.1, 0.9]) } });

	// hand to the brow, he searches the sky: one side, slowly across, the other
	one('lookout', 3.2, [
		[0.16, { hip: [5, -10, -0.8], bend: [-2, -3], R: [r0[0] - 10, r0[1] - 14, -6], look: [0.2, -0.5] }],
		[0.5, P({ hip: [-14, -3, 1.6], bend: [3, 4], gird: 0.6, head: 5, look: [-0.1, 0.9], turn: [-0.6, 0.7], R: BROW, L: [l0[0] + 10, l0[1] + 8, -6], tail: -8 })],
		[1.1, { hip: [-15, -4, 1.7], look: [-0.1, 0.8], head: 6 }],
		[1.35, { look: [0.6, 1] }],
		[1.75, P({ hip: [15, -4, -1.8], bend: [-3, -3.5], gird: 0.3, head: -6, look: [1, 0.9], turn: [0.9, 0.7], R: [BROW[0] + 4, BROW[1] - 3, BROW[2] - 4], L: [l0[0] + 14, l0[1] + 14, -8], tail: 8 })],
		[2.4, { hip: [14, -5, -1.6], look: [1, 0.7], head: -5 }],
		[2.72, { R: [58, 60, -14], look: [0.3, 0], hip: [2, -7, 0], bend: [0, -1] }],
	], { eyes: [[0, null], [0.3, 'blink'], [0.4, null], [1.28, 'blink'], [1.38, null], [2.6, 'blink'], [2.7, null]], mouth: [[0, null], [0.6, 'shock'], [0.95, null]] });

	one('weightShift', 3.3, [
		[0.5, P({ hip: [20, -10, -3], bend: [2.4, 3], gird: -0.5, head: -2, look: [0.7, 0], R: [r0[0] - 8, r0[1] - 14, -8], L: [l0[0] + 8, l0[1] - 2, 4], tail: 8 })],
		[1.1, { hip: [18, -8, -2.6] }],
		[1.4, P({ hip: [2, -4, 0], bend: [0, 0], fL: [-6, 16, 8], look: [0, 0] })],
		[1.7, P({ hip: [-20, -12, 3], bend: [-2.6, -3.2], gird: 0.5, head: 2.4, R: HIPS, L: [l0[0] + 3, l0[1] + 12, -4], fL: [0, 0, 0], tail: -8 })],
		[2.5, { hip: [-18, -9, 2.6], head: 3.5, look: [0, 0.2] }],
		[2.85, { R: [44, 0, -8], hip: [-4, -5, 0.4] }],
	], { eyes: blinks(0.4, 1.5, 2.7) });

	// foot tapping, head going: he has a tune in his head
	one('headBob', 8 * B, Array.from({ length: 7 }, (_, i) => [
		[(i + 0.62) * B, { hip: [i % 2 ? -11 : 11, -11, i % 2 ? 1.6 : -1.6], bend: [i % 2 ? -1.6 : 1.6, i % 2 ? -2.4 : 2.4], gird: i % 2 ? 0.5 : -0.5, head: i % 2 ? 6 : -5, heels: [0, 0], R: [r0[0] + (i % 2 ? 4 : 16), r0[1] + (i % 2 ? 26 : 54), i % 2 ? -10 : 8], L: [l0[0] + (i % 2 ? 16 : 6), l0[1] + (i % 2 ? 36 : 12), i % 2 ? 8 : -8], tail: i % 2 ? 9 : -9 }],
		[(i + 1.1) * B, { hip: [i % 2 ? -5 : 5, 1, 0], heels: [i % 2 ? 0 : 9, i % 2 ? 9 : 0], look: [i % 4 === 3 ? 0.8 : 0, 0] }],
	]).flat(), { eyes: [[0, null], [1.2 * B, 'laugh_rising'], [3.4 * B, null], [5.2 * B, 'laugh_rising'], [7.2 * B, null]], mouth: [[0, null], [0.6 * B, 'laugh_settle'], [7.2 * B, null]] });

	// leans over and back: what are the reels up to?
	one('peek', 1.5, [
		[0.14, { hip: [9, -7, -1.4], bend: [-2, -3], head: -3, look: [0.4, 0] }],
		[0.42, P({ hip: [-27, -13, 4], bend: [5, 6], gird: 0.4, head: 10, look: [-0.12, 0], turn: [-1, 0], R: [r0[0] + 26, r0[1] + 30, 10], L: [l0[0] + 14, l0[1] - 4, 8], heels: [0, 16], tail: 12 })],
		[0.86, { hip: [-28, -12, 4], head: 12 }],
		[1.12, { hip: [2, -6, -0.4], bend: [0, 0], look: [0.3, 0], heels: [0, 0] }],
	], { eyes: [[0, null], [0.3, 'grin'], [1.0, 'blink'], [1.1, null]] });

	one('stretch', 3.4, [
		[0.35, P({ hip: [0, -16, 0], bend: [-1, -5], head: 5, look: [0.3, -0.8], R: [18, -30, -10], L: [18, 16, 6], tail: -6 })],
		[0.95, P({ hip: [6, 14, -1], bend: [-2, -5], gird: 0.2, head: -5, look: [0.4, 1], R: pick([134, 150, 24], [150, 172, 20]), L: pick([112, 120, -42], [112, 142, 4]), heels: [14, 14], tail: 14 })],
		[1.55, P({ hip: [14, 12, -2.6], bend: [-5, -7], head: -8, look: [0.6, 1], R: pick([140, 156, 30], [158, 182, 26]), L: pick([118, 126, -44], [116, 146, 8]), heels: [14, 14], tail: 16 })],
		[2.05, P({ hip: [-12, 10, 2.4], bend: [5, 6], head: 7, look: [0.2, 1], R: pick([130, 144, 18], [146, 168, 14]), L: pick([108, 118, -40], [110, 140, 2]), heels: [12, 12], tail: -10 })],
		[2.5, { hip: [0, -14, 0], bend: [0, -3], heels: [0, 0], R: [60, 40, -20], L: [34, 40, 10], look: [0.2, -0.3], head: 2 }],
	], { eyes: [[0, null], [0.7, 'laugh_rising'], [2.35, 'blink'], [2.5, null]], mouth: [[0, null], [0.75, 'shock'], [2.2, null]] });

	// nods off, sinks, catches himself
	one('nodOff', 4.2, [
		[0.8, { head: 6, hip: [-4, -5, 0.6], look: [0, -0.6], bend: [0, -2] }],
		[1.7, P({ hip: [-8, -14, 1.2], bend: [-1, -6], head: 13, look: [0, -1], R: [22, 4, -8], L: [2, 14, 6], tail: -6 })],
		[2.25, P({ hip: [-10, -20, 1.6], bend: [-2, -8], head: 18, look: [0, -1], R: [18, 0, -10], L: [0, 8, 10] })],
		[2.42, P({ hip: [6, 10, -0.8], bend: [1, 4], head: -8, look: [0.5, 0.7], R: [62, 84, 20], L: [44, 70, -10], heels: [10, 10], tail: 16 })],
		[2.72, { hip: [2, -8, 0], heels: [0, 0], R: [48, 60, 0] }],
		[3.0, { look: [1, 0], head: -6, hip: [4, -2, -0.6] }],
		[3.45, { look: [0, 0], head: 5, R: [36, 30, 0], L: [14, 40, 0] }],
	], { eyes: [[0, null], [0.5, 'blink'], [0.62, null], [1.0, 'blink'], [2.36, 'shock'], [2.95, null], [3.3, 'blink'], [3.4, null]], mouth: [[0, null], [2.36, 'shock'], [2.95, 'laugh_settle'], [3.8, null]] });

	// ── answers: small ───────────────────────────────────────────────────────
	one('nod', 1.1, [
		[0.13, { hip: [4, -8, -0.6], head: -4, look: [0.1, 0.3], bend: [-1, -2] }],
		[0.34, { hip: [-7, -10, 1], head: 9, bend: [1.5, 3], look: [0, -0.3], turn: [-0.3, -0.7], R: [r0[0] + 12, r0[1] + 26, 8], L: [l0[0] + 8, l0[1] + 16, -10] }],
		[0.54, { hip: [-5, 2, 0.6], head: -2, turn: [-0.2, 0.3] }],
		[0.72, { hip: [-3, -5, 0.4], head: 5, turn: [0, -0.4] }],
	], { eyes: [[0, null], [0.28, 'laugh_rising'], [0.72, null]], mouth: [[0, null], [0.2, 'laugh_settle'], [0.95, null]], lights: { lightL: flash([0.34]) } });

	one('alert', 1.3, [
		[0.1, { hip: [2, -12, 0], bend: [0, -3], look: [0.2, -0.3] }],
		[0.3, P({ hip: [-6, 12, 0.6], bend: [1, 4], gird: 0.2, head: -4, look: [0, 0.4], turn: [-0.4, 0.5], R: [50, 66, 22], L: pick([26, 66, -22], [30, 80, 8]), heels: [12, 12], tail: 18 })],
		[0.52, { hip: [-8, -6, 1], heels: [0, 0], head: 4 }],
		[0.95, { hip: [-7, -3, 0.8], head: 3, look: [0, 0.2], R: [40, 40, 6] }],
	], { eyes: [[0, null], [0.18, 'shock'], [0.7, null]], mouth: [[0, null], [0.18, 'shock'], [0.55, 'laugh_settle'], [1.1, null]], lights: { lightL: flash([0.32], [0.52]), lightA: flash([0.3, 0.1], [0.55, 0.1]) } });

	one('flinch', 0.95, [
		[0.12, P({ hip: [16, -20, -2.4], bend: [-3, -6], gird: -0.2, head: -7, look: [0.1, 0], turn: [0.6, 0], R: [46, 118, 26], L: [30, 74, 6], heels: [0, 0], tail: 16 })],
		[0.36, { hip: [14, -13, -2], look: [0, 0], turn: [-0.3, 0], head: 2 }],
		[0.62, { hip: [3, -5, -0.4], R: [36, 44, 0], L: [14, 44, 0] }],
	], { snap: 0.8, eyes: [[0, null], [0.05, 'laugh_peak'], [0.3, 'shock'], [0.62, null]], mouth: [[0, null], [0.05, 'shock'], [0.62, null]] });

	one('sigh', 2.6, [
		[0.4, P({ hip: [2, 4, -0.3], bend: [0, 3], head: -4, look: [0.4, 0.7], R: [r0[0] + 5, r0[1] + 6, 4], L: [l0[0] + 4, l0[1] + 5, 0] })],
		[1.0, P({ hip: [-6, -20, 1], bend: [-2, -9], gird: 0, head: 12, look: [0.2, -1], R: [10, 2, -14], L: [-4, 10, 12], tail: -14 })],
		[1.6, { hip: [-6, -18, 1], head: 13, look: [0.3, -0.9] }],
		[1.85, { head: 8, look: [0.6, 0] }],
		[2.1, { hip: [2, -5, 0], bend: [0, -1], head: 1, look: [0, 0] }],
	], { eyes: [[0, null], [0.62, 'blink'], [1.3, null], [1.78, 'blink'], [1.88, null]] });

	one('shakeHead', 1.9, [
		[0.2, { head: -3, turn: [0.9, 0], look: [0.9, 0], hip: [5, -5, -0.8], bend: [0, -2] }],
		[0.46, { head: 4, turn: [-0.9, -0.2], look: [0, 0], hip: [-5, -6, 0.8], R: [52, -20, -10], L: [l0[0] + 12, l0[1] + 10, 0] }],
		[0.72, { head: -4, turn: [0.8, -0.2], look: [0.8, 0], hip: [3, -7, -0.5] }],
		[0.98, { head: 4, turn: [-0.7, -0.3], look: [0, -0.2], hip: [-3, -8, 0.5], R: HIPS, bend: [-1, -3] }],
		[1.4, { head: 7, turn: [0, -0.4], look: [0, -0.4], hip: [-3, -8, 0.5], R: HIPS }],
		[1.62, { R: [44, 4, -6], hip: [1, -4, 0] }],
	], { eyes: [[0, null], [0.12, 'blink'], [1.2, null]] });

	// the signal on every paying spin (free game): quick, the pot (the remote) does the work
	one('ping', 0.9, [
		[0.1, { hip: [2, -9, -0.4], head: -2 }],
		[0.28, { hip: [-6, 5, 0.8], bend: [1, 2.4], head: 5, look: [0, 0.3], L: [l0[0] + 14, l0[1] + 30, pick(-16, 6)], R: [r0[0] + 10, r0[1] + 22, 10], tail: 10 }],
		[0.52, { hip: [-3, -5, 0.4], head: 1 }],
	], { mouth: [[0, null], [0.16, 'grin'], [0.72, null]], lights: { lightL: flash([0.28]), signalL: flash([0.3, 0.16]), lightA: flash([0.24, 0.12], [0.5, 0.1]), signalA: flash([0.26, 0.3]), scale: (t) => 0.8 + 0.4 * smooth(((t - 0.24) % 0.26) / 0.2) } });

	// ── the zap: aimed, pressed at 0.57 on the win's first beat, kicked back by it ───────────────
	one('zap', 1.45, [
		[0.16, { hip: [10, -10, -1.6], bend: [-2, -5], gird: -0.4, head: -3, look: [0, 0], L: [l0[0] - 8, l0[1] - 6, 14], R: [r0[0] + 8, r0[1] + 16, 4], tail: 6 }],
		[0.44, P({ hip: [-20, -10, 2.6], bend: [4, 6], gird: 0.7, head: 7, turn: [-0.8, 0], L: [AIM[0] + 14, AIM[1] + 12, AIM[2]], R: [58, 20, -20], fR: [4, 0, 0], tail: -10 })],
		[0.57, { hip: [-22, -11, 2.8], L: [AIM[0] + 12, AIM[1] + 8, AIM[2] - 6] }],
		[0.66, { hip: [-9, -7, 1], bend: [0, 0], head: 2, L: [AIM[0] + 20, AIM[1] + 34, AIM[2] + 26] }],
		[0.86, { hip: [-14, -4, 1.8], bend: [2, 3], L: [AIM[0] + 6, AIM[1] + 10, AIM[2] + 6], head: 5 }],
		[1.12, { L: [l0[0] + 6, l0[1] + 8, 4], hip: [2, -5, -0.4], bend: [0, 0], R: [r0[0] + 4, r0[1] + 4, 0] }],
	], { snap: 0.85, mouth: [[0, null], [0.56, 'grin'], [1.2, null]], eyes: blinks(1.1), lights: { lightL: flash([0.57, 0.12]), signalL: flash([0.59, 0.24]), lightA: flash([0.57, 0.2]), signalA: flash([0.59, 0.24]) } });

	// ── the throw: the signal for the transition leaves at 0.52 ───────────────
	one('throwit', 1.6, [
		[0.24, P({ hip: [24, -20, -4], bend: [-5, -9], gird: -1, head: -6, look: [0, 0.2], L: pick([-6, 58, 26], [2, 40, 0]), R: [64, 92, 14], fL: [-6, 26, 10], tail: 16 })],
		[0.38, { fL: [-14, 8, 0], hip: [2, -12, 0] }],
		[0.52, P({ hip: [-24, 6, 4], bend: [6, 11], gird: 1, head: 6, look: [0, 0.6], turn: [-0.8, 0.5], L: SKY, R: [20, -14, -20], fL: [-16, 0, 0], heels: [0, 20], tail: -16 })],
		[0.78, { hip: [-28, -8, 4], bend: [6, 10], L: [SKY[0] - 8, SKY[1] - 14, SKY[2]], head: 8 }],
		[1.1, { hip: [-14, -9, 2], bend: [2, 3], L: [50, 80, -10], R: [30, 14, 0], heels: [0, 0], fL: [-10, 6, 0] }],
		[1.24, { fL: [0, 0, 0] }],
	], { snap: 0.8, mouth: [[0, null], [0.34, 'laugh_inhale'], [1.2, null]], eyes: [[0, null], [0.14, 'laugh_rising'], [0.34, 'grin'], [1.05, 'blink'], [1.15, null]], lights: { lightL: flash([0.5, 0.34]), signalL: flash([0.52, 0.34]), lightA: flash([0.5, 0.3]), signalA: flash([0.52, 0.3]) } });

	// ── answers: middling ────────────────────────────────────────────────────
	const hop = (a, b, h) => ({ add: { my: (t) => leap(a, b, h)(t) } });
	one('hopHop', 1.9, [
		[0.16, P({ hip: [0, -30, 0], bend: [0, -5], head: 4, R: [12, -10, -10], L: [0, 20, 10], tail: -8 })],
		[0.34, P({ hip: [0, 12, 0], bend: [0, 4], gird: 0, head: -3, look: [0, 0.7], R: [112, 150, 24], L: pick([92, 116, -42], [92, 134, 12]), fL: [10, 12, -16], fR: [-10, 12, 16], tail: 18 })],
		[0.6, { hip: [0, -24, 0], bend: [0, -4], fL: [0, 0, 0], fR: [0, 0, 0], R: [58, 70, -20], L: pick([48, 90, -10], [48, 84, 0]) }],
		[0.84, P({ hip: [8, 14, -2], bend: [-3, -2], gird: 0.4, head: -5, look: [0.4, 0.8], R: [126, 166, 26], L: pick([104, 122, -42], [102, 146, 12]), fL: [22, 20, -22], fR: [6, 6, 8], tail: 18 })],
		[1.12, { hip: [0, -26, 0], bend: [0, -5], fL: [0, 0, 0], fR: [0, 0, 0], head: 6, R: [60, 74, -20], L: [44, 80, 0] }],
		[1.36, { hip: [-5, 3, 0.6], bend: [0, 1], head: 1, R: [44, 30, 4], L: [16, 50, 0] }],
	], { add: { my: (t) => leap(0.27, 0.56, 46)(t) + leap(0.77, 1.08, 58)(t) }, eyes: [[0, null], [0.24, 'laugh_rising'], [1.4, null]], mouth: [[0, null], [0.2, 'laugh_rising'], [0.62, 'laugh_inhale'], [0.8, 'laugh_rising'], [1.3, 'laugh_settle'], [1.7, null]], lights: { lightL: flash([0.36, 0.12], [0.88, 0.14]), lightA: flash([0.36, 0.12], [0.88, 0.14]) } });

	// hips from side to side, elbows in, very pleased with himself
	one('wiggle', 6 * B, Array.from({ length: 5 }, (_, i) => { const d = i % 2 ? 1 : -1; return [
		[(i + 0.62) * B, { hip: [26 * d, -12, -4 * d], bend: [4 * d, 6 * d], gird: -0.8 * d, head: -5 * d, look: [d > 0 ? 0.7 : 0, 0.1], R: [d > 0 ? 34 : 50, d > 0 ? 116 : 138, d > 0 ? -14 : 14], L: pick([d > 0 ? 26 : 14, d > 0 ? 100 : 84, d > 0 ? -34 : -14], [d > 0 ? 34 : 20, d > 0 ? 112 : 92, d > 0 ? 0 : 16]), heels: d > 0 ? [16, 0] : [0, 16], tail: -16 * d }],
		[(i + 1.12) * B, { hipy: 0 }],
	]; }).flat(), { eyes: [[0, null], [0.5 * B, 'laugh_rising'], [2.6 * B, 'grin'], [3.6 * B, 'laugh_rising'], [5.2 * B, null]], mouth: [[0, null], [0.4 * B, 'grin'], [5.3 * B, null]] });

	one('fistPump', 1.7, [
		[0.17, P({ hip: [12, -24, -2], bend: [-3, -7], gird: -0.6, head: 4, look: [0, -0.3], R: [24, 140, 20], L: [l0[0], l0[1] + 6, 4], tail: 8 })],
		[0.36, P({ hip: [-8, 14, 1.4], bend: [2, 5], gird: 1, head: -5, look: [0, 0.9], R: [146, 176, 8], L: [30, 40, -10], fR: [-6, 26, 18], tail: -14 })],
		[0.58, P({ hip: [8, -20, -1.6], bend: [-2, -5], gird: -0.5, head: 7, look: [0, 0], R: [44, 150, 14], L: [16, 40, 0], fR: [0, 0, 0], tail: 10 })],
		[0.8, { hip: [4, -4, -0.8], R: [66, 164, 8], head: 2 }],
		[0.98, { hip: [8, -17, -1.6], R: [42, 148, 14], head: 7 }],
		[1.26, { hip: [0, -4, 0], R: [40, 40, -10], bend: [0, 0], head: 1 }],
	], { snap: 0.85, eyes: [[0, null], [0.3, 'laugh_rising'], [1.1, null]], mouth: [[0, null], [0.3, 'laugh_rising'], [0.62, 'grin'], [1.4, null]], lights: { lightA: flash([0.36, 0.1]) } });

	// ── answers: large ───────────────────────────────────────────────────────
	// straight up at the sky, and it answers
	one('cheer', 2.3, [
		[0.2, P({ hip: [6, -38, -1], bend: [-2, -9], gird: -0.6, head: 6, look: [0, -0.4], R: [6, -30, -16], L: [-6, 30, 20], tail: -12 })],
		[0.38, P({ hip: [-4, 16, 0.6], bend: [2, 6], gird: 0.2, head: -5, look: [0, 1], turn: [-0.3, 1], R: [140, 166, 26], L: SKY, fL: [14, 20, -20], fR: [-14, 20, 20], tail: 20 })],
		[0.72, P({ hip: [-6, -26, 0.8], bend: [1, 1], head: 2, look: [0, 0.8], R: [118, 150, 0], L: [SKY[0] - 14, SKY[1] - 8, SKY[2]], fL: [-6, 0, 0], fR: [6, 0, 0] })],
		[0.94, P({ hip: [-12, 3, 1.8], bend: [4, 6], gird: 0.6, head: 1, look: [0, 1], turn: [-0.4, 1], R: [132, 172, 16], L: SKY, fL: [-6, 0, 0], fR: [6, 0, 0], tail: 14 })],
		[1.25, { hip: [10, -6, -1.6], bend: [-3, -4], R: [140, 158, 24], L: [SKY[0] - 6, SKY[1] - 14, SKY[2] + 14] }],
		[1.55, { hip: [-10, -3, 1.6], bend: [3, 4], R: [128, 170, 12], L: SKY, look: [0, 0.8] }],
		[1.88, { hip: [0, -12, 0], bend: [0, -2], R: [62, 60, -20], L: [38, 70, -8], head: 4, look: [0, 0], fL: [-4, 5, 0], fR: [4, 5, 0] }],
		[2.0, { fL: [0, 0, 0], fR: [0, 0, 0] }],
	], { ...hop(0.29, 0.66, 84), snap: 0.88, eyes: [[0, null], [0.28, 'laugh_rising'], [0.8, 'grin'], [1.3, 'laugh_rising'], [1.8, null]], mouth: [[0, null], [0.24, 'laugh_rising'], [0.66, 'laugh_inhale'], [0.9, 'laugh_rising'], [1.7, 'laugh_settle'], [2.1, null]], lights: { lightL: (t) => env(t, 0.36, 1.6) * (0.75 + 0.25 * Math.sin(t * 24)), signalL: (t) => env(t, 0.4, 1.6) * (0.55 + 0.45 * Math.sin(t * 14)), lightA: (t) => env(t, 0.36, 1.6) * (Math.sin(t * 24) > -0.3 ? 1 : 0.4), signalA: (t) => env(t, 0.4, 1.5), scale: (t) => 0.8 + 0.4 * smooth(((t - 0.36 + 9 * 0.27) % 0.27) / 0.2) } });

	// arms wide: ta-da, and he lets them look
	one('taDa', 2.4, [
		[0.22, P({ hip: [12, -22, -2.4], bend: [-3, -10], gird: -0.4, head: 9, look: [0.1, -0.5], R: [-8, -86, -20], L: [-10, -20, 20], fL: [4, 14, -4], tail: -14 })],
		[0.44, P({ hip: [-6, 8, 0.6], bend: [2, 7], gird: 0.2, head: -5, look: [0, 0.5], turn: [-0.3, 0.6], R: [102, 124, 30], L: pick([68, 106, -44], [68, 104, 10]), fL: [-22, 0, 0], tail: 18 })],
		[0.74, { hip: [-8, -9, 0.8], bend: [2, 4], R: [94, 112, 12], L: pick([62, 100, -44], [64, 98, 4]), head: 2 }],
		[1.2, { hip: [-6, -3, 0.8], bend: [2, 6], R: [98, 122, 20], L: pick([64, 104, -44], [66, 102, 8]), head: -2, look: [0.4, 0.3] }],
		[1.6, { hip: [-6, -5, 0.8], head: 0, look: [0, 0.2] }],
		[1.9, { R: [56, 40, -14], L: [30, 62, 0], hip: [0, -10, 0], bend: [0, 0], fL: [-12, 10, 0] }],
		[2.08, { fL: [0, 0, 0] }],
	], { snap: 0.9, eyes: [[0, null], [0.2, 'blink'], [0.36, 'grin'], [1.0, 'laugh_rising'], [1.7, null]], mouth: [[0, null], [0.36, 'grin'], [2.0, null]], lights: { lightL: flash([0.46, 0.3]), lightA: flash([0.46, 0.3]) } });

	one('bow', 2.4, [
		[0.24, P({ hip: [6, 5, -0.8], bend: [-1, 4], gird: 0.3, head: -4, look: [0, 0.3], R: [96, 120, 24], L: [24, 50, -10], tail: 6 })],
		[0.62, { R: [44, 10, -20], look: [0, 0] }],
		[0.9, P({ hip: [14, -26, -3], bend: [9, 17], gird: 0.2, head: 14, look: [0, -0.7], turn: [-0.5, -1], R: [-4, -84, -26], L: [54, 60, 14], fR: [8, 0, 0], tail: 24 })],
		[1.35, { hip: [14, -26, -3], bend: [9, 17], head: 16, R: [-6, -88, -20] }],
		[1.75, P({ hip: [-3, 2, 0.4], bend: [0, 2], head: -3, look: [0, 0.3], R: [40, 0, 10], L: [14, 42, 0], tail: -4 })],
		[2.0, { hip: [0, -4, 0], head: 2 }],
	], { eyes: [[0, null], [0.72, 'laugh_rising'], [1.6, null]], mouth: [[0, null], [0.1, 'laugh_settle'], [2.1, null]] });

	// ── the laugh: each HA is a kick from the belly, teeth bared for the whole run ───────────────
	{
		const beats = Array.from({ length: LAUGH.beats }, (_, i) => (LAUGH.startMs + i * LAUGH.gapMs) / 1000), gap = LAUGH.gapMs / 1000, end = LAUGH.endMs / 1000, D = 4.1;
		const kick = (t) => beats.reduce((a, b, i) => a + (i % 3 === 0 ? 1 : 0.72) * hump(t, b - 0.03, gap * 0.95), 0);
		const mouth = [[0, null], [0.16, 'laugh_inhale']], eyes = [[0, null], [0.2, 'laugh_rising']];
		beats.forEach((b, i) => { mouth.push([b, 'laugh_peak'], [b + gap * 0.55, 'laugh_rising']); if (i % 3 === 0) eyes.push([b, 'laugh_peak'], [b + gap * 1.4, 'laugh_rising']); });
		mouth.push([end, 'laugh_settle'], [D - 0.14, null]);
		eyes.push([end + 0.05, null]);
		one('chestbeat', D, [
			[0.28, P({ hip: [6, 8, -1], bend: [-3, -6], gird: 0.2, head: -8, look: [0.2, 0.6], R: [48, 60, 10], L: [24, 56, -6] })],
			[0.5, P({ hip: [-4, -14, 0.6], bend: [2, 5], head: 5, R: [40, -62, -24], L: [18, 56, -6], look: [0, 0.2], tail: 8 })],
			[1.3, P({ hip: [8, -10, -1.4], bend: [-4, -7], gird: 0.2, head: -9, turn: [0.3, 0.9], R: [42, -66, -20], L: [30, 66, -12], tail: 12 })],
			[2.1, P({ hip: [-14, -22, 2.4], bend: [6, 12], head: 10, turn: [-0.4, -0.5], R: [26, -80, -22], L: [40, 48, 6], tail: -10 })],
			[2.95, P({ hip: [6, -10, -1], bend: [-3, -7], head: -8, turn: [0.2, 0.9], R: [50, -50, -20], L: [28, 62, -10], tail: 12 })],
			[3.55, { hip: [0, -10, 0], bend: [0, 0], head: 2, turn: [0, 0], R: [40, -30, -10], L: [16, 46, 0] }],
		], { add: { hipy: (t) => -13 * kick(t) * env(t, 0.4, 3.5), chest: (t) => 4.5 * kick(t), head: (t) => -4.5 * kick(t), turny: (t) => 0.5 * kick(t), gird: (t) => 0.5 * kick(t) * Math.sin((Math.PI * (t - 0.48)) / gap), Lf: (t) => 10 * kick(t), Rf: (t) => -9 * kick(t), fRr: () => 0 }, snap: 0.72, eyes, mouth, lights: { lightL: (t) => env(t, 0.45, 3.4) * kick(t) * 0.8, lightA: (t) => env(t, 0.45, 3.4) * kick(t) } });
	}

	// ── loops ────────────────────────────────────────────────────────────────
	// the held reel: crouched, everything drawn in, eyes on it, shaking a little faster than he breathes
	loop('anticipation', 4, { hip: [-20, -24, 3], bend: [6, 9], gird: 0.2, head: 8, look: [0, 0.1], turn: [-0.9, 0], R: pick([28, 128, 12], [36, 134, 16]), L: pick([20, 104, -46], [24, 100, 6]), heels: [0, 14], tail: 6 }, {
		hipy: (t) => 7 * w(t, 2) - 2, hipx: (t) => 3 * w(t, 4), chest: (t) => 1.6 * w(t, 2, -0.6), gird: (t) => 0.35 * w(t, 2, -0.3), Rf: (t) => 9 * w(t, 1), Lf: (t) => 5 * w(t, 2, 1), head: (t) => 1.8 * w(t, 4, -0.8), tail: (t) => 10 * w(t, 2, -1), hR: (t) => 5 * w(t, 1),
	}, { eyes: [[0, 'grin'], [2.7 * B, 'blink'], [2.7 * B + 0.1, 'grin']], mouth: [[0, 'laugh_settle']], lights: { lightL: (t) => 0.2 + 0.5 * bounce(t) ** 6 } });

	// flying the saucer: up on the balls of his feet, steering it round with his whole body
	loop('control', 8, { hip: [-6, -10, 1], bend: [2, 4], gird: 0.5, head: 1, look: [0, 0.8], turn: [-0.3, 0.7], R: [84, 118, 10], L: SKY, tail: 6 }, {
		hipx: (t) => -17 * w(t, 4), hipy: (t) => -11 * (1 - bounce(t)) + 4, hipr: (t) => 2.6 * w(t, 4), belly: (t) => 2.4 * w(t, 4, -0.3), chest: (t) => 4 * w(t, 4, -0.5), gird: (t) => 0.6 * w(t, 4, -0.4),
		Lu: (t) => -10 * w(t, 4, -0.4), Lf: (t) => 15 * w(t, 4, -0.8), Lh: (t) => 8 * w(t, 2, -1), Ru: (t) => 14 * w(t, 4, 2.6), Rf: (t) => 24 * w(t, 4, 2.1), Rh: (t) => 12 * w(t, 4, 1.4), head: (t) => -5 * w(t, 4, -0.8), lookx: (t) => 0.35 + 0.35 * w(t, 4, 3.4), tail: (t) => 14 * w(t, 4, -1.2), hR: (t) => 8 * Math.max(0, w(t, 4)), hL: (t) => 8 * Math.max(0, -w(t, 4)),
	}, { eyes: [[0, null], [3.2 * B, 'laugh_rising'], [5 * B, 'grin'], [6.4 * B, null]], mouth: [[0, 'grin'], [3 * B, 'laugh_inhale'], [5.2 * B, 'grin']], lights: { lightL: (t) => 0.75 + 0.25 * bounce(t), signalL: (t) => 0.35 + 0.65 * bounce(t), lightA: (t) => 0.3 + 0.7 * bounce(t) ** 2, signalA: () => 1, scale: (t) => 0.8 + 0.4 * smooth(((t / B) % 1) / 0.6) } });

	// the groove for a big win's count: two phrases. Side steps with the arms rolling, then the point: up, and across
	{
		const T = 8 * B, half = (t) => smooth((t - 3.7 * B) / (0.6 * B)) * (1 - smooth((t - 7.7 * B) / (0.6 * B))) + (t < 0.3 * B ? 1 - smooth((t + 0.3 * B) / (0.6 * B)) : 0);
		const A = (t) => 1 - half(t), side = (t) => Math.sin((Math.PI * t) / B - Math.PI / 2 + 0.35);
		loop('dance', 8, { hip: [0, -10, 0], bend: [0, 1], look: [0, 0.2], R: [52, 100, 0], L: pick([40, 100, -28], [46, 108, 8]) }, {
			hipx: (t) => 22 * side(t), hipy: (t) => -13 * (1 - bounce(t)) + 3, hipr: (t) => -3.4 * side(t), belly: (t) => 3 * side(t - 0.03), chest: (t) => 6 * side(t - 0.06), gird: (t) => -0.9 * side(t - 0.05), head: (t) => -5 * side(t - 0.1) + 3 * bounce(t),
			turnx: (t) => 0.5 * side(t - 0.08), lookx: (t) => 0.4 + 0.4 * side(t),
			Ru: (t) => A(t) * 16 * Math.sin((TAU * t) / (2 * B)) + half(t) * (side(t) > 0 ? 1 : 1) * (24 + 56 * side(t - 0.04)),
			Rf: (t) => A(t) * 34 * Math.sin((TAU * t) / (2 * B) - 0.9) + half(t) * (-22 + 84 * side(t - 0.07)),
			Lu: (t) => A(t) * 16 * Math.sin((TAU * t) / (2 * B) + 2.6) + half(t) * (4 - 14 * side(t - 0.04)),
			Lf: (t) => A(t) * 28 * Math.sin((TAU * t) / (2 * B) + 1.7) + half(t) * (4 - 26 * side(t - 0.07)),
			Rh: (t) => 12 * side(t - 0.12), Lh: (t) => 10 * side(t - 0.14),
			hL: (t) => 20 * Math.max(0, side(t)) ** 2, hR: (t) => 20 * Math.max(0, -side(t)) ** 2, tail: (t) => -18 * side(t - 0.12), net: (t) => 4 * side(t - 0.1),
		}, { eyes: [[0, null], [B, 'laugh_rising'], [2.5 * B, 'grin'], [4.4 * B, 'laugh_rising'], [6.4 * B, 'grin'], [7.6 * B, null]], mouth: [[0, 'grin'], [2 * B, 'laugh_inhale'], [4 * B, 'laugh_rising'], [6 * B, 'grin']], lights: { lightL: (t) => bounce(t + B / 2) ** 6, signalL: (t) => half(t) * bounce(t + B / 2) ** 4, lightA: (t) => 0.25 + 0.75 * bounce(t + B / 2) ** 4, signalA: (t) => bounce(t + B / 2) ** 2, scale: (t) => 0.8 + 0.4 * smooth(((t / B) % 1) / 0.6) } });
	}

	if (mg) {
		// a proper space-captain's salute
		one('salute', 2.1, [
			[0.18, { hip: [5, -9, -0.6], bend: [-1, -4], R: [18, -10, -14], look: [0.1, -0.2] }],
			[0.46, P({ hip: [-3, 8, 0.3], bend: [1, 5], gird: 0.4, head: -2, look: [0, 0.2], turn: [-0.4, 0.2], R: [100, 192, 36], L: [2, 20, 4], heels: [6, 6], tail: 4 })],
			[0.62, { hip: [-3, -2, 0.3], heels: [0, 0], R: [97, 189, 34] }],
			[1.2, { R: [98, 190, 34], head: -1 }],
			[1.42, { R: [92, 138, 0], bend: [1, 2], head: 2 }],
			[1.62, { R: [50, 40, -20], hip: [0, -5, 0] }],
		], { snap: 0.8, eyes: blinks(0.3, 1.36), mouth: [[0, null], [1.3, 'laugh_settle'], [1.85, null]] });
		// the remote is not doing what it should: he looks, taps it with the other hand, and it lights
		one('checkRemote', 3.4, [
			[0.3, { look: [-0.1, -0.6], L: [8, 74, -34], head: 4, hip: [-4, -5, 0.6] }],
			[0.62, P({ hip: [-10, -8, 1.8], bend: [2, 3], gird: -0.2, head: 9, look: [-0.12, -0.8], turn: [-0.9, -0.6], L: [12, 108, -54], R: [10, -66, -6], tail: -6 })],
			[0.95, { R: [2, -82, 4] }],
			[1.1, { R: [-8, -92, -16], L: [10, 102, -46], head: 11 }],
			[1.28, { R: [4, -80, 6], L: [12, 109, -54] }],
			[1.44, { R: [-8, -93, -16], L: [10, 101, -45], head: 11 }],
			[1.66, { R: [8, -70, 0], L: [14, 112, -56], head: 5, look: [-0.12, -0.3] }],
			[1.95, P({ hip: [-4, 6, 0.8], bend: [0, 3], head: -3, look: [0, 0.4], turn: [-0.4, 0.4], L: [36, 124, -48], R: [44, 34, 10], tail: 12 })],
			[2.5, { L: [30, 114, -44], hip: [-3, -4, 0.6], head: 1, look: [0, 0] }],
			[2.95, { L: [10, 48, 4], R: [34, 20, 0] }],
		], { eyes: [[0, null], [0.2, 'blink'], [0.3, null], [1.78, 'grin'], [2.7, null]], mouth: [[0, null], [1.8, 'grin'], [2.8, null]], lights: { lightL: flash([1.12, 0.02, 0.4], [1.47, 0.02, 0.4], [1.8, 0.4], [2.35, 0.12]), signalL: flash([1.86, 0.3]) } });
		// knock, knock on the glass
		one('tapHelmet', 2.5, [
			[0.2, { hip: [4, -7, -0.6], R: [30, 40, 0], look: [0.6, 0.2] }],
			[0.52, P({ hip: [9, -4, -1.4], bend: [-1, -2], gird: 0.4, head: -4, look: [1, 0.3], turn: [0.8, 0.2], R: [86, 176, 14], L: [8, 36, 2], tail: 6 })],
			[0.68, { R: [84, 190, 44], head: -1 }], [0.82, { R: [86, 178, 10], head: -4 }], [0.98, { R: [84, 190, 44], head: -1 }], [1.12, { R: [86, 176, 8], head: -4 }],
			[1.45, { R: [82, 168, 4], look: [1, 0.2], head: -5 }],
			[1.68, { look: [0, 0], turn: [-0.3, 0], head: 4, R: [70, 120, -8], hip: [-5, -6, 0.8] }],
			[2.05, { R: [38, 30, -8] }],
		], { eyes: [[0, null], [0.4, 'blink'], [0.5, null], [0.68, 'blink'], [0.76, null], [0.98, 'blink'], [1.06, null], [1.6, 'blink'], [1.7, null]], mouth: [[0, null], [1.65, 'laugh_settle'], [2.3, null]] });
		// fist on the hip, chest out, the cape does the rest
		one('heroPose', 3, [
			[0.24, P({ hip: [16, -24, -3], bend: [-4, -9], gird: -0.7, head: 6, look: [0, -0.3], R: [6, -40, -16], L: [-6, 24, 18], tail: -10 })],
			[0.5, P({ hip: [-10, 6, 1.4], bend: [2, 9], gird: 0.8, head: -6, look: [0, 0.8], turn: [-0.3, 0.9], R: HIPS, L: [88, 122, -44], fL: [-24, 0, 0], tail: 20 })],
			[0.8, { hip: [-12, -8, 1.6], bend: [2, 6], L: [80, 114, -44], head: -2 }],
			[1.5, { hip: [-11, -4, 1.4], bend: [2, 8], L: [83, 118, -44], head: -5, look: [0, 0.6] }],
			[1.75, { look: [0.7, 0.2], head: -3 }],
			[2.15, { look: [0, 0.2], L: [80, 112, -42], head: 1 }],
			[2.42, { L: [38, 70, -12], R: [44, -10, -6], hip: [-4, -10, 0.4], bend: [0, 0], fL: [-14, 12, 0] }],
			[2.6, { fL: [0, 0, 0] }],
		], { eyes: [[0, null], [0.34, 'blink'], [0.44, null], [2.05, 'laugh_rising'], [2.3, null]], mouth: [[0, null], [0.44, 'laugh_settle'], [1.9, 'grin'], [2.6, null]], lights: { lightL: flash([0.52, 0.2]), signalL: flash([0.56, 0.4]) } });
		// one small step: he pushes off, and gravity takes its time
		one('floaty', 3.6, [
			[0.26, P({ hip: [0, -36, 0], bend: [0, -7], head: 6, look: [0, 0.2], R: [10, -16, -12], L: [-2, 20, 12], tail: -10 })],
			[0.56, P({ hip: [0, 8, 0], bend: [0, 3], head: -4, look: [0, 0.9], R: [76, 96, -14], L: [58, 96, -30], fL: [6, 14, 18], fR: [-6, 6, -18], tail: 14 })],
			[1.2, P({ hip: [6, 2, 4], bend: [3, 4], head: -4, look: [0.6, 0.6], R: [112, 138, 18], L: [82, 130, -40], fL: [30, 44, -10], fR: [-4, 14, -14], mr: -5, tail: 10 })],
			[1.95, P({ hip: [-6, 0, -4], bend: [-3, -4], head: 5, look: [0, 0.4], R: [92, 104, -12], L: [98, 150, -34], fL: [4, 10, 14], fR: [-26, 40, 8], mr: 5, tail: -12 })],
			[2.6, P({ hip: [0, -4, 0], bend: [0, 0], head: 6, look: [0, -0.6], R: [80, 84, -20], L: [60, 90, -20], fL: [0, 0, 6], fR: [0, 0, -6], mr: 0 })],
			[2.86, { hip: [0, -26, 0], bend: [0, -5], head: 8, R: [54, 40, -10], L: [28, 56, 0], fL: [0, 0, 0], fR: [0, 0, 0] }],
			[3.15, { hip: [0, 2, 0], bend: [0, 1], head: 0, look: [0, 0.2], R: [36, 24, 0], L: [8, 38, 0] }],
		], { add: { my: (t) => 118 * Math.sin(Math.PI * smooth((t - 0.38) / 4.6) * 0 + Math.PI * Math.min(1, Math.max(0, (t - 0.38) / 2.36))) ** 0.8 }, eyes: [[0, null], [0.5, 'shock'], [0.95, 'grin'], [2.3, null], [2.86, 'blink'], [2.98, null]], mouth: [[0, null], [0.46, 'shock'], [0.95, 'grin'], [3.2, null]], lights: { lightL: flash([0.5, 0.1]) } });
		// thumb over the shoulder at the cape, a swing of the hips, and it flies
		one('capeSwirl', 2.2, [
			[0.24, P({ hip: [26, -16, -4], bend: [-5, -9], gird: -1, head: -4, look: [0.8, 0], turn: [0.9, 0], R: [70, 84, 10], L: [-8, 6, 16], heels: [18, 0], tail: 18 })],
			[0.52, P({ hip: [-28, -10, 4.6], bend: [6, 12], gird: 1, head: 6, look: [0, 0.1], turn: [-0.9, 0], R: [12, -60, -24], L: [40, 80, -30], heels: [0, 20], tail: -24 })],
			[0.86, P({ hip: [20, -8, -3], bend: [-4, -8], gird: -0.8, head: -3, look: [0.4, 0.2], R: [84, 104, 26], L: [6, 30, 6], heels: [12, 0], tail: 20 })],
			[1.2, P({ hip: [-10, -4, 1.6], bend: [2, 5], gird: 0.4, head: 3, look: [0, 0.1], R: HIPS, L: [16, 48, -8], tail: -8 })],
			[1.7, { hip: [-9, -5, 1.4], R: HIPS, head: 4 }],
			[1.94, { R: [42, 0, -6], hip: [0, -4, 0] }],
		], { eyes: blinks(0.4, 1.6), mouth: [[0, null], [0.5, 'laugh_settle'], [1.9, null]] });
	} else {
		one('wave', 2.4, [
			[0.16, { hip: [6, -9, -0.8], R: [20, 6, -10], look: [0, 0.1] }],
			[0.42, P({ hip: [-10, 4, 1.4], bend: [2, 4], gird: 0.7, head: 4, look: [0, 0.2], turn: [-0.5, 0.2], R: [104, 164, 0], L: [l0[0] + 8, l0[1] + 8, 6], heels: [0, 10], tail: 10 })],
			[0.64, { R: [108, 192, 24], hip: [-7, -4, 1] }], [0.86, { R: [102, 150, -18], hip: [-11, 1, 1.5] }], [1.08, { R: [108, 192, 24], hip: [-7, -4, 1] }], [1.3, { R: [102, 150, -18], hip: [-11, 1, 1.5] }], [1.52, { R: [106, 184, 18], hip: [-8, -3, 1] }],
			[1.86, { R: [56, 60, -20], hip: [0, -7, 0], heels: [0, 0], bend: [0, 0] }],
		], { eyes: [[0, null], [0.5, 'laugh_rising'], [1.1, 'grin'], [1.8, null]], mouth: [[0, null], [0.36, 'grin'], [2.0, null]] });
		// what was that light? he scratches under the pot
		one('scratchHead', 3, [
			[0.24, { look: [0.6, 0.6], R: [36, 50, 0], hip: [5, -5, -0.8] }],
			[0.6, P({ hip: [12, -6, -2], bend: [-2, -3], gird: 0.5, head: -8, look: [0.9, 0.8], turn: [0.6, 0.4], R: [102, 200, 30], L: [l0[0] - 4, l0[1] - 14, 8], pot: [6, 5], tail: 8 })],
			...[0, 1, 2, 3].map((i) => [0.78 + i * 0.17, { R: [i % 2 ? 100 : 105, i % 2 ? 196 : 206, i % 2 ? 14 : 40], pot: [i % 2 ? 5 : 9, i % 2 ? 3 : 8] }]),
			[1.7, { look: [0.1, 1], turn: [-0.3, 0.7], head: -4, R: [102, 200, 26], pot: [6, 5] }],
			[2.2, { look: [0, 0], turn: [0, 0], head: 3, R: [80, 130, -14], pot: [0, -2] }],
			[2.56, { R: [36, 30, -6], hip: [0, -4, 0], pot: [0, 0] }],
		], { eyes: blinks(0.5, 1.6, 2.2), mouth: [[0, null], [1.72, 'shock'], [2.1, null]] });
		// the pot slides down over his eyes; he pushes it back up
		one('potSlip', 2.9, [
			[0.2, { hip: [0, -14, 0], head: 6, bend: [0, -3] }],
			[0.42, P({ hip: [-4, -6, 0.6], bend: [1, 2], head: 9, look: [0, 0], R: [r0[0] + 18, r0[1] + 26, 12], L: [l0[0] + 12, l0[1] + 6, 0], pot: [-36, 7], tail: 10 })],
			[0.62, { pot: [-33, 6] }],
			[0.86, { hip: [8, -9, -1], head: -5, turn: [0.8, -0.2], pot: [-35, 4] }],
			[1.14, { hip: [-8, -9, 1], head: 5, turn: [-0.8, -0.2], pot: [-34, 8], R: [40, 50, 0] }],
			[1.46, P({ hip: [6, -10, -0.8], bend: [-1, -3], gird: 0.4, head: 1, turn: [0, -0.2], R: [98, 190, 16], L: [l0[0] + 6, l0[1] + 6, 0], pot: [-34, 6] })],
			[1.66, { hip: [4, 6, -0.6], bend: [0, 2], R: [112, 206, 26], pot: [9, -5], head: -5, look: [0, 0.4], turn: [0, 0.4] }],
			[1.9, { pot: [0, 2], hip: [2, -4, 0] }],
			[2.2, { R: [70, 110, -14], look: [0, 0], head: 3, pot: [0, 0] }],
			[2.5, { R: [34, 26, -4] }],
		], { eyes: [[0, null], [0.36, 'blink'], [1.72, 'shock'], [2.2, 'blink'], [2.3, null]], mouth: [[0, null], [0.4, 'shock'], [0.9, null], [1.7, 'grin'], [2.6, null]] });
		// torch up: he goes over the sky with it, corner to corner
		one('skySearch', 3.4, [
			[0.2, { hip: [6, -10, -1], L: [l0[0] - 6, l0[1] - 10, 0], look: [0, -0.2] }],
			[0.55, P({ hip: [-12, 2, 1.6], bend: [2, 4], gird: -0.4, head: 0, look: [0, 1], turn: [-0.5, 1], L: [108, 134, 6], R: [44, 50, 8], heels: [0, 8], tail: 10 })],
			[1.1, { L: [100, 120, -4], hip: [-15, -5, 2], head: 3 }],
			[1.7, P({ hip: [12, 1, -1.8], bend: [-2, -4], gird: -0.4, head: -6, look: [0.9, 1], turn: [0.7, 1], L: [122, 172, 22], R: [52, 64, 12], heels: [8, 0], tail: -8 })],
			[2.3, { L: [116, 164, 14], hip: [13, -4, -1.8], look: [0.8, 0.9] }],
			[2.75, { L: [58, 92, 0], look: [0, 0.2], hip: [0, -7, 0], bend: [0, 0], R: [34, 26, 0], heels: [0, 0] }],
		], { eyes: blinks(0.4, 1.3, 2.6), mouth: [[0, null], [0.7, 'shock'], [1.2, null], [2.0, 'laugh_settle'], [3.0, null]], lights: { lightL: (t) => env(t, 0.4, 2.6) * 0.9 } });
		one('shiver', 2, [
			[0.2, P({ hip: [4, -16, -0.8], bend: [-1, -6], gird: 0, head: 4, look: [0.5, 0], R: [6, -96, -20], L: [2, 20, 4], heels: [6, 6], tail: 10 })],
			[1.3, { hip: [2, -18, 0], bend: [-1, -7], R: [4, -98, -20], L: [0, 18, 4], heels: [6, 6], look: [0, 0.2], head: 3 }],
			[1.6, { hip: [0, -4, 0], R: [30, 10, -6], heels: [0, 0], bend: [0, 0] }],
		], { add: { hipx: (t) => 2.6 * env(t, 0.25, 1.25) * Math.sin(TAU * 8 * t), head: (t) => 2.6 * env(t, 0.25, 1.25) * Math.sin(TAU * 8 * t + 1.4), Lf: (t) => 5 * env(t, 0.25, 1.25) * Math.sin(TAU * 8 * t + 2) }, snap: 0.55, eyes: [[0, null], [0.2, 'shock'], [1.35, 'blink'], [1.45, null]], mouth: [[0, null], [0.2, 'grin'], [1.4, null]] });
		// the net comes round and he hops after it
		one('netSwing', 2.3, [
			[0.24, P({ hip: [22, -18, -3.6], bend: [-5, -9], gird: -0.8, head: -2, look: [0, 0.7], turn: [0.3, 0.6], R: [110, 178, 20], L: [l0[0] - 4, l0[1] - 10, 0], net: 7, tail: 14 })],
			[0.5, P({ hip: [-24, 10, 4], bend: [6, 11], gird: 1, head: 5, look: [0, 0.6], turn: [-0.8, 0.5], R: [124, 214, 40], L: [48, 70, 10], fR: [-10, 20, 16], net: -8, tail: -20 })],
			[0.86, { hip: [-24, -18, 3.6], bend: [6, 9], fR: [-10, 0, 0], net: -4, look: [0, -0.3], head: 9 }],
			[1.2, { hip: [-20, -10, 3], look: [0, -0.4], head: 10, net: 2, R: [96, 180, 16] }],
			[1.6, P({ hip: [2, -8, 0], bend: [0, -1], fR: [-6, 8, 0], R: [58, 60, -16], look: [0.4, 0], net: 0 })],
			[1.76, { fR: [0, 0, 0] }],
			[1.95, { head: -3, look: [0, 0] }],
		], { ...hop(0.36, 0.72, 40), snap: 0.88, eyes: [[0, null], [0.4, 'grin'], [0.95, 'shock'], [1.4, 'blink'], [1.5, null]], mouth: [[0, null], [0.4, 'laugh_inhale'], [0.9, null], [1.0, 'shock'], [1.5, null]] });
	}

	// ── the layer over everything (track 1): breath, and the tail's own mind ───
	out.flutter = { flutter: true };
	return out;
}

/** breath and tail, 6.4 s, on bones no act touches */
export function flutter(rest, mg) {
	const T = 6.4, N = 192, ts = Array.from({ length: N + 1 }, (_, i) => (i / N) * T);
	const br = (t, p = 0) => Math.sin((TAU * t) / 3.2 - p);
	const curl = (t, i) => 1.2 * Math.sin((TAU * t) / T - i * 0.7) - 3 * hump(t, 2.6 + i * 0.09, 1.5) + 1.5 * hump(t, 3.9 + i * 0.09, 1.1);
	const b = { breath: { translatey: ts.map((t) => 2.2 * br(t)), scalex: ts.map((t) => 1 + 0.02 * br(t)), scaley: ts.map((t) => 1 + 0.012 * br(t)) }, chest: { translatey: ts.map((t) => 1.7 * br(t, 0.2)) } };
	for (let i = 4; i <= 7; i++) b['tail' + i] = { rotate: ts.map((t) => curl(t, i - 4)) };
	return { T, ts, b };
}
