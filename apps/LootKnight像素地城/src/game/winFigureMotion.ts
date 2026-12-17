/**
 * The big-win figures (BIG = the fox, SUPER = the butcher, MEGA / MAX = the
 * boss) as living stills: self-check 2026-11-17 H25 found them motionless for
 * the whole of a level (0.0-0.5 % of their pixels changing in 8 frames, only
 * the koban shower moving), which reviewers file as "poor animations".
 *
 * Each figure is ONE drawing, warped on a mesh (WinFigure.svelte): no cut
 * parts, so nothing can come apart, show a seam or leave a fragment (house
 * rule: no residual / detached parts). The warp is a smooth field over the
 * picture, zero at the soles, so the feet stay planted:
 *
 *   sway      the whole figure leans from the ankles, more the higher up
 *   breath    above the waist the body lifts and the chest widens a little
 *   head      the head drifts against the body, a beat behind it
 *   extras    fox: the trailing hem and the hanging sleeve follow the sway;
 *             butcher: a slow belly-laugh bob in bursts, head back;
 *             boss: a slow heavy nod (the glare settles)
 *
 * plus a slow push-in (WinFigure: 1 -> PUSH over PUSH_S from each level's
 * start, scaled from the soles, never smaller than the drawn size).
 *
 * All periods are 1.2 s or longer and every term is a sine, so nothing reads
 * as a shake. Amplitudes are fractions of the picture's height (dx too, so a
 * narrow and a wide figure lean alike), measured on the 1400 px art: 0.005 is
 * 7 art px, ~4 screen px at 1440x900.
 *
 * Heights are h = 1 - v (0 at the soles, 1 at the top of the picture);
 * anatomy marks were read off people/{fox,butcher,boss}.png.
 *
 * No imports: plain functions of (t, u, v).
 */

export type WinFigureKind = 'fox' | 'butcher' | 'boss';

type Rig = {
	/** heights (0 = soles, 1 = top of the picture) */
	waist: number;
	chest: number;
	neck: number;
	/** horizontal centre of the torso, 0..1 of the width */
	torsoU: number;
	sway: { a: number; period: number; phase: number };
	breath: { lift: number; widen: number; period: number };
	head: { a: number; period: number; phase: number };
};

const RIGS: Record<WinFigureKind, Rig> = {
	// the fox: a slow, graceful S-sway; light breath; head a beat behind
	fox: {
		waist: 0.58,
		chest: 0.72,
		neck: 0.8,
		torsoU: 0.45,
		sway: { a: 0.0065, period: 4.6, phase: 0 },
		breath: { lift: 0.0045, widen: 0.012, period: 3.4 },
		head: { a: 0.004, period: 4.6, phase: -0.9 },
	},
	// the butcher: heavy chest, a broad rocking stance
	butcher: {
		waist: 0.56,
		chest: 0.74,
		neck: 0.82,
		torsoU: 0.52,
		sway: { a: 0.0045, period: 3.8, phase: 0.6 },
		breath: { lift: 0.0055, widen: 0.016, period: 3.0 },
		head: { a: 0.0045, period: 3.8, phase: -1.1 },
	},
	// the boss: arms folded, barely moving — weight, not play
	boss: {
		waist: 0.55,
		chest: 0.7,
		neck: 0.82,
		torsoU: 0.5,
		sway: { a: 0.003, period: 5.6, phase: 0.3 },
		breath: { lift: 0.005, widen: 0.014, period: 4.2 },
		head: { a: 0.0025, period: 5.6, phase: -1.0 },
	},
};

/** push-in over the level: the figure grows this much from its soles */
export const PUSH = 0.035;
export const PUSH_S = 4.5;

const TAU = Math.PI * 2;
const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);
/** smoothstep from a to b (a > b runs the other way) */
const ramp = (a: number, b: number, x: number) => {
	const t = clamp01((x - a) / (b - a));
	return t * t * (3 - 2 * t);
};
/** a soft bump around c with half-width w */
const bump = (c: number, w: number, x: number) => {
	const d = (x - c) / w;
	return d <= -1 || d >= 1 ? 0 : (1 - d * d) ** 2;
};

/** push-in scale at t seconds into a level: eased 1 -> 1 + PUSH */
export const pushAt = (t: number) => {
	const p = clamp01(t / PUSH_S);
	return 1 + PUSH * (0.5 - 0.5 * Math.cos(Math.PI * p));
};

/**
 * Offset of the picture point (u, v) (0..1, v down) at t seconds, as fractions
 * of the picture's HEIGHT for both axes.
 */
export const warpAt = (kind: WinFigureKind, t: number, u: number, v: number): [number, number] => {
	const r = RIGS[kind];
	const h = 1 - v;
	let dx = 0;
	let dy = 0;

	// lean from the ankles
	const sway = Math.sin((TAU * t) / r.sway.period + r.sway.phase);
	dx += r.sway.a * sway * h ** 1.5;

	// breath: 0..1, the body above the waist lifts, the chest widens
	const breath = 0.5 - 0.5 * Math.cos((TAU * t) / r.breath.period);
	dy -= r.breath.lift * breath * ramp(r.waist, r.chest, h);
	dx += (u - r.torsoU) * r.breath.widen * breath * bump(r.chest, 0.1, h) * 0.5;

	// the head drifts against the body, a beat late
	const above = ramp(r.neck - 0.02, r.neck + 0.08, h) * (0.4 + 0.6 * clamp01((h - r.neck) / (1 - r.neck)));
	dx += r.head.a * Math.sin((TAU * t) / r.head.period + r.head.phase) * above;

	if (kind === 'fox') {
		// the trailing hem (bottom right of the picture) and the hanging sleeve
		// (left edge, mid height) follow the sway, later and softer
		const late = Math.sin((TAU * t) / r.sway.period + r.sway.phase - 1.2);
		dx += 0.009 * late * ramp(0.6, 0.98, u) * ramp(0.68, 0.94, v);
		dx += 0.0035 * late * ramp(0.24, 0.02, u) * bump(0.52, 0.2, v);
	} else if (kind === 'butcher') {
		// belly laugh: bursts of a slow bob (1.6 Hz, smooth) every ~2.8 s,
		// the head tipping back with it
		const env = ramp(0.35, 0.9, 0.5 + 0.5 * Math.sin((TAU * t) / 2.8));
		const bob = env * (0.5 - 0.5 * Math.cos(TAU * 1.6 * t));
		dy -= 0.004 * bob * ramp(r.waist, r.chest + 0.04, h);
		dx -= 0.003 * bob * above;
	} else {
		// the boss: a slow nod down and back up
		const nod = 0.5 - 0.5 * Math.cos((TAU * t) / 4.8 + 0.7);
		dy += 0.0035 * nod * above;
	}
	return [dx, dy];
};
