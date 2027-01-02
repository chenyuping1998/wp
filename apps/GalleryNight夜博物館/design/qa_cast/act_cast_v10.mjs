// The cast's acting, v10 (2026-12-25; user: 人物動態更流暢自然 / 觸發百搭轉換的動作太生硬，關節要做好一點).
//
//   node design/qa_cast/act_cast_v10.mjs [appDir] [--only clip,clip]
//
// Reads cast-motion-v9.json (the rollback) and writes cast-motion-v10.json: the joints of rig_cast_v10.mjs and every
// clip acted again with flow_cast_v10.mjs. Run fix_joints_v10.py once before (it edits the atlas), and
// act_fx_table.mjs + audit_cast43.mjs after.
//
// Angles are degrees, counter-clockwise; the board is on the left, so + on the chest leans to the board.
//   F: [angle, reach]  the hand with the lamp / torch, round its shoulder (reach: share of the whole arm)
//   B: [angle, reach]  the hand on the hip (at rest about -84 / -102, 0.72)
//   tilt               how far the thing in the hand leans to the board
//   girdle             the shoulders turned: + the lamp's shoulder toward the board, - drawn back
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { rerig } from './rig_cast_v10.mjs';
import { Stage } from './flow_cast_v10.mjs';

const args = process.argv.slice(2);
const only = args.includes('--only') ? new Set(args[args.indexOf('--only') + 1].split(',')) : null;
const app = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const TAU = 2 * Math.PI;
/** a beat's push: up fast on the beat, let go slowly; `u` in beats */
const pulse = (u) => { const p = ((u % 1) + 1) % 1; return p < 0.18 ? Math.sin((p / 0.18) * (Math.PI / 2)) : Math.cos(((p - 0.18) / 0.82) * (Math.PI / 2)) ** 1.6; };

/** the release of a throw, s into trans_out; bookEventHandlerMap / CastAlchemy read it from the rig (wildAlchemy.v10) */
const RELEASE = 0.42;
/** the part of trans_out before the arm comes forward: it can be drawn out to meet the beat (CastAlchemy) */
const WINDUP = 0.2;

