// THE ACTING LIBRARY (2026-11-23, after Stake's notes on the sister games: "character animations feel clunky …
// refined easing curves, crossfades and secondary motion"). Lays 13 more moves onto BOTH shipped casts (Master,
// Apprentice) without regenerating the rig — like add_pour_clip.mjs, idempotent: rerun after editing a move.
//
//   node design/acting_library.mjs
//
// How they move: the size of each move is carried by the ROOT (a lean about the feet) and the HIP (a hop, a
// sway — the whole figure, rigidly), the torso follows a beat later, the head a beat after that; the arms stay
// well inside the rig's budget (MAX_SHOULDER 26 / MAX_ELBOW 22 in generate_monkey_spine.mjs: past them the art
// breaks) and never rise. The sash, pendant, ribbons and hem are the rig's own Spine physics: they follow
// whatever the body does. Keys are sampled at 30 fps with Catmull-Rom Bezier curves, so the velocity is
// continuous through every key (no dead stops), loops wrap at the seam, and every one-shot starts and ends on
// the idle pose so Mascot.svelte can cross-fade into and out of it.
//
// TOWARD the board: +rotation (CCW) leans toward -x, where the board is (pour_motion.mjs).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const T = 1; // + leans toward the board
const BEAT = 0.5;
const smooth = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
const hump2 = (t, a, len) => { const u = (t - a) / len; return u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 2; };
/** Catmull-Rom through (time, value) keys, flat at both ends */
const flow = (t, pts) => {
	if (t <= pts[0][0]) return pts[0][1];
	if (t >= pts[pts.length - 1][0]) return pts[pts.length - 1][1];
	for (let i = 0; i < pts.length - 1; i++) {
		const [t0, v0] = pts[i], [t1, v1] = pts[i + 1];
		if (t <= t1) {
			const h = t1 - t0;
			const m0 = i === 0 ? 0 : ((v1 - pts[i - 1][1]) / (t1 - pts[i - 1][0])) * h;
			const m1 = i + 2 >= pts.length ? 0 : ((pts[i + 2][1] - v0) / (pts[i + 2][0] - t0)) * h;
			const u = (t - t0) / h;
			return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (-2 * u ** 3 + 3 * u ** 2) * v1 + (u ** 3 - u ** 2) * m1;
		}
	}
	return pts[pts.length - 1][1];
};
const later = (pts, dt) => (t) => flow(t - dt, pts);

