// Time-based demonstrations only; these never write to gameplay or bet state.
export const INTRO_REVEAL_MS = 2050;
export const INTRO_LOOP_DELAY = 600;
export const INTRO_LOOP_MS = 5800;   // 2026-11-15: all three cards perform together, then rest
export const BAT_AT = 120;
export const BAT_SPIN_MS = 1450;
export const MOON_AT = 120;
export const MOON_SPIN_MS = 1600;
export const BAT_STRIP = [4, 32, 2, 10, 16, 6, 12, 8, 14];
const CLIMB = [2, 6, 16, 32];
export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const mod = (v: number, n: number) => ((v % n) + n) % n;
export const easeOut = (v: number) => 1 - Math.pow(1 - clamp01(v), 3);
const back = (v: number) => 1 + 2.70158 * (v - 1) ** 3 + 1.70158 * (v - 1) ** 2;
const bump = (age: number, duration: number) => age <= 0 || age >= duration ? 0 : Math.sin(age / duration * Math.PI);

export function revealAt(ms: number, index: number, reduced = false) {
 if (reduced) return { visible: true, drop: 0, open: 1, art: 1, text: 1 };
 const delay = 0;   // the three scrolls rise and unroll together
 const rise = clamp01((ms - 100 - delay) / 380);
 const open = easeOut((ms - 720 - delay) / 470);
 return {
  visible: rise > 0,
  drop: 1 - back(rise),
  open,
  art: easeOut((ms - 1150 - delay) / 350),
  text: clamp01((ms - 1330 - delay) / 320),
 };
}

// Each demo uses the previous cycle's settled pose as its next start, including
// a full reset between FEATURES after 32X (never a downgrade within a feature).
export function introPoseAt(elapsed: number, reduced = false) {
 const loop = reduced ? -1 : elapsed - INTRO_REVEAL_MS - INTRO_LOOP_DELAY;
 const cycle = loop < 0 ? -1 : Math.floor(loop / INTRO_LOOP_MS);
 const phase = loop < 0 ? -1 : mod(loop, INTRO_LOOP_MS);
 const rung = mod(Math.max(0, cycle), CLIMB.length);
 const end = (n: number) => BAT_STRIP.indexOf(CLIMB[mod(n, CLIMB.length)]) + n * BAT_STRIP.length * 3;
 const batProgress = clamp01((phase - BAT_AT) / BAT_SPIN_MS);
 const batLanded = phase >= BAT_AT + BAT_SPIN_MS;
 const batPosition = cycle < 0 ? end(-1) : end(cycle - 1) + (end(cycle) - end(cycle - 1)) * easeOut(batProgress);
 const batShown = cycle < 0 ? 1 : batLanded ? CLIMB[rung] : rung === 0 ? 1 : CLIMB[rung - 1];
 const batHit = batLanded ? bump(phase - BAT_AT - BAT_SPIN_MS, 420) : 0;
 const moonProgress = clamp01((phase - MOON_AT) / MOON_SPIN_MS);
 const moonLanded = phase >= MOON_AT + MOON_SPIN_MS;
 // UP is at twelve o'clock on levels 1–3; the max prize is segment 6 on level 4.
 const needleEnd = (n: number) => n < 0 ? 0.35 : (n + 1) * Math.PI * 6 + (mod(n, 4) === 3 ? Math.PI : 0);
 const moonFrom = needleEnd(cycle - 1);
 const moonTo = needleEnd(Math.max(0, cycle));
 const level = cycle < 0 ? 1 : rung + 1;
 const upgraded = moonLanded && level < 4;
 const scatterAge = phase >= 0 && phase < 1600 ? phase : -1;
 const flap = scatterAge < 0 ? 0 : Math.sin(scatterAge / 1600 * Math.PI) * Math.sin(scatterAge / 1600 * Math.PI * 5) * 0.31;
 return {
  cycle, phase, flap,
  scatterLift: scatterAge < 0 ? 0 : -Math.sin(scatterAge / 1600 * Math.PI) * 0.045,
  batPosition, batShown, batHit,
  batFlap: phase >= BAT_AT && phase < BAT_AT + BAT_SPIN_MS ? Math.sin((phase - BAT_AT) / 130) * 0.13 : 0,
  batSpinning: phase >= BAT_AT && !batLanded,
  // A reset is labelled as a NEW FEATURE, so 32X -> 1X is never taught as a loss.
  newFeature: cycle >= 0 && rung === 0 && phase < BAT_AT + BAT_SPIN_MS,
  moonRotation: cycle < 0 ? 0.35 : moonFrom + (moonTo - moonFrom) * easeOut(moonProgress),
  moonLevel: upgraded ? level + 1 : level,
  // The old disc stays beneath the needle while it lands, then changes level.
  moonDiscLevel: upgraded && phase - MOON_AT - MOON_SPIN_MS >= 300 ? level + 1 : level,
  moonBanner: upgraded ? bump(phase - MOON_AT - MOON_SPIN_MS, 1050) : 0,
  moonHit: moonLanded ? bump(phase - MOON_AT - MOON_SPIN_MS, 450) : 0,
  moonSpinning: phase >= MOON_AT && !moonLanded,
 };
}

// The attachment rail (top 8%) is fixed. The tied waist moves less than the hem.
export function curtainOffset(u: number, v: number, seconds: number, side: number) {
 const free = clamp01((v - 0.08) / 0.92);
 const tie = 1 - 0.8 * Math.exp(-(((v - 0.42) / 0.085) ** 2));
 return side * free * tie * (Math.sin(seconds * 1.15 + v * 3.2 + side) * 0.017 + Math.sin(seconds * 1.8 - v * 5 + u) * 0.006);
}
