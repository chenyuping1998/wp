// Cast v7 (2026-11-23, second pass): the conversion is performed, the reactions read.
//
//   node --experimental-strip-types design/qa_cast/refine_cast_v7.mjs [appDir]
//
// Reads cast-motion-v6.json (left as the rollback) and writes cast-motion-v7.json.
//
//   conversion   trans_in / trans_loop / trans_out / trans_back (and the FG
//                figure's _02 set) were the v1 clips: raise the prop, hold it
//                dead still through the spin, dissolve 0.2 s into trans_out
//                before anything moved. Now, per skill slot-motion-recipes §4.2
//                (道具發射: anticipation → fire → hold):
//                  trans_in    a dip, then the prop goes up with an overshoot,
//                              eyes on it, the focused face
//                  trans_loop  the prop SHAKES (4 Hz, the wrist a beat behind),
//                              the body bobs at 2 Hz — charging; _02 stirs it
//                              in circles instead
//                  trans_out   crouch (0.14 s), spring up onto the toes and snap
//                              the prop toward the board (0.28 s), `cast_release`
//                              at 0.30 s — the game launches the swarm from the
//                              prop's tip at that instant (CastAlchemy →
//                              WildTransfer's cast stream) and fades the figure
//                  trans_back  drops back in from the hop, squash, the prop
//                              comes down, a satisfied nod at the board
//                The raised hand never goes above v1's raised pose (the arm
//                shortens as the body rises): the layout measures every clip's
//                highest point (castRig43 measure.top), and it must not move.
//   outcome      convert_yes / convert_no: the figure answers the reveal (pumps at
//                the board for a WILD, deflates when every person held)
//   reactions    the body channels (hip, chest, neck, head, look, the robe roots)
//                of react_small, tease, cheer, win_01, win_025, signature and the
//                idle variations scaled about the rest pose — the first versions
//                moved a few px at the size the figure is drawn.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const FPS = 30;
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const ease5 = (x) => { const u = clamp01(x); return u * u * u * (u * (u * 6 - 15) + 10); };
const track = (t, pts) => {
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) { const [a, x] = pts[i - 1], [b, y] = pts[i]; if (t <= b) return x + (y - x) * ease5((t - a) / (b - a)); }
  return pts[pts.length - 1][1];
};
const round = (v) => Math.round(v * 1e5) / 1e5;
const TAU = 2 * Math.PI;
const firstValue = (anim, bone, ch) => anim?.bones?.[bone]?.[ch]?.[0]?.value ?? 0;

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
  // a loop keeps its face across the seam (a closing key would flash for a frame)
  if (!spec.loop && spec.face.at(-1)[0] < spec.duration) anim.slots.head.attachment.push({ time: spec.duration, name: 'head_idle' });
  if (spec.events?.length) anim.events = spec.events.map(([time, name]) => (time ? { time, name } : { name }));
  return anim;
}

