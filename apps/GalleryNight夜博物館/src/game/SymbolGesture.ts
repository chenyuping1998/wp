/**
 * Part motion for the layered (framed) symbols — 2026-11-22 rewrite.
 *
 * The frame never moves; the plate never moves; what moves is what is cut out
 * on top of them (a chain, a bandana knot, a hammer, harp strings, a sail, the
 * closed-eye layer, a glyph). Shared by the three Wild Alchemy reskins; `theme`
 * picks the choreography.
 *
 * Two entry points:
 *   symbolGesture      the win act, t in ms over the 970ms HOLD (symbolWinMotion)
 *   symbolIdleGesture  a settled-board act, u in 0..1 over that symbol's act
 *                      window from symbolIdleMotion's schedule
 *
 * What the previous version did: every symbol of every theme ran one 970ms
 * gesture at ~2 degrees and ~2% shear, and nothing at all on a settled board
 * (framed art skips the whole-sprite idle so the frame does not wobble). The
 * rules below come from skill slot-motion-recipes §1:
 *   - three beats: anticipation dip -> push -> overshoot -> smaller second
 *     push -> settle, with the Spine-default ease (smoothstep), not cubic
 *   - follow-through by delay, not physics: a held prop starts its swing
 *     0.04-0.08 of the act after the body, soft things shear instead of rotate,
 *     the tip of a swing grows and decays
 *   - one wink/blink, short (~70ms), where there is an eye layer
 *   - idle is an order of magnitude smaller than the win, one gesture, then
 *     a long still
 * Every curve returns exactly 0 (and scale exactly 1) at both ends, so the
 * part stack is pixel-identical to the flat sprite it swaps with.
 */
export type GesturePart = { file: string; pivot: number[]; motion: string };
export type GestureRig = { parts: GesturePart[]; kind: string };
type PartPose = { rotation: number; skew: number; sx: number; sy: number; dx: number; dy: number; alpha: number };
/** the body cut-out's bend (game/symbolBody.ts BodyPose; kept import-free so the QA scripts load this file bare) */
type Body = { head: number; torso: number; lookX: number; lookY: number; nod: number; breath: number };
type Pose = { group: { rotation: number; dy: number }; parts: PartPose[]; body: Body };
type Choreo = (u: number, part: GesturePart, n: number) => Partial<PartPose>;
type GroupChoreo = (u: number, n: number) => { rotation?: number; dy?: number };

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
/** Spine's default handles [.25,0,.75,1] are within a few % of smoothstep. */
const ease = (x: number) => {
	const u = clamp01(x);
	return u * u * (3 - 2 * u);
};
/** Keyframed track, eased per segment; holds the end values outside. */
const track = (u: number, pts: number[][]) => {
	if (u <= pts[0][0]) return pts[0][1];
	for (let i = 1; i < pts.length; i++) {
		const [a, x] = pts[i - 1];
		const [b, y] = pts[i];
		if (u <= b) return x + (y - x) * ease((u - a) / (b - a));
	}
	return pts[pts.length - 1][1];
};
/** The main three-beat: dip, push, overshoot, second push, settle. */
const BEAT = [[0, 0], [0.1, -0.18], [0.34, 1], [0.52, -0.22], [0.68, 0.55], [0.84, -0.06], [1, 0]];
const beat = (u: number, lag = 0) => (u < lag ? 0 : track((u - lag) / (1 - lag), BEAT));
/** Lift-and-hold: up on the first beat, held, down by the end. */
const LIFT = [[0, 0], [0.12, 0.12], [0.36, -1], [0.62, -0.85], [0.86, -0.05], [1, 0]];
const lift = (u: number, lag = 0) => (u < lag ? 0 : track((u - lag) / (1 - lag), LIFT));
/** A decaying swing started at u0; reaches exactly 0 at u=1. */
const swing = (u: number, u0: number, cycles: number, decay = 3) => {
	if (u <= u0 || u >= 1) return 0;
	const v = (u - u0) / (1 - u0);
	return Math.sin(2 * Math.PI * cycles * v) * Math.exp(-decay * v) * (1 - v);
};
/** 0 at the ends, 1 in the middle. */
const bell = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 2);
/** A blink: the closed-eye layer up for ~70ms around u = at (window w of the act). */
const blink = (u: number, at: number, w = 0.075) => track(u, [[0, 0], [at - w * 0.4, 0], [at - w * 0.15, 1], [at + w * 0.35, 1], [at + w * 0.6, 0], [1, 0]]);
const vib = (u: number, hz: number, from: number, to: number) => {
	if (u <= from || u >= to) return 0;
	const v = (u - from) / (to - from);
	return Math.sin(2 * Math.PI * hz * v) * (1 - v) * Math.min(1, v * 8);
};