function acts(s, who) {
	const old = who === 'alchemist';
	const home = s.home;
	const P = (p, from) => ({ full: s.pose(p, from) });
	const h0 = [home.Fa, home.Fr];
	const b0 = [home.Ba, home.Br];
	/** the curator is heavier and slower in the hips, the marble girl lighter and wider */
	const k = old ? 1 : 1.15;

	// ── the conversion ───────────────────────────────────────────────────────
	// the light held up, drawing itself in: what trans_in ends on, trans_loop moves round and trans_out leaves
	const HELD = s.pose({ hip: [-6, 2, 0.6], chest: 3.5, girdle: 0.35, head: 1.5, look: [5, 9], F: [73, 0.87], tilt: 6, B: [b0[0] - 5, b0[1] + 0.05], palm: -4 });
	// after the throw: weight on the foot next to the board, the lamp still up, the other hand off the hip
	const CAST = s.pose({ hip: [-13 * k, -1, 1], chest: 5, girdle: 0.5, head: 0, look: [-9, 3], F: [86, 0.74], tilt: 14, B: [b0[0] - 9, b0[1] + 0.13], palm: -12, footB: [-8, 0] });

	const transIn = {
		duration: 1,
		snap: old ? 1 : 0.95,
		poses: [
			[0, P({})],
			// gathers it in first: down and back onto the far leg, the lamp drawn close
			[0.17, P({ hip: [9 * k, -17, -1.2], chest: -5.5, girdle: -0.6, head: -2, look: [7, -5], F: [h0[0] - 16, h0[1] + 0.02], tilt: -9, B: [b0[0] + 5, b0[1] - 0.03], palm: 3 })],
			// then out and round, not straight up
			[0.4, { F: [46, 0.55], tilt: -4 }],
			[0.42, { hip: [11 * k, -5, -0.6], chest: -2, girdle: -0.2, look: [10, 3] }],
			[0.62, P({ hip: [-7 * k, 10, 1], chest: 6, girdle: 0.7, head: 4, look: [8, 12], F: [77, 0.91], tilt: 9, B: [b0[0] - 8, b0[1] + 0.08], palm: -8 })],
			[1, { full: HELD }],
		],
		face: [[0, 'idle'], [0.1, 'blink'], [0.2, 'idle']],
		events: [[0, 'foretell']],
	};

	// two beats of the music (CastAlchemy runs it on the music clock): the lamp is swept round, the body sways
	// against it and gives on every beat
	const LOOP = 2;
	const transLoop = {
		duration: LOOP,
		loop: true,
		poses: [[0, { full: HELD }]],
		add: {
			Fa: (t) => 9 * Math.cos((TAU * t) / LOOP),
			Fr: (t) => 0.035 * Math.sin((TAU * t) / LOOP) + 0.03 * (pulse(t) - 0.5),
			tilt: (t) => 11 * Math.sin((TAU * t) / LOOP - 0.5),
			hipx: (t) => -7 * k * Math.cos((TAU * t) / LOOP - 0.3),
			hipy: (t) => -9 * (1 - pulse(t)) + 2,
			chest: (t) => 3 * Math.sin((TAU * t) / LOOP - 0.4),
			girdle: (t) => 0.4 * Math.sin((TAU * t) / LOOP - 0.2),
			Ba: (t) => -5 * Math.cos((TAU * t) / LOOP - 0.7),
			head: (t) => 1.6 * Math.sin((TAU * t) / LOOP - 1.1),
			lookx: (t) => 4 * Math.cos((TAU * t) / LOOP - 0.2),
		},
	};

	// over the top: back onto the far leg with the lamp behind, a step to the board, hips, chest, shoulder, elbow,
	// wrist, and the arm carries on past it
	const transOut = {
		duration: 1.3,
		snap: 0.8,
		poses: [
			[0, { full: HELD }],
			[WINDUP, P({ hip: [25 * k, -20, -2.4], chest: -10, girdle: -1, head: 4, look: [-11, 1], F: [50, 0.54], tilt: -24, B: [b0[0] - 26, b0[1] + 0.15], palm: -20, footB: [6, 24] })],
			[0.3, { hip: [2, -8, 0.4], chest: -3, footB: [-14, 6], girdle: -0.3 }],
			[0.36, { footB: [-16, 0], F: [78, 0.9] }],
			[0.42, P({ hip: [-25 * k, 9, 3], chest: 12, girdle: 1, head: 3, look: [-17, -4], F: [101, 0.93], tilt: 40, B: [b0[0] + 3, b0[1] - 0.05], palm: 12, footB: [-16, 0] })],
			[0.62, P({ hip: [-30 * k, -11, 3], chest: 14, girdle: 1, head: 6, look: [-17, -6], F: [113, 0.8], tilt: 58, B: [b0[0] + 6, b0[1] - 0.04], palm: 8, footB: [-16, 0] })],
			[0.9, { F: [98, 0.72], tilt: 24, hip: [-20 * k, -4, 1.6], chest: 7 }],
			[1.3, { full: CAST }],
		],
		face: [[0, 'idle'], [0.55, 'blink'], [0.65, 'idle']],
		events: [[RELEASE, 'cast_release']],
	};

	// the stance the cards are turned from (castSpine43 conductConversion works on top of it): it breathes, and the
	// weight goes from foot to foot once in four beats
	const HOLD = 4;
	const transReleased = {
		duration: HOLD,
		loop: true,
		poses: [[0, { full: CAST }]],
		add: {
			hipx: (t) => 6 * k * Math.sin((TAU * t) / HOLD),
			hipy: (t) => -3 * (1 - Math.cos((2 * TAU * t) / HOLD)) / 2,
			chest: (t) => -2 * Math.sin((TAU * t) / HOLD - 0.35),
			girdle: (t) => 0.18 * Math.sin((TAU * t) / HOLD - 0.5),
			Fa: (t) => 4 * Math.sin((TAU * t) / HOLD - 0.7),
			Fr: (t) => 0.02 * Math.sin((2 * TAU * t) / HOLD - 0.4),
			tilt: (t) => 4 * Math.sin((TAU * t) / HOLD - 1.2),
			Ba: (t) => 4 * Math.sin((TAU * t) / HOLD - 0.9),
			head: (t) => 1.2 * Math.sin((TAU * t) / HOLD - 1),
		},
	};

	// the lamp comes home the long way round, past the hip and up into the palm; the coat is set right
	const transBack = {
		duration: 1.7,
		poses: [
			[0, { full: CAST }],
			[0.2, { hip: [-12 * k, 7, 0.6], chest: 5, F: [82, 0.8], girdle: 0.4, look: [2, 6], head: 1, B: [b0[0] - 13, b0[1] + 0.13], palm: -14, tilt: 6 }],
			[0.5, { F: [48, 0.6], tilt: -4 }],
			[0.62, { hip: [7 * k, -14, -1.2], chest: -4, girdle: -0.45, look: [6, -2], head: -1, footB: [0, 0] }],
			[0.78, { F: [8, 0.42], tilt: 5, B: [b0[0] + 6, b0[1] - 0.03], palm: 8 }],
			[1.02, P({ hip: [4, 3, -0.3], chest: 1, girdle: 0.1, look: [-7, 3], head: 4, F: [h0[0] + 5, h0[1] + 0.015], tilt: -3, B: [b0[0] - 2, b0[1]], palm: -2 })],
			[1.28, { head: -1, look: [-3, 1], F: [h0[0] - 1, h0[1]], tilt: 1 }],
			[1.7, { full: home }],
		],
		face: [[0, 'idle'], [0.74, 'blink'], [0.84, 'idle']],
	};

	const out = { trans_in: transIn, trans_loop: transLoop, trans_out: transOut, trans_released: transReleased, trans_back: transBack };

	// the marble girl's other way: she turns with it. The torch goes down past the hip and round, and leaves on an
	// underhand scoop
	if (!old) {
		const HELD2 = s.pose({ hip: [8, 2, -0.6], chest: -2, girdle: -0.3, head: 2, look: [4, 7], F: [67, 0.68], tilt: 4, B: [b0[0] - 8, b0[1] + 0.1], palm: -10 });
		out.trans_in_02 = {
			duration: 1,
			poses: [
				[0, P({})],
				[0.18, P({ hip: [-12, -14, 1.4], chest: 6, girdle: 0.7, head: 2, look: [-6, -4], F: [h0[0] + 12, h0[1] - 0.06], tilt: 12, B: [b0[0] - 10, b0[1] + 0.03], palm: -6 })],
				[0.42, { F: [-34, 0.5], tilt: -12, hip: [4, -12, -0.4], chest: -2, look: [5, -5] }],
				[0.64, P({ hip: [15, 8, -1.4], chest: -6, girdle: -0.7, head: 1, look: [9, 6], F: [44, 0.62], tilt: -4, B: [b0[0] - 14, b0[1] + 0.13], palm: -16 })],
				[1, { full: HELD2 }],
			],
			face: [[0, 'idle'], [0.1, 'blink'], [0.2, 'idle']],
			events: [[0, 'foretell']],
		};
		out.trans_loop_02 = {
			duration: LOOP,
			loop: true,
			poses: [[0, { full: HELD2 }]],
			add: {
				Fa: (t) => 15 * Math.sin((TAU * t) / LOOP),
				Fr: (t) => 0.06 * Math.sin((TAU * t) / LOOP + 0.5) + 0.02 * (pulse(t) - 0.5),
				tilt: (t) => 15 * Math.sin((TAU * t) / LOOP - 0.8),
				hipx: (t) => -11 * Math.sin((TAU * t) / LOOP - 0.2),
				hipy: (t) => -8 * (1 - pulse(t)) + 2,
				chest: (t) => 4 * Math.sin((TAU * t) / LOOP - 0.3),
				girdle: (t) => 0.55 * Math.sin((TAU * t) / LOOP - 0.1),
				Ba: (t) => -9 * Math.sin((TAU * t) / LOOP - 0.6),
				head: (t) => 1.8 * Math.sin((TAU * t) / LOOP - 1.2),
				lookx: (t) => -4 * Math.sin((TAU * t) / LOOP),
			},
		};
		out.trans_out_02 = {
			duration: 1.3,
			snap: 0.8,
			poses: [
				[0, { full: HELD2 }],
				[WINDUP, P({ hip: [20, -30, -2], chest: -9, girdle: -1, head: 6, look: [-12, -2], F: [-26, 0.5], tilt: -24, B: [b0[0] - 28, b0[1] + 0.15], palm: -22, footB: [6, 20] })],
				[0.3, { hip: [0, -16, 0.4], chest: -2, footB: [-14, 4], girdle: -0.2, F: [22, 0.62] }],
				[0.36, { footB: [-16, 0], F: [58, 0.93] }],
				[0.42, P({ hip: [-24, 16, 3], chest: 11, girdle: 1, head: 1, look: [-16, 3], F: [92, 0.94], tilt: 30, B: [b0[0] + 2, b0[1] - 0.05], palm: 12, footB: [-16, 0], footF: [0, 6] })],
				[0.62, P({ hip: [-30, 6, 3], chest: 13, girdle: 1, head: 2, look: [-17, 4], F: [108, 0.86], tilt: 52, B: [b0[0] + 4, b0[1] - 0.03], palm: 8, footB: [-16, 0], footF: [0, 6] })],
				[0.9, { F: [96, 0.76], tilt: 24, hip: [-20, -5, 1.6], chest: 7, footF: [0, 0] }],
				[1.3, { full: CAST }],
			],
			face: [[0, 'idle'], [0.55, 'blink'], [0.65, 'idle']],
			events: [[RELEASE, 'cast_release']],
		};
		out.trans_released_02 = transReleased;
	}

	// ── standing ─────────────────────────────────────────────────────────────
	// ten seconds: the weight settles on one leg, stays, and goes back. The breath and the coat are the game's own
	// layer (castSpine43 applyLife)
	const REST = old ? 10 : 10.2;
	out.idle_refined = {
		duration: REST,
		loop: true,
		poses: [
			[0, P({})],
			[2.6, P({})],
			[3.7, P({ hip: [-8 * k, -4, 0.9], chest: -1.6, girdle: 0.12, head: 0.8, look: [-2, 0], F: [h0[0] + 2.5, h0[1] + 0.012], tilt: -1.5, B: [b0[0] - 1.5, b0[1] + 0.01], palm: -1 })],
			[6.6, P({ hip: [-7 * k, -4, 0.8], chest: -1.3, girdle: 0.1, head: 0.2, look: [-3, 1], F: [h0[0] + 1.2, h0[1] + 0.004], tilt: 0.5, B: [b0[0] - 1.2, b0[1] + 0.01], palm: -1 })],
			[7.9, P({ hip: [2, 0, -0.2], chest: 0.5, head: -0.5, F: [h0[0] - 1.2, h0[1]], tilt: 1 })],
			[8.8, P({})],
		],
		face: [[0, 'idle'], [1.7, 'blink'], [1.8, 'idle'], [4.9, 'blink'], [5, 'idle'], [7.5, 'blink'], [7.6, 'idle']],
	};
	// eyes first, then the head, then the shoulders: to the lamp, and over to the board
	out.idle_look = {
		duration: 3.8,
		poses: [
			[0, P({})],
			[0.32, { look: [9, 3], head: -1 }],
			[0.62, P({ hip: [6 * k, -3, -0.5], chest: -2.6, girdle: -0.25, head: -2.5, look: [10, 4], F: [h0[0] + 6, h0[1] + 0.02], tilt: -4 })],
			[1.35, P({ hip: [6 * k, -2, -0.5], chest: -2.2, girdle: -0.2, head: -2, look: [10, 5], F: [h0[0] + 8, h0[1] + 0.03], tilt: 3 })],
			[1.62, { look: [-11, 1] }],
			[2.05, P({ hip: [-10 * k, -4, 1], chest: 3, girdle: 0.35, head: 2.5, look: [-13, 0], F: [h0[0] + 1, h0[1]], tilt: -2, B: [b0[0] - 3, b0[1] + 0.01], palm: -2 })],
			[2.9, P({ hip: [-9 * k, -3, 0.9], chest: 2.6, girdle: 0.3, head: 3, look: [-13, -1], F: [h0[0] + 1, h0[1]], tilt: 0 })],
			[3.8, { full: home }],
		],
		face: [[0, 'idle'], [0.24, 'blink'], [0.33, 'idle'], [1.54, 'blink'], [1.63, 'idle'], [3.0, 'blink'], [3.1, 'idle']],
	};
	// weight over to the other leg; the hand leaves the hip, shakes out and is set down again
	out.idle_shift = {
		duration: 3.6,
		poses: [
			[0, P({})],
			[0.55, P({ hip: [-15 * k, -7, 1.8], chest: -3.4, girdle: 0.35, head: 1.4, look: [-3, 0], F: [h0[0] + 5, h0[1] + 0.02], tilt: -4 })],
			[1.2, { B: [b0[0] - 2, b0[1]], palm: 0 }],
			[1.5, { B: [b0[0] - 13, b0[1] + 0.1], palm: -14, look: [-6, -5], head: 3 }],
			[1.75, { palm: 10 }],
			[2.05, { B: [b0[0] + 3, b0[1] - 0.03], palm: 4, chest: -2, hip: [-12 * k, -4, 1.4] }],
			[2.3, { B: [b0[0], b0[1]], palm: 0, look: [0, 1], head: 0, F: [h0[0] - 3, h0[1]], tilt: 2 }],
			[2.75, { hip: [4, -3, -0.5], chest: 1.4, girdle: -0.1, F: [h0[0] + 1, h0[1]], tilt: 0 }],
			[3.6, { full: home }],
		],
		face: [[0, 'idle'], [0.5, 'blink'], [0.6, 'idle'], [2.1, 'blink'], [2.2, 'idle']],
	};
	// the lamp is brought up to the eye and swirled once round to see how it burns
	out.idle_prop = {
		duration: 3.6,
		poses: [
			[0, P({})],
			[0.3, { look: [8, 2], head: -1, hip: [5, -5, -0.4], F: [h0[0] - 4, h0[1]], tilt: -3 }],
			[0.75, P({ hip: [7 * k, -2, -0.6], chest: -3, girdle: -0.2, head: -2, look: [10, 5], F: [44, 0.46], tilt: 6 })],
			[1.05, { F: [54, 0.5], tilt: 12 }],
			[1.35, { F: [50, 0.58], tilt: -2 }],
			[1.65, { F: [38, 0.55], tilt: -14 }],
			[1.95, { F: [42, 0.47], tilt: 0, look: [10, 6], chest: -2.4, hip: [6 * k, 1, -0.5] }],
			[2.25, { F: [50, 0.5], tilt: 5, head: 0 }],
			[2.6, { head: 3, look: [6, 2], hip: [4, -2, -0.3], chest: -1 }],
			[3, { F: [h0[0] - 3, h0[1] - 0.005], tilt: 3 }],
			[3.6, { full: home }],
		],
		face: [[0, 'idle'], [0.28, 'blink'], [0.37, 'idle'], [2.55, 'blink'], [2.65, 'idle']],
	};

	// ── answers ──────────────────────────────────────────────────────────────
	// A gesture's accent falls 0.36 s in, half a beat of the base music after the cue, the next one a beat later.
	out.react_small = {
		duration: 1.5,
		poses: [
			[0, P({})],
			[0.13, P({ hip: [6 * k, -13, -0.8], chest: -4, girdle: -0.4, head: -2, look: [3, -4], F: [h0[0] - 10, h0[1]], tilt: -8, B: [b0[0] + 3, b0[1] - 0.02], palm: 2 })],
			[0.36, P({ hip: [-10 * k, 9, 1], chest: 5.5, girdle: 0.6, head: 1, look: [-10, 6], F: [h0[0] + 30, h0[1] + 0.2], tilt: 14, B: [b0[0] - 5, b0[1] + 0.05], palm: -6 })],
			[0.62, { hip: [-7 * k, -6, 0.7], chest: 3, F: [h0[0] + 18, h0[1] + 0.08], tilt: 5, head: 6, look: [-10, -5] }],
			[0.84, { head: 0, look: [-8, 1], F: [h0[0] + 21, h0[1] + 0.11], tilt: 8, hip: [-6 * k, 1, 0.6] }],
			[1.12, { F: [h0[0] + 2, h0[1] + 0.01], tilt: -4, chest: -0.6, hip: [1, -3, 0], B: [b0[0] + 1, b0[1]], palm: 1 }],
			[1.5, { full: home }],
		],
		face: [[0, 'idle'], [0.1, 'blink'], [0.2, 'idle'], [0.78, 'blink'], [0.87, 'idle']],
	};
	out.win_01 = {
		duration: 1.8,
		poses: [
			[0, P({})],
			[0.15, P({ hip: [11 * k, -20, -1.4], chest: -7.5, girdle: -0.8, head: -2, look: [4, -5], F: [h0[0] - 18, h0[1] + 0.02], tilt: -12, B: [b0[0] + 5, b0[1] - 0.03], palm: 4 })],
			[0.27, { F: [46, 0.6] }],
			[0.38, P({ hip: [-14 * k, 13, 1.8], chest: 9, girdle: 0.9, head: 1, look: [-13, 8], F: [74, 0.88], tilt: 26, B: [b0[0] - 9, b0[1] + 0.12], palm: -12 })],
			[0.66, { hip: [-13 * k, -7, 1.5], chest: 6.5, F: [82, 0.76], tilt: 32, head: 5, look: [-13, -3] }],
			[0.96, { hip: [-11 * k, 3, 1.2], chest: 6, girdle: 0.7, F: [77, 0.81], tilt: 20, head: 1, look: [-12, 3], B: [b0[0] - 8, b0[1] + 0.1], palm: -8 }],
			[1.24, { F: [42, 0.56], tilt: -5, hip: [5, -9, -0.6], chest: -2, girdle: -0.2 }],
			[1.45, { F: [h0[0] - 3, h0[1] - 0.01], tilt: 4, B: [b0[0] + 2, b0[1] - 0.01], palm: 3, head: 1, look: [-3, 0] }],
			[1.8, { full: home }],
		],
		face: [[0, 'idle'], [0.12, 'blink'], [0.22, 'idle'], [1.2, 'blink'], [1.3, 'idle']],
	};
	// held up and rung like a bell, a beat to each side
	out.win_02 = {
		duration: 2.3,
		poses: [
			[0, P({})],
			[0.16, P({ hip: [9 * k, -22, -1.2], chest: -7, girdle: -0.7, head: -2, look: [4, -5], F: [h0[0] - 16, h0[1] + 0.02], tilt: -10, B: [b0[0] + 5, b0[1] - 0.03], palm: 4 })],
			[0.28, { F: [46, 0.58] }],
			[0.4, P({ hip: [-13 * k, 15, 1.6], chest: 7, girdle: 0.8, head: 2, look: [-9, 9], F: [82, 0.9], tilt: 20, B: [b0[0] - 10, b0[1] + 0.13], palm: -14 })],
			[0.75, P({ hip: [10 * k, 3, -1.3], chest: -4.5, girdle: -0.6, head: -1, look: [4, 9], F: [60, 0.8], tilt: -20, B: [b0[0] - 2, b0[1] + 0.08], palm: 4 })],
			[1.11, P({ hip: [-13 * k, 12, 1.6], chest: 6.5, girdle: 0.8, head: 2, look: [-10, 8], F: [84, 0.89], tilt: 20, B: [b0[0] - 10, b0[1] + 0.13], palm: -14 })],
			[1.4, { hip: [-10 * k, -7, 1.2], chest: 4, F: [78, 0.78], tilt: 9, head: 5, look: [-9, -2] }],
			[1.72, { F: [42, 0.56], tilt: -6, hip: [5, -9, -0.6], chest: -2, girdle: -0.2 }],
			[1.94, { F: [h0[0] - 3, h0[1] - 0.01], tilt: 4, B: [b0[0] + 2, b0[1] - 0.01], palm: 3, head: 1, look: [-3, 0] }],
			[2.3, { full: home }],
		],
		face: [[0, 'idle'], [0.12, 'blink'], [0.22, 'idle'], [1.36, 'blink'], [1.46, 'idle']],
	};
	// the big one: down, up onto the toes with the lamp thrown high, and it rocks there before it bows out
	out.cheer = {
		duration: 2.9,
		snap: 0.92,
		poses: [
			[0, P({})],
			[0.2, P({ hip: [8 * k, -32, -1.2], chest: -9, girdle: -0.9, head: -3, look: [2, -6], F: [h0[0] - 24, h0[1] + 0.03], tilt: -14, B: [b0[0] + 8, b0[1] - 0.05], palm: 8 })],
			[0.3, { F: [44, 0.6], footB: [0, 0], footF: [0, 0] }],
			[0.38, P({ hip: [-8 * k, old ? 24 : 34, 1.2], chest: 6, girdle: 0.8, head: -2, look: [-5, 12], F: [80, 0.92], tilt: 12, B: [b0[0] - 16, b0[1] + 0.2], palm: -20, footB: [-2, old ? 12 : 22], footF: [0, old ? 12 : 22] })],
			[0.58, { footB: [-2, 0], footF: [0, 0], hip: [-9 * k, -13, 1.2], F: [82, 0.8], chest: 5 }],
			[0.8, P({ hip: [11 * k, 9, -1.4], chest: -5, girdle: -0.7, head: -2, look: [3, 10], F: [62, 0.82], tilt: -18, B: [b0[0] - 6, b0[1] + 0.16], palm: 6, footB: [-2, 0] })],
			[0.98, { hip: [2, -5, 0] }],
			[1.16, P({ hip: [-14 * k, 10, 1.7], chest: 7, girdle: 0.9, head: 1, look: [-10, 9], F: [86, 0.88], tilt: 22, B: [b0[0] - 13, b0[1] + 0.16], palm: -16, footB: [-2, 0] })],
			[1.52, P({ hip: [7 * k, 5, -0.9], chest: -3, girdle: -0.4, head: 0, look: [0, 8], F: [68, 0.8], tilt: -10, B: [b0[0] - 6, b0[1] + 0.1], palm: 0 })],
			[1.9, { hip: [-14 * k, -13, 1.6], chest: 11, girdle: 0.7, head: 6, look: [-12, -6], F: [60, 0.58], tilt: 14 }],
			[2.25, { hip: [-9 * k, -9, 1], chest: 7, F: [34, 0.45], tilt: 4, B: [b0[0] + 2, b0[1] - 0.01], palm: 4, head: 4, look: [-9, -3] }],
			[2.9, { full: home }],
		],
		face: [[0, 'idle'], [0.14, 'blink'], [0.25, 'idle'], [1.8, 'blink'], [1.98, 'idle']],
	};
	// the showpiece: brought up to the eye, looked at, then offered to the board with a bow
	out.signature = {
		duration: 3.6,
		poses: [
			[0, P({})],
			[0.22, P({ hip: [6 * k, -11, -0.8], chest: -4, girdle: -0.3, head: -1, look: [6, -4], F: [h0[0] - 14, h0[1]], tilt: -8 })],
			[0.72, P({ hip: [9 * k, 5, -1], chest: -4, girdle: -0.4, head: -3, look: [11, 7], F: [60, 0.5], tilt: 8, B: [b0[0] - 2, b0[1] + 0.01], palm: -2 })],
			[1.1, { F: [66, 0.53], tilt: -8, look: [11, 8] }],
			[1.42, { F: [58, 0.52], tilt: 4, hip: [10 * k, 3, -1], chest: -4.4, head: -2 }],
			[1.6, { look: [-4, 4], hip: [11 * k, -8, -1.1], chest: -6, F: [50, 0.5], tilt: -8 }],
			[1.98, P({ hip: [-17 * k, 6, 2], chest: 9, girdle: 1, head: 2, look: [-14, 4], F: [82, 0.8], tilt: 28, B: [b0[0] - 10, b0[1] + 0.13], palm: -14, footB: [-6, 0] })],
			[2.35, P({ hip: [-19 * k, -11, 2], chest: 14, girdle: 0.9, head: 7, look: [-13, -7], F: [78, 0.66], tilt: 30, B: [b0[0] - 6, b0[1] + 0.1], palm: -8, footB: [-6, 0] })],
			[2.72, { hip: [-13 * k, -5, 1.3], chest: 8, head: 3, look: [-11, 1], F: [58, 0.56], tilt: 10 }],
			[3.08, { F: [h0[0] + 2, h0[1] - 0.01], tilt: -3, hip: [3, -4, -0.3], chest: -1, B: [b0[0] + 2, b0[1] - 0.01], palm: 3, footB: [0, 0] }],
			[3.6, { full: home }],
		],
		face: [[0, 'idle'], [0.3, 'blink'], [0.4, 'idle'], [1.5, 'blink'], [1.6, 'idle'], [2.3, 'blink'], [2.48, 'idle']],
	};
	// one short of the feature: leans in to see, and stays there a moment
	out.tease = {
		duration: 2,
		poses: [
			[0, P({})],
			[0.18, P({ hip: [7 * k, -9, -0.7], chest: -4, girdle: -0.4, head: -2, look: [-4, 0], F: [h0[0] - 8, h0[1]], tilt: -6 })],
			[0.56, P({ hip: [-23 * k, -10, 2.4], chest: 10, girdle: 0.9, head: 3, look: [-16, -1], F: [58, 0.56], tilt: 10, B: [b0[0] + 3, b0[1] - 0.01], palm: 2, footB: [-6, 0] })],
			[1.25, P({ hip: [-25 * k, -12, 2.5], chest: 11.5, girdle: 0.9, head: 5, look: [-17, -3], F: [62, 0.58], tilt: 13, B: [b0[0] + 3, b0[1] - 0.01], palm: 2, footB: [-6, 0] })],
			[1.6, { hip: [2, -4, -0.2], chest: -1, F: [h0[0] + 3, h0[1]], tilt: -5, head: -1, look: [-5, 2], footB: [0, 0] }],
			[2, { full: home }],
		],
		face: [[0, 'idle'], [0.2, 'blink'], [0.29, 'idle'], [1.45, 'blink'], [1.54, 'idle']],
	};
	// it worked: two lifts, a beat apart, the second one smaller
	out.convert_yes = {
		duration: 1.8,
		poses: [
			[0, P({})],
			[0.14, P({ hip: [7 * k, -19, -1], chest: -6, girdle: -0.6, head: -2, look: [-2, -5], F: [h0[0] - 14, h0[1] + 0.01], tilt: -10, B: [b0[0] + 4, b0[1] - 0.03], palm: 3 })],
			[0.26, { F: [44, 0.58] }],
			[0.37, P({ hip: [-13 * k, 14, 1.6], chest: 8, girdle: 0.9, head: 1, look: [-12, 7], F: [72, 0.86], tilt: 18, B: [b0[0] - 8, b0[1] + 0.12], palm: -12 })],
			[0.64, { hip: [-9 * k, -13, 1], chest: 3, F: [58, 0.62], tilt: 4, head: 6, look: [-13, -4] }],
			[0.8, { hip: [-8 * k, -14, 0.9], chest: 2.5, F: [56, 0.6], tilt: -2 }],
			[1.05, { hip: [-12 * k, 9, 1.4], chest: 7, girdle: 0.8, F: [70, 0.8], tilt: 16, head: 0, look: [-12, 6], B: [b0[0] - 7, b0[1] + 0.1], palm: -8 }],
			[1.36, { F: [30, 0.46], tilt: -5, hip: [3, -7, -0.4], chest: -1.5, girdle: -0.1, head: 2, look: [-5, 0] }],
			[1.8, { full: home }],
		],
		face: [[0, 'idle'], [0.1, 'blink'], [0.2, 'idle'], [0.72, 'blink'], [0.81, 'idle']],
	};
	// it did not: a breath in, the shoulders go, a small shake of the head, and up again
	out.convert_no = {
		duration: 1.9,
		poses: [
			[0, P({})],
			[0.24, P({ hip: [0, 6, 0], chest: -2, girdle: -0.1, head: -2.5, look: [-6, 5], F: [h0[0] + 5, h0[1] + 0.02], tilt: 3 })],
			[0.66, P({ hip: [5 * k, -15, -0.8], chest: 4.5, girdle: -0.35, head: 8, look: [-6, -10], F: [h0[0] - 15, h0[1] - 0.01], tilt: 12, B: [b0[0] + 3, b0[1] - 0.02], palm: 4 })],
			[0.84, { look: [-12, -9] }],
			[1.02, { look: [1, -9], hip: [5 * k, -15, -0.8], chest: 4 }],
			[1.2, { look: [-9, -8], head: 7, F: [h0[0] - 14, h0[1] - 0.01], tilt: 9 }],
			[1.5, { hip: [1, 3, 0], chest: -1, head: -1, look: [-3, 2], F: [h0[0] + 3, h0[1] + 0.01], tilt: -4, girdle: 0.1 }],
			[1.9, { full: home }],
		],
		face: [[0, 'idle'], [0.42, 'blink'], [0.6, 'idle'], [1.32, 'blink'], [1.42, 'idle']],
	};
	if (!old) {
		// a turn of the wrist from below, all the way round and up
		out.win_025 = {
			duration: 2.3,
			poses: [
				[0, P({})],
				[0.2, P({ hip: [-10, -14, 1.2], chest: 5, girdle: 0.6, head: 2, look: [-7, -4], F: [h0[0] + 12, h0[1] - 0.05], tilt: 12, B: [b0[0] - 6, b0[1] + 0.04], palm: -6 })],
				[0.46, { F: [-34, 0.5], tilt: -14, hip: [7, -18, -0.6], chest: -3, look: [6, -6], girdle: -0.5 }],
				[0.6, { F: [30, 0.62] }],
				[0.74, P({ hip: [12, 16, -1.2], chest: -5, girdle: -0.5, head: -1, look: [6, 10], F: [76, 0.92], tilt: 8, B: [b0[0] - 13, b0[1] + 0.16], palm: -18, footB: [0, 8] })],
				[1.11, P({ hip: [-13, 6, 1.6], chest: 7, girdle: 0.8, head: 2, look: [-11, 6], F: [88, 0.86], tilt: 24, B: [b0[0] - 8, b0[1] + 0.12], palm: -10 })],
				[1.42, { hip: [-10, -7, 1.2], chest: 5, F: [80, 0.74], tilt: 12, head: 6, look: [-10, -3] }],
				[1.76, { F: [44, 0.56], tilt: -6, hip: [4, -8, -0.4], chest: -2, girdle: -0.2 }],
				[1.98, { F: [h0[0] - 3, h0[1] - 0.01], tilt: 4, B: [b0[0] + 2, b0[1] - 0.01], palm: 3, head: 1, look: [-3, 0] }],
				[2.3, { full: home }],
			],
			face: [[0, 'idle'], [0.4, 'blink'], [0.5, 'idle'], [1.36, 'blink'], [1.46, 'idle']],
		};
		// torch up, on the toes, and held there
		out.win_03 = {
			duration: 2.3,
			poses: [
				[0, P({})],
				[0.18, P({ hip: [9, -28, -1.2], chest: -8, girdle: -0.8, head: -3, look: [3, -6], F: [h0[0] - 22, h0[1] + 0.02], tilt: -14, B: [b0[0] + 6, b0[1] - 0.04], palm: 6 })],
				[0.29, { F: [46, 0.62] }],
				[0.4, P({ hip: [-10, 26, 1.4], chest: 6, girdle: 0.8, head: -3, look: [-6, 13], F: [80, 0.94], tilt: 8, B: [b0[0] - 15, b0[1] + 0.18], palm: -20, footB: [-2, 14], footF: [0, 14] })],
				[1.12, P({ hip: [-12, 20, 1.6], chest: 7.5, girdle: 0.9, head: -1, look: [-9, 11], F: [84, 0.92], tilt: 14, B: [b0[0] - 13, b0[1] + 0.16], palm: -16, footB: [-2, 10], footF: [0, 10] })],
				[1.42, { hip: [-8, -13, 1], chest: 5, F: [74, 0.72], tilt: 10, footB: [0, 0], footF: [0, 0], head: 5, look: [-10, -3] }],
				[1.74, { F: [42, 0.56], tilt: -6, hip: [4, -7, -0.4], chest: -2, girdle: -0.2 }],
				[1.96, { F: [h0[0] - 3, h0[1] - 0.01], tilt: 4, B: [b0[0] + 2, b0[1] - 0.01], palm: 3, head: 1, look: [-3, 0] }],
				[2.3, { full: home }],
			],
			face: [[0, 'idle'], [0.12, 'blink'], [0.22, 'idle'], [1.34, 'blink'], [1.44, 'idle']],
		};
	}
	out.idle = out.idle_refined;
	return out;
}