// each move: duration, loop?, and per bone channel functions of t
// channels: rot (degrees), x, y (hip translate)
const MOVES = {
	lookout: { D: 2.6, f: () => { const p = [[0, 0], [0.5, 1], [1.95, 1], [2.5, 0]]; const scan = (t) => Math.sin((2 * Math.PI * (t - 0.55)) / 1.4) * hump2(t, 0.55, 1.4);
		return { root: { rot: (t) => T * 2.6 * flow(t, p) }, hip: { x: (t) => -6 * flow(t, p) }, torso: { rot: (t) => T * 2 * later(p, 0.05)(t) }, head: { rot: (t) => T * (6 * later(p, 0.1)(t) + 3 * scan(t)) } }; } },
	peek: { D: 1.3, f: () => { const p = [[0, 0], [0.28, 1], [0.85, 1], [1.25, 0]];
		return { root: { rot: (t) => T * 3 * flow(t, p) }, hip: { x: (t) => -8 * flow(t, p), y: (t) => -3 * hump2(t, 0, 0.3) }, torso: { rot: (t) => T * 2.4 * later(p, 0.05)(t) }, head: { rot: (t) => T * 5 * later(p, 0.1)(t) } }; } },
	weightShift: { D: 2.6, f: () => { const p = [[0, 0], [0.55, 1], [1.2, 1], [1.8, -0.7], [2.15, -0.7], [2.6, 0]];
		return { root: { rot: (t) => 2.4 * flow(t, p) }, hip: { x: (t) => -7 * flow(t, p), y: (t) => -3 * Math.abs(flow(t, p)) }, torso: { rot: (t) => -1.4 * later(p, 0.06)(t) }, head: { rot: (t) => -2 * later(p, 0.13)(t) } }; } },
	headBob: { D: 2.0, f: () => { const on = (t) => smooth(t / 0.2) * smooth((2.0 - t) / 0.3); const ph = (t) => t / BEAT;
		return { hip: { y: (t) => -6 * Math.sin(Math.PI * ph(t)) ** 2 * on(t) }, torso: { rot: (t) => T * 1.8 * Math.sin(Math.PI * (ph(t) - 0.1)) * on(t) }, head: { rot: (t) => T * 4 * Math.sin(Math.PI * (ph(t) - 0.2)) ** 2 * on(t) } }; } },
	dance: { D: 2.0, loop: true, f: () => { const ph = (t) => t / BEAT; const hop = (t) => hump2(t, BEAT, 0.42) + hump2(t, 3 * BEAT, 0.42);
		return { root: { rot: (t) => 3 * Math.sin((2 * Math.PI * t) / (2 * BEAT)) }, hip: { y: (t) => -6 * Math.sin(Math.PI * ph(t)) ** 2 + 12 * hop(t) },
			torso: { rot: (t) => T * 1.8 * Math.sin(Math.PI * (ph(t) - 0.1)) }, head: { rot: (t) => T * 4 * Math.sin(Math.PI * (ph(t) - 0.2)) ** 2 - 2 * Math.sin((2 * Math.PI * (t - 0.12)) / (2 * BEAT)) },
			armL: { rot: (t) => 8 * Math.sin((2 * Math.PI * (t - 0.08)) / (2 * BEAT)) }, armR: { rot: (t) => 8 * Math.sin((2 * Math.PI * (t - 0.08)) / (2 * BEAT)) } }; } },
	nodOff: { D: 3.0, f: () => { const droop = (t) => flow(t, [[0, 0], [0.4, 0.15], [1.3, 0.7], [2.0, 1], [2.15, 1]]) * (1 - smooth((t - 2.15) / 0.12)); const wake = (t) => (t < 2.15 ? 0 : Math.exp(-4 * (t - 2.15)) * Math.sin(2 * Math.PI * 2 * (t - 2.15)));
		return { hip: { y: (t) => -5 * droop(t) + 10 * hump2(t, 2.15, 0.35) }, torso: { rot: (t) => T * 2 * droop(t) }, head: { rot: (t) => T * 9 * droop(t) - T * 4 * wake(t) }, armL: { rot: (t) => -4 * droop(t) }, armR: { rot: (t) => 4 * droop(t) } }; } },
	hopHop: { D: 1.4, f: () => ({ hip: { y: (t) => -5 * hump2(t, 0, 0.2) + 24 * hump2(t, 0.17, 0.32) - 4 * hump2(t, 0.47, 0.16) + 17 * hump2(t, 0.62, 0.3) - 4 * hump2(t, 0.9, 0.18) },
		torso: { rot: (t) => T * 1.5 * (hump2(t, 0.2, 0.3) - hump2(t, 0.64, 0.3)) }, head: { rot: (t) => -T * 3 * (hump2(t, 0.24, 0.3) + 0.7 * hump2(t, 0.68, 0.28)) + T * 4 * (hump2(t, 0.5, 0.2) + 0.7 * hump2(t, 0.94, 0.2)) },
		armL: { rot: (t) => -10 * (hump2(t, 0.2, 0.35) + 0.7 * hump2(t, 0.64, 0.33)) }, armR: { rot: (t) => 10 * (hump2(t, 0.2, 0.35) + 0.7 * hump2(t, 0.64, 0.33)) } }) },
	// a sway on the bar, not the beat: at 2 Hz the robe's own physics rang and stretched the hem (check_cast_flow)
	wiggle: { D: 2.0, f: () => { const on = (t) => smooth(t / 0.3) * smooth((2.0 - t) / 0.4); const w = (t, lag) => Math.sin((2 * Math.PI * (t - lag)) / (2 * BEAT));
		return { root: { rot: (t) => 2.4 * w(t, 0) * on(t) }, hip: { x: (t) => -2 * w(t, 0) * on(t), y: (t) => -3 * Math.sin((2 * Math.PI * t) / (2 * BEAT)) ** 2 * on(t) }, torso: { rot: (t) => 1.2 * w(t, 0.08) * on(t) }, head: { rot: (t) => -2 * w(t, 0.16) * on(t) } }; } },
	taDa: { D: 1.9, f: () => { const proud = [[0, 0], [0.5, 0], [0.75, 1], [1.25, 1], [1.65, 0]]; const out = [[0, 0], [0.22, -0.2], [0.55, 1], [1.25, 0.95], [1.7, 0]];
		return { root: { rot: (t) => -T * 2.2 * flow(t, proud) }, hip: { y: (t) => -6 * hump2(t, 0.05, 0.25) + 20 * hump2(t, 0.3, 0.32) }, head: { rot: (t) => -T * 5 * later(proud, 0.1)(t) },
			armL: { rot: (t) => -18 * flow(t, out) }, armL_fore: { rot: (t) => -12 * later(out, 0.06)(t) }, armR: { rot: (t) => 18 * flow(t, out) }, armR_fore: { rot: (t) => 12 * later(out, 0.06)(t) } }; } },
	// the tea master's bow: from the hips, the head going furthest and coming up last, the hands together in front
	bow: { D: 2.2, f: () => { const p = [[0, 0], [0.15, -0.15], [0.65, 1], [1.45, 1], [2.0, 0]];
		return { root: { rot: (t) => T * 3 * flow(t, p) }, hip: { x: (t) => -4 * flow(t, p) }, torso: { rot: (t) => T * 5 * later(p, 0.06)(t) }, head: { rot: (t) => T * 8 * later(p, 0.13)(t) },
			armL: { rot: (t) => 10 * later(p, 0.04)(t) }, armL_fore: { rot: (t) => 14 * later(p, 0.08)(t) }, armR: { rot: (t) => -10 * later(p, 0.04)(t) }, armR_fore: { rot: (t) => -14 * later(p, 0.08)(t) } }; } },
	sigh: { D: 2.4, f: () => { const k = [[0, 0], [0.7, -0.35], [1.15, 0.45], [1.8, 0.4], [2.4, 0]];
		return { hip: { y: (t) => flow(t, [[0, 0], [0.7, 4], [1.15, -7], [1.8, -6], [2.4, 0]]) }, torso: { rot: (t) => T * 3 * Math.max(0, flow(t, k)) / 0.45 },
			head: { rot: (t) => T * flow(t - 0.1, [[0, 0], [0.7, -2], [1.15, 7], [1.8, 6], [2.4, 0]]) }, armL: { rot: (t) => 3 * Math.max(0, flow(t, k)) / 0.45 }, armR: { rot: (t) => -3 * Math.max(0, flow(t, k)) / 0.45 } }; } },
	shakeHead: { D: 1.5, f: () => { const amp = (t) => 7 * Math.exp(-1.5 * Math.max(0, t - 0.15)) * smooth((t - 0.15) / 0.08) * smooth((1.35 - t) / 0.25);
		return { head: { rot: (t) => amp(t) * Math.sin((2 * Math.PI * (t - 0.15)) / 0.34) }, torso: { rot: (t) => -0.35 * amp(t) * Math.sin((2 * Math.PI * (t - 0.2)) / 0.34) }, hip: { y: (t) => -2 * hump2(t, 0.1, 1.3) } }; } },
	// the lean kept small: held, it lets the Apprentice's hairpin physics hang and drag her face mesh (check_cast_flow)
	anticipation: { D: 2.4, loop: true, f: () => ({ root: { rot: () => T * 1.1 }, hip: { x: () => -4, y: (t) => -2 + 1.2 * Math.sin((2 * Math.PI * 2 * t) / 2.4) },
		torso: { rot: (t) => T * (1.2 + 0.4 * Math.sin((2 * Math.PI * 2 * t) / 2.4)) }, head: { rot: (t) => T * (2.6 + 0.6 * Math.sin((2 * Math.PI * t) / 2.4)) } }) },
};