const isEyes = (p: GesturePart) => p.motion === 'eyes';
const isMover = (p: GesturePart) => p.motion !== 'none';
const sign = (n: number) => (n % 2 ? 1 : -1);

// ── win acts ─────────────────────────────────────────────────────────────────

const WIN_GROUP: Record<string, Record<string, GroupChoreo>> = {
	spray: {
		h1: (u) => ({ rotation: 0.026 * beat(u), dy: -5 * beat(u) }),
		h2: (u) => ({ rotation: -0.022 * beat(u), dy: -4 * beat(u) }),
		h3: (u) => ({ rotation: 0.012 * beat(u), dy: -3 * beat(u) }),
		// nods twice on the beat, like listening to the track in the headphones —
		// the head does the nodding since 11-23 (WIN_BODY), the picture only bounces
		h4: (u) => ({ rotation: 0.006 * beat(u), dy: -3 * beat(u) }),
	},
	gallery: {
		h1: (u) => ({ rotation: 0.02 * beat(u), dy: -4 * beat(u) }),
		h2: (u) => ({ rotation: -0.016 * beat(u), dy: -3 * beat(u) }),
		h3: (u) => ({ rotation: 0.012 * beat(u), dy: -2 * beat(u) }),
		h4: (u) => ({ rotation: -0.02 * beat(u), dy: -4 * beat(u) }), // proud lean back
	},
	fjord: {
		h1: (u) => ({ rotation: 0.02 * beat(u), dy: -4 * beat(u) }),
		h2: (u) => ({ rotation: -0.018 * beat(u), dy: -3 * beat(u) }),
		h3: (u) => ({ rotation: 0.014 * beat(u), dy: -2 * beat(u) }),
		// the recoil of the two strikes
		h4: (u) => ({ rotation: 0.012 * beat(u), dy: 3 * track(u, [[0, 0], [0.42, 0], [0.46, 1], [0.56, 0], [0.72, 0], [0.75, 0.6], [0.84, 0], [1, 0]]) }),
		s: (u) => ({ rotation: 0.03 * swing(u, 0.08, 1.5, 2.2), dy: -4 * beat(u) }), // the ship rocks
	},
};

