// Cast motion v4 (2026-11-22): secondary motion + the reactions the rig lacked.
//
//   node design/qa_cast/build_cast_v4.mjs [appDir]
//
// Reads static/assets/castSpine43/<who>/cast-signature-v1.json (left untouched,
// it is the rollback) and writes cast-motion-v4.json beside it:
//
//   physics   robeFront / robeL / robeR (and beard1 where the rig has one) get
//             Spine 4.3 physics constraints, so the coat and beard follow every
//             clip a beat late instead of only where idle_refined keyed them.
//             Conservative mix: the clips already key some follow-through.
//   clips     idle_look   looks down at the prop, blinks on the turn (3.6 s)
//             idle_shift  weight onto the back leg and back, robe trails (3.2 s)
//             idle_prop   lifts the prop to the face to inspect it (3.4 s)
//             react_small a nod, chest up, prop up a little (1.3 s) — base-game
//                         wins under the banner tier had no reaction at all
//             tease       leans in with the focused face (1.8 s) — four scatter
//                         cells on the board, one short of the feature
//
// Every new clip starts and ends on idle_refined's first pose, so a 0.3 s mix in
// and out is seamless; offsets ride on top of it. Keys are dense (30 fps) and
// eased with smoothstep (Spine's default handles, skill slot-motion-recipes §0.4).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const FPS = 30;
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const ease = (x) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
/** zero velocity AND acceleration at both ends: an IK arm amplifies smoothstep's end jerk */
const ease5 = (x) => { const u = clamp01(x); return u * u * u * (u * (u * 6 - 15) + 10); };
const bell2 = (x) => (x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x) ** 2);
/** 0 → 1 between a and b, held, 1 → 0 between c and d */
const hold = (t, a, b, c, d) => (t <= a ? 0 : t < b ? ease5((t - a) / (b - a)) : t <= c ? 1 : t < d ? 1 - ease5((t - c) / (d - c)) : 0);
/** follow-through: `f` delayed by `lag` s, with an overshoot of `over` x the move, settling */
const follow = (f, lag, over = 0.25) => (t) => {
  const v = f(t - lag);
  const dv = (f(t - lag) - f(t - lag - 0.12)) / 0.12; // still moving: lean into it
  return v + over * dv * 0.12;
};
/** eased keyframe track [[t, v], ...] */
const track = (t, pts) => {
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) { const [a, x] = pts[i - 1], [b, y] = pts[i]; if (t <= b) return x + (y - x) * ease5((t - a) / (b - a)); }
  return pts[pts.length - 1][1];
};

/** first value of a 4.3 channel timeline (0 when the channel is not keyed) */
const firstValue = (anim, bone, ch) => anim?.bones?.[bone]?.[ch]?.[0]?.value ?? 0;