// faces: the cast's face cels are attachments on head_2_face (names as in the skeleton)
const FACES = {
	headBob: 'head_2_face_settle', dance: 'head_2_face_laugh_1', hopHop: 'head_2_face_peak', wiggle: 'head_2_face_settle', taDa: 'head_2_face_peak', bow: 'head_2_face_blink',
};

const r5 = (v) => Math.round(v * 1e5) / 1e5;
/** sample a channel at 30 fps and give each segment the Catmull-Rom Bezier through its neighbours */
function bake(fn, D, loop, fields) {
	const n = Math.max(2, Math.round(D * 30));
	const vals = Array.from({ length: n + 1 }, (_, i) => fields.map((f) => fn(f, (i / n) * D)));
	if (loop) vals[n] = vals[0];
	const at = (j, c) => (loop ? vals[((j % n) + n) % n][c] : vals[Math.max(0, Math.min(n, j))][c]);
	return vals.map((v, i) => {
		const time = r5((i / n) * D);
		const key = { time };
		fields.forEach((f, c) => (key[f] = r5(v[c])));
		if (i < n) {
			const h = D / n, t0 = time, t1 = r5(((i + 1) / n) * D), curve = [];
			fields.forEach((_, c) => {
				const m0 = (at(i + 1, c) - at(i - 1, c)) / 2, m1 = (at(i + 2, c) - at(i, c)) / 2;
				curve.push(r5(t0 + h / 3), r5(v[c] + m0 / 3), r5(t1 - h / 3), r5(vals[i + 1][c] - m1 / 3));
			});
			key.curve = curve;
		}
		return key;
	});
}