const WIN: Record<string, Record<string, Choreo>> = {
	spray: {
		// gold chain: hangs from the neck, swings late and keeps going
		h1: (u, p) => (isMover(p) ? { rotation: 0.09 * beat(u, 0.06) + 0.07 * swing(u, 0.34, 2, 2.6) } : {}),
		// bandana knot tails flick in the wind
		h2: (u, p) => (isMover(p) ? { skew: 0.1 * beat(u, 0.08) + 0.06 * swing(u, 0.3, 3, 2.4), rotation: 0.03 * beat(u, 0.1) } : {}),
		// shows the tablet: lifts it, tips it to the viewer, puts it back
		h3: (u, p) => (isMover(p) ? { dy: 11 * lift(u, 0.04), rotation: -0.055 * beat(u, 0.05), sx: 1 + 0.03 * bell(u) } : {}),
		// headphones bounce on the nods (back and front are one object)
		h4: (u, p) => (isMover(p) ? { dy: -4 * track(u, [[0, 0], [0.18, 1], [0.3, -0.3], [0.52, 1], [0.64, -0.3], [0.84, 0], [1, 0]]), rotation: 0.05 * beat(u, 0.05) } : {}),
	},
	gallery: {
		h1: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.28) } : isMover(p) ? { skew: 0.07 * beat(u, 0.08) + 0.04 * swing(u, 0.36, 2, 3), sy: 1 + 0.02 * beat(u, 0.08) } : {}),
		// lifts the rose to her face and closes her eyes for it
		h2: (u, p) => (isEyes(p) ? { alpha: track(u, [[0, 0], [0.36, 0], [0.4, 1], [0.6, 1], [0.66, 0], [1, 0]]) } : isMover(p) ? { rotation: 0.12 * lift(u, 0.04), dy: 8 * lift(u, 0.04) } : {}),
		// reads: the book lifts, a small page-turn rock
		h3: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.3) } : isMover(p) ? { dy: 6 * lift(u, 0.05), rotation: 0.05 * swing(u, 0.4, 2, 2.5) } : {}),
		// chest out: the epaulettes rise and spread
		h4: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.72) } : isMover(p) ? { sx: 1 + 0.035 * beat(u, 0.03), sy: 1 + 0.03 * beat(u, 0.05), dy: -3 * beat(u, 0.03) } : {}),
	},
	fjord: {
		// fur collar in the sea wind
		h1: (u, p) => (isMover(p) ? { skew: 0.08 * beat(u, 0.08) + 0.05 * swing(u, 0.32, 3, 2.5), sy: 1 + 0.015 * beat(u, 0.08) } : {}),
		// raises what she holds, as an offering
		h2: (u, p) => (isMover(p) ? { rotation: -0.08 * beat(u, 0.05), dy: 9 * lift(u, 0.05) } : {}),
		// two strums: the strings shiver and decay
		h3: (u, p) => (isMover(p) ? { skew: 0.05 * (vib(u, 7, 0.26, 0.62) + 0.7 * vib(u, 7, 0.64, 0.98)), sx: 1 + 0.012 * bell(u) } : {}),
		// raises the hammer and strikes twice (head up = clockwise about the grip)
		h4: (u, p) => (isMover(p) ? { rotation: track(u, [[0, 0], [0.12, 0.06], [0.34, 0.26], [0.44, -0.13], [0.52, -0.04], [0.62, 0.17], [0.74, -0.09], [0.84, -0.01], [1, 0]]) } : {}), // 0.26 keeps the head off his ear
		// the sail fills
		s: (u, p) => (p.motion === 'sail' ? { sx: 1 + 0.07 * beat(u, 0.06), skew: 0.05 * swing(u, 0.2, 2, 2.5) } : {}),
	},
};

const winDefault = (theme: string, id: string, u: number, p: GesturePart, n: number): Partial<PartPose> => {
	if (p.motion === 'glyph') {
		// the low icons pop with an overshoot and settle; spray's paint glyphs
		// also stretch down like a fresh drip, fjord's carved runes stay rigid
		const s = 0.13 * beat(u);
		const drip = theme === 'spray' ? 0.05 * beat(u, 0.12) : 0;
		const tilt = theme === 'fjord' ? 0 : sign(n) * 0.07 * swing(u, 0.18, 2, 2.6);
		return { sx: 1 + s, sy: 1 + s + drip, rotation: tilt };
	}
	if (p.motion === 'awake') {
		// the WILD figure draws itself up
		return { sx: 1 + 0.02 * beat(u), sy: 1 + 0.045 * beat(u), dy: -6 * beat(u), skew: 0.015 * swing(u, 0.3, 2, 3) };
	}
	if (p.motion === 'train') {
		// pulls in, rocks, settles; a rumble while it moves
		return { dx: 16 * track(u, [[0, 0], [0.12, -0.25], [0.4, 1], [0.62, -0.38], [0.8, 0.18], [1, 0]]), dy: -2 * beat(u) + 0.9 * vib(u, 18, 0.1, 0.75) };
	}
	if (p.motion === 'building') return { dy: -4 * beat(u), sy: 1 + 0.03 * beat(u) };
	if (p.motion === 'sail') return { sx: 1 + 0.06 * beat(u, 0.06), skew: 0.04 * swing(u, 0.2, 2, 2.5) };
	if (isEyes(p)) return { alpha: blink(u, 0.28) };
	if (p.motion === 'cloth') return { skew: 0.06 * beat(u, 0.08) };
	if (p.motion === 'prop') return { rotation: 0.06 * beat(u, 0.06) };
	return {};
};

// ── idle acts (an order of magnitude smaller, one gesture each) ──────────────

