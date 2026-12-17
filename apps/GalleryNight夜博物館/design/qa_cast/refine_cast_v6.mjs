// Cast v6 (2026-11-23): a fake-3D head and win reactions with a performance in them.
//
//   node --experimental-strip-types design/qa_cast/refine_cast_v6.mjs [appDir]
//
// Reads cast-motion-v5.json (left as the rollback) and writes cast-motion-v6.json,
// with the Spine editor's own tools (E:\stake\spine-generator\src\rig):
//
//   look     a `look` bone under the head. The three faces (idle / blink /
//            focus) become 6×6 meshes bound to the head, with a Gaussian share
//            painted to `look` (0.5 at the centre of the face, < 0.1 at the
//            outline — skill slot-motion-recipes §3 A). Moving `look` slides the
//            features more than the silhouette: the head reads as turning toward
//            the viewer or lifting its chin, which a single 3/4 drawing could
//            not do. The beard root follows it at 0.3 (editor "跟隨").
//   glances  look keys on the clips where the figure attends to something:
//            down at the prop (idle_look, idle_prop), out at the viewer
//            (react_small, cheer, signature), over at the board (tease).
//   win_01   rebuilt (the free games play it on every win up to 10x, the base
//            game on half the 15–25x wins). The v1 clip raised the can with a
//            dead face; now it follows §4.2: head turns first (0.15 s), a dip
//            with the body turned and the can drawn in (0.3 s), the raise with
//            the face changing on a blink (0.45 s), a HELD pose with two nods
//            (0.5–1.15 s), settle.
//   win_025  (FG figure, 10–25x) the same with two pumps and a longer hold.
//
// Every clip starts and ends on idle_refined's first pose. The arm reach is the
// rig's own trans_loop raised pose scaled down, so the IK arm never straightens.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const KIT = 'E:/stake/spine-generator/src/rig';
const D = await import(pathToFileURL(`${KIT}/doc.ts`).href);
const M = await import(pathToFileURL(`${KIT}/mesh.ts`).href);
const C = await import(pathToFileURL(`${KIT}/constraints.ts`).href);

const FPS = 30;
const clamp01 = (x) => Math.max(0, Math.min(1, x));
/** zero velocity and acceleration at both ends (an IK arm amplifies smoothstep's end jerk) */
const ease5 = (x) => { const u = clamp01(x); return u * u * u * (u * (u * 6 - 15) + 10); };
const track = (t, pts) => {
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) { const [a, x] = pts[i - 1], [b, y] = pts[i]; if (t <= b) return x + (y - x) * ease5((t - a) / (b - a)); }
  return pts[pts.length - 1][1];
};
const hold = (t, a, b, c, d) => (t <= a ? 0 : t < b ? ease5((t - a) / (b - a)) : t <= c ? 1 : t < d ? 1 - ease5((t - c) / (d - c)) : 0);
const round = (v) => Math.round(v * 1e5) / 1e5;
const firstValue = (anim, bone, ch) => anim?.bones?.[bone]?.[ch]?.[0]?.value ?? 0;
const clipLength = (anim) => {
  let t = 0;
  for (const chans of Object.values(anim.bones ?? {})) for (const keys of Object.values(chans)) for (const k of keys) t = Math.max(t, k.time ?? 0);
  for (const s of Object.values(anim.slots ?? {})) for (const keys of Object.values(s)) for (const k of keys) t = Math.max(t, k.time ?? 0);
  return t;
};

/** dense 30 fps keys with Hermite handles (velocity continuous across keys), as build_cast_v4.mjs */
function denseKeys(val, duration) {
  const n = Math.round(duration * FPS);
  const step = duration / n;
  const slope = (t) => { const a = Math.max(0, t - 1e-3), b = Math.min(duration, t + 1e-3); return (val(b) - val(a)) / (b - a); };
  const keys = [];
  for (let i = 0; i <= n; i++) {
    const t = i * step;
    const key = i === 0 ? { value: round(val(t)) } : { time: round(t), value: round(val(t)) };
    if (i < n) {
      const t1 = (i + 1) * step;
      key.curve = [round(t + step / 3), round(val(t) + (slope(t) * step) / 3), round(t1 - step / 3), round(val(t1) - (slope(t1) * step) / 3)];
    }
    keys.push(key);
  }
  return keys;
}