// ── the conversion set ───────────────────────────────────────────────────────
// R: the v1 raised hand (trans_loop's IK target). `look` is the head-frame pose;
// toLook maps world (dx right, dy up) into it.
function conversionClips(R, toLook, variant) {
  const [rx, ry] = R;
  // the raised pose every clip in the set meets
  const RAISED = { handF: -14, chest: 2.5, head: 6, lookX: 6, lookY: 9 };
  const look = (fx, fy) => ({ translatex: (t) => toLook(fx(t), fy(t))[0], translatey: (t) => toLook(fx(t), fy(t))[1] });
  const two = variant === '_02';

  const transIn = (() => {
    const dipD = two ? -12 : -9;
    const a = (t) => track(t, [[0, 0], [0.12, -0.12], [0.4, 1.04], [0.5, 1]]);
    const dip = (t) => track(t, [[0, 0], [0.12, dipD], [0.38, 3], [0.5, 0]]);
    return {
      duration: 0.5,
      bones: {
        hip: { translatey: dip },
        'ik-fist-back': { translatey: dip },
        'ik-fist-front': { translatex: (t) => rx * a(t), translatey: (t) => ry * a(t) + dip(t) },
        handF: { rotate: (t) => RAISED.handF * clamp01(a(t - 0.05)) },
        // the chest trails the hip's dip, the head trails the chest (secondary motion)
        chest: { rotate: (t) => track(t - 0.04, [[0, 0], [0.11, -2], [0.38, 3], [0.46, RAISED.chest]]) },
        // the head follows the chest a beat late (hub review: secondary motion), landing on RAISED at 0.5
        head: { rotate: (t) => track(t - 0.04, [[0, 0], [0.1, -2], [0.32, two ? 8 : 7], [0.46, RAISED.head]]) },
        look: look((t) => track(t, [[0, 0], [0.1, -4], [0.36, 7], [0.5, RAISED.lookX]]), (t) => track(t, [[0, 0], [0.1, -4], [0.36, 10], [0.5, RAISED.lookY]])),
      },
      face: [[0, 'head_idle'], [0.08, 'head_blink'], [0.17, 'head_focus']],
      events: [[0, 'foretell']],
    };
  })();

  const transLoop = (() => {
    const bob = (t) => -2.5 * (1 - Math.cos(TAU * 2 * t));
    const shakeX = two ? (t) => 10 * Math.cos(TAU * 2 * t) - 10 : (t) => 5 * Math.sin(TAU * 4 * t + 0.5);
    // never above the raised pose (layout), so the shake hangs below it
    const shakeY = two ? (t) => 10 * Math.sin(TAU * 2 * t) - 10 : (t) => -11 * (0.5 - 0.5 * Math.cos(TAU * 4 * t));
    const wrist = two ? (t) => 10 * Math.sin(TAU * 2 * t - 1.2) : (t) => 9 * Math.sin(TAU * 4 * t - 0.9);
    return {
      duration: 1.0,
      loop: true,
      bones: {
        hip: { translatey: bob },
        'ik-fist-back': { translatey: bob },
        'ik-fist-front': { translatex: (t) => rx + shakeX(t), translatey: (t) => ry + shakeY(t) + bob(t) },
        handF: { rotate: (t) => RAISED.handF + wrist(t) },
        chest: { rotate: (t) => RAISED.chest + 1.2 * Math.sin(TAU * 2 * t - 0.6) },
        head: { rotate: (t) => RAISED.head + 1.0 * Math.sin(TAU * 2 * t - 1.2) },
        look: look(() => RAISED.lookX, (t) => RAISED.lookY + 1.5 * Math.sin(TAU * 2 * t - 1.2)),
      },
      face: [[0, 'head_focus']],
    };
  })();

  const transOut = (() => {
    const hip = (t) => track(t, [[0, 0], [0.14, -14], [0.3, 18], [0.45, 20], [1.0, 22]]);
    // the hand rises with the body only as far as the raised pose allows
    const handY = (t) => Math.min(ry, ry * track(t, [[0, 1], [0.14, 0.9], [0.3, 1], [1, 1]]) + hip(t) - Math.max(0, hip(t)));
    const flick = two ? [[0, RAISED.handF], [0.14, -28], [0.28, 22], [0.4, 14], [1, 12]] : [[0, RAISED.handF], [0.14, -24], [0.28, 16], [0.4, 10], [1, 8]];
    const feet = (t) => track(t, [[0, 0], [0.2, 0], [0.3, 10], [1, 12]]);
    return {
      duration: 1.0,
      bones: {
        hip: { translatey: hip },
        'ik-fist-back': { translatey: hip },
        'ik-foot-back': { translatey: feet },
        'ik-foot-front': { translatey: feet },
        'ik-fist-front': { translatex: (t) => rx * track(t, [[0, 1], [0.14, 0.94], [0.3, 1], [1, 1]]), translatey: handY },
        // the wrist snaps a beat after the body springs, the head follows the chest
        handF: { rotate: (t) => track(t - 0.05, flick) },
        chest: { rotate: (t) => track(t, [[0, RAISED.chest], [0.14, -1.5], [0.28, 5], [1, 4]]) },
        head: { rotate: (t) => track(t - 0.04, [[0, RAISED.head], [0.14, 1], [0.28, 9], [1, 8]]) },
        look: look((t) => track(t, [[0, RAISED.lookX], [0.14, 2], [0.28, -14], [1, -14]]), (t) => track(t, [[0, RAISED.lookY], [0.14, 4], [0.28, 8], [1, 8]])),
      },
      face: [[0, 'head_focus'], [0.24, 'head_blink'], [0.32, 'head_idle']],
      events: [[0.3, 'cast_release']],
    };
  })();

  const transBack = (() => {
    const hip = (t) => track(t, [[0, 20], [0.22, -12], [0.4, 3], [0.6, -1], [0.85, 0], [1.53, 0]]);
    const a = (t) => track(t, [[0, 0.75], [0.22, 0.55], [0.6, 0.12], [0.9, 0], [1.53, 0]]);
    return {
      duration: 1.53,
      bones: {
        hip: { translatey: hip },
        'ik-fist-back': { translatey: hip },
        'ik-foot-back': { translatey: (t) => track(t, [[0, 12], [0.22, 0], [1.53, 0]]) },
        'ik-foot-front': { translatey: (t) => track(t, [[0, 12], [0.22, 0], [1.53, 0]]) },
        'ik-fist-front': { translatex: (t) => rx * a(t), translatey: (t) => Math.min(ry, ry * a(t) + hip(t)) },
        handF: { rotate: (t) => track(t, [[0, 8], [0.3, -6], [0.7, 0], [1.53, 0]]) },
        chest: { rotate: (t) => track(t, [[0, 3], [0.22, -3], [0.5, 1.5], [0.9, 0], [1.53, 0]]) },
        head: { rotate: (t) => track(t, [[0, 6], [0.22, -3], [0.5, 4], [0.75, 2], [0.95, 3.5], [1.3, 0], [1.53, 0]]) },
        look: look((t) => track(t, [[0, -10], [0.6, -12], [1.2, 0], [1.53, 0]]), (t) => track(t, [[0, 4], [0.5, 5], [1.2, 0], [1.53, 0]])),
      },
      face: [[0, 'head_idle'], [0.7, 'head_blink'], [0.79, 'head_idle']],
    };
  })();
  return { transIn, transLoop, transOut, transBack };
}

