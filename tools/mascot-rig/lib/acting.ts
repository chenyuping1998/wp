// Extra acting for any character built on the front-facing template: a living idle, idle breaks, graded win
// reactions, waiting loops, a second way to be disappointed, and a full shock. Written against the rig's measurements
// like lib/motions.ts, so one file serves every template character. First made for Volt Monster (2026-11-13) after a
// review called the eight template moves stiff; inject_acting.mjs adds these to a game that is already installed.
//
// Rules followed throughout (wp/.claude/skills/slot-motion-recipes):
// - every one-shot starts and ends on the drawn pose, so it can cut in and out of idle at any time
// - anticipation goes the opposite way first; the pose then HOLDS longer than it moved
// - a chain repeats its parent's value a little later (belly → chest → head, upper arm → forearm → hand)
// - the pelvis never rises above standing height (the legs are drawn nearly straight)
// - hands placed by IK stay at belly height: at chest height the elbow folds past what the mesh takes
// Face changes are Spine events (`face_*`) for the game to act on.
import type { Measure } from './rig.ts';

type Pt = { time: number; value: number; ease?: string };
type S = 'L' | 'R';
type ArmKey = [time: number, upper: number | null, fore: number | null, ease?: string];

export const ACTING_LABELS: Record<string, string> = {
  idle: '待機（重心轉移＋呼吸）', look: '東張西望', scratch: '抓頭', jolt: '靜電一抖', stretch: '伸懶腰', footTap: '踏腳等待',
  bellyScratch: '抓肚子', nod: '小贏點頭', fistPump: '握拳振臂', clap: '拍手', flex: '秀肌肉', dance2: '舉手跳舞（循環）',
  anticipate: '緊張期待（循環）', pointLoop: '指著盤面（循環）', sigh: '垂頭搖頭', shock: '觸電', peek: '瞄一眼盤面', egypt: '埃及舞步',
  hopHop: '開心彈跳', headBob: '跟著節奏搖頭', yawn: '打哈欠伸懶腰', wiggle: '扠腰扭屁股', facepalm: '扶額', shrug: '聳肩攤手', airGuitar: '空氣吉他', stomp: '重步踏地', taDa: '登登！張手亮相',
  drumroll: '拍肚擊鼓', knock: '敲敲盤面', salute: '敬禮', rubHands: '搓手奸笑', bow: '鞠躬謝幕', kick: '踢腿出拳', sneeze: '打噴嚏', phew: '擦汗鬆口氣', nodOff: '打瞌睡驚醒',
  runInPlace: '原地興奮跑', pointUp: '第一名！指天', kneeSlap: '拍腿大笑', startle: '嚇一跳', ponder: '托下巴思考', muscleKiss: '親吻二頭肌', waveBoth: '雙手揮手', lassoSpin: '甩套索', jazzHands: '爵士手',
  lookout: '手遮眼眺望', shimmy: '抖肩舞', fingerWag: '搖手指不不不', robot: '機器人舞', bellyLaugh: '捧腹大笑', sideStretch: '側彎伸展', fanSelf: '搧風好熱', sideStep: '側步舞', cupEar: '側耳傾聽',
  capeReveal: '低身舉臂蓄勢、張臂亮相（噴蝙蝠）', hiss: '齜牙嘶聲', levitate: '離地飄浮', batSummon: '甩披風召蝙蝠', collarFix: '整理高領抬下巴', cowerCape: '躲披風發抖偷看',
  steeple: '指尖相抵陰笑', toastMoon: '舉杯敬月亮', capeSwirl: '甩披風轉身亮相', draculaBow: '宮廷深鞠躬', waltz: '6/8 華爾茲搖擺（循環）',
  nailBuff: '端詳指甲、在衣領擦亮', sniffAir: '嗅空氣聞到大蒜嚇退',
};
/** Moves written for one character; inject_acting.mjs only merges them into the mascot named here (mascot.json). */
export const GAME_ONLY: Record<string, string> = {
  capeReveal: 'fangCount', hiss: 'fangCount', levitate: 'fangCount', batSummon: 'fangCount', collarFix: 'fangCount', cowerCape: 'fangCount',
  steeple: 'fangCount', toastMoon: 'fangCount', capeSwirl: 'fangCount', draculaBow: 'fangCount', waltz: 'fangCount',
  nailBuff: 'fangCount', sniffAir: 'fangCount',
};
export const ACTING_CUES: Record<string, string> = {
  idle: '平常待機', look: '待機變化', scratch: '待機變化', jolt: '待機變化、電壓錶高倍', stretch: '閒置很久', footTap: '閒置很久',
  bellyScratch: '待機變化', nod: '小額中獎', fistPump: '中額中獎', clap: '中額中獎', flex: '大額中獎', dance2: '大獎跑分循環',
  anticipate: '差一個 Scatter', pointLoop: '輪盤轉動中', sigh: '期待落空', shock: '觸發免費遊戲、特斯拉輪', peek: '開始轉動時偶爾', egypt: '中額中獎、待機變化',
  hopHop: '中額中獎', headBob: '待機變化（配樂感）', yawn: '閒置很久', wiggle: '中額中獎、待機變化', facepalm: '期待落空', shrug: '期待落空', airGuitar: '大額中獎', stomp: '中額中獎、待機變化（科學怪人）', taDa: '大額中獎、特色結果',
  drumroll: '差一個 Scatter（接緊張期待循環）', knock: '開始轉動時偶爾', salute: '小額中獎', rubHands: '大獎前、期待', bow: '大獎結束', kick: '中額中獎', sneeze: '待機變化（喜感）', phew: '期待落空後、小贏', nodOff: '閒置很久',
  runInPlace: '大額中獎', pointUp: '中額中獎', kneeSlap: '中額中獎', startle: '待機變化（喜感）', ponder: '待機變化', muscleKiss: '大額中獎', waveBoth: '閒置很久、進場', lassoSpin: '待機變化', jazzHands: '中額中獎',
  steeple: '小額中獎（吸血鬼陰笑）', toastMoon: '中額中獎（吸血鬼愛面子）', capeSwirl: '中大額中獎（吸血鬼）', draculaBow: '大獎結束（吸血鬼）', waltz: '大獎跑分循環（吸血鬼）',
  nailBuff: '待機變化、W 中獎（吸血鬼愛面子）', sniffAir: '待機變化（吸血鬼怕大蒜）',
  capeReveal: '大額中獎、觸發免費遊戲（吸血鬼）', hiss: '差一個 Scatter（吸血鬼）', levitate: '待機變化、免費遊戲開始（吸血鬼）', batSummon: '大額中獎（吸血鬼）', collarFix: '小額中獎、待機變化（吸血鬼愛面子）', cowerCape: '期待落空、受驚（吸血鬼膽小）',
  lookout: '開始轉動時偶爾、待機變化', shimmy: '中額中獎', fingerWag: '期待落空', robot: '中額中獎、待機變化', bellyLaugh: '大額中獎', sideStretch: '閒置很久', fanSelf: '小額中獎、大獎結束', sideStep: '中額中獎', cupEar: '待機變化',
};

const norm = (d: number) => ((((d % 360) + 540) % 360) - 180);
const r2 = (x: number) => Math.round(x * 100) / 100;