const IDLE: Record<string, Record<string, Choreo>> = {
	spray: {
		h1: (u, p) => (isMover(p) ? { rotation: 0.045 * swing(u, 0, 2, 2.2) } : {}), // the chain swings once
		h2: (u, p) => (isMover(p) ? { skew: 0.05 * swing(u, 0, 2.5, 2.2) } : {}), // a gust in the knot
		h3: (u, p) => (isMover(p) ? { dy: -3 * bell(u), rotation: -0.025 * bell(u) } : {}), // shifts the tablet
		h4: (u, p) => (isMover(p) ? { dy: -2.5 * track(u, [[0, 0], [0.2, 1], [0.4, 0], [0.6, 1], [0.8, 0], [1, 0]]) } : {}), // two nods
		s: (u, p) => (p.motion === 'train' ? { dx: 5 * bell(u), dy: 0.6 * vib(u, 12, 0, 1) } : {}),
	},
	gallery: {
		h1: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.47, 0.12) } : isMover(p) ? { skew: 0.1 * lift(u, 0.08) + 0.045 * swing(u, 0.42, 2), rotation: -0.06 * lift(u, 0.12) } : {}),
		h2: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.6, 0.16) } : isMover(p) ? { rotation: 0.095 * lift(u, 0.04), dy: -9 * lift(u, 0.04) } : {}),
		h3: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.39, 0.12) } : isMover(p) ? { dy: -7 * lift(u, 0.1), rotation: 0.075 * swing(u, 0.18, 1.5, 1.2) } : {}),
		h4: (u, p) => (isEyes(p) ? { alpha: blink(u, 0.55, 0.12) } : isMover(p) ? { sx: 1 + 0.04 * lift(u, 0.08), sy: 1 + 0.03 * lift(u, 0.1), dy: -5 * lift(u, 0.08) } : {}),
		w: (u, p) => p.motion === 'awake' ? { sy: 1 + 0.041 * lift(u, 0.07), dy: -10 * lift(u, 0.08) }
			: isEyes(p) ? { alpha: blink(u, 0.5, 0.12) } : {},
		l1: (u) => ({ rotation: 0.095 * bell(u) - 0.06 * lift(u, 0.45), dy: -11 * bell(u) }),
		l2: (u) => ({ sx: 1 + 0.095 * lift(u, 0.06), sy: 1 - 0.055 * lift(u, 0.06) }),
		l3: (u) => ({ rotation: -0.12 * lift(u, 0.07), dx: 13 * lift(u, 0.09), sy: 1 + 0.035 * bell(u) }),
		l4: (u) => ({ dy: -19 * lift(u, 0.16), sx: 1 - 0.045 * lift(u, 0.12), sy: 1 + 0.08 * lift(u, 0.14) }),
		s: (u, p) => (p.motion === 'building' ? { dy: -10 * lift(u, 0.14), sy: 1 + 0.048 * lift(u, 0.12), rotation: 0.035 * swing(u, 0.08, 1.5, 1.5) } : {}),
	},
	fjord: {
		h1: (u, p) => (isMover(p) ? { skew: 0.035 * swing(u, 0, 2, 2.2) } : {}),
		h2: (u, p) => (isMover(p) ? { rotation: -0.035 * bell(u), dy: 2.5 * bell(u) } : {}),
		h3: (u, p) => (isMover(p) ? { skew: 0.03 * vib(u, 6, 0.1, 0.9) } : {}), // a stray pluck
		h4: (u, p) => (isMover(p) ? { rotation: track(u, [[0, 0], [0.35, 0.09], [0.5, -0.035], [0.62, 0], [1, 0]]) } : {}), // a light tap
		s: (u, p) => (p.motion === 'sail' ? { skew: 0.03 * swing(u, 0, 1.5, 2), sx: 1 + 0.02 * bell(u) } : {}),
	},
};

const idleDefault = (theme: string, u: number, p: GesturePart): Partial<PartPose> => {
	if (p.motion === 'glyph') return { sx: 1 + 0.035 * bell(u), sy: 1 + 0.035 * bell(u) + (theme === 'spray' ? 0.015 * bell(u) : 0) };
	if (p.motion === 'awake') return { sy: 1 + 0.02 * bell(u), dy: -2 * bell(u) };
	if (isEyes(p)) return { alpha: blink(u, 0.5, 0.12) };
	return {};
};

