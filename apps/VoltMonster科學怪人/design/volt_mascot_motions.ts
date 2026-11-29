// Volt Monster's own performance, on top of the shared front-facing template (tools/mascot-rig/lib/motions.ts).
//
// The template gives eight generic mascot moves. A reviewer read the result as stiff: the idle barely moved, the
// anticipation froze on one frame, and every win got the same laugh. This file replaces the idle and adds the moves
// that make him a character: idle breaks (look around, scratch, static jolt, stretch, foot tap, belly scratch),
// graded win reactions (nod, fist pump, clap, flex, a second dance), a living anticipation loop and pointing loop,
// a second way to be disappointed, and a full electric shock.
//
// Rules followed throughout (wp/.claude/skills/slot-motion-recipes):
// - every one-shot starts and ends on the drawn pose, so it can cut in and out of idle at any time
// - anticipation goes the opposite way first; the pose then HOLDS longer than it moved
// - a chain repeats its parent's value a little later (belly → chest → head, upper arm → forearm → hand)
// - the pelvis never rises above standing height (the legs are drawn nearly straight)
// Face changes are Spine events (`face_*`); Mascot.svelte swaps the head attachment on them.
import type { Measure } from '../../../tools/mascot-rig/lib/rig.ts';

type Pt = { time: number; value: number; ease?: string };
type S = 'L' | 'R';
type ArmKey = [time: number, upper: number | null, fore: number | null, ease?: string];

export const VOLT_LABELS: Record<string, string> = {
  idle: '待機（重心轉移＋呼吸）', look: '東張西望', scratch: '抓頭', jolt: '靜電一抖', stretch: '伸懶腰', footTap: '踏腳等待',
  bellyScratch: '抓肚子', nod: '小贏點頭', fistPump: '握拳振臂', clap: '拍手', flex: '秀肌肉', dance2: '舉手跳舞（循環）',
  anticipate: '緊張期待（循環）', pointLoop: '指著盤面（循環）', sigh: '垂頭搖頭', shock: '觸電', peek: '瞄一眼盤面',
};
export const VOLT_CUES: Record<string, string> = {
  idle: '平常待機', look: '待機變化', scratch: '待機變化', jolt: '待機變化、電壓錶高倍', stretch: '閒置很久', footTap: '閒置很久',
  bellyScratch: '待機變化', nod: '小額中獎', fistPump: '中額中獎', clap: '中額中獎', flex: '大額中獎', dance2: '大獎跑分循環',
  anticipate: '差一個 Scatter', pointLoop: '輪盤轉動中', sigh: '期待落空', shock: '觸發免費遊戲、特斯拉輪', peek: '開始轉動時偶爾',
};

const norm = (d: number) => ((((d % 360) + 540) % 360) - 180);
const r2 = (x: number) => Math.round(x * 100) / 100;