/** a whole clip on idle_refined's rest pose: every idle channel held, spec channels offset */
function buildClip(json, spec) {
  const base = json.animations.idle_refined;
  const anim = { bones: {}, slots: {} };
  const channels = new Map();
  for (const [bone, chans] of Object.entries(base.bones ?? {})) for (const ch of Object.keys(chans)) channels.set(`${bone}|${ch}`, [bone, ch]);
  for (const [bone, chans] of Object.entries(spec.bones)) for (const ch of Object.keys(chans)) channels.set(`${bone}|${ch}`, [bone, ch]);
  const boneNames = new Set(json.bones.map((b) => b.name));
  for (const [bone, ch] of channels.values()) {
    if (!boneNames.has(bone)) continue;
    const b0 = firstValue(base, bone, ch);
    const f = spec.bones[bone]?.[ch];
    ((anim.bones[bone] ??= {})[ch] = f ? denseKeys((t) => b0 + f(t), spec.duration) : [{ value: round(b0) }, { time: spec.duration, value: round(b0) }]);
  }
  anim.slots.head = { attachment: spec.face.map(([time, name]) => (time === 0 ? { name } : { time, name })) };
  if (spec.face.at(-1)[0] < spec.duration) anim.slots.head.attachment.push({ time: spec.duration, name: 'head_idle' });
  return anim;
}

// ── win reactions ────────────────────────────────────────────────────────────
// look(t) in WORLD px: dx + = screen right, dy + = up (converted to the head's frame below)
const winSpec = (reach, big) => {
  const [rx, ry] = reach;
  const D1 = big ? 2.0 : 1.6;
  const arm = big
    ? (t) => track(t, [[0, 0], [0.15, 0], [0.3, -0.1], [0.5, 0.88], [0.66, 0.78], [0.84, 0.9], [1.0, 0.8], [1.18, 0.9], [1.4, 0.86], [1.78, 0], [2.0, 0]])
    : (t) => track(t, [[0, 0], [0.15, 0], [0.3, -0.1], [0.48, 0.66], [0.62, 0.6], [0.9, 0.64], [1.15, 0.6], [1.42, 0], [1.6, 0]]);
  const bounce = big
    ? (t) => track(t, [[0, 0], [0.15, 0], [0.3, -15], [0.5, 6], [0.66, -3], [0.84, 3], [1.0, -3], [1.18, 3], [1.4, 0], [2.0, 0]])
    : (t) => track(t, [[0, 0], [0.15, 0], [0.3, -13], [0.48, 5], [0.62, -1.5], [0.9, 1.5], [1.15, 0], [1.6, 0]]);
  return {
    duration: D1,
    bones: {
      hip: {
        translatey: bounce,
        // the body turns into the dip and opens on the raise
        rotate: big ? (t) => track(t, [[0, 0], [0.3, -2.4], [0.55, 1.4], [1.4, 1], [1.85, 0], [2.0, 0]]) : (t) => track(t, [[0, 0], [0.3, -2.2], [0.5, 1.2], [1.1, 0.6], [1.45, 0], [1.6, 0]]),
      },
      'ik-fist-back': { translatey: bounce },
      'ik-fist-front': { translatex: (t) => rx * arm(t), translatey: (t) => ry * arm(t) + bounce(t) },
      // follow-through: the wrist trails the arm, the chest trails the hip (hub review: secondary motion)
      handF: { rotate: (t) => -12 * clamp01(arm(t - 0.08)) },
      chest: {
        rotate: big
          ? (t) => track(t - 0.05, [[0, 0], [0.15, 0.5], [0.3, -3], [0.52, 4], [0.84, 3], [1.18, 4], [1.5, 2], [1.9, 0], [2.0, 0]])
          : (t) => track(t - 0.05, [[0, 0], [0.15, 0.5], [0.3, -3], [0.5, 3.5], [0.9, 2.6], [1.15, 3], [1.5, 0], [1.6, 0]]),
      },
      // the head leads: turns first, then nods through the hold
      head: {
        rotate: big
          ? (t) => track(t, [[0, 0], [0.15, 2.5], [0.3, -2.5], [0.55, 6], [0.75, 4], [0.9, 6], [1.06, 4], [1.22, 6], [1.85, 0], [2.0, 0]])
          : (t) => track(t, [[0, 0], [0.15, 2.5], [0.3, -2], [0.52, 5], [0.7, 3], [0.86, 5], [1.02, 3.2], [1.48, 0], [1.6, 0]]),
      },
    },
    look: big
      ? { dx: (t) => track(t, [[0, 0], [0.12, 0], [0.3, -22], [1.5, -20], [1.85, 0], [2.0, 0]]), dy: (t) => track(t, [[0, 0], [0.3, -4], [0.55, 8], [1.4, 7], [1.85, 0], [2.0, 0]]) }
      : { dx: (t) => track(t, [[0, 0], [0.12, 0], [0.3, -20], [1.2, -18], [1.5, 0], [1.6, 0]]), dy: (t) => track(t, [[0, 0], [0.3, -4], [0.5, 7], [1.15, 6], [1.5, 0], [1.6, 0]]) },
    face: big
      ? [[0, 'head_idle'], [0.24, 'head_focus'], [0.46, 'head_blink'], [0.55, 'head_idle'], [1.55, 'head_blink'], [1.64, 'head_idle']]
      : [[0, 'head_idle'], [0.24, 'head_focus'], [0.44, 'head_blink'], [0.53, 'head_idle'], [1.3, 'head_blink'], [1.39, 'head_idle']],
  };
};