// ── landing (the 240 ms after a reel stops, every symbol of every spin) ───────
//
// Framed art skips the whole-sprite landing squash (it would bend the frame),
// so a settled board used to land dead still. Now the cut-out parts take the
// impact instead: a held prop sinks and rebounds, a glyph squashes, cloth
// flicks, the train brakes. Short and small: it is seen on every spin.
const SETTLE = [[0, 0], [0.28, 1], [0.58, -0.4], [0.84, 0.12], [1, 0]];
const settle = (u: number) => track(u, SETTLE);
const landPart = (theme: string, u: number, p: GesturePart, n: number): Partial<PartPose> => {
	switch (p.motion) {
		case 'prop':
			return { dy: 5 * settle(u), rotation: sign(n) * 0.04 * swing(u, 0.15, 1.5, 2) };
		case 'cloth':
			return { skew: 0.05 * swing(u, 0.1, 1.5, 2), sy: 1 - 0.02 * settle(u) };
		case 'glyph': {
			const k = settle(u);
			return { sx: 1 + 0.07 * k, sy: 1 - 0.09 * k + (theme === 'spray' ? 0.03 * Math.max(0, -k) : 0) };
		}
		case 'awake':
			return { sy: 1 - 0.03 * settle(u), dy: 2 * settle(u) };
		case 'train':
			return { dx: -6 * settle(u) };
		case 'building':
			return { sy: 1 - 0.025 * settle(u) };
		case 'sail':
			return { sx: 1 + 0.04 * settle(u), skew: 0.03 * swing(u, 0.1, 1.5, 2) };
		default:
			return {};
	}
};

// ── the body (2026-11-23) ────────────────────────────────────────────────────
//
// The person on a high / WILD card now bends (game/symbolBody.ts): the torso
// leans first, the head follows a beat later and lifts its chin on the push,
// the chest fills. One personal act per card on top of that; the props above
// keep their own acts and ride the body where they sit on it. Radians for
// head/torso (+ = clockwise), px for look/nod (y down), fraction for breath.
const BODY_REST: Body = { head: 0, torso: 0, lookX: 0, lookY: 0, nod: 0, breath: 0 };
type BodyChoreo = (u: number, n: number) => Partial<Body>;
const winBody = (u: number, tilt = 1): Partial<Body> => ({
	torso: 0.016 * tilt * beat(u),
	head: 0.045 * tilt * beat(u, 0.06),
	nod: -4 * beat(u, 0.05),
	lookY: -8 * lift(u, 0.04),
	breath: 0.012 * Math.max(0, beat(u, 0.02)),
});
/** two nods on the music, the head leading the headphones */
const NODS = [[0, 0], [0.14, 1], [0.28, -0.35], [0.48, 1], [0.62, -0.35], [0.82, 0.15], [1, 0]];
const STRIKES = [[0, 0], [0.42, 0], [0.46, 1], [0.56, 0], [0.72, 0], [0.75, 0.6], [0.84, 0], [1, 0]];