// ── after the reveal: the figure answers the outcome (11-23, third pass) ──────
// convert_yes  at least one WILD came up: two pumps toward the board, eyes on it
// convert_no   every person held (free games only): deflates, a sigh, looks away
function outcomeClips(R, toLook) {
  const [rx, ry] = R;
  const look = (fx, fy) => ({ translatex: (t) => toLook(fx(t), fy(t))[0], translatey: (t) => toLook(fx(t), fy(t))[1] });
  const yesArm = (t) => track(t, [[0, 0], [0.12, -0.08], [0.38, 0.62], [0.52, 0.5], [0.7, 0.66], [0.86, 0.52], [1.02, 0.62], [1.3, 0.1], [1.5, 0]]);
  const yesHip = (t) => track(t, [[0, 0], [0.12, -10], [0.36, 6], [0.52, -2], [0.7, 3], [0.86, -2], [1.02, 2], [1.3, 0], [1.5, 0]]);
  const yes = {
    duration: 1.5,
    bones: {
      hip: { translatey: yesHip },
      'ik-fist-back': { translatey: yesHip },
      'ik-fist-front': { translatex: (t) => rx * yesArm(t), translatey: (t) => ry * yesArm(t) + yesHip(t) },
      handF: { rotate: (t) => -12 * clamp01(yesArm(t - 0.06)) },
      chest: { rotate: (t) => track(t - 0.04, [[0, 0], [0.12, -2.5], [0.38, 4], [0.7, 3], [1.02, 3.5], [1.4, 0], [1.46, 0]]) },
      head: { rotate: (t) => track(t - 0.08, [[0, 0], [0.14, -2], [0.4, 6], [0.56, 3], [0.72, 6], [0.88, 3], [1.04, 5], [1.38, 0], [1.42, 0]]) },
      look: look((t) => track(t, [[0, 0], [0.1, -6], [0.3, -20], [1.2, -18], [1.45, 0], [1.5, 0]]), (t) => track(t, [[0, 0], [0.3, 5], [1.1, 5], [1.45, 0], [1.5, 0]])),
    },
    face: [[0, 'head_idle'], [0.1, 'head_blink'], [0.19, 'head_focus'], [0.62, 'head_blink'], [0.71, 'head_idle']],
  };
  const noHip = (t) => track(t, [[0, 0], [0.2, 2], [0.5, -7], [1.1, -6], [1.5, 0], [1.6, 0]]);
  const noArm = (t) => track(t, [[0, 0], [0.5, -0.06], [1.1, -0.05], [1.5, 0], [1.6, 0]]);
  const no = {
    duration: 1.6,
    bones: {
      hip: { translatey: noHip },
      'ik-fist-back': { translatey: noHip },
      'ik-fist-front': { translatex: (t) => rx * noArm(t), translatey: (t) => ry * noArm(t) + noHip(t) },
      handF: { rotate: (t) => track(t - 0.06, [[0, 0], [0.55, 8], [1.1, 7], [1.5, 0]]) },
      chest: { rotate: (t) => track(t - 0.05, [[0, 0], [0.2, 1], [0.55, -3.5], [1.1, -3], [1.5, 0], [1.55, 0]]) },
      head: { rotate: (t) => track(t - 0.1, [[0, 0], [0.25, 1.5], [0.6, -6], [0.8, -4], [1.0, -6], [1.2, -5], [1.45, 0], [1.5, 0]]) },
      look: look((t) => track(t, [[0, 0], [0.3, -10], [0.6, 4], [1.2, 4], [1.55, 0], [1.6, 0]]), (t) => track(t, [[0, 0], [0.6, -9], [1.2, -8], [1.55, 0], [1.6, 0]])),
    },
    face: [[0, 'head_idle'], [0.32, 'head_blink'], [0.41, 'head_focus'], [1.3, 'head_blink'], [1.39, 'head_idle']],
  };
  return { yes, no };
}