// glances added to existing clips (world px, see above); each starts and ends at 0
const GLANCES = {
  idle_look: { dx: (t) => 5 * hold(t, 0.33, 0.9, 2.38, 3.05), dy: (t) => -9 * hold(t, 0.33, 0.9, 2.38, 3.05) },
  idle_prop: { dx: (t) => 6 * hold(t, 0.42, 1.1, 2.28, 3.0), dy: (t) => -7 * hold(t, 0.42, 1.1, 2.28, 3.0) },
  react_small: { dx: (t) => track(t, [[0, 0], [0.15, -12], [0.7, -10], [1.1, 0], [1.3, 0]]), dy: (t) => track(t, [[0, 0], [0.36, 5], [0.8, 3], [1.15, 0], [1.3, 0]]) },
  tease: { dx: (t) => -16 * hold(t, 0.2, 0.62, 1.28, 1.74), dy: (t) => -3 * hold(t, 0.2, 0.62, 1.28, 1.74) },
  cheer: { dx: (t) => track(t, [[0, 0], [0.2, -14], [1.45, -12], [2.0, 0], [2.2, 0]]), dy: (t) => track(t, [[0, 0], [0.18, -3], [0.5, 9], [1.45, 8], [2.0, 0], [2.2, 0]]) },
  signature: { dx: (t, T) => track(t, [[0, 0], [0.3, 0], [0.7, -14], [1.6, -12], [2.2, 0], [T, 0]]), dy: (t, T) => track(t, [[0, 0], [0.7, 4], [1.6, 3], [2.2, 0], [T, 0]]) },
};

