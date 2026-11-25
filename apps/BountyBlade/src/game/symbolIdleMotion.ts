import { frameActHit, frameActMs, frameActPeakMs } from './symbolFrameAct.ts'; // .ts: the node gates load this file directly

/** Settled-board motion. Rigid props keep their shape; acts use their real pivot.
 * All periods divide the shared 520s clock, including at wrap-around. */
export type IdleFrame = {
  dx: number;
  dy: number;
  rotation: number;
  scaleX: number;
  scaleY: number;
  alpha: number;
  act: number;
  actU: number;
  /** ms into the act, -1 outside it: drives a hand-drawn frame act (symbolFrameAct.ts) */
  actT: number;
  loopU: number;
};
type Spec = {
  loopMs: number;
  cycleMs: number;
  actMs: number;
  frame: (u: number, l: number) => Partial<IdleFrame>;
  overlay?: boolean;
  /** the act is a hand-drawn frame sequence (symbolFrameAct.ts); `frame` only adds the pop on its peak */
  frames?: boolean;
};
const TAU = Math.PI * 2;
const bell = (u: number) => (u < 0 ? 0 : Math.sin(Math.PI * u) ** 2);
const ring = (u: number, n: number) =>
  u < 0 ? 0 : Math.sin(Math.PI * n * u) * Math.sin(Math.PI * u);
// Rotation about (0, py) measured in cell units, not the artwork's centre.
const pivot = (r: number, py: number) => ({
  rotation: r,
  dx: py * Math.sin(r),
  dy: py * (1 - Math.cos(r)),
});
// A symbol whose act is DRAWN (symbolFrameAct.ts): this table only adds what code is for — the ambient loop, and a
// pop (with an optional short shake) that lands on the peak drawing.
const drawn = (name: string, actMs: number, pop: number, shake: number, loop: (l: number) => Partial<IdleFrame>) =>
  (u: number, l: number): Partial<IdleFrame> => {
    const ms = u * actMs;
    const hit = frameActHit(name, ms);
    const base = loop(l);
    return {
      ...base,
      dx: (base.dx ?? 0) + shake * frameActHit(name, ms, 150) * Math.sin((ms - frameActPeakMs(name)) * 0.144),
      scaleX: (base.scaleX ?? 1) + pop * hit,
      scaleY: (base.scaleY ?? 1) + pop * hit,
    };
  };