// offsets per clip: { [bone]: { [channel]: (t) => offset } }, plus the head face
const CLIPS = {
  idle_look: {
    duration: 3.6,
    bones: {
      head: { rotate: (t) => -6 * hold(t, 0.35, 0.95, 2.4, 3.1) },
      chest: { rotate: (t) => -1.5 * hold(t, 0.45, 1.1, 2.5, 3.25) },
      handF: { rotate: (t) => -5 * hold(t, 0.5, 1.15, 2.35, 3.0) },
    },
    face: [[0, 'head_idle'], [0.42, 'head_blink'], [0.51, 'head_focus'], [2.3, 'head_blink'], [2.39, 'head_idle']],
  },
  idle_shift: {
    duration: 3.2,
    bones: {
      hip: {
        translatex: (t) => -7 * hold(t, 0.3, 1.05, 2.0, 2.85),
        translatey: (t) => -2.5 * (bell2((t - 0.3) / 0.75) + bell2((t - 2.0) / 0.85)),
      },
      chest: { rotate: (t) => 2 * hold(t, 0.38, 1.15, 2.08, 2.95) },
      head: { rotate: (t) => -1.6 * hold(t, 0.45, 1.25, 2.15, 3.05) },
      // the IK hands live under root: they move with the body or the arms stretch
      'ik-fist-front': { translatex: (t) => -7 * hold(t, 0.3, 1.05, 2.0, 2.85) },
      'ik-fist-back': { translatex: (t) => -7 * hold(t, 0.3, 1.05, 2.0, 2.85) },
      // the coat trails the hip: swings the other way, late, and settles
      robeFront: { rotate: follow((t) => 1.0 * hold(t, 0.3, 1.05, 2.0, 2.85), 0.12) },
      robeL: { rotate: follow((t) => 1.3 * hold(t, 0.3, 1.05, 2.0, 2.85), 0.16) },
      robeR: { rotate: follow((t) => 1.1 * hold(t, 0.3, 1.05, 2.0, 2.85), 0.14) },
    },
    face: [[0, 'head_idle'], [1.6, 'head_blink'], [1.69, 'head_idle']],
  },
  idle_prop: {
    duration: 3.4,
    bones: {
      'ik-fist-front': {
        translatex: (t) => -22 * hold(t, 0.35, 1.05, 2.25, 3.0),
        translatey: (t) => 42 * hold(t, 0.35, 1.05, 2.25, 3.0),
      },
      handF: { rotate: (t) => 9 * hold(t, 0.4, 1.12, 2.25, 3.0) + 2.5 * Math.sin(2 * Math.PI * (t - 1.1) / 1.2) * hold(t, 1.1, 1.3, 1.9, 2.25) },
      head: { rotate: (t) => -4.5 * hold(t, 0.45, 1.15, 2.3, 3.05) },
      chest: { rotate: (t) => -1 * hold(t, 0.4, 1.1, 2.3, 3.05) },
    },
    face: [[0, 'head_idle'], [0.3, 'head_blink'], [0.39, 'head_focus'], [2.2, 'head_idle']],
  },
  react_small: {
    duration: 1.3,
    bones: {
      hip: { translatey: (t) => track(t, [[0, 0], [0.12, -6], [0.36, 5], [0.62, -1.5], [0.95, 0], [1.3, 0]]) },
      chest: { rotate: (t) => track(t, [[0, 0], [0.12, -2], [0.38, 3], [0.7, 0.8], [1.05, 0], [1.3, 0]]) },
      head: { rotate: (t) => track(t, [[0, 0], [0.18, 2], [0.32, 4], [0.5, -5], [0.7, 2], [0.95, 0], [1.3, 0]]) },
      'ik-fist-front': { translatey: (t) => track(t, [[0, 0], [0.12, -6], [0.38, 22], [0.72, 18], [1.15, 0], [1.3, 0]]) },
      'ik-fist-back': { translatey: (t) => track(t, [[0, 0], [0.12, -6], [0.36, 5], [0.62, -1.5], [0.95, 0], [1.3, 0]]) },
      handF: { rotate: (t) => track(t, [[0, 0], [0.14, -3], [0.4, 12], [0.75, 9], [1.15, 0], [1.3, 0]]) },
      robeL: { rotate: (t) => track(t, [[0, 0], [0.2, 0], [0.42, 1.4], [0.66, -0.8], [0.9, 0.3], [1.15, 0], [1.3, 0]]) },
      robeR: { rotate: (t) => track(t, [[0, 0], [0.22, 0], [0.45, -1.2], [0.7, 0.7], [0.94, -0.2], [1.18, 0], [1.3, 0]]) },
    },
    face: [[0, 'head_idle'], [0.62, 'head_blink'], [0.71, 'head_idle']],
  },
  tease: {
    duration: 1.8,
    bones: {
      hip: {
        rotate: (t) => -2.5 * hold(t, 0.15, 0.55, 1.25, 1.7),
        translatex: (t) => 4 * hold(t, 0.15, 0.55, 1.25, 1.7),
      },
      chest: { rotate: (t) => -2 * hold(t, 0.2, 0.62, 1.3, 1.75) },
      head: { rotate: (t) => -4 * hold(t, 0.25, 0.7, 1.32, 1.78) },
      'ik-fist-front': { translatex: (t) => 12 * hold(t, 0.15, 0.6, 1.25, 1.72), translatey: (t) => 8 * hold(t, 0.15, 0.6, 1.25, 1.72) },
      'ik-fist-back': { translatex: (t) => 4 * hold(t, 0.15, 0.55, 1.25, 1.7) },
      handF: { rotate: (t) => -6 * hold(t, 0.2, 0.62, 1.28, 1.74) },
      // the hip leans 2.5 deg forward; the coat hangs, so it counter-rotates, late
      robeFront: { rotate: follow((t) => 1.6 * hold(t, 0.15, 0.55, 1.25, 1.7), 0.1) },
      robeL: { rotate: follow((t) => 2.0 * hold(t, 0.15, 0.55, 1.25, 1.7), 0.14) },
      robeR: { rotate: follow((t) => 1.8 * hold(t, 0.15, 0.55, 1.25, 1.7), 0.12) },
    },
    face: [[0, 'head_idle'], [0.28, 'head_focus'], [1.42, 'head_blink'], [1.51, 'head_idle']],
  },
};