const WIN_BODY: Record<string, Record<string, BodyChoreo>> = {
	spray: {
		h1: (u) => ({ ...winBody(u), lookY: -10 * lift(u, 0.04) }), // chin up, cocky
		h2: (u) => ({ ...winBody(u), lookX: -6 * lift(u, 0.1) }), // a glance out of the card
		// looks down at the tablet, then up, pleased
		h3: (u) => ({ ...winBody(u, -1), lookY: track(u, [[0, 0], [0.12, 6], [0.3, 6], [0.5, -8], [0.8, -6], [1, 0]]) }),
		h4: (u) => ({ torso: 0.01 * beat(u), head: 0.06 * track(u, NODS), nod: 4 * track(u, NODS), lookY: 5 * track(u, NODS), breath: 0.01 * Math.max(0, beat(u)) }),
	},
	gallery: {
		h1: (u) => ({ ...winBody(u, -1), lookY: -10 * lift(u, 0.04) }), // proud
		// bends to the rose and breathes it in
		h2: (u) => ({ torso: 0.01 * beat(u), head: -0.045 * lift(u, 0.06), lookY: 7 * lift(u, 0.04), breath: 0.018 * lift(u, 0.05) }),
		// down to the page, then up from it
		h3: (u) => ({ ...winBody(u, -1), lookY: track(u, [[0, 0], [0.15, 7], [0.4, 7], [0.6, -6], [0.85, -4], [1, 0]]) }),
		// chest out, chin up, leaning back
		// the head is carried up by the chest, a beat behind it
		h4: (u) => ({ torso: -0.012 * beat(u), head: -0.03 * lift(u, 0.08), lookY: -10 * lift(u, 0.03), nod: -3 * beat(u, 0.05), breath: 0.03 * lift(u, 0.03) }),
	},
	fjord: {
		h1: (u) => ({ ...winBody(u), lookY: -9 * lift(u, 0.04), lookX: 6 * lift(u, 0.1) }), // to the horizon
		// bows her head over the offering
		h2: (u) => ({ torso: 0.012 * beat(u), head: 0.04 * lift(u, 0.07), lookY: 6 * lift(u, 0.05), breath: 0.01 * lift(u, 0.03) }),
		// sways with the strums, eyes up
		h3: (u) => ({ torso: 0.008 * beat(u), head: 0.04 * swing(u, 0.2, 2, 2), lookY: -6 * lift(u, 0.06), breath: 0.012 * lift(u, 0.04) }),
		// eyes on the work, flinches on each strike
		h4: (u) => ({ torso: 0.01 * beat(u), head: 0.03 * beat(u, 0.05), nod: 3.5 * track(u, STRIKES), lookY: track(u, [[0, 0], [0.12, 5], [0.8, 5], [1, 0]]) }),
	},
};
/** the WILD statue wakes: chest fills, chin lifts, the head turns */
const wildBody: BodyChoreo = (u, n) => ({ torso: 0.012 * beat(u), head: 0.04 * sign(n) * beat(u, 0.07), nod: -3 * beat(u, 0.05), lookY: -9 * lift(u, 0.05), breath: 0.024 * lift(u, 0.03) });

const IDLE_BODY: Record<string, Record<string, BodyChoreo>> = {
	// the shoulders lead the two nods a little, the head follows (secondary motion)
	spray: { h4: (u) => ({ torso: 0.006 * track(u, [[0, 0], [0.16, 1], [0.36, 0], [0.56, 1], [0.76, 0], [1, 0]]), head: 0.02 * track(u, [[0, 0], [0.2, 1], [0.4, 0], [0.6, 1], [0.8, 0], [1, 0]]), lookY: 2 * bell(u) }) },
	gallery: {
		h1: (u) => ({ head: 0.025 * lift(u, 0.04), torso: 0.025 * bell(u), lookX: 6 * lift(u, 0.05) }),
		h2: (u) => ({ head: -0.035 * lift(u, 0.1), lookY: 7 * lift(u, 0.08), breath: 0.012 * bell(u) }),
		h3: (u) => ({ head: 0.022 * lift(u, 0.06), lookY: 9 * lift(u, 0.08), lookX: -5 * lift(u, 0.13) }),
		h4: (u) => ({ head: -0.035 * lift(u, 0.13), lookY: -7 * lift(u, 0.1), breath: 0.018 * bell(u) }),
		w: (u) => ({ torso: -0.019 * lift(u, 0.12), lookY: -11 * lift(u, 0.16), breath: 0.025 * lift(u, 0.08) }),
	},
	fjord: { h3: (u) => ({ head: 0.015 * swing(u, 0, 1, 1.5), breath: 0.006 * bell(u) }) },
};
const idleBody: BodyChoreo = (u, n) => ({ head: 0.014 * sign(n) * bell(u), lookY: -3 * bell(u), breath: 0.006 * bell(u) });

const hasBody = (rig: GestureRig) => rig.kind === 'high' || rig.kind === 'wild';
/**
 * 11-23 second pass: at the board's real size (a 96 px cell, ~0.2 screen px per
 * rig px) the first amplitudes moved a face by 1–2 screen px. Every body act is
 * scaled here, after checking the bend at these peaks on contact sheets.
 */