// Bounty Blade: every act is what the drawn object would do (the mask hangs from its cords, the sign
// hangs from its rope, the flask tips to pour). The four lettered tags stay small on purpose: the low
// symbols recede and the feature symbols (FIRE, VS, KILL, S, W) act the largest.
export const IDLE_SPECS: Record<string, Spec> = {
  H1: {
    loopMs: 3250, cycleMs: 6500, actMs: Math.round(frameActMs('H1')), frames: true,
    frame: (u, l) => {
      const ms = u * frameActMs('H1');
      const hit = frameActHit('H1', ms);
      const since = ms - frameActPeakMs('H1');
      const sway = pivot(0.02 * Math.sin(TAU * l), -0.34);
      return { ...sway, dx: sway.dx + 0.012 * frameActHit('H1', ms, 150) * Math.sin(since * 0.144), scaleX: 1 + 0.07 * hit, scaleY: 1 + 0.07 * hit };
    },
  }, // oni mask: hangs from its cords; the act is drawn — it clenches and roars (frames), tassels thrown out
  H2: {
    loopMs: 4000, cycleMs: 8000, actMs: 1200, frames: true,
    frame: drawn('H2', 1200, 0.05, 0, (l) => ({ dy: -0.003 * Math.sin(TAU * l) })),
  }, // straw hat: drawn — tipped up from the front, shows its inside, drops back
  H3: {
    loopMs: 5200, cycleMs: 6500, actMs: 1400, frames: true,
    frame: drawn('H3', 1400, 0.04, 0, (l) => ({ dy: -0.003 * Math.sin(TAU * l) })),
  }, // sake flask: drawn — tips, pours into the cup, stands back up
  H4: {
    loopMs: 2600, cycleMs: 5200, actMs: 800, frames: true,
    frame: drawn('H4', 800, 0.05, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // rice balls: drawn — they hop one after the other and wobble back
  H5: {
    loopMs: 4000, cycleMs: 6500, actMs: 900, frames: true,
    frame: drawn('H5', 900, 0.06, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // koban: drawn — the bundle fans open and snaps shut
  W: {
    loopMs: 4000, cycleMs: 4000, actMs: 1000, frames: true,
    frame: drawn('W', 1000, 0.04, 0, (l) => pivot(0.022 * Math.sin(TAU * l), -0.32)),
  }, // WILD sign: sways on its rope; the act is drawn — struck, it swings, rope bowing, splinters, cloth tail whipping
  FIRE: {
    loopMs: 3250, cycleMs: 5200, actMs: 900, frames: true,
    frame: drawn('FIRE', 900, 0.06, 0, (l) => ({ scaleX: 1 + 0.006 * Math.sin(TAU * l), scaleY: 1 + 0.006 * Math.sin(TAU * l) })),
  }, // VOLLEY: drawn — she snaps her kunai up into a fan beside her face
  VS: {
    loopMs: 2600, cycleMs: 6500, actMs: 700, frames: true,
    frame: drawn('VS', 700, 0.07, 0.012, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // DUEL: drawn — the two men thrust their faces at each other across the bolt
  KILL: {
    loopMs: 5200, cycleMs: 8000, actMs: 700, frames: true,
    frame: drawn('KILL', 700, 0.06, 0.01, (l) => ({ scaleX: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // SLASH: drawn — one rising cut along the crescent, back to guard
  S: {
    loopMs: 5200, cycleMs: 5200, actMs: 1000, frames: true,
    frame: (u, l) => {
      const hit = frameActHit('S', u * 1000);
      return { scaleX: 1 + 0.05 * hit, scaleY: 1 + 0.05 * hit + 0.004 * Math.sin(TAU * l) };
    },
  }, // wanted poster: the act is drawn — a gust lifts the sheet off its burst and it snaps back (frames)
  L1: {
    loopMs: 4000, cycleMs: 6500, actMs: 800,
    frame: (u, l) => ({ scaleX: 1 + 0.045 * ring(u, 2) + 0.004 * Math.sin(TAU * l), scaleY: 1 - 0.06 * bell(u) }),
  },
  L2: {
    loopMs: 3250, cycleMs: 8000, actMs: 900,
    frame: (u, l) => ({ rotation: 0.075 * ring(u, 2), dy: -0.003 * Math.sin(TAU * l) }),
  },
  L3: {
    loopMs: 2600, cycleMs: 5200, actMs: 700,
    frame: (u, l) => ({ dy: -0.04 * bell(u), scaleY: 1 + 0.004 * Math.sin(TAU * l) }),
  },
  L4: {
    loopMs: 5200, cycleMs: 6500, actMs: 1000,
    frame: (u, l) => ({ scaleX: 1 - 0.09 * bell(u) + 0.004 * Math.sin(TAU * l), rotation: -0.02 * ring(u, 2) }),
  },
};
const REST: IdleFrame = {
  dx: 0,
  dy: 0,
  rotation: 0,
  scaleX: 1,
  scaleY: 1,
  alpha: 1,
  act: 0,
  actU: -1,
  actT: -1,
  loopU: 0,
};
export const symbolIdleFrame = (
  name: string,
  t: number,
  phase: number,
  // false = the ambient loop only, no signature act (SymbolSprite: a drawn act that may not start now)
  act = true,
): IdleFrame => {
  const spec = IDLE_SPECS[name];
  if (!spec) return REST;
  const offset = phase / TAU;
  const c =
    (((t + offset * spec.cycleMs) % spec.cycleMs) + spec.cycleMs) %
    spec.cycleMs;
  const u = act && c < spec.actMs ? c / spec.actMs : -1;
  const l =
    ((((t + offset * spec.loopMs) % spec.loopMs) + spec.loopMs) % spec.loopMs) /
    spec.loopMs;
  return { ...REST, ...spec.frame(u, l), act: bell(u), actU: u, actT: u < 0 ? -1 : c, loopU: l };
};