/**
 * The coat and the beard follow the body: [inertia, strength, damping] of each physics link. Up to v9 the side panels
 * were so stiff that the hem moved 4 degrees in the biggest throw, i.e. not at all; the curator's beard swung more than
 * his coat. The marble girl's front panel was right already.
 */
const CLOTH = {
	alchemist: { robeFront: [0.7, 60, 0.88], robeFront_2: [0.8, 44, 0.88], robeFront_3: [0.85, 40, 0.88], beard1: [0.4, 110, 0.82], beard1_2: [0.35, 160, 0.86], beard1_3: [0.35, 160, 0.86] },
	homunculus: {},
	both: { robeL: [0.8, 48, 0.88], robeR: [0.8, 48, 0.88], robeL_2: [0.9, 34, 0.9], robeR_2: [0.9, 34, 0.9], robeL_3: [0.95, 30, 0.9], robeR_3: [0.95, 30, 0.9] },
};

const report = [];
for (const who of ['alchemist', 'homunculus']) {
	const dir = path.join(app, 'static/assets/castSpine43', who);
	const v9 = JSON.parse(fs.readFileSync(path.join(dir, 'cast-motion-v9.json'), 'utf8'));
	const v9Box = JSON.parse(fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'measure_v9.json'), 'utf8'))[who];
	const json = rerig(v9);
	for (const c of json.constraints) {
		const set = c.type === 'physics' ? { ...CLOTH.both, ...CLOTH[who] }[c.bone] : null;
		if (!set) continue;
		[c.inertia, c.strength, c.damping] = set;
		if (c.bone.startsWith('robe')) c.mix = 1;
	}
	const stage = new Stage(json);
	const set = acts(stage, who);
	const rows = [];
	for (const [name, spec] of Object.entries(set)) {
		if (only && !only.has(name)) continue;
		const { anim, maxWrist } = stage.clip(spec);
		const throwAt = name.startsWith('trans_out') ? stage.fastest(anim, name, 0.2, 0.8) : null;
		json.animations[name] = anim;
		rows.push(`${name} ${spec.duration}s wrist ${maxWrist.toFixed(0)}°${throwAt ? ` fastest ${throwAt.at.toFixed(3)}s ${throwAt.speed.toFixed(0)}u/s` : ''}`);
	}
	json.wildAlchemy = { ...json.wildAlchemy, v10: { built: '2026-12-25', release: RELEASE, windup: WINDUP, loopBeats: 2, releasedBeats: 4, measure: v9Box, clips: Object.keys(set) } };
	fs.writeFileSync(path.join(dir, 'cast-motion-v10.json'), JSON.stringify(json));
	report.push(`${who} ${(fs.statSync(path.join(dir, 'cast-motion-v10.json')).size / 1024).toFixed(0)} KB\n  ${rows.join('\n  ')}`);
}
console.log(report.join('\n'));