/**
 * Big-win cheer (the BIG WIN banner and up had no cast reaction): dip, raise
 * the prop overhead, two pumps on the beat, chest up, lower. The overhead reach
 * is this rig's own trans_loop pose (the arm held up for the conversion) at 92%,
 * so the arm IK never straightens or flips.
 */
const cheerClip = (reach) => {
  const [rx, ry] = [reach[0] * 0.92, reach[1] * 0.92];
  const arm = (t) => track(t, [[0, 0], [0.15, -0.06], [0.45, 1.06], [0.6, 0.97], [0.78, 1.04], [0.95, 0.97], [1.12, 1.04], [1.3, 1], [1.55, 1], [2.05, 0], [2.2, 0]]);
  const bounce = (t) => track(t, [[0, 0], [0.15, -10], [0.42, 4], [0.6, -2], [0.78, 3], [0.95, -2], [1.12, 3], [1.35, 0], [2.2, 0]]);
  return {
    duration: 2.2,
    bones: {
      hip: { translatey: bounce },
      'ik-fist-back': { translatey: bounce },
      'ik-fist-front': { translatex: (t) => rx * arm(t), translatey: (t) => ry * arm(t) + bounce(t) },
      handF: { rotate: (t) => -14 * Math.min(1, Math.max(0, arm(t))) },
      chest: { rotate: (t) => track(t, [[0, 0], [0.15, -1.5], [0.45, 3], [1.3, 2.5], [1.9, 0], [2.2, 0]]) },
      head: { rotate: (t) => track(t, [[0, 0], [0.18, -2], [0.5, 5], [0.78, 3.5], [1.12, 5], [1.45, 4], [2.0, 0], [2.2, 0]]) },
      robeL: { rotate: (t) => track(t, [[0, 0], [0.25, 1.2], [0.5, -1], [0.85, 0.8], [1.2, -0.6], [1.6, 0.2], [2.2, 0]]) },
      robeR: { rotate: (t) => track(t, [[0, 0], [0.28, -1], [0.55, 0.9], [0.9, -0.7], [1.25, 0.5], [1.65, -0.15], [2.2, 0]]) },
    },
    face: [[0, 'head_idle'], [0.4, 'head_focus'], [1.25, 'head_blink'], [1.34, 'head_idle']],
  };
};

const PHYSICS = [
  // name, bone, inertia, strength, damping, mix
  ['phys-robe-front', 'robeFront', 0.4, 110, 0.85, 0.55],
  ['phys-robe-l', 'robeL', 0.45, 100, 0.85, 0.6],
  ['phys-robe-r', 'robeR', 0.45, 100, 0.85, 0.6],
  ['phys-beard', 'beard1', 0.5, 90, 0.82, 0.7],
];

const round = (v) => Math.round(v * 1e5) / 1e5;