export function actingMotions(m: Measure, opts: { reels?: 'left' | 'right' } = {}) {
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
  // no preset here: the follow preset would bake physics over the tail's own slow sway
  const idle = { name: 'idle', duration: T, loop: true, tracks: [
    ...m.tail.map((b, i) => lwave(b, 2 + i * 0.9, B, Math.round((0.4 + i * 0.12) * 100) / 100)),
    ...(m.ears ? [lwave('earL', 1.5, B, 1.6), lwave('earR', 1.5, B, 1.7)] : []),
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

  // ---- egypt (3.2 s): the frieze pose. Elbows at right angles, one forearm up and one down, swapped twice; the head
  // slides sideways (a slide, not a turn) against the hips. Each pose is reached with a little overshoot and held.
  const EU = 6, EUP = 96, EDN = -78;                      // upper arm just above level; forearm up / down (world, right side)
  const pose = (s: S, up: boolean): [number, number] => [EU, up ? EUP : EDN];
  const egyptKeys = (s: S, first: boolean): ArmKey[] => {
    const a = pose(s, first), b = pose(s, !first);
    return [[0, null, null], [0.36, a[0], a[1], 'backOut'], [0.86, a[0], a[1]], [1.22, b[0], b[1], 'backOut'], [1.72, b[0], b[1]], [2.08, a[0], a[1], 'backOut'], [2.62, a[0], a[1]], [3.2, null, null, 'sineInOut']];
  };
  const slide = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.36, value: v, ease: 'backOut' }, { time: 0.86, value: v }, { time: 1.22, value: -v, ease: 'backOut' }, { time: 1.72, value: -v }, { time: 2.08, value: v, ease: 'backOut' }, { time: 2.62, value: v }, { time: 3.2, value: 0, ease: 'sineInOut' }];
  const egypt = { name: 'egypt', ...follow(3.2), tracks: [
    ...arm('R', egyptKeys('R', true), 3.2), ...arm('L', egyptKeys('L', false), 3.2),
    ...(['L', 'R'] as S[]).map((s) => lposes('hand' + s, slide(bend(s, 10) * (s === 'R' ? 1 : -1)))),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.36, value: clavUp(s, 6), ease: 'sineOut' }, { time: 2.62, value: clavUp(s, 6) }, { time: 3.2, value: 0, ease: 'sineInOut' }])),
    poses('head', 'x', slide(12 * k)), poses('hip', 'x', slide(-6 * k)),
    poses('hip', 'y', [{ time: 0, value: 0 }, ...[0.36, 1.22, 2.08].flatMap((t) => [{ time: t - 0.12, value: -7 * k, ease: 'sineIn' }, { time: t, value: -2 * k, ease: 'sineOut' }] as Pt[]), { time: 3.2, value: 0, ease: 'sineInOut' }]),
    ...spine(slide(1.6), 3.2),
  ] };

  // ═══════════ 2026-11-15: nine more moves, so the character has more fun things to do (each a little scene:
  // a wind-up, the action with overshoot, a hold that reads, a soft settle; nothing moves at one speed).

  // ---- hopHop (1.4 s): happy bounces, three of them, the arms flung up on each and swung down between
  const hopT = [0.3, 0.64, 0.98];
  const hopHip: Pt[] = [{ time: 0, value: 0 }, { time: 0.16, value: -15 * k, ease: 'sineOut' }];
  hopT.forEach((t, i) => hopHip.push({ time: t, value: (2 - i) * -1 * k, ease: 'backOut' }, { time: t + 0.16, value: -12 * k * (1 - i * 0.2), ease: 'sineIn' }));
  hopHip.push({ time: 1.4, value: 0, ease: 'sineInOut' });
  const hopHop = { name: 'hopHop', ...follow(1.4), events: [face('laugh', 0.1), face('idle', 1.25)], tracks: [
    poses('hip', 'y', hopHip),
    ...both([[0, null, null], [0.16, -62, -30, 'sineOut'], [0.32, 34, 78, 'backOut'], [0.48, -55, -25, 'sineInOut'], [0.66, 38, 82, 'backOut'], [0.82, -52, -22, 'sineInOut'], [1.0, 40, 84, 'backOut'], [1.4, null, null, 'sineInOut']], 1.4, 1 / 30),
    lposes('chest', [{ time: 0, value: 1 }, ...hopT.flatMap((t) => [{ time: t - 0.12, value: 0.965, ease: 'sineIn' }, { time: t, value: 1.04, ease: 'backOut' }] as Pt[]), { time: 1.4, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.3, 4, 0.34, tw * 5, -tw * 5), { time: 1.4, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, ...osc(0.3, 3, 0.34, 2, -2), { time: 1.4, value: 0, ease: 'sineInOut' }], 1.4),   // ends early: the lag must not push a key onto the last frame
  ] };

  // ---- headBob (2.4 s): grooving to the music: the head nods on the beat, shoulders pop in turn, hips sway
  const beat = 0.3;
  const bobPts = (v: number, off = 0): Pt[] => [{ time: 0, value: 0 }, ...Array.from({ length: 7 }, (_, i) => [{ time: r2(0.15 + off + i * beat), value: v, ease: 'quadIn' }, { time: r2(0.28 + off + i * beat), value: v * 0.15, ease: 'sineOut' }] as Pt[]).flat(), { time: 2.4, value: 0, ease: 'sineInOut' }];
  const headBob = { name: 'headBob', ...follow(2.4), events: [face('laugh', 0.3), face('idle', 2.1)], tracks: [
    poses('head', 'y', bobPts(-7 * k)), poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.2, 7, 0.3, 4, -4), { time: 2.4, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).map((s, i) => lposes('clav' + s, [{ time: 0, value: 0 }, ...Array.from({ length: 4 }, (_, j) => [{ time: r2(0.15 + (2 * j + i) * beat), value: clavUp(s, 9), ease: 'quadOut' }, { time: r2(0.3 + (2 * j + i) * beat), value: 0, ease: 'sineIn' }] as Pt[]).flat(), { time: 2.4, value: 0, ease: 'sineInOut' }])),
    // sways as keyed swings that come home at the end (a free-running wave would not end on the drawn pose)
    poses('hip', 'x', [{ time: 0, value: 0 }, ...osc(0.3, 3, 0.6, 7 * k, -7 * k), { time: 2.4, value: 0, ease: 'sineInOut' }]), poses('hip', 'y', bobPts(-5 * k, -0.04)),
    lposes('belly', [{ time: 0, value: 0 }, ...osc(0.36, 3, 0.6, 1.6, -1.6), { time: 2.4, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 0 }, ...osc(0.42, 3, 0.6, 1.8, -1.8), { time: 2.4, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).map((s, i) => lposes('foreArm' + s, [{ time: 0, value: 0 }, { time: 0.3, value: bend(s, 28), ease: 'sineOut' }, ...osc(0.45, 6, 0.3, bend(s, 34 - i * 6), bend(s, 22)), { time: 2.4, value: 0, ease: 'sineInOut' }])),
  ] };

  // ---- yawn (3.2 s): the outer arm goes up in a big stretch, the head tips back with the mouth open, then a shake
  const yawn = { name: 'yawn', ...follow(3.2), events: [face('laugh', 0.55), face('blink', 2.0), face('idle', 2.6)], tracks: [
    ...arm(X, [[0, null, null], [0.45, -70, -96, 'sineInOut'], [1.2, 72, 98, 'sineInOut'], [1.9, 78, 100, 'sineInOut'], [2.45, null, null, 'quadIn'], [3.2, null, null]], 3.2),
    ...arm(Y, [[0, null, null], [0.5, -84, -20, 'sineInOut'], [1.9, -84, -18], [2.5, null, null, 'sineInOut'], [3.2, null, null]], 3.2),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 1.2, value: clavUp(X, 14), ease: 'sineInOut' }, { time: 1.9, value: clavUp(X, 16) }, { time: 2.45, value: 0, ease: 'quadIn' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 1.0, value: 7 * sg(Y), ease: 'sineInOut' }, { time: 1.9, value: 8 * sg(Y) }, { time: 2.3, value: 0, ease: 'sineInOut' }, ...osc(2.4, 4, 0.12, -5, 5), { time: 3.0, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 1.0, value: 6 * k, ease: 'sineInOut' }, { time: 1.9, value: 7 * k }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 1.1, value: 1.06, ease: 'sineInOut' }, { time: 1.9, value: 1.065 }, { time: 2.5, value: 0.97, ease: 'quadIn' }, { time: 3.2, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.45, value: -8 * k, ease: 'sineInOut' }, { time: 1.2, value: 2 * k, ease: 'sineInOut' }, { time: 2.5, value: -12 * k, ease: 'quadIn' }, { time: 3.2, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- wiggle (2.0 s): hands on hips, a quick hip wiggle (four swings), the head bobbing against it
  const akU = -42, akF = -128;
  const wiggle = { name: 'wiggle', ...follow(2.2), events: [face('laugh', 0.3), face('idle', 1.8)], tracks: [
    ...both([[0, null, null], [0.3, akU, akF, 'backOut'], [1.4, akU, akF], [1.85, null, null, 'sineInOut']], 2.2, 1 / 30),
    // six swings, done by 1.3 s: the rest of the clip lets a tail (follow physics) settle before idle takes over
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.42, 6, 0.15, 13 * k, -13 * k), { time: 1.45, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.42, 6, 0.15, 4, -4), { time: 1.45, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: -9 * k, ease: 'sineOut' }, { time: 1.4, value: -9 * k }, { time: 1.85, value: 0, ease: 'sineInOut' }]),
    lposes('belly', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.45, 6, 0.15, -3, 3), { time: 1.5, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.48, 6, 0.15, 5, -5), { time: 1.55, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- facepalm (1.8 s): a slow hand up to the forehead, the head drops into it and shakes, then a sigh out
  const facepalm = { name: 'facepalm', ...follow(1.8), events: [face('blink', 0.4), face('zap', 0.9), face('idle', 1.5)], tracks: [
    ...arm(X, [[0, null, null], [0.38, 52, 148, 'backOut'], [1.3, 52, 148], [1.8, null, null, 'sineInOut']], 1.8),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 0.38, value: clavUp(X, 10), ease: 'sineOut' }, { time: 1.3, value: clavUp(X, 10) }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.45, value: 5 * sg(X), ease: 'sineOut' }, ...osc(0.6, 5, 0.14, 2 * sg(X), 8 * sg(X)), { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.45, value: -6 * k, ease: 'sineOut' }, { time: 1.3, value: -6 * k }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.4, value: -10 * k, ease: 'sineOut' }, { time: 1.3, value: -12 * k }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    lposes('foreArm' + Y, [{ time: 0, value: 0 }, { time: 0.5, value: bend(Y, 10), ease: 'sineOut' }, { time: 1.3, value: bend(Y, 10) }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- shrug (1.4 s): shoulders up, palms out, head tilted: "eh, oh well"
  const shrug = { name: 'shrug', ...follow(1.4), events: [face('blink', 0.3), face('idle', 1.1)], tracks: [
    ...both([[0, null, null], [0.28, -72, -6, 'backOut'], [0.85, -70, -4], [1.4, null, null, 'sineInOut']], 1.4, 1 / 30),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.25, value: clavUp(s, 16), ease: 'backOut' }, { time: 0.85, value: clavUp(s, 14) }, { time: 1.3, value: 0, ease: 'sineInOut' }])),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: tw * 9, ease: 'backOut' }, { time: 0.85, value: tw * 8 }, { time: 1.4, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.12, value: -5 * k, ease: 'sineOut' }, { time: 0.3, value: 2 * k, ease: 'backOut' }, { time: 0.9, value: 0 }, { time: 1.4, value: 0 }]),
  ] };

  // ---- airGuitar (2.4 s): big win. Outer hand strums across the belly, reel-side hand high on the neck, head bangs
  const strum = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...Array.from({ length: 8 }, (_, i) => [{ time: r2(0.38 + i * 0.2), value: v, ease: 'quadIn' }, { time: r2(0.48 + i * 0.2), value: -v * 0.4, ease: 'sineOut' }] as Pt[]).flat(), { time: 2.4, value: 0, ease: 'sineInOut' }];
  const airGuitar = { name: 'airGuitar', ...follow(2.4), events: [face('laugh', 0.3), face('idle', 2.2)], tracks: [
    ...arm(X, [[0, null, null], [0.3, -68, -160, 'backOut'], [2.0, -68, -160], [2.4, null, null, 'sineInOut']], 2.4),
    ...arm(Y, [[0, null, null], [0.32, 18, 58, 'backOut'], [2.0, 18, 58], [2.4, null, null, 'sineInOut']], 2.4),
    lposes('foreArm' + X, strum(bend(X, -16))), lposes('hand' + X, strum(bend(X, -22))),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...Array.from({ length: 8 }, (_, i) => [{ time: r2(0.4 + i * 0.2), value: -8 * k, ease: 'quadIn' }, { time: r2(0.5 + i * 0.2), value: 1 * k, ease: 'sineOut' }] as Pt[]).flat(), { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: tw * 6, ease: 'sineOut' }, { time: 2.0, value: tw * 6 }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: -14 * k, ease: 'sineOut' }, ...osc(0.4, 8, 0.2, -18 * k, -11 * k), { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.3, value: d * 6 * k, ease: 'sineOut' }, { time: 2.0, value: d * 6 * k }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.3, value: tw * 4, ease: 'sineOut' }, ...osc(0.4, 8, 0.2, tw * 5, tw * 3), { time: 2.4, value: 0, ease: 'sineInOut' }], 2.4),
  ] };

  // ---- stomp (2.0 s): heavy steps on the spot, knees high, arms stiff and swinging against the legs
  const STEP = [0.25, 0.65, 1.05, 1.45];
  const lift = (s: S): Pt[] => [{ time: 0, value: 0 }, ...STEP.flatMap((t, i) => ((i % 2 === 0) === (s === X) ? [{ time: r2(t - 0.12), value: 0 }, { time: t, value: 34 * k, ease: 'sineOut' }, { time: r2(t + 0.12), value: 0, ease: 'quadIn' }] : []) as Pt[]), { time: 2, value: 0 }];
  const stomp = { name: 'stomp', ...follow(2), tracks: [
    poses(foot('L'), 'y', lift('L')), poses(foot('R'), 'y', lift('R')),
    poses('hip', 'x', [{ time: 0, value: 0 }, ...STEP.map((t, i) => ({ time: t, value: (i % 2 ? 1 : -1) * sg(X) * 8 * k, ease: 'sineInOut' })), { time: 2, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, ...STEP.flatMap((t) => [{ time: r2(t + 0.12), value: -11 * k, ease: 'quadIn' }, { time: r2(t + 0.26), value: -3 * k, ease: 'sineOut' }] as Pt[]), { time: 2, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).map((s) => lposes('upperArm' + s, [{ time: 0, value: 0 }, ...STEP.map((t, i) => ({ time: t, value: ((i % 2 === 0) === (s === Y) ? 14 : -14) * sg(s), ease: 'sineInOut' })), { time: 2, value: 0, ease: 'sineInOut' }])),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...STEP.flatMap((t, i) => [{ time: r2(t + 0.12), value: (i % 2 ? 4 : -4), ease: 'quadIn' }, { time: r2(t + 0.3), value: 0, ease: 'backOut' }] as Pt[]), { time: 2, value: 0 }]),
    lposes('chest', [{ time: 0, value: 1 }, ...STEP.flatMap((t) => [{ time: r2(t + 0.12), value: 0.96, ease: 'quadIn' }, { time: r2(t + 0.26), value: 1.01, ease: 'sineOut' }] as Pt[]), { time: 2, value: 1, ease: 'sineInOut' }], 'scaleY'),
  ] };

  // ---- taDa (1.8 s): big win / feature result. A crouch, then both arms flung wide and up, chest out, a held "ta-da!"
  const taDa = { name: 'taDa', ...follow(1.8), events: [face('laugh', 0.28), face('idle', 1.6)], tracks: [
    ...both([[0, null, null], [0.22, -84, -118, 'sineOut'], [0.36, 38, 56, 'expoOut'], [0.5, 34, 50, 'sineInOut'], [1.3, 36, 54], [1.8, null, null, 'sineInOut']], 1.8, 1 / 30),
    ...(['L', 'R'] as S[]).flatMap((s) => [lposes('hand' + s, [{ time: 0, value: 0 }, { time: 0.36, value: bend(s, -20), ease: 'backOut' }, ...osc(0.6, 6, 0.1, bend(s, -12), bend(s, -24)), { time: 1.8, value: 0, ease: 'sineInOut' }]),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.22, value: clavUp(s, -6), ease: 'sineOut' }, { time: 0.36, value: clavUp(s, 13), ease: 'expoOut' }, { time: 1.3, value: clavUp(s, 11) }, { time: 1.8, value: 0, ease: 'sineInOut' }])]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.22, value: -22 * k, ease: 'sineOut' }, { time: 0.36, value: 3 * k, ease: 'expoOut' }, { time: 0.5, value: 0, ease: 'sineInOut' }, { time: 1.3, value: 0 }, { time: 1.8, value: 0 }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.22, value: 0.95, ease: 'sineOut' }, { time: 0.36, value: 1.07, ease: 'expoOut' }, { time: 1.3, value: 1.05 }, { time: 1.8, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.36, value: 0 }, { time: 0.5, value: tw * 4, ease: 'backOut' }, { time: 1.3, value: tw * 3 }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.22, value: -4 * k, ease: 'sineOut' }, { time: 0.4, value: 5 * k, ease: 'backOut' }, { time: 1.3, value: 4 * k }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
  ] };

  // ═══════════ 2026-11-15, batch 2: everyday comedy. Same rules: every one-shot ends on the drawn pose, swings
  // are keyed (no free-running waves), lagged channels end early, and the last ~0.4 s is calm so a tail can settle.
  const bellyY = m.belly[1] + 26 * k;
  const atBelly = (s: S, spread: number, dy = 0) => toward(s, [m.hip[0] + sg(s) * spread * m.shoulderHalf, bellyY + dy]);

  // ---- drumroll (1.8 s, both hands IK): hands to the belly, eight quick pats in turn (down fast, up slower), back.
  // A one-shot that hands over to the anticipate loop (the game plays drumroll, then anticipate).
  const drumHand = (s: S, i: 0 | 1, phase: number): Pt[] => {
    const up = atBelly(s, 0.42, -14 * k), dn = atBelly(s, 0.42, 4 * k), rest0 = atBelly(s, 0.42, -6 * k);
    const pats = Array.from({ length: 8 }, (_, j) => {
      const t = 0.3 + j * 0.16 + (phase ? 0.08 : 0);
      return [{ time: r2(t), value: dn[i], ease: 'quadIn' }, { time: r2(t + 0.08), value: up[i], ease: 'sineOut' }] as Pt[];
    }).flat();
    return [{ time: 0, value: 0 }, { time: 0.22, value: rest0[i], ease: 'cubicOut' }, ...pats.filter((p) => p.time < 1.6), { time: 1.8, value: 0, ease: 'sineInOut' }];
  };
  const drumroll = { name: 'drumroll', ...follow(1.8), tracks: [
    ...(['L', 'R'] as S[]).flatMap((s, n) => [poses(hand(s), 'x', drumHand(s, 0, n)), poses(hand(s), 'y', drumHand(s, 1, n))]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.22, value: -9 * k, ease: 'sineOut' }, ...osc(0.3, 8, 0.16, -12 * k, -9 * k), { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: tw * 4, ease: 'sineOut' }, { time: 1.5, value: tw * 5 }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- knock (1.6 s): leans to the reels and knocks three times on the glass, "come on!"
  const knockF = (base: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...[0.42, 0.62, 0.82].flatMap((t) => [{ time: r2(t - 0.07), value: bend(Y, -base), ease: 'sineOut' }, { time: t, value: bend(Y, base * 0.6), ease: 'quadIn' }] as Pt[]), { time: 1.0, value: 0, ease: 'sineOut' }, { time: 1.6, value: 0 }];
  const knock = { name: 'knock', ...follow(1.6), tracks: [
    ...arm(Y, [[0, null, null], [0.3, -6, 58, 'backOut'], [0.95, -6, 58], [1.3, null, null, 'sineInOut'], [1.6, null, null]], 1.6),
    lposes('foreArm' + Y, knockF(14)), lposes('hand' + Y, knockF(18)),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.3, value: d * 12 * k, ease: 'sineOut' }, { time: 0.95, value: d * 12 * k }, { time: 1.3, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: tw * 7, ease: 'sineOut' }, ...[0.42, 0.62, 0.82].map((t) => ({ time: t, value: tw * 5, ease: 'quadIn' })), { time: 0.95, value: tw * 7 }, { time: 1.3, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.3, value: tw * 3, ease: 'sineOut' }, { time: 0.95, value: tw * 3 }, { time: 1.2, value: 0, ease: 'sineInOut' }], 1.6),
  ] };

  // ---- salute (1.3 s): snaps a hand to the brow, chest out, holds, then a crisp drop
  const salute = { name: 'salute', ...follow(1.3), events: [face('laugh', 0.2), face('idle', 1.0)], tracks: [
    ...arm(X, [[0, null, null], [0.18, 50, 146, 'expoOut'], [0.75, 50, 146], [0.98, null, null, 'quadIn'], [1.3, null, null]], 1.3),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.2, value: bend(X, -14), ease: 'expoOut' }, { time: 0.75, value: bend(X, -14) }, { time: 0.98, value: 0, ease: 'quadIn' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.2, value: 1.05, ease: 'expoOut' }, { time: 0.75, value: 1.045 }, { time: 1.0, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.1, value: -4 * k, ease: 'sineOut' }, { time: 0.22, value: 2 * k, ease: 'expoOut' }, { time: 0.75, value: 2 * k }, { time: 1.0, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.22, value: 3 * k, ease: 'expoOut' }, { time: 0.75, value: 3 * k }, { time: 1.0, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- rubHands (1.8 s, both hands IK): a greedy rub in front of the chest, shoulders up, a sly head tilt
  const rubTrack = (s: S, i: 0 | 1): Pt[] => {
    const shut = atBelly(s, 0.3, -18 * k), a = atBelly(s, 0.3 + (s === 'L' ? 0.12 : -0.12), -22 * k), b = atBelly(s, 0.3 - (s === 'L' ? 0.12 : -0.12), -14 * k);
    return [{ time: 0, value: 0 }, { time: 0.25, value: shut[i], ease: 'cubicOut' }, ...Array.from({ length: 8 }, (_, j) => ({ time: r2(0.35 + j * 0.12), value: (j % 2 ? a : b)[i], ease: 'sineInOut' })), { time: 1.4, value: shut[i], ease: 'sineInOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }];
  };
  const rubHands = { name: 'rubHands', ...follow(1.8), events: [face('laugh', 0.3), face('idle', 1.5)], tracks: [
    ...(['L', 'R'] as S[]).flatMap((s) => [poses(hand(s), 'x', rubTrack(s, 0)), poses(hand(s), 'y', rubTrack(s, 1)),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.3, value: clavUp(s, 11), ease: 'sineOut' }, { time: 1.35, value: clavUp(s, 11) }, { time: 1.7, value: 0, ease: 'sineInOut' }])]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.35, value: -tw * 7, ease: 'sineOut' }, { time: 1.35, value: -tw * 6 }, { time: 1.7, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: -8 * k, ease: 'sineOut' }, ...osc(0.4, 8, 0.12, -10 * k, -7 * k), { time: 1.7, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- bow (2.0 s): a thank-you. One hand to the belly, the other out to the side, head and chest dip, hold, rise
  const bowAt = atBelly(X, 0.2, -6 * k);
  const bow = { name: 'bow', ...follow(2), events: [face('blink', 0.6), face('laugh', 1.2), face('idle', 1.7)], tracks: [
    poses(hand(X), 'x', [{ time: 0, value: 0 }, { time: 0.35, value: bowAt[0], ease: 'cubicOut' }, { time: 1.2, value: bowAt[0] }, { time: 1.6, value: 0, ease: 'sineInOut' }]),
    poses(hand(X), 'y', [{ time: 0, value: 0 }, { time: 0.35, value: bowAt[1], ease: 'cubicOut' }, { time: 1.2, value: bowAt[1] }, { time: 1.6, value: 0, ease: 'sineInOut' }]),
    ...arm(Y, [[0, null, null], [0.4, -34, -20, 'sineOut'], [1.2, -34, -20], [1.6, null, null, 'sineInOut'], [2, null, null]], 2),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.45, value: -20 * k, ease: 'sineInOut' }, { time: 1.15, value: -21 * k }, { time: 1.55, value: 2 * k, ease: 'backOut' }, { time: 1.75, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.5, value: -12 * k, ease: 'sineInOut' }, { time: 1.15, value: -12 * k }, { time: 1.6, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.5, value: 0.93, ease: 'sineInOut' }, { time: 1.15, value: 0.93 }, { time: 1.6, value: 1, ease: 'sineInOut' }], 'scaleY'),
  ] };

  // ---- kick (1.6 s): fists up, a high knee, the foot snaps out to the side, a punch across, back to guard, down
  const kick = { name: 'kick', ...follow(1.6), events: [face('laugh', 0.3), face('idle', 1.35)], tracks: [
    ...both([[0, null, null], [0.2, -38, 22, 'backOut'], [1.05, -38, 22], [1.35, null, null, 'sineInOut'], [1.6, null, null]], 1.6, 1 / 30),   // fists low: a high guard folds the elbow mesh
    poses(foot(X), 'y', [{ time: 0, value: 0 }, { time: 0.25, value: 0 }, { time: 0.4, value: 30 * k, ease: 'sineOut' }, { time: 0.48, value: 34 * k, ease: 'expoOut' }, { time: 0.62, value: 30 * k }, { time: 0.8, value: 0, ease: 'quadIn' }, { time: 1.6, value: 0 }]),
    poses(foot(X), 'x', [{ time: 0, value: 0 }, { time: 0.4, value: 0 }, { time: 0.48, value: sg(X) * 22 * k, ease: 'expoOut' }, { time: 0.62, value: sg(X) * 18 * k }, { time: 0.8, value: 0, ease: 'quadIn' }, { time: 1.6, value: 0 }]),
    lposes('upperArm' + Y, [{ time: 0, value: 0 }, { time: 0.7, value: 0 }, { time: 0.78, value: 32 * sg(Y), ease: 'expoOut' }, { time: 0.95, value: 0, ease: 'sineInOut' }, { time: 1.6, value: 0 }]),
    lposes('foreArm' + Y, [{ time: 0, value: 0 }, { time: 0.7, value: 0 }, { time: 0.78, value: bend(Y, -40), ease: 'expoOut' }, { time: 0.95, value: 0, ease: 'sineInOut' }, { time: 1.6, value: 0 }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.3, value: -sg(X) * 9 * k, ease: 'sineOut' }, { time: 0.85, value: -sg(X) * 9 * k }, { time: 1.2, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.2, value: -10 * k, ease: 'sineOut' }, { time: 0.48, value: -4 * k, ease: 'expoOut' }, { time: 0.82, value: -12 * k, ease: 'quadIn' }, { time: 1.2, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.48, value: -sg(X) * 5, ease: 'expoOut' }, { time: 0.78, value: sg(X) * 4, ease: 'expoOut' }, { time: 1.2, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- sneeze (2.2 s): "ah... ah..." the head tips back twice, bigger; "CHOO!" everything jerks forward; a sniff
  const sneeze = { name: 'sneeze', ...follow(2.2), events: [face('blink', 0.2), face('laugh', 0.5), face('blink', 1.05), face('zap', 1.12), face('idle', 1.7)], tracks: [
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.4, value: 5 * k, ease: 'sineOut' }, { time: 0.55, value: 2 * k, ease: 'sineIn' }, { time: 0.95, value: 9 * k, ease: 'sineOut' }, { time: 1.1, value: -10 * k, ease: 'expoOut' }, { time: 1.35, value: -3 * k, ease: 'sineOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.95, value: tw * 4, ease: 'sineOut' }, { time: 1.1, value: -tw * 3, ease: 'expoOut' }, { time: 1.5, value: tw * 2, ease: 'sineInOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.4, value: 1.03, ease: 'sineOut' }, { time: 0.55, value: 1.01 }, { time: 0.95, value: 1.06, ease: 'sineOut' }, { time: 1.1, value: 0.93, ease: 'expoOut' }, { time: 1.4, value: 1.01, ease: 'sineOut' }, { time: 1.8, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.95, value: 3 * k, ease: 'sineOut' }, { time: 1.1, value: -16 * k, ease: 'expoOut' }, { time: 1.45, value: -2 * k, ease: 'backOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).flatMap((s) => [lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.95, value: clavUp(s, 9), ease: 'sineOut' }, { time: 1.1, value: clavUp(s, -6), ease: 'expoOut' }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
      lposes('foreArm' + s, [{ time: 0, value: 0 }, { time: 0.95, value: bend(s, 8), ease: 'sineOut' }, { time: 1.1, value: bend(s, -18), ease: 'expoOut' }, { time: 1.5, value: 0, ease: 'sineInOut' }])]),
  ] };

  // ---- phew (1.8 s): the back of the hand drawn across the brow and flicked away, a long breath out
  const phew = { name: 'phew', ...follow(1.8), events: [face('blink', 0.3), face('laugh', 1.0), face('idle', 1.5)], tracks: [
    ...arm(X, [[0, null, null], [0.3, 46, 146, 'sineOut'], [0.62, 64, 128, 'sineInOut'], [0.78, 20, 50, 'expoOut'], [1.1, null, null, 'sineInOut'], [1.8, null, null]], 1.8),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.78, value: bend(X, -28), ease: 'expoOut' }, { time: 1.1, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.6, value: 1.04, ease: 'sineInOut' }, { time: 1.2, value: 0.95, ease: 'sineInOut' }, { time: 1.6, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.6, value: 2 * k, ease: 'sineInOut' }, { time: 1.2, value: -12 * k, ease: 'sineInOut' }, { time: 1.6, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.4, value: -sg(X) * 4, ease: 'sineOut' }, { time: 0.9, value: sg(X) * 3, ease: 'sineInOut' }, { time: 1.4, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.6, value: clavUp(s, 5), ease: 'sineInOut' }, { time: 1.2, value: clavUp(s, -7), ease: 'sineInOut' }, { time: 1.6, value: 0, ease: 'sineInOut' }])),
  ] };

  // ---- nodOff (3.2 s): bored. The head droops slowly, comes back; droops deeper; jerks awake, a quick look round
  const nodOff = { name: 'nodOff', ...follow(3.2), events: [face('blink', 0.3), face('zap', 2.05), face('idle', 2.6)], tracks: [
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.8, value: -8 * k, ease: 'sineIn' }, { time: 1.05, value: -2 * k, ease: 'sineOut' }, { time: 1.95, value: -14 * k, ease: 'sineIn' }, { time: 2.05, value: 3 * k, ease: 'expoOut' }, { time: 2.6, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.8, value: 5, ease: 'sineIn' }, { time: 1.05, value: 1, ease: 'sineOut' }, { time: 1.95, value: 9, ease: 'sineIn' }, { time: 2.05, value: -2, ease: 'expoOut' }, { time: 2.3, value: tw * 6, ease: 'sineInOut' }, { time: 2.55, value: -tw * 5, ease: 'sineInOut' }, { time: 2.8, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.8, value: -6 * k, ease: 'sineIn' }, { time: 1.05, value: -1 * k }, { time: 1.95, value: -11 * k, ease: 'sineIn' }, { time: 2.05, value: 2 * k, ease: 'expoOut' }, { time: 2.5, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).flatMap((s) => [lposes('clav' + s, [{ time: 0, value: 0 }, { time: 1.95, value: clavUp(s, -8), ease: 'sineIn' }, { time: 2.05, value: clavUp(s, 10), ease: 'expoOut' }, { time: 2.5, value: 0, ease: 'sineInOut' }]),
      lposes('foreArm' + s, [{ time: 0, value: 0 }, { time: 1.95, value: bend(s, 10), ease: 'sineIn' }, { time: 2.05, value: bend(s, -14), ease: 'expoOut' }, { time: 2.5, value: 0, ease: 'sineInOut' }])]),
  ] };

  // ═══════════ 2026-11-15, batch 3: celebrations and little scenes (same rules as batches 1-2).

  // ---- runInPlace (1.8 s): too excited to stand still: quick steps on the spot, arms pumping, then a hop to stop
  const RUN = [0.2, 0.38, 0.56, 0.74, 0.92, 1.1];
  const runLift = (s: S): Pt[] => [{ time: 0, value: 0 }, ...RUN.flatMap((t, i) => ((i % 2 === 0) === (s === X) ? [{ time: r2(t - 0.09), value: 0 }, { time: t, value: 24 * k, ease: 'sineOut' }, { time: r2(t + 0.09), value: 0, ease: 'quadIn' }] : []) as Pt[]), { time: 1.8, value: 0 }];
  const runInPlace = { name: 'runInPlace', ...follow(1.8), events: [face('laugh', 0.15), face('idle', 1.55)], tracks: [
    poses(foot('L'), 'y', runLift('L')), poses(foot('R'), 'y', runLift('R')),
    ...(['L', 'R'] as S[]).flatMap((s) => [
      lposes('upperArm' + s, [{ time: 0, value: 0 }, ...RUN.map((t, i) => ({ time: t, value: ((i % 2 === 0) === (s === Y) ? 22 : -18) * sg(s), ease: 'sineInOut' })), { time: 1.35, value: 0, ease: 'sineInOut' }]),
      lposes('foreArm' + s, [{ time: 0, value: 0 }, { time: 0.15, value: bend(s, 70), ease: 'sineOut' }, { time: 1.15, value: bend(s, 70) }, { time: 1.45, value: 0, ease: 'sineInOut' }]),
    ]),
    poses('hip', 'y', [{ time: 0, value: 0 }, ...RUN.flatMap((t) => [{ time: r2(t + 0.05), value: -8 * k, ease: 'quadIn' }, { time: r2(t + 0.13), value: -3 * k, ease: 'sineOut' }] as Pt[]), { time: 1.3, value: -14 * k, ease: 'sineIn' }, { time: 1.42, value: 2 * k, ease: 'backOut' }, { time: 1.6, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.2, 6, 0.18, 3, -3), { time: 1.45, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- pointUp (1.6 s): "number one!" One arm shoots straight up, the other fist on the hip, chest out, a held pose
  const pointUp = { name: 'pointUp', ...follow(1.6), events: [face('laugh', 0.25), face('idle', 1.35)], tracks: [
    ...arm(Y, [[0, null, null], [0.14, -70, -100, 'sineOut'], [0.28, 86, 90, 'expoOut'], [1.05, 86, 90], [1.35, null, null, 'sineInOut'], [1.6, null, null]], 1.6),
    ...arm(X, [[0, null, null], [0.3, -42, -128, 'backOut'], [1.05, -42, -128], [1.35, null, null, 'sineInOut'], [1.6, null, null]], 1.6),
    lposes('clav' + Y, [{ time: 0, value: 0 }, { time: 0.28, value: clavUp(Y, 15), ease: 'expoOut' }, { time: 1.05, value: clavUp(Y, 13) }, { time: 1.35, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.14, value: 0.97, ease: 'sineOut' }, { time: 0.28, value: 1.06, ease: 'expoOut' }, { time: 1.05, value: 1.05 }, { time: 1.4, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.14, value: -12 * k, ease: 'sineOut' }, { time: 0.28, value: 3 * k, ease: 'expoOut' }, { time: 1.05, value: 1 * k }, { time: 1.4, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: tw * 6, ease: 'backOut' }, { time: 1.05, value: tw * 5 }, { time: 1.4, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- kneeSlap (1.8 s): doubled up laughing, both hands slapping the thighs, three slaps
  const SLAP = [0.42, 0.72, 1.02];
  const kneeSlap = { name: 'kneeSlap', ...follow(1.8), events: [face('laugh', 0.2), face('idle', 1.5)], tracks: [
    ...both([[0, null, null], [0.28, -80, -86, 'sineOut'], [1.2, -80, -86], [1.5, null, null, 'sineInOut'], [1.8, null, null]], 1.8, 0),
    ...(['L', 'R'] as S[]).flatMap((s) => [
      lposes('upperArm' + s, [{ time: 0, value: 0 }, { time: 0.28, value: 0 }, ...SLAP.flatMap((t) => [{ time: r2(t - 0.12), value: 16 * sg(s), ease: 'sineOut' }, { time: t, value: -3 * sg(s), ease: 'quadIn' }] as Pt[]), { time: 1.3, value: 0, ease: 'sineInOut' }]),
      lposes('clav' + s, [{ time: 0, value: 0 }, ...SLAP.flatMap((t) => [{ time: r2(t - 0.12), value: clavUp(s, 7), ease: 'sineOut' }, { time: t, value: clavUp(s, -3), ease: 'quadIn' }] as Pt[]), { time: 1.35, value: 0, ease: 'sineInOut' }])]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.28, value: -16 * k, ease: 'sineOut' }, ...SLAP.flatMap((t) => [{ time: r2(t - 0.1), value: -11 * k, ease: 'sineOut' }, { time: t, value: -20 * k, ease: 'quadIn' }] as Pt[]), { time: 1.5, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.28, value: 0.95, ease: 'sineOut' }, ...SLAP.flatMap((t) => [{ time: r2(t - 0.1), value: 0.98, ease: 'sineOut' }, { time: t, value: 0.93, ease: 'quadIn' }] as Pt[]), { time: 1.5, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.3, 6, 0.15, 6, -6), { time: 1.5, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- startle (1.6 s): something spooks him: a little jump, arms fly up, a tremble, then a long breath out
  const startle = { name: 'startle', ...follow(1.6), events: [face('shock', 0), face('blink', 0.75), face('idle', 1.2)], tracks: [
    ...both([[0, null, null], [0.08, 30, 64, 'expoOut'], [0.55, 32, 66], [0.95, -60, -80, 'sineInOut'], [1.3, null, null, 'sineInOut'], [1.6, null, null]], 1.6, 0),
    ...(['L', 'R'] as S[]).flatMap((s, i) => [shake('hand' + s, 'rotate', 9, 16, 0.5, 'decay', 30 + i, 'local'),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.08, value: clavUp(s, 16), ease: 'expoOut' }, { time: 0.55, value: clavUp(s, 14) }, { time: 1.0, value: clavUp(s, -6), ease: 'sineInOut' }, { time: 1.35, value: 0, ease: 'sineInOut' }])]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.08, value: 4 * k, ease: 'expoOut' }, { time: 0.22, value: 0, ease: 'quadIn' }, { time: 0.55, value: 0 }, { time: 1.0, value: -14 * k, ease: 'sineInOut' }, { time: 1.35, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.08, value: 1.06, ease: 'expoOut' }, { time: 0.55, value: 1.05 }, { time: 1.0, value: 0.95, ease: 'sineInOut' }, { time: 1.35, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...buzz(0.05, 0.45, 3, 21), { time: 0.6, value: 0 }, { time: 1.35, value: 0 }]),
  ] };

  // ---- ponder (2.6 s): hand to the chin, the head tilts, a slow tap of the foot, a little "hmm" nod
  const ponder = { name: 'ponder', ...follow(2.6), events: [face('blink', 0.9), face('idle', 2.2)], tracks: [
    ...arm(X, [[0, null, null], [0.4, 28, 122, 'sineInOut'], [2.0, 28, 122], [2.4, null, null, 'sineInOut'], [2.6, null, null]], 2.6),
    ...arm(Y, [[0, null, null], [0.45, -60, -150, 'sineInOut'], [2.0, -60, -150], [2.4, null, null, 'sineInOut'], [2.6, null, null]], 2.6),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.6, value: sg(X) * 7, ease: 'sineInOut' }, { time: 1.4, value: sg(X) * 9, ease: 'sineInOut' }, { time: 1.65, value: sg(X) * 5, ease: 'sineOut' }, { time: 1.85, value: sg(X) * 8, ease: 'sineInOut' }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses(foot(Y), 'y', [{ time: 0, value: 0 }, ...[0.8, 1.2, 1.6].flatMap((t) => [{ time: t, value: 12 * k, ease: 'sineOut' }, { time: r2(t + 0.12), value: 0, ease: 'quadIn' }] as Pt[]), { time: 2.6, value: 0 }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.5, value: sg(X) * 6 * k, ease: 'sineInOut' }, { time: 2.0, value: sg(X) * 6 * k }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- muscleKiss (2.0 s): big win. One arm curls into a flex, he admires it and plants a kiss on the bicep
  const muscleKiss = { name: 'muscleKiss', ...follow(2), events: [face('laugh', 0.3), face('blink', 1.0), face('laugh', 1.25), face('idle', 1.75)], tracks: [
    ...arm(Y, [[0, null, null], [0.2, -82, -122, 'sineOut'], [0.34, 14, 110, 'quartIn'], [0.46, 17, 112, 'sineOut'], [1.5, 14, 110], [1.85, null, null, 'sineInOut'], [2, null, null]], 2),
    ...arm(X, [[0, null, null], [0.35, -42, -128, 'backOut'], [1.5, -42, -128], [1.85, null, null, 'sineInOut'], [2, null, null]], 2),
    lposes('foreArm' + Y, [{ time: 0, value: 0 }, { time: 0.6, value: 0 }, ...osc(0.7, 2, 0.14, bend(Y, 6), 0), { time: 1.5, value: 0 }, { time: 2, value: 0 }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.5, value: tw * 6, ease: 'sineOut' }, { time: 0.95, value: tw * 10, ease: 'sineInOut' }, { time: 1.12, value: tw * 14, ease: 'quadIn' }, { time: 1.3, value: tw * 8, ease: 'backOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'x', [{ time: 0, value: 0 }, { time: 0.95, value: d * 6 * k, ease: 'sineInOut' }, { time: 1.12, value: d * 10 * k, ease: 'quadIn' }, { time: 1.3, value: d * 5 * k, ease: 'backOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.2, value: -14 * k, ease: 'sineOut' }, { time: 0.34, value: -2 * k, ease: 'quartIn' }, { time: 1.5, value: -3 * k }, { time: 1.85, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.36, value: 1.05, ease: 'quartIn' }, { time: 1.5, value: 1.04 }, { time: 1.85, value: 1, ease: 'sineInOut' }], 'scaleY'),
  ] };

  // ---- waveBoth (1.8 s): both arms high, a big two-handed "hey!" wave, bouncing on the knees
  const waveBoth = { name: 'waveBoth', ...follow(1.8), events: [face('laugh', 0.2), face('idle', 1.55)], tracks: [
    ...both([[0, null, null], [0.25, 58, 96, 'backOut'], [1.3, 58, 96], [1.65, null, null, 'sineInOut'], [1.8, null, null]], 1.8, 1 / 30),
    ...(['L', 'R'] as S[]).map((s, i) => lposes('foreArm' + s, [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.38 + i * 0.07, 6, 0.15, bend(s, 18), bend(s, -14)), { time: 1.4, value: 0, ease: 'sineInOut' }, { time: 1.8, value: 0 }])),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.25, value: -6 * k, ease: 'sineOut' }, ...osc(0.4, 6, 0.15, -10 * k, -4 * k), { time: 1.55, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.35, 5, 0.18, 5, -5), { time: 1.5, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- lassoSpin (2.4 s): one hand high, whirling an invisible lasso over the head, then a throw toward the reels
  const lasso = (amp: number, phase: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.4, value: 0 }, ...Array.from({ length: 10 }, (_, i) => ({ time: r2(0.5 + i * 0.12), value: amp * Math.sin(phase + i * Math.PI / 2), ease: 'sineInOut' })), { time: 1.75, value: 0, ease: 'sineInOut' }, { time: 2.4, value: 0 }];
  const lassoSpin = { name: 'lassoSpin', ...follow(2.4), events: [face('laugh', 0.5), face('idle', 2.1)], tracks: [
    ...arm(X, [[0, null, null], [0.4, 74, 104, 'sineInOut'], [1.6, 74, 104], [1.82, 10, 14, 'expoOut'], [2.1, null, null, 'sineInOut'], [2.4, null, null]], 2.4),
    lposes('upperArm' + X, lasso(9 * sg(X), 0)), lposes('foreArm' + X, lasso(22 * sg(X), Math.PI / 2)), lposes('hand' + X, lasso(26 * sg(X), Math.PI)),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 0.4, value: clavUp(X, 12), ease: 'sineInOut' }, { time: 1.6, value: clavUp(X, 12) }, { time: 2.1, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.5, value: 0 }, ...osc(0.6, 4, 0.24, 5 * k, -5 * k), { time: 1.82, value: d * 9 * k, ease: 'expoOut' }, { time: 2.2, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.4, value: -sg(X) * 5, ease: 'sineOut' }, { time: 1.6, value: -sg(X) * 5 }, { time: 1.82, value: tw * 6, ease: 'expoOut' }, { time: 2.2, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- jazzHands (1.6 s): arms up and open, hands shaking fast, a bounce, a big grin
  const jazzHands = { name: 'jazzHands', ...follow(1.6), events: [face('laugh', 0.15), face('idle', 1.35)], tracks: [
    ...both([[0, null, null], [0.2, 26, 66, 'backOut'], [1.1, 28, 68], [1.4, null, null, 'sineInOut'], [1.6, null, null]], 1.6, 0),
    // the shake as keyed swings that come home (a free shake track does not end at zero)
    ...(['L', 'R'] as S[]).map((s, i) => lposes('hand' + s, [{ time: 0, value: 0 }, { time: 0.2, value: 0 }, ...osc(0.25 + i * 0.035, 12, 0.07, bend(s, -15), bend(s, 15), 'linear'), { time: 1.25, value: 0, ease: 'sineInOut' }, { time: 1.6, value: 0 }])),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.2, value: clavUp(s, 12), ease: 'backOut' }, { time: 1.1, value: clavUp(s, 12) }, { time: 1.4, value: 0, ease: 'sineInOut' }])),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.2, value: -8 * k, ease: 'sineOut' }, ...osc(0.3, 6, 0.14, -12 * k, -6 * k), { time: 1.4, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.25, 5, 0.18, 4, -4), { time: 1.4, value: 0, ease: 'sineInOut' }]),
  ] };


  // ═══════════ 2026-11-15, batch 4: little characters and dance bits (same rules as batches 1-3).

  // ---- lookout (2.4 s): the outer hand shades the eyes, a lean toward the reels, a slow scan, back
  const lookout = { name: 'lookout', ...follow(2.4), events: [face('blink', 1.1), face('idle', 2.1)], tracks: [
    ...arm(X, [[0, null, null], [0.3, 50, 146, 'sineOut'], [1.75, 50, 146], [2.1, null, null, 'sineInOut'], [2.4, null, null]], 2.4),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.32, value: bend(X, -14), ease: 'sineOut' }, { time: 1.75, value: bend(X, -14) }, { time: 2.1, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.4, value: d * 10 * k, ease: 'sineInOut' }, { time: 1.75, value: d * 10 * k }, { time: 2.15, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.4, value: tw * 7, ease: 'sineOut' }, { time: 0.85, value: tw * 7 }, { time: 1.2, value: tw * 2, ease: 'sineInOut' }, { time: 1.5, value: tw * 2 }, { time: 1.75, value: tw * 6, ease: 'sineInOut' }, { time: 2.15, value: 0, ease: 'sineInOut' }]),
    poses('head', 'x', [{ time: 0, value: 0 }, { time: 0.4, value: d * 8 * k, ease: 'sineOut' }, { time: 1.75, value: d * 8 * k }, { time: 2.15, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.4, value: tw * 4, ease: 'sineOut' }, { time: 1.75, value: tw * 4 }, { time: 2.1, value: 0, ease: 'sineInOut' }], 2.4),
  ] };

  // ---- shimmy (1.8 s): elbows bent at the sides, the shoulders shake in turn, knees bouncing
  const shimmy = { name: 'shimmy', ...follow(1.8), events: [face('laugh', 0.2), face('idle', 1.5)], tracks: [
    ...both([[0, null, null], [0.22, -64, -6, 'sineOut'], [1.2, -64, -6], [1.5, null, null, 'sineInOut'], [1.8, null, null]], 1.8, 0),
    ...(['L', 'R'] as S[]).map((s, i) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.25, value: 0 }, ...osc(0.3 + i * 0.12, 8, 0.12, clavUp(s, -5), clavUp(s, 10)), { time: 1.4, value: 0, ease: 'sineInOut' }, { time: 1.8, value: 0 }])),
    lposes('chest', [{ time: 0, value: 0 }, { time: 0.25, value: 0 }, ...osc(0.3, 8, 0.12, -3, 3), { time: 1.35, value: 0, ease: 'sineInOut' }, { time: 1.8, value: 0 }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.22, value: -10 * k, ease: 'sineOut' }, ...osc(0.3, 8, 0.12, -13 * k, -8 * k), { time: 1.45, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.3, 8, 0.12, -3, 3), { time: 1.4, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- fingerWag (1.8 s): "nuh-uh". The reel-side forearm up, the hand wags, the head shakes along
  const fingerWag = { name: 'fingerWag', ...follow(1.8), events: [face('blink', 0.15), face('idle', 1.45)], tracks: [
    ...arm(Y, [[0, null, null], [0.25, -14, 64, 'backOut'], [1.2, -14, 64], [1.5, null, null, 'sineInOut'], [1.8, null, null]], 1.8),
    lposes('hand' + Y, [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.36, 7, 0.12, bend(Y, -18), bend(Y, 18)), { time: 1.3, value: 0, ease: 'sineInOut' }, { time: 1.8, value: 0 }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: 0 }, ...osc(0.38, 6, 0.14, -5, 5), { time: 1.35, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.3, value: -d * 6 * k, ease: 'sineOut' }, { time: 1.2, value: -d * 6 * k }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.3, value: -tw * 3, ease: 'sineOut' }, { time: 1.2, value: -tw * 3 }, { time: 1.45, value: 0, ease: 'sineInOut' }], 1.8),
  ] };

  // ---- robot (2.4 s): stiff, snapped poses with dead-still holds: upper arms out, forearms up / down in turn
  const robotArm = (s: S, first: number): ArmKey[] => [[0, null, null], [0.25, -4, first, 'expoOut'], [0.6, -4, first], [0.7, -4, -first, 'expoOut'], [1.05, -4, -first], [1.15, -4, first, 'expoOut'], [1.5, -4, first], [1.9, null, null, 'sineInOut'], [2.4, null, null]];
  const tick = (a: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.25, value: a, ease: 'expoOut' }, { time: 0.6, value: a }, { time: 0.7, value: -a, ease: 'expoOut' }, { time: 1.05, value: -a }, { time: 1.15, value: a, ease: 'expoOut' }, { time: 1.5, value: a }, { time: 1.9, value: 0, ease: 'sineInOut' }];
  const robot = { name: 'robot', ...follow(2.4), events: [face('blink', 0.1), face('laugh', 1.6), face('idle', 2.1)], tracks: [
    ...arm(Y, robotArm(Y, 80), 2.4, 0), ...arm(X, robotArm(X, -80), 2.4, 0),
    poses('head', 'rotate', tick(tw * 8)), poses('hip', 'x', tick(d * 5 * k)),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.25, value: -6 * k, ease: 'expoOut' }, { time: 1.5, value: -6 * k }, { time: 1.9, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- bellyLaugh (2.0 s, both hands IK): hands on the belly, head back, the whole body shakes with laughter
  const holdBelly = (s: S, i: 0 | 1): Pt[] => { const p = atBelly(s, 0.42, -6 * k); return [{ time: 0, value: 0 }, { time: 0.25, value: p[i], ease: 'cubicOut' }, { time: 1.5, value: p[i] }, { time: 1.8, value: 0, ease: 'sineInOut' }]; };
  const bellyLaugh = { name: 'bellyLaugh', ...follow(2), events: [face('laugh', 0.15), face('idle', 1.7)], tracks: [
    ...(['L', 'R'] as S[]).flatMap((s) => [poses(hand(s), 'x', holdBelly(s, 0)), poses(hand(s), 'y', holdBelly(s, 1))]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: 6 * k, ease: 'sineOut' }, { time: 0.9, value: 5 * k }, { time: 1.2, value: -6 * k, ease: 'sineInOut' }, { time: 1.5, value: -5 * k }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.25, value: 1.03, ease: 'sineOut' }, ...osc(0.32, 9, 0.12, 0.95, 1.03), { time: 1.6, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.25, value: -6 * k, ease: 'sineOut' }, ...osc(0.32, 9, 0.12, -11 * k, -5 * k), { time: 1.65, value: 0, ease: 'sineInOut' }]),
    lposes('belly', [{ time: 0, value: 0 }, ...osc(0.3, 6, 0.2, 4, -4), { time: 1.6, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...osc(0.35, 6, 0.2, -5, 5), { time: 1.65, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- sideStretch (3.0 s): bored. One arm over the head, a long lean the other way, the other hand on the hip
  const leanPts = (v: number): Pt[] => [{ time: 0, value: 0 }, { time: 0.7, value: v, ease: 'sineInOut' }, { time: 1.9, value: v * 1.1, ease: 'sineInOut' }, { time: 2.6, value: 0, ease: 'sineInOut' }];
  const sideStretch = { name: 'sideStretch', ...follow(3), events: [face('blink', 0.8), face('laugh', 1.4), face('idle', 2.4)], tracks: [
    ...arm(X, [[0, null, null], [0.6, 96, 124, 'sineInOut'], [1.9, 98, 128, 'sineInOut'], [2.55, null, null, 'sineInOut'], [3, null, null]], 3),
    ...arm(Y, [[0, null, null], [0.55, -42, -128, 'sineInOut'], [1.9, -42, -128], [2.5, null, null, 'sineInOut'], [3, null, null]], 3),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 0.6, value: clavUp(X, 12), ease: 'sineInOut' }, { time: 1.9, value: clavUp(X, 13) }, { time: 2.5, value: 0, ease: 'sineInOut' }]),
    ...spine(leanPts(sg(X) * 18), 3),
    poses('head', 'rotate', scale(leanPts(sg(X) * 7), 1, 3 * LAG, 3)),
    poses('hip', 'x', leanPts(sg(X) * 8 * k)),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.7, value: 1.04, ease: 'sineInOut' }, { time: 1.9, value: 1.05 }, { time: 2.6, value: 1, ease: 'sineInOut' }], 'scaleY'),
  ] };

  // ---- fanSelf (2.0 s): "phew, hot!" a hand fans the face fast, the head tips back, a breath out
  const fanSelf = { name: 'fanSelf', ...follow(2), events: [face('laugh', 0.2), face('blink', 1.2), face('idle', 1.75)], tracks: [
    ...arm(X, [[0, null, null], [0.25, 38, 128, 'sineOut'], [1.4, 38, 128], [1.75, null, null, 'sineInOut'], [2, null, null]], 2),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.28, value: 0 }, ...osc(0.32, 10, 0.1, bend(X, -22), bend(X, 16)), { time: 1.5, value: 0, ease: 'sineInOut' }, { time: 2, value: 0 }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.35, value: 4 * k, ease: 'sineOut' }, { time: 1.35, value: 4 * k }, { time: 1.75, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.35, value: -sg(X) * 5, ease: 'sineOut' }, { time: 1.35, value: -sg(X) * 5 }, { time: 1.75, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.4, value: 1.04, ease: 'sineOut' }, { time: 1.2, value: 1.03 }, { time: 1.5, value: 0.96, ease: 'sineInOut' }, { time: 1.8, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 1.2, value: 0 }, { time: 1.5, value: -8 * k, ease: 'sineInOut' }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- sideStep (2.0 s): a little step-touch dance, out to one side and the other, arms swinging, a dip on each landing
  const SS = [0.2, 0.6, 1.0, 1.4];
  const stepFoot = (s: S, ch: 'x' | 'y'): Pt[] => [{ time: 0, value: 0 }, ...SS.flatMap((t, i) => ((i % 2 === 0) === (s === Y) ? (ch === 'x'
    // the foot only travels while it is off the floor: x eases in and out inside the lift (no sliding on contact)
    ? [{ time: t, value: 0 }, { time: r2(t + 0.02), value: 0 }, { time: r2(t + 0.14), value: sg(s) * 18 * k, ease: 'sineInOut' }, { time: r2(t + 0.25), value: sg(s) * 18 * k }, { time: r2(t + 0.27), value: sg(s) * 18 * k }, { time: r2(t + 0.37), value: 0, ease: 'sineInOut' }]
    : [{ time: t, value: 0 }, { time: r2(t + 0.08), value: 12 * k, ease: 'sineOut' }, { time: r2(t + 0.16), value: 0, ease: 'quadIn' }, { time: r2(t + 0.25), value: 0 }, { time: r2(t + 0.32), value: 9 * k, ease: 'sineOut' }, { time: r2(t + 0.38), value: 0, ease: 'quadIn' }]) : []) as Pt[]), { time: 2, value: 0 }];
  const ssSide = (i: number) => (i % 2 === 0 ? sg(Y) : sg(X));
  const sideStep = { name: 'sideStep', ...follow(2), events: [face('laugh', 0.2), face('idle', 1.75)], tracks: [
    poses(foot('L'), 'x', stepFoot('L', 'x')), poses(foot('R'), 'x', stepFoot('R', 'x')),
    poses(foot('L'), 'y', stepFoot('L', 'y')), poses(foot('R'), 'y', stepFoot('R', 'y')),
    poses('hip', 'x', [{ time: 0, value: 0 }, ...SS.flatMap((t, i) => [{ time: r2(t + 0.15), value: ssSide(i) * 8 * k, ease: 'sineOut' }, { time: r2(t + 0.38), value: 0, ease: 'sineInOut' }] as Pt[]), { time: 2, value: 0 }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, ...SS.flatMap((t) => [{ time: r2(t + 0.15), value: -9 * k, ease: 'quadIn' }, { time: r2(t + 0.25), value: -4 * k, ease: 'sineOut' }, { time: r2(t + 0.38), value: -9 * k, ease: 'quadIn' }] as Pt[]), { time: 1.95, value: 0, ease: 'sineInOut' }]),
    ...(['L', 'R'] as S[]).map((s) => lposes('upperArm' + s, [{ time: 0, value: 0 }, ...SS.map((t, i) => ({ time: r2(t + 0.15), value: (ssSide(i) === sg(s) ? 16 : -10) * sg(s), ease: 'sineInOut' })), { time: 1.95, value: 0, ease: 'sineInOut' }])),
    ...(['L', 'R'] as S[]).map((s) => lposes('foreArm' + s, [{ time: 0, value: 0 }, { time: 0.2, value: bend(s, 30), ease: 'sineOut' }, { time: 1.75, value: bend(s, 30) }, { time: 2, value: 0, ease: 'sineInOut' }])),
    poses('head', 'rotate', [{ time: 0, value: 0 }, ...SS.map((t, i) => ({ time: r2(t + 0.2), value: -ssSide(i) * 4, ease: 'sineInOut' })), { time: 1.95, value: 0, ease: 'sineInOut' }]),
  ] };

  // ---- cupEar (2.4 s): "what was that?" a hand cupped behind the ear, the head leans in toward the reels, a little nod
  const cupEar = { name: 'cupEar', ...follow(2.4), events: [face('blink', 0.5), face('laugh', 1.6), face('idle', 2.1)], tracks: [
    ...arm(Y, [[0, null, null], [0.32, 46, 136, 'backOut'], [1.75, 46, 136], [2.1, null, null, 'sineInOut'], [2.4, null, null]], 2.4),
    lposes('hand' + Y, [{ time: 0, value: 0 }, { time: 0.35, value: bend(Y, 18), ease: 'sineOut' }, { time: 1.75, value: bend(Y, 18) }, { time: 2.1, value: 0, ease: 'sineInOut' }]),
    lposes('clav' + Y, [{ time: 0, value: 0 }, { time: 0.32, value: clavUp(Y, 8), ease: 'backOut' }, { time: 1.75, value: clavUp(Y, 8) }, { time: 2.1, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.45, value: -tw * 8, ease: 'sineOut' }, { time: 1.2, value: -tw * 9, ease: 'sineInOut' }, { time: 1.4, value: -tw * 4, ease: 'sineOut' }, { time: 1.55, value: -tw * 8, ease: 'sineInOut' }, { time: 1.75, value: -tw * 8 }, { time: 2.15, value: 0, ease: 'sineInOut' }]),
    poses('head', 'x', [{ time: 0, value: 0 }, { time: 0.45, value: d * 9 * k, ease: 'sineOut' }, { time: 1.75, value: d * 9 * k }, { time: 2.15, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.45, value: d * 8 * k, ease: 'sineOut' }, { time: 1.75, value: d * 8 * k }, { time: 2.15, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.45, value: tw * 3, ease: 'sineOut' }, { time: 1.75, value: tw * 3 }, { time: 2.1, value: 0, ease: 'sineInOut' }], 2.4),
  ] };

  // ═══════════ 2026-11-28, Fang Frenzy only (GAME_ONLY below): the Count's own vampire acting. He is vain and timid,
  // so half of these are showing off and half are hiding. Same rules: start and end on the drawn pose, elbows under
  // 110°, the pose holds longer than it moved. The cape is a separate mesh that follows his shoulders.
  // ---- capeReveal (2.2 s): he sinks, the outer arm raised over his head in the classic Dracula pose (the cape is a
  // separate mesh, so the arm cannot really hold it over his face), a sly beat, then both arms
  // fling it wide open, chest out, chin up (bats burst on the fling: CountBatBurst)
  const capeReveal = { name: 'capeReveal', ...follow(2.2), events: [face('blink', 0.2), face('laugh', 1.08), face('idle', 2.0)], tracks: [
    ...arm(X, [[0, null, null], [0.32, 36, 140, 'sineInOut'], [0.9, 40, 142, 'sineInOut'], [1.08, 20, 30, 'expoOut'], [1.7, 22, 34], [2.2, null, null, 'sineInOut']], 2.2),
    ...arm(Y, [[0, null, null], [0.32, -72, -118, 'sineInOut'], [0.92, -74, -120], [1.12, 28, 44, 'expoOut'], [1.7, 30, 46], [2.2, null, null, 'sineInOut']], 2.2),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.32, value: clavUp(s, s === X ? 8 : -4), ease: 'sineInOut' }, { time: 0.9, value: clavUp(s, s === X ? 9 : -4) }, { time: 1.08, value: clavUp(s, 12), ease: 'expoOut' }, { time: 1.7, value: clavUp(s, 10) }, { time: 2.2, value: 0, ease: 'sineInOut' }])),
    ...(['L', 'R'] as S[]).map((s) => lposes('hand' + s, [{ time: 0, value: 0 }, { time: 1.08, value: 0 }, { time: 1.2, value: bend(s, -22), ease: 'backOut' }, { time: 1.7, value: bend(s, -16) }, { time: 2.2, value: 0, ease: 'sineInOut' }])),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.32, value: -14 * k, ease: 'sineInOut' }, { time: 0.9, value: -16 * k }, { time: 1.08, value: 2 * k, ease: 'expoOut' }, { time: 1.3, value: 0, ease: 'sineOut' }, { time: 2.2, value: 0 }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.32, value: 0.965, ease: 'sineInOut' }, { time: 0.9, value: 0.96 }, { time: 1.08, value: 1.06, ease: 'expoOut' }, { time: 1.7, value: 1.045 }, { time: 2.2, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.36, value: -tw * 5, ease: 'sineInOut' }, { time: 0.9, value: -tw * 6 }, { time: 1.12, value: tw * 3, ease: 'backOut' }, { time: 1.7, value: tw * 2.5 }, { time: 2.2, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.36, value: -4 * k, ease: 'sineInOut' }, { time: 0.92, value: -5 * k }, { time: 1.12, value: 6 * k, ease: 'backOut' }, { time: 1.7, value: 5 * k }, { time: 2.2, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.32, value: -tw * 2.4, ease: 'sineInOut' }, { time: 0.9, value: -tw * 2.6 }, { time: 1.08, value: tw * 1.6, ease: 'expoOut' }, { time: 1.7, value: tw * 1.2 }, { time: 2.2, value: 0, ease: 'sineInOut' }], 2.2),
  ] };

  // ---- hiss (1.6 s): leans at the reels, hands up as claws beside the shoulders, fangs out, a tremble; then
  // straightens up as if nothing happened
  const hiss = { name: 'hiss', ...follow(1.6), events: [face('laugh', 0.18), face('idle', 1.2)], tracks: [
    ...both([[0, null, null], [0.24, -18, 70, 'backOut'], [1.0, -16, 72], [1.6, null, null, 'sineInOut']], 1.6, 1 / 30),
    ...(['L', 'R'] as S[]).flatMap((s, i) => [shake('hand' + s, 'rotate', 9, 14, 0.75, 'decay', 41 + i, 'local'),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.24, value: clavUp(s, 10), ease: 'backOut' }, { time: 1.0, value: clavUp(s, 9) }, { time: 1.6, value: 0, ease: 'sineInOut' }])]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.22, value: tw * 7, ease: 'backOut' }, { time: 1.0, value: tw * 6 }, { time: 1.45, value: 0, ease: 'sineInOut' }]),
    poses('head', 'x', [{ time: 0, value: 0 }, { time: 0.22, value: d * 11 * k, ease: 'backOut' }, { time: 1.0, value: d * 10 * k }, { time: 1.45, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.26, value: d * 7 * k, ease: 'sineOut' }, { time: 1.0, value: d * 7 * k }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.24, value: -10 * k, ease: 'sineOut' }, { time: 1.0, value: -9 * k }, { time: 1.5, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.24, value: tw * 3.2, ease: 'backOut' }, { time: 1.0, value: tw * 3 }, { time: 1.5, value: 0, ease: 'sineInOut' }], 1.6),
  ] };

  // ---- levitate (3.0 s): he floats up off the floor, feet and all, arms out low with the palms down, bobs twice,
  // and sets down with a small settle. Hip and both foot targets rise together, so the legs stay as drawn.
  const floatH = 30 * k;
  const floatPts = (lag = 0): Pt[] => [{ time: 0, value: 0 }, { time: 0.65 + lag, value: floatH, ease: 'sineInOut' }, { time: 1.15 + lag, value: floatH - 5 * k, ease: 'sineInOut' }, { time: 1.65 + lag, value: floatH + 2 * k, ease: 'sineInOut' }, { time: 2.15 + lag, value: floatH - 4 * k, ease: 'sineInOut' }, { time: 2.75 + lag, value: 0, ease: 'sineInOut' }, { time: 3.0, value: 0 }];
  const levitate = { name: 'levitate', ...follow(3), events: [face('blink', 0.5), face('laugh', 0.9), face('idle', 2.4)], tracks: [
    poses('hip', 'y', floatPts()), poses(foot('L'), 'y', floatPts(1 / 30)), poses(foot('R'), 'y', floatPts(2 / 30)),
    ...both([[0, null, null], [0.65, -38, -52, 'sineInOut'], [2.2, -40, -55, 'sineInOut'], [2.8, null, null, 'sineInOut'], [3, null, null]], 3, 2 / 30),
    ...(['L', 'R'] as S[]).map((s) => lposes('hand' + s, [{ time: 0, value: 0 }, { time: 0.7, value: bend(s, 14), ease: 'sineInOut' }, { time: 1.4, value: bend(s, 8), ease: 'sineInOut' }, { time: 2.1, value: bend(s, 14), ease: 'sineInOut' }, { time: 2.8, value: 0, ease: 'sineInOut' }])),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.8, value: -tw * 3, ease: 'sineInOut' }, { time: 2.2, value: -tw * 3.5 }, { time: 2.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.8, value: 3 * k, ease: 'sineInOut' }, { time: 2.2, value: 3 * k }, { time: 2.8, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.65, value: 1.03, ease: 'sineInOut' }, { time: 2.2, value: 1.03 }, { time: 2.78, value: 0.975, ease: 'sineIn' }, { time: 3, value: 1, ease: 'sineOut' }], 'scaleY'),
  ] };

  // ---- batSummon (2.0 s): the outer arm winds down and back, sweeps the cape up across in one arc, both hands end
  // high and open; the bats leave on the sweep (CountBatBurst)
  const batSummon = { name: 'batSummon', ...follow(2), events: [face('blink', 0.15), face('laugh', 0.66), face('idle', 1.75)], tracks: [
    ...arm(X, [[0, null, null], [0.26, -100, -62, 'sineOut'], [0.58, 8, 22, 'quartIn'], [0.72, 58, 80, 'expoOut'], [1.45, 56, 78], [2.0, null, null, 'sineInOut']], 2),
    ...arm(Y, [[0, null, null], [0.3, -80, -112, 'sineOut'], [0.78, 48, 70, 'expoOut'], [1.45, 50, 72], [2.0, null, null, 'sineInOut']], 2),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.26, value: clavUp(s, -5), ease: 'sineOut' }, { time: 0.74, value: clavUp(s, 13), ease: 'expoOut' }, { time: 1.45, value: clavUp(s, 11) }, { time: 2.0, value: 0, ease: 'sineInOut' }])),
    poses('hip', 'rotate', [{ time: 0, value: 0 }, { time: 0.26, value: tw * 2, ease: 'sineOut' }, { time: 0.72, value: -tw * 1.6, ease: 'expoOut' }, { time: 1.45, value: -tw * 1.2 }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.26, value: -17 * k, ease: 'sineOut' }, { time: 0.7, value: 1 * k, ease: 'expoOut' }, { time: 0.9, value: 0, ease: 'sineOut' }, { time: 2.0, value: 0 }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.26, value: -4 * k, ease: 'sineOut' }, { time: 0.76, value: 6 * k, ease: 'backOut' }, { time: 1.45, value: 5 * k }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.26, value: tw * 2.5, ease: 'sineOut' }, { time: 0.72, value: -tw * 2, ease: 'expoOut' }, { time: 1.45, value: -tw * 1.5 }, { time: 2.0, value: 0, ease: 'sineInOut' }], 2),
  ] };

  // ---- collarFix (2.0 s): vanity. The outer hand comes up to the high collar and tugs it twice, then the chin goes
  // up and the chest puffs out, nose in the air; the other hand rests behind the hip
  const collarFix = { name: 'collarFix', ...follow(2), events: [face('blink', 0.32), face('laugh', 0.95), face('idle', 1.65)], tracks: [
    ...arm(X, [[0, null, null], [0.38, 20, 118, 'sineInOut'], [1.2, 20, 118], [1.6, null, null, 'sineInOut'], [2.0, null, null]], 2),
    ...arm(Y, [[0, null, null], [0.45, -62, -148, 'sineInOut'], [1.5, -62, -148], [1.9, null, null, 'sineInOut'], [2.0, null, null]], 2),
    lposes('foreArm' + X, [{ time: 0, value: 0 }, { time: 0.5, value: 0 }, { time: 0.58, value: bend(X, -8), ease: 'sineOut' }, { time: 0.68, value: 0, ease: 'backOut' }, { time: 0.78, value: bend(X, -7), ease: 'sineOut' }, { time: 0.88, value: 0, ease: 'backOut' }]),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.45, value: bend(X, 18), ease: 'sineOut' }, { time: 1.2, value: bend(X, 18) }, { time: 1.6, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.5, value: tw * 3, ease: 'sineOut' }, { time: 0.95, value: -tw * 5, ease: 'backOut' }, { time: 1.6, value: -tw * 4.5 }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.95, value: 5 * k, ease: 'backOut' }, { time: 1.6, value: 4.5 * k }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.9, value: 1 }, { time: 1.05, value: 1.045, ease: 'backOut' }, { time: 1.6, value: 1.04 }, { time: 2.0, value: 1, ease: 'sineInOut' }], 'scaleX'),
    ...spine([{ time: 0, value: 0 }, { time: 0.95, value: -tw * 1.8, ease: 'backOut' }, { time: 1.6, value: -tw * 1.6 }, { time: 2.0, value: 0, ease: 'sineInOut' }], 2),
  ] };

  // ---- cowerCape (2.2 s): timid. Both forearms snap up across his face, he shrinks and trembles, the reel-side arm
  // drops a little so he can peek at the reels, then back behind the cape, and he slowly comes out
  const cowerCape = { name: 'cowerCape', ...follow(2.2), events: [face('shock', 0), face('blink', 1.05), face('shock', 1.2), face('idle', 1.85)], tracks: [
    ...arm(X, [[0, null, null], [0.12, 34, 122, 'expoOut'], [1.5, 36, 124], [2.0, null, null, 'sineInOut'], [2.2, null, null]], 2.2, 0),
    ...arm(Y, [[0, null, null], [0.14, 30, 116, 'expoOut'], [0.85, 32, 118], [1.05, 4, 78, 'sineInOut'], [1.3, 30, 116, 'expoOut'], [1.5, 32, 118], [2.0, null, null, 'sineInOut'], [2.2, null, null]], 2.2, 0),
    ...(['L', 'R'] as S[]).flatMap((s, i) => [shake('hand' + s, 'rotate', 6, 18, 0.8, 'decay', 51 + i, 'local'),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.12, value: clavUp(s, 14), ease: 'expoOut' }, { time: 1.5, value: clavUp(s, 12) }, { time: 2.0, value: 0, ease: 'sineInOut' }])]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.14, value: -20 * k, ease: 'expoOut' }, { time: 1.5, value: -18 * k }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    shake('hip', 'x', 3 * k, 14, 0.9, 'decay', 57),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.14, value: -tw * 4, ease: 'expoOut' }, { time: 0.85, value: -tw * 4 }, { time: 1.05, value: tw * 6, ease: 'sineInOut' }, { time: 1.3, value: -tw * 4, ease: 'expoOut' }, { time: 1.5, value: -tw * 4 }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.14, value: -6 * k, ease: 'expoOut' }, { time: 1.5, value: -6 * k }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.14, value: 0.95, ease: 'expoOut' }, { time: 1.5, value: 0.955 }, { time: 2.0, value: 1, ease: 'sineInOut' }], 'scaleY'),
  ] };

  // ═══════════ 2026-12-12, Fang Frenzy only, batch 2 (user: the Count's win acting must be in the game's style): the
  // generic win moves (air guitar, robot, muscle kiss, running…) give way to a vampire's. Same rules as above.
  // ---- steeple (1.6 s, both hands IK): the villain's fingertips. Hands meet in front of the chest, the fingers tap
  // twice, the chin drops and he grins at the reels, then lets go
  const stAt = (s: S) => toward(s, [m.hip[0] + sg(s) * 0.12 * m.shoulderHalf, bellyY - 18 * k]);
  const stTrack = (s: S, i: 0 | 1): Pt[] => [{ time: 0, value: 0 }, { time: 0.3, value: stAt(s)[i], ease: 'cubicOut' }, { time: 1.2, value: stAt(s)[i] }, { time: 1.55, value: 0, ease: 'sineInOut' }];
  const steeple = { name: 'steeple', ...follow(1.6), events: [face('laugh', 0.34), face('idle', 1.3)], tracks: [
    ...(['L', 'R'] as S[]).flatMap((s) => [poses(hand(s), 'x', stTrack(s, 0)), poses(hand(s), 'y', stTrack(s, 1)),
      lposes('hand' + s, [{ time: 0, value: 0 }, { time: 0.3, value: bend(s, 10), ease: 'sineOut' }, ...osc(0.5, 4, 0.12, bend(s, 4), bend(s, 12)), { time: 1.2, value: bend(s, 10) }, { time: 1.55, value: 0, ease: 'sineInOut' }]),
      lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.3, value: clavUp(s, 8), ease: 'sineOut' }, { time: 1.2, value: clavUp(s, 8) }, { time: 1.55, value: 0, ease: 'sineInOut' }])]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.34, value: tw * 6, ease: 'sineOut' }, { time: 1.2, value: tw * 5 }, { time: 1.55, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.34, value: -5 * k, ease: 'sineOut' }, { time: 1.2, value: -5 * k }, { time: 1.55, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.3, value: -6 * k, ease: 'sineOut' }, { time: 1.2, value: -6 * k }, { time: 1.55, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.3, value: tw * 2, ease: 'sineOut' }, { time: 1.2, value: tw * 2 }, { time: 1.55, value: 0, ease: 'sineInOut' }], 1.6),
  ] };

  // ---- toastMoon (2.0 s): vanity. The outer hand lifts an invisible goblet high to the moon, a little clink-bump at
  // the top, chin up and chest out; the other hand rests on the hip. Then a slow sip-nod and back
  const toastMoon = { name: 'toastMoon', ...follow(2), events: [face('blink', 0.1), face('laugh', 0.5), face('idle', 1.75)], tracks: [
    ...arm(X, [[0, null, null], [0.36, 48, 84, 'backOut'], [0.6, 52, 90, 'sineOut'], [0.72, 48, 84, 'sineInOut'], [1.3, 47, 82], [1.75, null, null, 'sineInOut'], [2, null, null]], 2),
    ...arm(Y, [[0, null, null], [0.42, -36, -24, 'sineOut'], [1.4, -36, -24], [1.85, null, null, 'sineInOut'], [2, null, null]], 2),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.36, value: bend(X, -16), ease: 'sineOut' }, { time: 1.3, value: bend(X, -16) }, { time: 1.75, value: 0, ease: 'sineInOut' }]),
    lposes('clav' + X, [{ time: 0, value: 0 }, { time: 0.36, value: clavUp(X, 11), ease: 'backOut' }, { time: 1.3, value: clavUp(X, 10) }, { time: 1.75, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.45, value: -tw * 5, ease: 'backOut' }, { time: 1.1, value: -tw * 4.5 }, { time: 1.3, value: tw * 2, ease: 'sineInOut' }, { time: 1.5, value: -tw * 1, ease: 'sineInOut' }, { time: 1.9, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.45, value: 5 * k, ease: 'backOut' }, { time: 1.1, value: 5 * k }, { time: 1.3, value: -2 * k, ease: 'sineInOut' }, { time: 1.9, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.4, value: 1.045, ease: 'backOut' }, { time: 1.3, value: 1.04 }, { time: 1.8, value: 1, ease: 'sineInOut' }], 'scaleX'),
    ...spine([{ time: 0, value: 0 }, { time: 0.4, value: -tw * 2, ease: 'backOut' }, { time: 1.3, value: -tw * 1.8 }, { time: 1.85, value: 0, ease: 'sineInOut' }], 2),
  ] };

  // ---- capeSwirl (1.8 s): he whirls the cape. A wind-up away from the reels, the hips swing through toward them with
  // both arms trailing a beat behind (the cape follows the shoulders), then he lands in a wide, chin-up pose
  const capeSwirl = { name: 'capeSwirl', ...follow(1.8), events: [face('blink', 0.12), face('laugh', 0.6), face('idle', 1.6)], tracks: [
    ...arm(X, [[0, null, null], [0.24, -70, -40, 'sineOut'], [0.6, 34, 58, 'expoOut'], [0.8, 30, 54, 'sineInOut'], [1.35, 32, 56], [1.8, null, null, 'sineInOut']], 1.8),
    ...arm(Y, [[0, null, null], [0.3, -40, -64, 'sineOut'], [0.68, 14, 36, 'expoOut'], [1.35, 12, 34], [1.8, null, null, 'sineInOut']], 1.8, 2 / 30),
    ...(['L', 'R'] as S[]).map((s) => lposes('clav' + s, [{ time: 0, value: 0 }, { time: 0.24, value: clavUp(s, -4), ease: 'sineOut' }, { time: 0.62, value: clavUp(s, 11), ease: 'expoOut' }, { time: 1.35, value: clavUp(s, 9) }, { time: 1.8, value: 0, ease: 'sineInOut' }])),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.24, value: -d * 9 * k, ease: 'sineOut' }, { time: 0.6, value: d * 8 * k, ease: 'expoOut' }, { time: 0.85, value: d * 5 * k, ease: 'sineInOut' }, { time: 1.35, value: d * 5 * k }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'rotate', [{ time: 0, value: 0 }, { time: 0.24, value: -tw * 2.4, ease: 'sineOut' }, { time: 0.6, value: tw * 2, ease: 'expoOut' }, { time: 1.35, value: tw * 1.2 }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.24, value: -12 * k, ease: 'sineOut' }, { time: 0.6, value: 2 * k, ease: 'expoOut' }, { time: 0.8, value: 0, ease: 'sineOut' }, { time: 1.8, value: 0 }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.3, value: tw * 4, ease: 'sineOut' }, { time: 0.66, value: -tw * 5, ease: 'backOut' }, { time: 1.35, value: -tw * 4 }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.66, value: 5 * k, ease: 'backOut' }, { time: 1.35, value: 4 * k }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.24, value: -tw * 2.4, ease: 'sineOut' }, { time: 0.6, value: tw * 2.2, ease: 'expoOut' }, { time: 1.35, value: tw * 1.5 }, { time: 1.8, value: 0, ease: 'sineInOut' }], 1.8),
  ] };

  // ---- draculaBow (2.2 s): the courtly bow. The outer hand sweeps to the chest, the other arm opens wide and low
  // behind him like a cape held out, a deep dip of head and chest, a held beat, and he rises chin first
  const dbAt = atBelly(X, 0.1, -22 * k);
  const draculaBow = { name: 'draculaBow', ...follow(2.2), events: [face('blink', 0.7), face('laugh', 1.4), face('idle', 1.9)], tracks: [
    poses(hand(X), 'x', [{ time: 0, value: 0 }, { time: 0.38, value: dbAt[0], ease: 'cubicOut' }, { time: 1.35, value: dbAt[0] }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses(hand(X), 'y', [{ time: 0, value: 0 }, { time: 0.38, value: dbAt[1], ease: 'cubicOut' }, { time: 1.35, value: dbAt[1] }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    ...arm(Y, [[0, null, null], [0.44, -46, -34, 'sineOut'], [1.35, -46, -34], [1.8, null, null, 'sineInOut'], [2.2, null, null]], 2.2),
    lposes('clav' + Y, [{ time: 0, value: 0 }, { time: 0.44, value: clavUp(Y, 6), ease: 'sineOut' }, { time: 1.35, value: clavUp(Y, 6) }, { time: 1.8, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.5, value: -24 * k, ease: 'sineInOut' }, { time: 1.3, value: -25 * k }, { time: 1.72, value: 2 * k, ease: 'backOut' }, { time: 1.95, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.55, value: -14 * k, ease: 'sineInOut' }, { time: 1.3, value: -14 * k }, { time: 1.75, value: 3 * k, ease: 'backOut' }, { time: 2.05, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 1.3, value: 0 }, { time: 1.75, value: -tw * 4, ease: 'backOut' }, { time: 2.1, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 0.55, value: 0.92, ease: 'sineInOut' }, { time: 1.3, value: 0.92 }, { time: 1.75, value: 1.03, ease: 'backOut' }, { time: 2.1, value: 1, ease: 'sineInOut' }], 'scaleY'),
  ] };

  // ---- waltz (2.4 s loop = two 6/8 bars at the base tempo): he dances with an invisible partner. Arms held in the
  // frame (outer hand up and out, the other curved in front), the weight rocks side to side once a bar, a soft dip on
  // each dotted quarter, head and chest leading the turn a little behind the hips
  const wzUx = fkUpper(X, mir(X, 22)), wzFx = fkFore(X, mir(X, 22), mir(X, 78));
  const wzUy = fkUpper(Y, mir(Y, -24)), wzFy = fkFore(Y, mir(Y, -24), mir(Y, 40));
  const waltz = { name: 'waltz', ...follow(2.4, true), tracks: [
    wave('hip', 'x', 8 * k, 2.4, 0.6), wave('hip', 'y', 5 * k, 1.2, 0.3, -12 * k), wave('hip', 'rotate', 1.4, 2.4, 0.75),
    lwave('belly', 1.8, 2.4, 0.8), lwave('chest', 2.2, 2.4, 0.88), wave('head', 'rotate', 4, 2.4, 0.95),
    lwave('upperArm' + X, 5 * sg(X), 2.4, 0.7, wzUx), lwave('foreArm' + X, 7 * sg(X), 2.4, 0.78, wzFx), lwave('hand' + X, 5 * sg(X), 2.4, 0.85),
    lwave('upperArm' + Y, 4 * sg(Y), 2.4, 0.7, wzUy), lwave('foreArm' + Y, 6 * sg(Y), 2.4, 0.78, wzFy), lwave('hand' + Y, 4 * sg(Y), 2.4, 0.9),
    ...(['L', 'R'] as S[]).map((s) => lwave('clav' + s, 2.5 * sg(s), 2.4, s === X ? 0.7 : 1.9, clavUp(s, 7))),
  ] };

  // ═══════════ 2026-12-12, Fang Frenzy only, batch 3 (user: keep improving the Count's acting): two idle acts that
  // only a vain, timid vampire would do.
  // ---- nailBuff (2.4 s): he lifts the outer hand before his face and studies his nails, buffs them three times on
  // the lapel, then holds them up again, chin high, pleased with himself. The other hand rests behind the hip.
  const NB_RUB = [1.05, 1.25, 1.45];
  const nailBuff = { name: 'nailBuff', ...follow(2.4), events: [face('blink', 0.55), face('laugh', 1.72), face('idle', 2.15)], tracks: [
    ...arm(X, [[0, null, null], [0.4, 36, 124, 'sineInOut'], [0.78, 36, 124], [0.98, 18, 114, 'sineInOut'], [1.5, 18, 114], [1.7, 36, 124, 'backOut'], [2.0, 36, 124], [2.4, null, null, 'sineInOut']], 2.4),
    ...arm(Y, [[0, null, null], [0.45, -62, -148, 'sineInOut'], [2.0, -62, -148], [2.4, null, null, 'sineInOut']], 2.4),
    lposes('foreArm' + X, [{ time: 0, value: 0 }, { time: 0.98, value: 0 }, ...NB_RUB.flatMap((t) => [{ time: r2(t - 0.08), value: bend(X, -9), ease: 'sineOut' }, { time: t, value: 0, ease: 'quadIn' }] as Pt[]), { time: 1.5, value: 0 }]),
    lposes('hand' + X, [{ time: 0, value: 0 }, { time: 0.4, value: bend(X, -20), ease: 'sineOut' }, { time: 0.78, value: bend(X, -20) }, { time: 0.98, value: bend(X, 10), ease: 'sineInOut' }, { time: 1.5, value: bend(X, 10) }, { time: 1.7, value: bend(X, -24), ease: 'backOut' }, { time: 2.0, value: bend(X, -22) }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.45, value: tw * 4, ease: 'sineInOut' }, { time: 0.8, value: tw * 4 }, { time: 1.0, value: tw * 6, ease: 'sineInOut' }, { time: 1.5, value: tw * 6 }, { time: 1.75, value: -tw * 5, ease: 'backOut' }, { time: 2.05, value: -tw * 4.5 }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.45, value: -2 * k, ease: 'sineInOut' }, { time: 1.5, value: -3 * k }, { time: 1.75, value: 5 * k, ease: 'backOut' }, { time: 2.05, value: 4.5 * k }, { time: 2.4, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, { time: 1.55, value: 1 }, { time: 1.75, value: 1.045, ease: 'backOut' }, { time: 2.05, value: 1.04 }, { time: 2.4, value: 1, ease: 'sineInOut' }], 'scaleX'),
    ...spine([{ time: 0, value: 0 }, { time: 1.0, value: tw * 1.2, ease: 'sineInOut' }, { time: 1.5, value: tw * 1.2 }, { time: 1.75, value: -tw * 1.8, ease: 'backOut' }, { time: 2.05, value: -tw * 1.6 }, { time: 2.4, value: 0, ease: 'sineInOut' }], 2.4),
  ] };

  // ---- sniffAir (2.2 s): chin up, he sniffs the night air three times, turning his nose a little each time; on the
  // third he catches garlic, jerks back from the reels with the reel-side forearm up as a shield and shudders, then
  // straightens up as if nothing happened
  const SNIFF = [0.34, 0.56, 0.78];
  const sniffAir = { name: 'sniffAir', ...follow(2.2), events: [face('blink', 0.12), face('shock', 0.96), face('blink', 1.5), face('idle', 1.85)], tracks: [
    poses('head', 'y', [{ time: 0, value: 0 }, { time: 0.22, value: 4 * k, ease: 'sineOut' }, ...SNIFF.flatMap((t) => [{ time: r2(t - 0.05), value: 4 * k }, { time: t, value: 6.5 * k, ease: 'quadOut' }, { time: r2(t + 0.1), value: 4 * k, ease: 'sineInOut' }] as Pt[]), { time: 0.96, value: 2 * k, ease: 'expoOut' }, { time: 1.5, value: 1 * k }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    poses('head', 'rotate', [{ time: 0, value: 0 }, { time: 0.24, value: -tw * 4, ease: 'sineOut' }, { time: 0.45, value: -tw * 2, ease: 'sineInOut' }, { time: 0.67, value: -tw * 5, ease: 'sineInOut' }, { time: 0.86, value: -tw * 3, ease: 'sineInOut' }, { time: 0.98, value: -tw * 9, ease: 'expoOut' }, { time: 1.5, value: -tw * 7 }, { time: 2.05, value: 0, ease: 'sineInOut' }]),
    poses('head', 'x', [{ time: 0, value: 0 }, { time: 0.86, value: d * 2 * k, ease: 'sineInOut' }, { time: 0.98, value: -d * 8 * k, ease: 'expoOut' }, { time: 1.5, value: -d * 7 * k }, { time: 2.05, value: 0, ease: 'sineInOut' }]),
    lposes('chest', [{ time: 0, value: 1 }, ...SNIFF.flatMap((t) => [{ time: r2(t - 0.05), value: 1.0 }, { time: t, value: 1.025, ease: 'quadOut' }, { time: r2(t + 0.1), value: 1.005, ease: 'sineInOut' }] as Pt[]), { time: 0.98, value: 0.965, ease: 'expoOut' }, { time: 1.5, value: 0.97 }, { time: 2.0, value: 1, ease: 'sineInOut' }], 'scaleY'),
    poses('hip', 'x', [{ time: 0, value: 0 }, { time: 0.88, value: d * 3 * k, ease: 'sineInOut' }, { time: 1.0, value: -d * 9 * k, ease: 'expoOut' }, { time: 1.5, value: -d * 8 * k }, { time: 2.05, value: 0, ease: 'sineInOut' }]),
    poses('hip', 'y', [{ time: 0, value: 0 }, { time: 0.9, value: 0 }, { time: 1.0, value: -9 * k, ease: 'expoOut' }, { time: 1.5, value: -8 * k }, { time: 2.0, value: 0, ease: 'sineInOut' }]),
    lposes('neck', [{ time: 0, value: 0 }, { time: 1.0, value: 0 }, ...buzz(1.0, 0.5, 3, 63), { time: 1.6, value: 0 }]),
    ...arm(Y, [[0, null, null], [0.9, null, null], [1.04, 30, 114, 'expoOut'], [1.5, 32, 116], [1.95, null, null, 'sineInOut'], [2.2, null, null]], 2.2, 0),
    lposes('clav' + Y, [{ time: 0, value: 0 }, { time: 0.92, value: 0 }, { time: 1.04, value: clavUp(Y, 12), ease: 'expoOut' }, { time: 1.5, value: clavUp(Y, 10) }, { time: 1.95, value: 0, ease: 'sineInOut' }]),
    ...spine([{ time: 0, value: 0 }, { time: 0.3, value: -tw * 1.2, ease: 'sineOut' }, { time: 0.9, value: -tw * 1.2 }, { time: 1.0, value: -tw * 3, ease: 'expoOut' }, { time: 1.5, value: -tw * 2.6 }, { time: 2.0, value: 0, ease: 'sineInOut' }], 2.2),
  ] };

  const anims = [idle, look, scratch, jolt, stretch, footTap, bellyScratch, nod, fistPump, clap, flex, dance2, anticipate, pointLoop, sigh, shock, peek, egypt,
    capeReveal, hiss, levitate, batSummon, collarFix, cowerCape, steeple, toastMoon, capeSwirl, draculaBow, waltz, nailBuff, sniffAir,
    hopHop, headBob, yawn, wiggle, facepalm, shrug, airGuitar, stomp, taDa,
    drumroll, knock, salute, rubHands, bow, kick, sneeze, phew, nodOff,
    runInPlace, pointUp, kneeSlap, startle, ponder, muscleKiss, waveBoth, lassoSpin, jazzHands,
    lookout, shimmy, fingerWag, robot, bellyLaugh, sideStretch, fanSelf, sideStep, cupEar];
  const fk: Record<string, string[]> = Object.fromEntries(anims.map((a: any) => [a.name, (['L', 'R'] as S[]).filter((s) => !a.tracks.some((t: any) => t.bone === hand(s))).map((s) => `arm-${s.toLowerCase()}`)]));
  return { anims, fk };
}

/** Replace the template's idle, append the rest. */
export function extendActing(motions: any, m: Measure, opts: { reels?: 'left' | 'right' }, labels: Record<string, string>, cues: Record<string, string>) {
  const extra = actingMotions(m, opts);
  const names = new Set(extra.anims.map((a) => a.name));
  motions.anims = [...extra.anims.filter((a) => a.name === 'idle'), ...motions.anims.filter((a: any) => !names.has(a.name)), ...extra.anims.filter((a) => a.name !== 'idle')];
  Object.assign(motions.fk, extra.fk);
  Object.assign(labels, ACTING_LABELS);
  Object.assign(cues, ACTING_CUES);
}