// ── reaction gain ────────────────────────────────────────────────────────────
const GAIN = { react_small: 1.5, tease: 1.4, cheer: 1.3, win_01: 1.35, win_025: 1.3, signature: 1.3, idle_look: 1.25, idle_shift: 1.25, idle_prop: 1.2 };
const BODY = ['hip', 'chest', 'neck', 'head', 'look', 'robeFront', 'robeL', 'robeR', 'ik-fist-back'];
/** the raised arm is not scaled where it is already near full reach */
const ARM_OK = new Set(['react_small', 'tease', 'win_01', 'idle_look', 'idle_shift', 'idle_prop']);
function amplify(json, name, k) {
  const anim = json.animations[name];
  const base = json.animations.idle_refined;
  if (!anim) return false;
  const bones = [...BODY, ...(ARM_OK.has(name) ? ['ik-fist-front', 'handF'] : ['handF'])];
  for (const bone of bones) {
    const chans = anim.bones?.[bone];
    if (!chans) continue;
    for (const ch of ['rotate', 'translatex', 'translatey']) {
      const keys = chans[ch];
      if (!keys) continue;
      const b0 = firstValue(base, bone, ch);
      const kk = bone === 'ik-fist-front' ? Math.min(k, 1.2) : bone === 'handF' ? Math.min(k, 1.2) : k;
      for (const key of keys) {
        key.value = round(b0 + kk * ((key.value ?? 0) - b0));
        if (Array.isArray(key.curve)) {
          key.curve[1] = round(b0 + kk * (key.curve[1] - b0));
          key.curve[3] = round(b0 + kk * (key.curve[3] - b0));
        }
      }
    }
  }
  return true;
}

const report = [];
for (const who of ['alchemist', 'homunculus']) {
  const dir = path.join(app, 'static/assets/castSpine43', who);
  const src = path.join(dir, 'cast-motion-v6.json');
  if (!fs.existsSync(src)) continue;
  const j = JSON.parse(fs.readFileSync(src, 'utf8'));
  if (!j.bones.some((b) => b.name === 'look')) throw new Error(`${who}: v6 has no look bone`);
  const raised = j.animations.trans_loop.bones['ik-fist-front'];
  const R = [raised.translatex[0].value, raised.translatey[0].value];
  // world (dx right, dy up) → the head's frame, at the setup pose (as v6)
  const head = (() => {
    let a = 0;
    for (let b = j.bones.find((x) => x.name === 'head'); b; b = j.bones.find((x) => x.name === b.parent)) a += b.rotation ?? 0;
    return (a * Math.PI) / 180;
  })();
  const toLook = (dx, dy) => [dx * Math.cos(head) + dy * Math.sin(head), -dx * Math.sin(head) + dy * Math.cos(head)];

  const amped = Object.entries(GAIN).filter(([name, k]) => amplify(j, name, k)).map(([n]) => n);
  const rebuilt = [];
  for (const variant of ['', '_02']) {
    if (!j.animations[`trans_loop${variant}`]) continue;
    const c = conversionClips(R, toLook, variant);
    j.animations[`trans_in${variant}`] = buildClip(j, c.transIn);
    j.animations[`trans_loop${variant}`] = buildClip(j, c.transLoop);
    j.animations[`trans_out${variant}`] = buildClip(j, c.transOut);
    rebuilt.push(`trans_in${variant}`, `trans_loop${variant}`, `trans_out${variant}`);
    if (!variant) { j.animations.trans_back = buildClip(j, c.transBack); rebuilt.push('trans_back'); }
  }
  const outcome = outcomeClips(R, toLook);
  j.animations.convert_yes = buildClip(j, outcome.yes);
  j.animations.convert_no = buildClip(j, outcome.no);
  rebuilt.push('convert_yes', 'convert_no');
  j.wildAlchemy = { ...(j.wildAlchemy ?? {}), v7: { built: '2026-11-23', rebuilt, amplified: amped, castRelease: 0.3 } };
  fs.writeFileSync(path.join(dir, 'cast-motion-v7.json'), JSON.stringify(j));
  report.push(`${who}: rebuilt ${rebuilt.join(', ')}; amplified ${amped.join(', ')}`);
}
console.log(report.join('\n'));