function buildClip(json, spec) {
  const base = json.animations.idle_refined;
  const anim = { bones: {}, slots: {} };
  const n = Math.round(spec.duration * FPS);
  // every channel idle_refined keys is held at its first value (the shared rest pose)
  const channels = new Map();
  for (const [bone, chans] of Object.entries(base.bones ?? {})) for (const ch of Object.keys(chans)) channels.set(`${bone}|${ch}`, [bone, ch]);
  for (const [bone, chans] of Object.entries(spec.bones)) for (const ch of Object.keys(chans)) channels.set(`${bone}|${ch}`, [bone, ch]);
  const boneNames = new Set(json.bones.map((b) => b.name));
  for (const [bone, ch] of channels.values()) {
    if (!boneNames.has(bone)) continue;
    const b0 = firstValue(base, bone, ch);
    const f = spec.bones[bone]?.[ch];
    const keys = [];
    const val = (t) => b0 + (f ? f(t) : 0);
    // slope for Bezier handles: cubic Hermite through the samples keeps velocity
    // continuous across keys (linear dense keys left a velocity step at every key)
    const slope = (t) => (val(Math.min(spec.duration, t + 1e-3)) - val(Math.max(0, t - 1e-3))) / (Math.min(spec.duration, t + 1e-3) - Math.max(0, t - 1e-3));
    const step = 1 / FPS;
    for (let i = 0; i <= n; i++) {
      const t = i / FPS;
      if (!f && i > 0 && i < n) continue; // a held channel needs two keys
      const key = i === 0 ? { value: round(val(t)) } : { time: round(t), value: round(val(t)) };
      if (f && i < n) {
        const t1 = (i + 1) / FPS;
        key.curve = [round(t + step / 3), round(val(t) + slope(t) * step / 3), round(t1 - step / 3), round(val(t1) - slope(t1) * step / 3)];
      }
      keys.push(key);
    }
    ((anim.bones[bone] ??= {})[ch] = keys);
  }
  anim.slots.head = { attachment: spec.face.map(([time, name]) => (time === 0 ? { name } : { time, name })) };
  if (spec.face.at(-1)[0] < spec.duration) anim.slots.head.attachment.push({ time: spec.duration, name: 'head_idle' });
  return anim;
}

let report = [];
for (const who of ['alchemist', 'homunculus']) {
  const dir = path.join(app, 'static/assets/castSpine43', who);
  const src = path.join(dir, 'cast-signature-v1.json');
  if (!fs.existsSync(src)) continue;
  const json = JSON.parse(fs.readFileSync(src, 'utf8'));
  const boneNames = new Set(json.bones.map((b) => b.name));
  const faces = new Set(Object.keys((json.skins[0] ?? json.skins).attachments?.head ?? {}));
  for (const name of ['head_idle', 'head_blink', 'head_focus']) if (!faces.has(name)) throw new Error(`${who}: no ${name} face`);
  json.constraints = (json.constraints ?? []).filter((c) => !String(c.name).startsWith('phys-'));
  for (const [name, bone, inertia, strength, damping, mix] of PHYSICS) {
    if (!boneNames.has(bone)) continue;
    json.constraints.push({ name, type: 'physics', bone, rotate: 1, inertia, strength, damping, mass: 1, mix });
  }
  for (const [name, spec] of Object.entries(CLIPS)) json.animations[name] = buildClip(json, spec);
  // the cheer's overhead reach comes from this rig's own raised-arm hold
  const hold = json.animations.trans_loop?.bones?.['ik-fist-front'];
  const reach = hold ? [hold.translatex[0].value, hold.translatey[0].value] : [-110, 250];
  json.animations.cheer = buildClip(json, cheerClip(reach));
  json.wildAlchemy = { ...(json.wildAlchemy ?? {}), motionV4: { built: '2026-11-22', clips: [...Object.keys(CLIPS), 'cheer'], physics: PHYSICS.filter((p) => boneNames.has(p[1])).map((p) => p[1]) } };
  fs.writeFileSync(path.join(dir, 'cast-motion-v4.json'), JSON.stringify(json));
  report.push(`${who}: +${Object.keys(CLIPS).length + 1} clips (cheer reach ${reach.map((v) => v.toFixed(0)).join(',')}), physics on ${PHYSICS.filter((p) => boneNames.has(p[1])).map((p) => p[1]).join('/')}`);
}
console.log(report.join('\n'));