function clip(name, move, skeleton) {
	const ch = move.f();
	const bones = {};
	const has = new Set(skeleton.bones.map((b) => b.name));
	for (const [bone, c] of Object.entries(ch)) {
		if (!has.has(bone)) continue;
		bones[bone] = {};
		if (c.rot) bones[bone].rotate = bake((_, t) => c.rot(t), move.D, !!move.loop, ['value']);
		if (c.x || c.y) bones[bone].translate = bake((f, t) => (f === 'x' ? (c.x ? c.x(t) : 0) : c.y ? c.y(t) : 0), move.D, !!move.loop, ['x', 'y']);
	}
	const anim = { bones };
	// the face: the idle's own face slot keys, with this move's expression held through it
	const face = skeleton.slots.find((s) => s.name === 'head_2_face');
	const idleFace = skeleton.animations.idle?.slots?.head_2_face?.attachment;
	if (face && FACES[name]) {
		const skin = skeleton.skins?.[0]?.attachments?.head_2_face ?? {};
		const want = FACES[name] in skin ? FACES[name] : null;
		if (want) anim.slots = { head_2_face: { attachment: [{ time: 0, name: want }, ...(move.loop ? [] : [{ time: r5(move.D - 0.12), name: face.attachment }])] } };
	} else if (idleFace && !move.loop) {
		anim.slots = { head_2_face: { attachment: [{ time: 0, name: face?.attachment ?? null }] } };
	}
	return anim;
}

for (const dir of ['sushiMaster', 'sushiApprentice']) {
	const file = path.join(appRoot, 'static/assets/spines', dir, 'monkey.json');
	const raw = fs.readFileSync(file, 'utf8');
	const skeleton = JSON.parse(raw);
	for (const [name, move] of Object.entries(MOVES)) skeleton.animations[name] = clip(name, move, skeleton);
	fs.writeFileSync(file, JSON.stringify(skeleton, null, 2) + (raw.endsWith('\n') ? '\n' : ''));
	console.log(dir, 'acting library:', Object.keys(MOVES).length, 'moves');
}