const report = [];
for (const who of ['alchemist', 'homunculus']) {
  const dir = path.join(app, 'static/assets/castSpine43', who);
  const src = path.join(dir, 'cast-motion-v5.json');
  if (!fs.existsSync(src)) continue;
  const j = JSON.parse(fs.readFileSync(src, 'utf8'));
  const skin = j.skins.find((s) => s.name === 'default') ?? j.skins[0];
  const faces = Object.keys(skin.attachments.head);
  const face0 = skin.attachments.head.head_idle;

  // 1. the look bone at the centre of the face drawing, and the faces as meshes
  D.addBone(j, { name: 'look', parent: 'head', x: face0.x, y: face0.y, rotation: 0, length: 0, color: 'e67e22ff' });
  const mats = D.worldMatrices(j);
  const L = mats.get('look');
  const R = 0.42 * Math.min(face0.width, face0.height);
  for (const name of faces) {
    const ref = M.regionToMesh(j, 'head', name, 6, 6);
    M.bindAuto(j, ref, ['head'], 1);
    const world = M.restWorld(j, ref, D.worldMatrices(j));
    const amounts = [];
    for (let i = 0; i < world.length / 2; i++) {
      const rr = ((world[i * 2] - L.x) ** 2 + (world[i * 2 + 1] - L.y) ** 2) / (R * R);
      amounts.push(0.5 * Math.exp(-rr / 0.4));
    }
    M.paintWeight(j, ref, 'look', amounts);
  }
  // the beard hangs off the chin: it follows the look a little, before its physics runs
  if (j.bones.some((b) => b.name === 'beard1')) {
    const name = C.addFollow(j, { bones: ['beard1'], source: 'look', props: ['x', 'y'], scale: 0.3, name: 'beard_follow_look' });
    const k = j.constraints.findIndex((c) => c.name === name);
    const [c] = j.constraints.splice(k, 1);
    const firstPhys = j.constraints.findIndex((x) => x.type === 'physics' && String(x.bone).startsWith('beard1'));
    j.constraints.splice(firstPhys < 0 ? j.constraints.length : firstPhys, 0, c);
  }

  // world (dx right, dy up) → the head's frame (look's x/y live in its parent, the head)
  const H = mats.get('head');
  const det = H.a * H.d - H.b * H.c;
  const toLocal = (dx, dy) => [(H.d * dx - H.b * dy) / det, (-H.c * dx + H.a * dy) / det];
  const lookChannels = (fx, fy) => ({
    translatex: (t) => toLocal(fx(t), fy(t))[0],
    translatey: (t) => toLocal(fx(t), fy(t))[1],
  });

  // 2. the reworked wins
  const raised = j.animations.trans_loop?.bones?.['ik-fist-front'];
  const reach = raised ? [raised.translatex[0].value, raised.translatey[0].value] : [-110, 250];
  const rebuilt = [];
  for (const [name, big] of [['win_01', false], ['win_025', true]]) {
    if (!j.animations[name]) continue;
    const spec = winSpec(reach, big);
    spec.bones.look = lookChannels(spec.look.dx, spec.look.dy);
    j.animations[name] = buildClip(j, spec);
    rebuilt.push(name);
  }

  // 3. glances on the existing clips
  const glanced = [];
  for (const [name, g] of Object.entries(GLANCES)) {
    const anim = j.animations[name];
    if (!anim) continue;
    const T = clipLength(anim);
    const ch = lookChannels((t) => g.dx(t, T), (t) => g.dy(t, T));
    (anim.bones ??= {}).look = { translatex: denseKeys(ch.translatex, T), translatey: denseKeys(ch.translatey, T) };
    glanced.push(name);
  }

  const problems = D.validate(j);
  if (problems.length) throw new Error(`${who}: ${problems.join('; ')}`);
  j.wildAlchemy = { ...(j.wildAlchemy ?? {}), v6: { built: '2026-11-23', faces, lookRadius: Math.round(R), rebuilt, glanced } };
  fs.writeFileSync(path.join(dir, 'cast-motion-v6.json'), JSON.stringify(j));
  report.push(`${who}: faces ${faces.join('/')} meshed (look R ${Math.round(R)}), rebuilt ${rebuilt.join(', ')}, glances ${glanced.join(', ')}`);
}
console.log(report.join('\n'));
