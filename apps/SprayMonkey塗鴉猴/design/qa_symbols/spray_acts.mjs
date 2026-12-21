// Spray Monkey: every card's own gag, on win and on EVERY stop (2026-12-19, task: symbol motion in the Fang Frenzy
// direction — each symbol, letters/glyphs included, plays an exaggerated act of its own on a win and a short act of
// its own on each landing, win or not; the win stays the main show).
//
// build_symbol_spine.mjs imports this for theme 'spray' and lays each entry on top of the baked SymbolGesture clip:
//   mode 'add'  the act is added to the baked channel (the person cards keep their gesture, physics and rim light)
//   mode 'set'  the act replaces the channel (the glyphs: their win and landing are authored here whole)
// Every function is 0 (or the rest value for 'set' scale) at t = 0 and at the clip's end, so each clip still
// starts and ends on the still card the board hands over to (a full 360° turn is the same picture).
//
// SIZE IN SCREEN PIXELS (the Fang lesson: its first landing moved ~4 px and nobody saw it). A card is 512 rig units
// drawn at SYMBOL_SIZE 96 × 0.92 (glyphs, 88 px) or × 0.97 (people, 93 px): ~5.8 / 5.5 units per px.
//   glyph landing hop  70-80 u  ≈ 13 px      glyph win leap   150-230 u ≈ 26-40 px (leaves the card; no mask)
//   head nod (land)    16-20 u  ≈ 3-4 px     head nod (win)   26-34 u   ≈ 5-6 px, on top of the baked nod
//   head tilt          6-12°                 the people stay inside their window (the frame masks them)
//
// Bones (build_symbol_spine.mjs): content (picture in the window, y up), itemBase > itemMid > itemTop > look on the
// people (local x = up along the bone, local y = left), itemBase > itemMid > itemTop up a glyph's height (scalex =
// stretch along the glyph's height, scaley = its width), itemBase alone on the scatter's train.