export function voltMotions(m: Measure, opts: { reels?: 'left' | 'right' } = {}) {
  const d = opts.reels === 'right' ? 1 : -1;          // x direction toward the reels
  const tw = -d;                                       // rotation sign that leans toward the reels
  const Y: S = d < 0 ? 'L' : 'R';                      // reel-side arm
  const X: S = Y === 'L' ? 'R' : 'L';                  // outer arm
  const k = m.H / 1251;
  const sg = (s: S) => (s === 'R' ? 1 : -1);
  const hand = (s: S) => `ik-hand-${s.toLowerCase()}`;
  const foot = (s: S) => `ik-foot-${s.toLowerCase()}`;
  const mir = (s: S, a: number) => (s === 'R' ? a : 180 - a);       // angles below are authored for the right arm
  const fkUpper = (s: S, world: number) => r2(norm(world - m.side[s].upper));
  const fkFore = (s: S, upperWorld: number, foreWorld: number) => r2(norm(norm(foreWorld - upperWorld) - m.side[s].foreLocal));
  const clavUp = (s: S, a: number) => sg(s) * a;
  /** Elbow bend toward the body, either side. */
  const bend = (s: S, a: number) => (s === 'L' ? a : -a);
  const toward = (s: S, p: [number, number]): [number, number] => [r2(p[0] - m.side[s].target[0]), r2(p[1] - m.side[s].target[1])];

  const poses = (bone: string, channel: string, points: Pt[], space = 'screen') => ({ bone, channel, space, type: 'poses', points: points.map((p) => ({ ...p, time: r2(p.time), value: Math.round(p.value * 1000) / 1000 })) });
  const lposes = (bone: string, points: Pt[], channel = 'rotate') => poses(bone, channel, points, 'local');
  const wave = (bone: string, channel: string, amplitude: number, period: number, peakAt: number, offset = 0, space = 'screen') => ({ bone, channel, space, type: 'wave', amplitude: Math.round(amplitude * 1000) / 1000, period, peakAt, offset: Math.round(offset * 1000) / 1000 });
  const lwave = (bone: string, amplitude: number, period: number, peakAt: number, offset = 0, channel = 'rotate') => wave(bone, channel, amplitude, period, peakAt, offset, 'local');
  const shake = (bone: string, channel: string, amplitude: number, frequency: number, duration: number, envelope: 'decay' | 'grow' | 'flat' = 'decay', seed = 1, space = 'screen') => ({ bone, channel, space, type: 'shake', amplitude: r2(amplitude), frequency, duration, envelope, seed });
  const follow = (duration: number, loop = false) => ({ preset: 'mascot-follow', params: { duration, loop } });
  const osc = (t0: number, n: number, step: number, lo: number, hi: number, ease = 'sineInOut'): Pt[] => Array.from({ length: n }, (_, i) => ({ time: r2(t0 + i * step), value: r2(i % 2 ? lo : hi), ease }));
  /** A decaying electric buzz as keys (the solver takes one track per bone channel, so a shake that is followed by
   *  posed motion on the same channel has to be keys too). One swing per frame, uneven like a real tremor. */
  const buzz = (t0: number, dur: number, amp: number, seed = 1): Pt[] => {
    const n = Math.max(2, Math.round(dur * 30));
    return Array.from({ length: n }, (_, i) => {
      const u = i / (n - 1), jitter = 0.72 + 0.28 * Math.abs(Math.sin(seed * 12.9898 + i * 4.137));
      return { time: r2(t0 + (i + 1) / 30), value: r2((i % 2 ? -1 : 1) * amp * jitter * (1 - u) ** 1.6), ease: 'linear' };
    });
  };
  const scale = (pts: Pt[], f: number, lag = 0, end = Infinity): Pt[] => pts.map((p) => ({ ...p, time: p.time === 0 ? 0 : Math.min(r2(p.time + lag), end), value: r2(p.value * f) }));
  const LAG = 2 / 30;
  /** Spine follow-through: the belly and chest repeat a lean a little later, then the head later still. */
  const spine = (pts: Pt[], D: number, belly = 0.6, chest = 0.5) => [lposes('belly', scale(pts, belly, LAG, D)), lposes('chest', scale(pts, chest, 2 * LAG, D))];
  /** One arm from world angles (authored for the right side); the forearm arrives a frame later, the hand two. */
  const arm = (s: S, keys: ArmKey[], D: number, lag = 1 / 30) => {
    const up: Pt[] = [], fo: Pt[] = [];
    for (const [t, U, F, ease] of keys) {
      const uw = U === null ? null : mir(s, U);
      up.push({ time: t, value: uw === null ? 0 : fkUpper(s, uw), ease });
      fo.push({ time: t === 0 ? 0 : Math.min(r2(t + lag), D), value: uw === null || F === null ? 0 : fkFore(s, uw, mir(s, F)), ease });
    }
    return [lposes('upperArm' + s, up), lposes('foreArm' + s, fo)];
  };
  const both = (keys: ArmKey[], D: number, late = 2 / 30) => [
    ...arm(X, keys, D),
    ...arm(Y, keys.map(([t, U, F, e]) => [t === 0 ? 0 : Math.min(r2(t + late), D), U, F, e] as ArmKey), D),
  ];
  const face = (name: string, time: number) => ({ name: `face_${name}`, time });

  // ---- idle (6.4 s loop): two breaths over one slow weight shift; nothing moves in step with anything else
  const T = 6.4, B = 3.2;
  const idle = { name: 'idle', ...follow(T, true), tracks: [
    lwave('chest', 0.03, B, 1.28, 1, 'scaleX'), lwave('chest', 0.012, B, 1.28, 1, 'scaleY'),
    wave('clavL', 'y', 3.6 * k, B, 1.38), wave('clavR', 'y', 3.6 * k, B, 1.42),
    wave('hip', 'x', 5 * k, T, 1.6), wave('hip', 'y', 2.2 * k, B, 1.28, -3.2 * k), wave('hip', 'rotate', 0.5, T, 1.7),
    lwave('belly', 0.9, T, 1.8), lwave('chest', 0.7, T, 1.95),
    lwave('head', 1.5, T, 2.2), lwave('head', 0.9, B, 1.45),
    lwave('upperArmR', 1.3, T, 2.0), lwave('foreArmR', 2.0, B, 1.5), lwave('handR', 2.6, B, 1.66),
    lwave('upperArmL', 1.3, T, 2.15), lwave('foreArmL', -2.0, B, 1.62), lwave('handL', -2.6, B, 1.8),
  ] };

  // ---- look (2.8 s): toward the reels, a hold, then up and away, a hold, back
  const lookPts = (a: number, b: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.33, value: a, ease: 'backOut' }, { time: 1.0, value: a }, { time: 1.47, value: b, ease: 'sineInOut' }, { time: 2.13, value: b }, { time: 2.8, value: 0, ease: 'sineInOut' }];
  const look = { name: 'look', ...follow(2.8), tracks: [
    poses('head', 'rotate', lookPts(tw * 11, -tw * 8)), poses('head', 'x', lookPts(d * 11 * k, -d * 8 * k)),
    poses('hip', 'x', scale(lookPts(d * 9 * k, -d * 5 * k), 1, LAG, 2.8)),
    ...spine(lookPts(tw * 4.5, -tw * 3), 2.8, 0.6, 0.9),
    lposes('foreArm' + Y, scale(lookPts(bend(Y, 5), bend(Y, -2)), 1, 3 * LAG, 2.8)), lposes('foreArm' + X, scale(lookPts(bend(X, -3), bend(X, 4)), 1, 4 * LAG, 2.8)),
  ] };

  // ---- scratch (2.6 s): outer hand up to the side of the head, a puzzled tilt, six short scratches
  const sU = 44, sF = 147;
  const scratch = { name: 'scratch', ...follow(2.6), tracks: [
    ...arm(X, [[0, null, null], [0.13, -78, -100, 'sineOut'], [0.47, sU, sF, 'backOut'], [1.73, sU, sF], [2.6, null, null, 'sineInOut']], 2.6),
    lposes('foreArm' + X, [{ time: 0, value: 0 }, { time: 0.53, value: 0 }, ...osc(0.63, 8, 0.13, -7 * sg(X), 6 * sg(X)), { time: 1.73, value: 0, ease: 'sineInOut' }]),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.5, value: 20 * sg(X), ease: 'sineOut' }, ...osc(0.66, 8, 0.13, 8 * sg(X), 30 * sg(X)), { time: 1.8, value: 20 * sg(X), ease: 'sineInOut' }, { time: 2.6, value: 0, ease: 'sineInOut' }]),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 0.43, value: clavUp(X, 9), ease: 'backOut' }, { time: 1.73, value: clavUp(X, 9) }, { time: 2.5, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.5, value: -6 * sg(X), ease: 'sineOut' }, { time: 1.2, value: -7.5 * sg(X), ease: 'sineInOut' }, { time: 1.8, value: -6 * sg(X) }, { time: 2.6, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.5, value: -4 * sg(X) * k, ease: 'sineOut' }, { time: 1.8, value: -4 * sg(X) * k }, { time: 2.6, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.47, value: 2.2 * sg(X), ease: 'sineOut' }, { time: 1.8, value: 2.2 * sg(X) }, { time: 2.6, value: 0, ease: 'sineInOut' }], 2.6),
    lposes('foreArm' + Y, [{ time: 0, value: 0 }, { time: 0.6, value: bend(Y, 9), ease: 'sineOut' }, { time: 1.8, value: bend(Y, 9) }, { time: 2.6, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- jolt (1.5 s): a stray static shock: everything snaps rigid and buzzes, then he shakes it off
  const snap = (v: number, t1 = 0.07, tHold = 0.5, tEnd = 1.03): Pt[] => [{ time: 0, value: 0 }, { time: t1, value: v, ease: 'expoOut' }, { time: tHold, value: v }, { time: tEnd, value: 0, ease: 'backOut' }];
  const jolt = { name: 'jolt', ...follow(1.5), events: [face('zap', 0), face('idle', 0.53)], tracks: [
    shake('hip', 'x', 5.5 * k, 15, 0.57, 'decay', 3),
    lposes('chest', snap(0.045).map((p) => ({ ...p, value: 1 + p.value })), 'scaleX'),
    ...(['L', 'R'] as S[]).flatMap((s) => [
      lposes('upperArm' + s, snap(15 * sg(s))), lposes('foreArm' + s, snap(-bend(s, 12), 0.1, 0.5, 1.1)), lposes('hand' + s, snap(-bend(s, 16), 0.13, 0.53, 1.17)),
      lposes('clav' + s, snap(clavUp(s, 9))), { ...shake('foreArm' + s, 'rotate', 4, 16, 0.53, 'decay', s === 'L' ? 7 : 9, 'local') },
    ]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.07, value: -3 * k, ease: 'expoOut' }, { time: 0.5, value: -3 * k }, { time: 0.67, value: -15 * k, ease: 'sineIn' }, { time: 1.03, value: 0, ease: 'backOut' }]),
    // shake it off
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...buzz(0, 0.5, 3.4, 5), { time: 0.67, value: 0 }, ...osc(0.8, 4, 0.13, -7, 7), { time: 1.37, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 0 }, { time: 0.73, value: 0 }, ...osc(0.87, 4, 0.13, 1.6, -1.6), { time: 1.43, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- stretch (3.0 s): a slow overhead stretch with a yawn, a little more at the top, then everything drops
  const stU = 70, stF = 96;
  const stretch = { name: 'stretch', ...follow(3), events: [face('laugh', 0.6), face('idle', 2.13)], tracks: [
    ...both([[0, null, null], [0.3, -72, -98, 'sineInOut'], [1.07, stU, stF, 'sineInOut'], [1.67, stU + 7, stF + 3, 'sineInOut'], [2.33, -66, -74, 'quadIn'], [2.57, -60, -86, 'sineOut'], [3, null, null, 'sineInOut']], 3),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 1.07, value: clavUp(s, 12), ease: 'sineInOut' }, { time: 1.67, value: clavUp(s, 15), ease: 'sineInOut' }, { time: 2.33, value: clavUp(s, -4), ease: 'quadIn' }, { time: 3, value: 0, ease: 'sineInOut' }])),
    ...(['L', 'R'] as S[]).map((s) => lposes('hand' + s, [{ time: 0, value: 0 }, { time: 1.13, value: bend(s, -18), ease: 'sineInOut' }, { time: 1.73, value: bend(s, -26), ease: 'sineInOut' }, { time: 2.4, value: bend(s, 14), ease: 'quadIn' }, { time: 3, value: 0, ease: 'sineInOut' }])),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.3, value: 0.985, ease: 'sineInOut' }, { time: 1.07, value: 1.05, ease: 'sineInOut' }, { time: 1.67, value: 1.065, ease: 'sineInOut' }, { time: 2.37, value: 0.96, ease: 'quadIn' }, { time: 2.7, value: 1.012, ease: 'sineOut' }, { time: 3, value: 1, ease: 'sineInOut' }], 'scaleX'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: -9 * k, ease: 'sineInOut' }, { time: 1.07, value: -1 * k, ease: 'sineInOut' }, { time: 1.67, value: 0, ease: 'sineInOut' }, { time: 2.37, value: -17 * k, ease: 'quadIn' }, { time: 2.7, value: -3 * k, ease: 'sineOut' }, { time: 3, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 1.13, value: 5, ease: 'sineInOut' }, { time: 1.73, value: 6.5, ease: 'sineInOut' }, { time: 2.43, value: -3, ease: 'sineInOut' }, { time: 3, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 1.07, value: 1.8, ease: 'sineInOut' }, { time: 1.67, value: 2.4, ease: 'sineInOut' }, { time: 2.37, value: -1, ease: 'sineInOut' }, { time: 3, value: 0, ease: 'sineInOut' }], 3),
  ] };

  // ---- footTap (2.6 s): weight onto the reel-side leg, the other foot taps four times, eyes wander off
  const tapPts: Pt[] = [{ time: 0, value: 0 }, { time: 0.37, value: 0 }];
  [0.53, 0.83, 1.13, 1.43].forEach((t, i) => tapPts.push({ time: t, value: (28 - i * 2) * k, ease: 'sineOut' }, { time: t + 0.1, value: 0, ease: 'quadIn' }));
  const shiftPts = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.4, value: v, ease: 'sineInOut' }, { time: 1.7, value: v }, { time: 2.6, value: 0, ease: 'sineInOut' }];
  const footTap = { name: 'footTap', ...follow(2.6), tracks: [
    poses(foot(X), 'y', tapPts), poses(foot(X), 'x', [{ time: 0, value: 0 }, { time: 0.5, value: sg(X) * 5 * k, ease: 'sineInOut' }, { time: 1.7, value: sg(X) * 5 * k }, { time: 2.2, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', shiftPts(d * 11 * k)), poses('hip', 'y', shiftPts(-5 * k)), poses('hip', 'rotate', shiftPts(-tw * 1.4)),
    ...spine(shiftPts(tw * 3.2), 2.6),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.5, value: -tw * 5, ease: 'sineInOut' }, { time: 1.1, value: -tw * 6.5, ease: 'sineInOut' }, { time: 1.7, value: -tw * 5 }, { time: 2.6, value: 0, ease: 'sineInOut' }]),
    poses('head', 'x', shiftPts(-d * 4 * k)),
    lposes('foreArm' + X, shiftPts(bend(X, 7))), lposes('foreArm' + Y, scale(shiftPts(bend(Y, -4)), 1, LAG, 2.6)),
  ] };

  // ---- bellyScratch (2.4 s, outer hand IK): hand to the belly, a few lazy scratches, head tips down to look
  const bellyAt = (s: S): [number, number] => [m.hip[0] + sg(s) * 0.42 * m.shoulderHalf, m.belly[1] - 6 * k];
  const bs = toward(X, bellyAt(X));
  const bellyScratch = { name: 'bellyScratch', ...follow(2.4), tracks: [
    poses(hand(X), 'x', [{ time: 0, value: 0 }, { time: 0.4, value: bs[0], ease: 'cubicOut' }, ...osc(0.57, 7, 0.17, bs[0] + 15 * k, bs[0] - 13 * k), { time: 1.8, value: bs[0], ease: 'sineInOut' }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses(hand(X), 'y', [{ time: 0, value: 0 }, { time: 0.4, value: bs[1], ease: 'cubicOut' }, ...osc(0.65, 7, 0.17, bs[1] - 7 * k, bs[1] + 6 * k), { time: 1.8, value: bs[1], ease: 'sineInOut' }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.47, value: 4.5 * sg(X), ease: 'sineOut' }, { time: 1.8, value: 4.5 * sg(X) }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.4, value: -6 * k, ease: 'sineOut' }, { time: 1.8, value: -6 * k }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 0 }, { time: 0.5, value: 0 }, ...osc(0.6, 7, 0.17, 0.9, -0.9), { time: 1.87, value: 0, ease: 'sineInOut' }]),
    lposes('foreArm' + Y, [{ time: 0, value: 0 }, { time: 0.5, value: bend(Y, 6), ease: 'sineOut' }, { time: 1.8, value: bend(Y, 6) }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- nod (1.0 s): small win. Two quick happy bounces with a forearm flick on each; over before the next spin
  const bounce2 = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.13, value: v, ease: 'sineOut' }, { time: 0.27, value: 0, ease: 'backOut' }, { time: 0.43, value: v * 0.75, ease: 'sineOut' }, { time: 0.6, value: 0, ease: 'backOut' }];
  const flick2 = (v: number, lag = 0): Pt[] => [{ time: 0, value: 0 }, { time: 0.13 + lag, value: -v * 0.25, ease: 'sineOut' }, { time: 0.3 + lag, value: v, ease: 'backOut' }, { time: 0.46 + lag, value: v * 0.3, ease: 'sineInOut' }, { time: 0.63 + lag, value: v * 0.85, ease: 'backOut' }, { time: 1, value: 0, ease: 'sineInOut' }];
  const nod = { name: 'nod', ...follow(1), tracks: [
    poses('hip', 'y', bounce2(-13 * k)), lposes('chest', bounce2(-0.028).map((p) => ({ ...p, value: 1 + p.value })), 'scaleX'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.2, value: tw * 4.5, ease: 'sineOut' }, { time: 0.67, value: tw * 4.5 }, { time: 1, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).flatMap((s) => [lposes('foreArm' + s, flick2(bend(s, 24), s === Y ? 0 : 0.03)), lposes('hand' + s, flick2(bend(s, 14), s === Y ? 0.04 : 0.07)), lposes('clav' + s, flick2(clavUp(s, 5)))]),
  ] };

  // ---- fistPump (1.5 s): medium win. Crouch and pull the outer arm down, punch it up beside the head, two small pumps
  const fpA: [number, number] = [-98, -52], fpU = 66, fpF = 92;
  const pumpPts = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.5, value: 0 }, { time: 0.6, value: v, ease: 'sineOut' }, { time: 0.72, value: 0, ease: 'backOut' }, { time: 0.84, value: v * 0.8, ease: 'sineOut' }, { time: 0.97, value: 0, ease: 'backOut' }];
  const fistPump = { name: 'fistPump', ...follow(1.5), tracks: [
    ...arm(X, [[0, null, null], [0.2, fpA[0], fpA[1], 'sineOut'], [0.33, fpU, fpF, 'quartIn'], [0.43, fpU + 5, fpF + 4, 'sineOut'], [0.53, fpU, fpF, 'sineInOut'], [1.07, fpU, fpF], [1.5, null, null, 'sineInOut']], 1.5),
    lposes('foreArm' + X, pumpPts(-14 * sg(X))), lposes('upperArm' + X, pumpPts(-7 * sg(X))),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 0.2, value: clavUp(X, -5), ease: 'sineOut' }, { time: 0.35, value: clavUp(X, 12), ease: 'quartIn' }, { time: 1.07, value: clavUp(X, 10) }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
    lposes('foreArm' + Y, [{ time: 0, value: 0 }, { time: 0.22, value: bend(Y, 34), ease: 'sineOut' }, { time: 0.37, value: bend(Y, 18), ease: 'quartIn' }, { time: 1.07, value: bend(Y, 22) }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.2, value: -18 * k, ease: 'sineOut' }, { time: 0.33, value: 0, ease: 'quartIn' }, { time: 0.6, value: -6 * k, ease: 'sineOut' }, { time: 0.72, value: 0, ease: 'backOut' }, { time: 0.84, value: -5 * k, ease: 'sineOut' }, { time: 0.97, value: 0, ease: 'backOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.2, value: 3 * sg(X), ease: 'sineOut' }, { time: 0.37, value: -6 * sg(X), ease: 'quartIn' }, { time: 1.07, value: -5 * sg(X) }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.2, value: -2.5 * sg(X), ease: 'sineOut' }, { time: 0.33, value: 3 * sg(X), ease: 'quartIn' }, { time: 1.07, value: 2.5 * sg(X) }, { time: 1.5, value: 0, ease: 'sineInOut' }], 1.5),
  ] };

  // ---- clap (1.7 s, both hands IK): hands meet in front of the chest five times, the body bobbing on each clap
  const clapY = m.belly[1] + 26 * k;        // belly height: higher up the elbows fold past what the mesh takes
  const open = (s: S) => toward(s, [m.hip[0] + sg(s) * 0.8 * m.shoulderHalf, clapY - 56 * k]);
  const shut = (s: S) => toward(s, [m.hip[0] + sg(s) * 0.36 * m.shoulderHalf, clapY]);
  const CLAPS = [0.37, 0.57, 0.77, 0.97, 1.17];
  const clapTrack = (s: S, i: 0 | 1): Pt[] => [{ time: 0, value: 0 }, { time: 0.23, value: open(s)[i], ease: 'cubicOut' },
    ...CLAPS.flatMap((t) => [{ time: t, value: shut(s)[i], ease: 'quadIn' }, { time: t + 0.1, value: open(s)[i] * 0.9 + shut(s)[i] * 0.1, ease: 'sineOut' }] as Pt[]),
    { time: 1.37, value: open(s)[i], ease: 'sineInOut' }, { time: 1.7, value: 0, ease: 'sineInOut' }];
  const clap = { name: 'clap', ...follow(1.7), events: CLAPS.map((t) => ({ name: 'clap', time: t })), tracks: [
    ...(['L', 'R'] as S[]).flatMap((s) => [poses(hand(s), 'x', clapTrack(s, 0)), poses(hand(s), 'y', clapTrack(s, 1))]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.23, value: -8 * k, ease: 'sineOut' }, ...CLAPS.flatMap((t) => [{ time: t, value: -13 * k, ease: 'quadIn' }, { time: t + 0.1, value: -6 * k, ease: 'sineOut' }] as Pt[]), { time: 1.7, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.27, value: 3, ease: 'sineOut' }, ...osc(0.47, 5, 0.2, -3, 3), { time: 1.5, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.5, 5, 0.2, 1.4, -1.4), { time: 1.5, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- flex (2.0 s): big win. Tuck, then snap into a double-biceps pose, two proud pumps, a long hold
  const flU = 14, flF = 114;
  const flexPump = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.63, value: 0 }, { time: 0.77, value: v, ease: 'sineOut' }, { time: 0.9, value: 0, ease: 'sineInOut' }, { time: 1.03, value: v, ease: 'sineOut' }, { time: 1.2, value: v * 0.6, ease: 'sineInOut' }, { time: 1.5, value: v * 0.6 }, { time: 1.9, value: 0, ease: 'sineInOut' }];
  const flex = { name: 'flex', ...follow(2), tracks: [
    ...both([[0, null, null], [0.2, -82, -122, 'sineOut'], [0.33, flU, flF, 'quartIn'], [0.43, flU + 3, flF, 'sineOut'], [0.57, flU, flF, 'sineInOut'], [1.5, flU, flF], [2, null, null, 'sineInOut']], 2, 1 / 30),
    ...(['L', 'R'] as S[]).flatMap((s) => [lposes('foreArm' + s, flexPump(bend(s, 7))), lposes('hand' + s, flexPump(bend(s, 16))),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.2, value: clavUp(s, -4), ease: 'sineOut' }, { time: 0.36, value: clavUp(s, 11), ease: 'quartIn' }, { time: 1.5, value: clavUp(s, 9) }, { time: 2, value: 0, ease: 'sineInOut' }])]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.2, value: -17 * k, ease: 'sineOut' }, { time: 0.33, value: -2 * k, ease: 'quartIn' }, { time: 0.77, value: -9 * k, ease: 'sineInOut' }, { time: 0.9, value: -3 * k, ease: 'sineInOut' }, { time: 1.03, value: -9 * k, ease: 'sineInOut' }, { time: 1.5, value: -5 * k, ease: 'sineInOut' }, { time: 2, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.2, value: 0.97, ease: 'sineOut' }, { time: 0.36, value: 1.05, ease: 'quartIn' }, { time: 1.5, value: 1.035, ease: 'sineInOut' }, { time: 2, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.36, value: 0 }, { time: 0.77, value: 5, ease: 'sineInOut' }, { time: 1.03, value: -5, ease: 'sineInOut' }, { time: 1.5, value: -3.5 }, { time: 2, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.63, value: 0 }, { time: 0.77, value: 2, ease: 'sineInOut' }, { time: 1.03, value: -2, ease: 'sineInOut' }, { time: 1.5, value: -1.2 }, { time: 2, value: 0, ease: 'sineInOut' }], 2),
  ] };

  // ---- dance2 (1.6 s loop): both arms up, pumping in turn ("raise the roof"), hips against the beat
  const d2U = (s: S) => fkUpper(s, mir(s, 56)), d2F = (s: S) => fkFore(s, mir(s, 56), mir(s, 94));
  const dance2 = { name: 'dance2', ...follow(1.6, true), tracks: [
    wave('hip', 'x', 15 * k, 1.6, 0.4), wave('hip', 'y', 9 * k, 0.4, 0.1, -11 * k), wave('hip', 'rotate', 1.4, 1.6, 1.2),
    lwave('belly', 2.6, 1.6, 0.47), lwave('chest', 3, 1.6, 0.53), wave('head', 'rotate', 5, 1.6, 0.62),
    ...(['L', 'R'] as S[]).flatMap((s) => [
      lwave('upperArm' + s, 10 * sg(s), 0.8, s === 'R' ? 0.2 : 0.6, d2U(s)), lwave('foreArm' + s, 15 * sg(s), 0.8, s === 'R' ? 0.26 : 0.66, d2F(s)),
      lwave('hand' + s, 12 * sg(s), 0.8, s === 'R' ? 0.33 : 0.73), lwave('clav' + s, 4 * sg(s), 0.8, s === 'R' ? 0.2 : 0.6, clavUp(s, 9)),
    ]),
  ] };

  // ---- anticipate (1.6 s loop, both hands IK): crouched toward the reels, fists up by the chest and trembling
  const tense = (s: S) => toward(s, [m.hip[0] + sg(s) * 0.42 * m.shoulderHalf + d * 14 * k, m.belly[1] + 34 * k]);
  const anticipate = { name: 'anticipate', ...follow(1.6, true), tracks: [
    wave('hip', 'x', 1.6 * k, 1.6, 0.4, d * 11 * k), wave('hip', 'y', 2.4 * k, 0.8, 0.2, -17 * k), wave('hip', 'rotate', 0.3, 1.6, 0.5, tw * 1.4),
    lwave('belly', 0.5, 1.6, 0.55, tw * 3), lwave('chest', 0.5, 1.6, 0.6, tw * 3),
    wave('head', 'rotate', 1.1, 0.8, 0.3, tw * 5.5), wave('head', 'x', 1.2 * k, 1.6, 0.6, d * 5 * k),
    ...(['L', 'R'] as S[]).flatMap((s, i) => [
      wave(hand(s), 'x', 2.2 * k, 0.2, 0.05 + i * 0.07, tense(s)[0]), wave(hand(s), 'y', 1.8 * k, 0.16, 0.04 + i * 0.05, tense(s)[1]),
      shake('hand' + s, 'rotate', 5, 7, 1.6, 'flat', 11 + i, 'local'),
      lwave('clav' + s, 1, 0.8, 0.25, clavUp(s, 8)),
    ]),
  ] };

  // ---- pointLoop (1.6 s loop): the `point` pose kept alive: small jabs at the reels, the body riding along
  const pm = (a: number) => (Y === 'L' ? a : 180 - a);       // the template's point pose, authored for the left arm
  const pointLoop = { name: 'pointLoop', ...follow(1.6, true), tracks: [
    lwave('upperArm' + Y, 1.6, 1.6, 0.4, fkUpper(Y, pm(176))), lwave('foreArm' + Y, 2.6, 1.6, 0.5, fkFore(Y, pm(176), pm(186))), lwave('hand' + Y, 3, 1.6, 0.6, 8 * (Y === 'L' ? -1 : 1)),
    wave('hip', 'x', 1.5 * k, 0.8, 0.2, 12 * d * k), wave('hip', 'rotate', 0.3, 1.6, 0.4, -2 * d), wave('hip', 'y', 1.6 * k, 0.8, 0.2, -3 * k),
    lwave('belly', 0.5, 1.6, 0.47, -3.5 * d), lwave('chest', 0.5, 1.6, 0.53, -3.5 * d), lwave('clav' + Y, 0.8, 1.6, 0.4, clavUp(Y, 6)),
    wave('head', 'rotate', 1.2, 1.6, 0.6, -7 * d), lwave('foreArm' + X, 2, 1.6, 0.7, bend(X, 6)),
  ] };

  // ---- sigh (2.0 s): the other way to be disappointed. Shoulders drop, a slow head shake, then back up
  const sag = (v: number, lag = 0): Pt[] => [{ time: 0, value: 0 }, { time: 0.13 + lag, value: -v * 0.2, ease: 'sineOut' }, { time: 0.5 + lag, value: v, ease: 'sineInOut' }, { time: 1.4, value: v }, { time: 2, value: 0, ease: 'sineInOut' }];
  const sigh = { name: 'sigh', ...follow(2), events: [face('zap', 0.1), face('blink', 0.6), face('idle', 1.5)], tracks: [
    poses('hip', 'y', sag(-27 * k)), lposes('chest', sag(-0.045).map((p) => ({ ...p, value: 1 + p.value })), 'scaleX'),
    ...(['L', 'R'] as S[]).flatMap((s, i) => [lposes('clav' + s, sag(clavUp(s, -9), i * 0.03)), lposes('upperArm' + s, sag(-7 * sg(s), 0.03 + i * 0.03)), lposes('foreArm' + s, sag(bend(s, 9), 0.07 + i * 0.03)), lposes('hand' + s, sag(bend(s, 12), 0.1 + i * 0.03))]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.5, value: 0 }, ...osc(0.67, 5, 0.17, 6.5, -6.5), { time: 1.57, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', sag(-7 * k, 0.07)),
  ] };

  // ---- shock (1.7 s): the full electrocution. Arms fly out and up, the whole body buzzes, then a slump and a shake-off
  const shU = 26, shF = 18;
  const shock = { name: 'shock', ...follow(1.7), events: [face('shock', 0), face('zap', 0.87), face('idle', 1.27)], tracks: [
    ...both([[0, null, null], [0.07, shU, shF, 'expoOut'], [0.83, shU, shF], [1.07, -70, -88, 'quadIn'], [1.27, -58, -84, 'sineOut'], [1.7, null, null, 'sineInOut']], 1.7, 0),
    shake('hip', 'x', 8 * k, 17, 0.87, 'decay', 2), shake('chest', 'rotate', 1.6, 15, 0.83, 'decay', 6, 'local'),
    ...(['L', 'R'] as S[]).flatMap((s, i) => [
      shake('upperArm' + s, 'rotate', 5, 16, 0.83, 'decay', 8 + i, 'local'), shake('foreArm' + s, 'rotate', 7, 18, 0.83, 'decay', 12 + i, 'local'), shake('hand' + s, 'rotate', 12, 20, 0.83, 'decay', 16 + i, 'local'),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.07, value: clavUp(s, 13), ease: 'expoOut' }, { time: 0.83, value: clavUp(s, 13) }, { time: 1.1, value: clavUp(s, -6), ease: 'quadIn' }, { time: 1.7, value: 0, ease: 'sineInOut' }]),
    ]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.07, value: 1.07, ease: 'expoOut' }, { time: 0.83, value: 1.06 }, { time: 1.1, value: 0.955, ease: 'quadIn' }, { time: 1.37, value: 1.012, ease: 'sineOut' }, { time: 1.7, value: 1, ease: 'sineInOut' }], 'scaleX'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.07, value: -2 * k, ease: 'expoOut' }, { time: 0.83, value: -2 * k }, { time: 1.1, value: -26 * k, ease: 'quadIn' }, { time: 1.4, value: -4 * k, ease: 'sineOut' }, { time: 1.7, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...buzz(0, 0.8, 4.4, 4), { time: 1.0, value: 0 }, ...osc(1.13, 4, 0.12, -7.5, 7.5), { time: 1.63, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- peek (1.2 s): a quick glance at the reels as they start
  const peekPts = (v: number, lag = 0): Pt[] => [{ time: 0, value: 0 }, { time: 0.1 + lag, value: -v * 0.18, ease: 'sineOut' }, { time: 0.27 + lag, value: v, ease: 'backOut' }, { time: 0.77, value: v }, { time: 1.2, value: 0, ease: 'sineInOut' }];
  const peek = { name: 'peek', ...follow(1.2), tracks: [
    poses('head', 'rotate', peekPts(tw * 7.5, 0.07)), poses('head', 'x', peekPts(d * 6 * k, 0.07)),
    poses('hip', 'x', peekPts(d * 6 * k)), ...spine(peekPts(tw * 3), 1.2),
    lposes('foreArm' + Y, peekPts(bend(Y, 8), 0.1)), lposes('foreArm' + X, peekPts(bend(X, -4), 0.13)),
  ] };

  const anims = [idle, look, scratch, jolt, stretch, footTap, bellyScratch, nod, fistPump, clap, flex, dance2, anticipate, pointLoop, sigh, shock, peek];
  const fk: Record<string, string[]> = Object.fromEntries(anims.map((a: any) => [a.name, (['L', 'R'] as S[]).filter((s) => !a.tracks.some((t: any) => t.bone === hand(s))).map((s) => `arm-${s.toLowerCase()}`)]));
  return { anims, fk };
}

/** Replace the template's idle, append the rest. */
export function extendVoltMotions(motions: any, m: Measure, opts: { reels?: 'left' | 'right' }, labels: Record<string, string>, cues: Record<string, string>) {
  const extra = voltMotions(m, opts);
  const names = new Set(extra.anims.map((a) => a.name));
  motions.anims = [...extra.anims.filter((a) => a.name === 'idle'), ...motions.anims.filter((a: any) => !names.has(a.name)), ...extra.anims.filter((a) => a.name !== 'idle')];
  Object.assign(motions.fk, extra.fk);
  Object.assign(labels, VOLT_LABELS);
  Object.assign(cues, VOLT_CUES);
}