const BODY_GAIN = { win: 1.9, idle: 1.5, land: 1 };
const scaleBody = (b: Body, k: number): Body => ({ head: b.head * k, torso: b.torso * k, lookX: b.lookX * k, lookY: b.lookY * k, nod: b.nod * k, breath: b.breath * k });
const bodyOf = (rig: GestureRig, f: BodyChoreo | undefined, u: number, n: number, k = 1): Body => (hasBody(rig) && f ? scaleBody({ ...BODY_REST, ...f(u, n) }, k) : BODY_REST);

/** The win acts read bigger with the frame still fixed (user, 2026-11-22: the symbols themselves should move more). */
const WIN_GAIN = 1.6; // 1.3 → 1.6 on 11-23 (second pass, read at the 96 px cell)
const gain = (m: Partial<PartPose>, k: number): Partial<PartPose> => {
	const out: Partial<PartPose> = { ...m };
	if (m.rotation !== undefined) out.rotation = m.rotation * k;
	if (m.skew !== undefined) out.skew = m.skew * k;
	if (m.dx !== undefined) out.dx = m.dx * k;
	if (m.dy !== undefined) out.dy = m.dy * k;
	if (m.sx !== undefined) out.sx = 1 + (m.sx - 1) * k;
	if (m.sy !== undefined) out.sy = 1 + (m.sy - 1) * k;
	return out;
};

// ── assembly ─────────────────────────────────────────────────────────────────

const REST_PART: PartPose = { rotation: 0, skew: 0, sx: 1, sy: 1, dx: 0, dy: 0, alpha: 1 };

const build = (rig: GestureRig, u: number, n: number, partOf: (p: GesturePart) => Partial<PartPose>, group: { rotation?: number; dy?: number }, body: Body = BODY_REST): Pose => ({
	group: { rotation: group.rotation ?? 0, dy: group.dy ?? 0 },
	body,
	parts: rig.parts.map((p) => {
		const m = { ...REST_PART, ...partOf(p) };
		// the closed-eye layer is OFF at rest
		if (isEyes(p)) m.alpha = partOf(p).alpha ?? 0;
		return m;
	}),
});

const baseId = (id: string) => (id.startsWith('w_') ? 'w' : id);

export function symbolGesture(theme: string, id: string, rig: GestureRig, t: number): Pose {
	const u = clamp01(t / 970);
	const n = Number(id.at(-1)) || 1;
	const key = baseId(id);
	const part = WIN[theme]?.[key];
	const g = WIN_GROUP[theme]?.[key]?.(u, n) ?? {};
	// a card whose person bends no longer needs the whole picture to rock as much
	const group = { rotation: (g.rotation ?? 0) * WIN_GAIN * (hasBody(rig) ? 0.5 : 1), dy: (g.dy ?? 0) * WIN_GAIN };
	const body = bodyOf(rig, key === 'w' ? wildBody : WIN_BODY[theme]?.[key] ?? ((v) => winBody(v)), u, n, BODY_GAIN.win);
	return build(rig, u, n, (p) => gain(part ? part(u, p, n) : winDefault(theme, id, u, p, n), WIN_GAIN), group, body);
}

/** t in ms over the 240 ms landing (symbolLandMotion.LAND_MS) */
export function symbolLandGesture(theme: string, id: string, rig: GestureRig, t: number): Pose {
	const u = clamp01(t / 240);
	const n = Number(id.at(-1)) || 1;
	// the head lands a beat after the card: dips and comes back
	const body = bodyOf(rig, (v) => ({ nod: 4.5 * track(v, [[0, 0], [0.12, 0], [0.4, 1], [0.7, -0.35], [1, 0]]), lookY: 3 * track(v, [[0, 0], [0.15, 0], [0.45, 1], [1, 0]]) }), u, n, BODY_GAIN.land);
	return build(rig, u, n, (p) => gain(landPart(theme, u, p, n), 1.4), { rotation: 0, dy: 2.2 * settle(u) }, body);
}

export function symbolIdleGesture(theme: string, id: string, rig: GestureRig, u01: number): Pose {
	const u = clamp01(u01);
	const n = Number(id.at(-1)) || 1;
	const key = baseId(id);
	const part = IDLE[theme]?.[key];
	const body = bodyOf(rig, IDLE_BODY[theme]?.[key] ?? idleBody, u, n, BODY_GAIN.idle);
	return build(rig, u, n, (p) => (part ? part(u, p, n) : idleDefault(theme, u, p)), {}, body);
}