/** piecewise smoothstep through [t, v] poses (t in seconds) */
const env = (pts) => (t) => {
	if (t <= pts[0][0]) return pts[0][1];
	for (let k = 1; k < pts.length; k++) {
		const [a, x] = pts[k - 1], [b, y] = pts[k];
		if (t <= b) { const v = (t - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
	}
	return pts[pts.length - 1][1];
};
/** a decaying shake between t0 and t1: amplitude a, n half-swings */
const rattle = (t0, t1, a, n) => (t) => {
	if (t <= t0 || t >= t1) return 0;
	const u = (t - t0) / (t1 - t0);
	return a * Math.sin(Math.PI * n * u) * (1 - u) ** 1.5;
};
const sum = (...fs) => (t) => fs.reduce((s, f) => s + f(t), 0);
const lag = (f, d) => (t) => f(Math.max(0, t - d));
const scaled = (f, k) => (t) => f(t) * k;

/** half of each glyph's height in rig units (part_geometry.json bbox): a spin turns about the glyph's middle */
const HALF = { l1: 118, l2: 161, l3: 150, l4: 149 };

/**
 * A glyph's act as curves on its foot bone (ty: hop in units, tx, rot: a rock about the foot in degrees CCW, spin: a
 * turn about the glyph's middle, sq: stretch along its height, +0.1 = 10% taller and proportionally thinner). Only
 * the rock reaches the middle and top bones, late (jelly, not a sticker): the glyph's mesh is blended across the
 * three bones, so a spin must turn them together or the glyph folds.
 */
function glyph(id, { ty = () => 0, tx = () => 0, rot = () => 0, spin = () => 0, sq = () => 0 }) {
	const c = HALF[id];
	const rad = (t) => (spin(t) * Math.PI) / 180;
	return [
		{ bone: 'itemBase', ch: 'translatey', mode: 'set', f: (t) => ty(t) + c * (1 - Math.cos(rad(t))) },
		{ bone: 'itemBase', ch: 'translatex', mode: 'set', f: (t) => tx(t) + c * Math.sin(rad(t)) },
		{ bone: 'itemBase', ch: 'rotate', mode: 'set', f: (t) => rot(t) + spin(t) },
		{ bone: 'itemBase', ch: 'scalex', mode: 'set', f: (t) => 1 + sq(t) },
		{ bone: 'itemBase', ch: 'scaley', mode: 'set', f: (t) => 1 - 0.75 * sq(t) },
		{ bone: 'itemMid', ch: 'rotate', mode: 'set', f: scaled(lag(rot, 0.04), 0.12) },
		{ bone: 'itemTop', ch: 'rotate', mode: 'set', f: scaled(lag(rot, 0.07), 0.22) },
		{ bone: 'itemTop', ch: 'scalex', mode: 'set', f: (t) => 1 + 0.5 * lag(sq, 0.06)(t) },
		{ bone: 'itemTop', ch: 'scaley', mode: 'set', f: (t) => 1 - 0.35 * lag(sq, 0.06)(t) },
	];
}

const add = (bone, ch, f) => ({ bone, ch, mode: 'add', f });

// ── landings (0.70 s; the baked impact squash rides 0-0.24 s, the act plays after the reel has settled) ─────────────
const LAND = {
	// crown: hops off, comes down crooked and rattles on its rim like a dropped crown
	l1: () => glyph('l1', {
		ty: env([[0, 0], [0.13, 0], [0.27, 78], [0.4, 0], [0.46, 12], [0.52, 0], [0.7, 0]]),
		rot: sum(env([[0, 0], [0.13, 0], [0.27, -13], [0.4, 6], [0.7, 0]]), rattle(0.4, 0.7, 6, 7)),
		sq: env([[0, 0], [0.1, -0.12], [0.17, 0.12], [0.3, 0.05], [0.4, -0.16], [0.46, 0.06], [0.53, 0], [0.7, 0]]),
	}),
	// lightning: crackles in place (fast sideways jitter), a short zap up, snaps back down
	l2: () => glyph('l2', {
		tx: rattle(0.1, 0.42, 11, 11),
		ty: env([[0, 0], [0.2, 0], [0.31, 52], [0.39, 0], [0.7, 0]]),
		rot: rattle(0.12, 0.5, 5, 9),
		sq: env([[0, 0], [0.1, -0.1], [0.24, 0.22], [0.31, 0.14], [0.39, -0.17], [0.46, 0.05], [0.54, 0], [0.7, 0]]),
	}),
	// star: a twirl on the way up, a counter-twist as it lands
	l3: () => glyph('l3', {
		ty: env([[0, 0], [0.13, 0], [0.28, 72], [0.42, 0], [0.48, 9], [0.54, 0], [0.7, 0]]),
		rot: env([[0, 0], [0.13, 0], [0.3, -34], [0.42, 11], [0.5, -5], [0.58, 2], [0.66, 0], [0.7, 0]]),
		sq: env([[0, 0], [0.1, -0.12], [0.18, 0.1], [0.32, 0], [0.42, -0.15], [0.49, 0.05], [0.56, 0], [0.7, 0]]),
	}),
	// smiley: a giggle — three quick little bounces, tilting each way
	l4: () => glyph('l4', {
		ty: env([[0, 0], [0.13, 0], [0.23, 48], [0.33, 0], [0.4, 26], [0.47, 0], [0.53, 10], [0.59, 0], [0.7, 0]]),
		rot: env([[0, 0], [0.13, 0], [0.23, 9], [0.33, 0], [0.4, -7], [0.47, 0], [0.53, 3], [0.62, 0], [0.7, 0]]),
		sq: env([[0, 0], [0.1, -0.1], [0.17, 0.1], [0.33, -0.13], [0.37, 0.06], [0.47, -0.09], [0.51, 0.03], [0.59, -0.04], [0.65, 0], [0.7, 0]]),
	}),
	// the people: each one a small reaction of their own once the reel has settled
	h1: () => [ // chin up — "'sup" — and back
		add('itemTop', 'translatex', env([[0, 0], [0.13, 0], [0.27, 18], [0.42, -14], [0.52, 4], [0.62, 0], [0.7, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.13, 0], [0.27, 6], [0.42, -3], [0.58, 0], [0.7, 0]])),
	],
	h2: () => [ // a head tilt to the viewer
		add('itemTop', 'rotate', env([[0, 0], [0.12, 0], [0.3, 10], [0.46, -4], [0.56, 2], [0.66, 0], [0.7, 0]])),
		add('look', 'translatey', env([[0, 0], [0.12, 0], [0.3, -16], [0.46, 4], [0.62, 0], [0.7, 0]])),
	],
	h3: () => [ // peers down at the sketchbook and back up
		add('look', 'translatex', env([[0, 0], [0.12, 0], [0.28, -15], [0.44, -13], [0.6, 0], [0.7, 0]])),
		add('itemTop', 'translatex', env([[0, 0], [0.12, 0], [0.28, -15], [0.44, -10], [0.6, 0], [0.7, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.12, 0], [0.28, -5], [0.6, 0], [0.7, 0]])),
	],
	h4: () => [ // two head-bobs on the beat in his headphones
		add('itemTop', 'translatex', env([[0, 0], [0.14, 0], [0.24, -20], [0.34, 0], [0.44, -16], [0.54, 0], [0.7, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.14, 0], [0.24, -4], [0.34, 0], [0.44, -3], [0.54, 0], [0.7, 0]])),
	],
	s: () => [ // the train rocks on its springs as it pulls in
		add('itemBase', 'rotate', env([[0, 0], [0.12, 0], [0.24, -7], [0.36, 4.5], [0.46, -2], [0.56, 0], [0.7, 0]])),
		add('itemBase', 'translatex', env([[0, 0], [0.12, 0], [0.24, 16], [0.38, -6], [0.52, 0], [0.7, 0]])),
	],
};
// the gold WILD busts: a sharp glance at the viewer, each its own way and beat
for (let n = 1; n <= 4; n++) {
	const side = n % 2 ? 1 : -1;
	const d = 0.02 * n;
	LAND[`w_h${n}`] = () => [
		add('look', 'translatey', env([[0, 0], [0.12 + d, 0], [0.26 + d, 22 * side], [0.44 + d, 20 * side], [0.62, 0], [0.7, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.12 + d, 0], [0.26 + d, 6 * side], [0.46 + d, -2 * side], [0.62, 0], [0.7, 0]])),
		add('itemTop', 'translatex', env([[0, 0], [0.3 + d, 0], [0.4 + d, -12], [0.5 + d, 0], [0.7, 0]])),
	];
}

// ── wins (0.97 s; the whole card's rubber beat is SymbolWinAnim's, the window lifts for the head: 破框) ────────────
const WIN = {
	// crown: crouch, a leap right off its plate, one full turn in the air, lands squashed and rattles
	l1: () => glyph('l1', {
		ty: env([[0, 0], [0.1, -10], [0.36, 230], [0.48, 150], [0.58, 0], [0.68, 42], [0.78, 0], [0.97, 0]]),
		spin: env([[0, 0], [0.16, 0], [0.52, 360], [0.97, 360]]),
		rot: rattle(0.78, 0.97, 7, 6),
		sq: env([[0, 0], [0.1, -0.2], [0.18, 0.28], [0.36, 0.06], [0.5, 0.1], [0.58, -0.26], [0.64, 0.1], [0.72, 0.04], [0.78, -0.14], [0.85, 0.04], [0.92, 0], [0.97, 0]]),
	}),
	// lightning: charges (squashed, crackling), STRIKES up long and thin, slams back down electrified, a second zap
	l2: () => glyph('l2', {
		tx: sum(rattle(0, 0.22, 9, 9), rattle(0.44, 0.66, 13, 9), rattle(0.74, 0.92, 6, 6)),
		ty: env([[0, 0], [0.2, -8], [0.32, 150], [0.38, 142], [0.45, 0], [0.62, 0], [0.7, 70], [0.78, 0], [0.97, 0]]),
		rot: env([[0, 0], [0.2, 0], [0.32, -8], [0.45, 6], [0.56, 0], [0.7, 5], [0.8, 0], [0.97, 0]]),
		sq: env([[0, 0], [0.18, -0.22], [0.3, 0.32], [0.38, 0.24], [0.45, -0.26], [0.52, 0.08], [0.62, -0.05], [0.68, 0.2], [0.78, -0.14], [0.86, 0.04], [0.92, 0], [0.97, 0]]),
	}),
	// star: two full turns clockwise as it rises like a thrown shuriken, drops, bounces, wobbles still
	l3: () => glyph('l3', {
		ty: env([[0, 0], [0.08, -8], [0.38, 165], [0.48, 150], [0.62, 0], [0.73, 36], [0.83, 0], [0.97, 0]]),
		spin: env([[0, 0], [0.08, 6], [0.6, -720], [0.97, -720]]),
		rot: rattle(0.62, 0.95, 8, 5),
		sq: env([[0, 0], [0.08, -0.16], [0.16, 0.18], [0.38, 0], [0.62, -0.22], [0.68, 0.08], [0.83, -0.1], [0.9, 0.02], [0.97, 0]]),
	}),
	// smiley: laughing — a bounce tilting one way, a big bounce with a full roll, a little one tilting back
	l4: () => glyph('l4', {
		ty: env([[0, 0], [0.06, -6], [0.18, 110], [0.3, 0], [0.47, 160], [0.62, 0], [0.73, 46], [0.83, 0], [0.97, 0]]),
		tx: env([[0, 0], [0.3, 0], [0.47, -24], [0.62, 0], [0.97, 0]]),
		rot: env([[0, 0], [0.18, 18], [0.3, 0], [0.66, 0], [0.73, -8], [0.85, 0], [0.97, 0]]),
		spin: env([[0, 0], [0.34, 0], [0.6, 360], [0.97, 360]]),
		sq: env([[0, 0], [0.06, -0.14], [0.12, 0.16], [0.24, 0], [0.3, -0.22], [0.36, 0.14], [0.47, 0], [0.62, -0.24], [0.67, 0.1], [0.73, 0], [0.83, -0.12], [0.89, 0.03], [0.97, 0]]),
	}),
	h1: () => [ // three hard rap nods on the beat, the body bouncing under them
		add('itemTop', 'translatex', env([[0, 0], [0.08, 6], [0.16, -28], [0.26, 0], [0.4, -32], [0.5, 0], [0.64, -34], [0.76, 0], [0.97, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.16, -6], [0.26, 0], [0.4, -6], [0.5, 0], [0.64, -7], [0.76, 0], [0.97, 0]])),
		add('itemBase', 'rotate', env([[0, 0], [0.16, 2.5], [0.4, -2.5], [0.64, 2.5], [0.84, 0], [0.97, 0]])),
		add('content', 'translatey', env([[0, 0], [0.18, -9], [0.28, 0], [0.42, -10], [0.52, 0], [0.66, -11], [0.78, 0], [0.97, 0]])),
	],
	h2: () => [ // grooves to her headphones: head bopping side to side, the body answering half a beat behind
		add('itemTop', 'rotate', env([[0, 0], [0.18, 12], [0.42, -12], [0.64, 10], [0.8, -4], [0.92, 0], [0.97, 0]])),
		add('look', 'translatey', env([[0, 0], [0.18, -20], [0.42, 20], [0.64, -16], [0.8, 6], [0.92, 0], [0.97, 0]])),
		add('itemBase', 'rotate', lag(env([[0, 0], [0.18, -4], [0.42, 4], [0.64, -3.5], [0.8, 1], [0.92, 0], [0.97, 0]]), 0.05)),
	],
	h3: () => [ // the old hand shows off his sketchbook: chest out, chin up, holds it, then a knowing nod
		add('itemMid', 'translatex', env([[0, 0], [0.1, -8], [0.3, 34], [0.6, 30], [0.78, 0], [0.97, 0]])),
		add('itemMid', 'rotate', env([[0, 0], [0.3, -4], [0.6, -4], [0.78, 0], [0.97, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.12, 0], [0.32, 8], [0.6, 7], [0.7, -4], [0.8, 0], [0.97, 0]])),
		add('itemTop', 'translatex', env([[0, 0], [0.6, 0], [0.7, -26], [0.82, 0], [0.97, 0]])),
		add('look', 'translatex', env([[0, 0], [0.12, 0], [0.32, 14], [0.6, 12], [0.72, -10], [0.86, 0], [0.97, 0]])),
	],
	h4: () => [ // head-bangs four times to the drop, rocking from the hips
		add('itemTop', 'translatex', env([[0, 0], [0.12, -30], [0.22, 2], [0.32, -32], [0.42, 2], [0.52, -32], [0.62, 2], [0.72, -26], [0.84, 0], [0.97, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.12, -7], [0.22, 1], [0.32, -7], [0.42, 1], [0.52, -7], [0.62, 1], [0.72, -6], [0.84, 0], [0.97, 0]])),
		add('itemBase', 'rotate', env([[0, 0], [0.22, 4], [0.42, -4], [0.62, 4], [0.82, 0], [0.97, 0]])),
	],
	s: () => [ // the train backs up on its springs, lurches forward with a jolt, rocks, rolls back to its stop
		add('itemBase', 'translatex', env([[0, 0], [0.12, -18], [0.3, 30], [0.46, -8], [0.62, 14], [0.8, 0], [0.97, 0]])),
		add('itemBase', 'rotate', env([[0, 0], [0.12, 6], [0.3, -9], [0.46, 5], [0.62, -3], [0.78, 0], [0.97, 0]])),
		add('itemBase', 'scalex', env([[0, 0], [0.12, -0.08], [0.3, 0.08], [0.46, -0.04], [0.62, 0.02], [0.78, 0], [0.97, 0]])),
	],
};
// WILD busts: a long look straight at the viewer, a double nod, a shimmy — each bust its own side and beat
for (let n = 1; n <= 4; n++) {
	const side = n % 2 ? 1 : -1;
	const d = 0.015 * n;
	WIN[`w_h${n}`] = () => [
		add('look', 'translatey', env([[0, 0], [0.1, -8 * side], [0.28 + d, 30 * side], [0.62, 26 * side], [0.84, 0], [0.97, 0]])),
		add('itemTop', 'rotate', env([[0, 0], [0.28 + d, 8 * side], [0.46 + d, -4 * side], [0.62 + d, 6 * side], [0.82, 0], [0.97, 0]])),
		add('itemTop', 'translatex', env([[0, 0], [0.4 + d, 0], [0.5 + d, -26], [0.6 + d, 0], [0.7 + d, -22], [0.8 + d, 0], [0.97, 0]])),
		add('itemBase', 'rotate', lag(env([[0, 0], [0.3, -3 * side], [0.5, 3 * side], [0.7, -2 * side], [0.86, 0], [0.97, 0]]), 0.04)),
	];
}

/** this card's act for one clip, or [] */
export function sprayActs(clip, id) {
	const table = clip === 'win' ? WIN : clip === 'land' ? LAND : null;
	return table?.[id]?.() ?? [];
}
