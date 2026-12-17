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
export const drawn = (name: string, actMs: number, pop: number, shake: number, loop: (l: number) => Partial<IdleFrame>) =>
  (u: number, l: number): Partial<IdleFrame> => {
    const ms = u * actMs;
    const hit = frameActHit(name, ms, 117, 'idle');
    const base = loop(l);
    return {
      ...base,
      dx: (base.dx ?? 0) + shake * frameActHit(name, ms, 150, 'idle') * Math.sin((ms - frameActPeakMs(name, 'idle')) * 0.144),
      scaleX: (base.scaleX ?? 1) + pop * hit,
      scaleY: (base.scaleY ?? 1) + pop * hit,
    };
  };
// Hairpin Heat (brief 1124F): the eight premium / feature acts are DRAWN (symbolFrameAct.ts FRAME_ACTS, 633 ms each);
// each window is 710 ms: the drawings, then 77 ms more for the peak's pop to die away. Pop and shake are no larger than Bounty Blade's
// for the same slot. CAR, W and the four lettered tags stay code motion: the low symbols recede on purpose, and the
// car's drawn act is the launch CarRun plays.
// 12-12 round 2: the idle window plays the drawn idle (IDLE_ACTS, 72 frames = 1.2 s) + 70 ms for the pop to die away;
// the pops are halved (the drawings move now, the pop only marks the peak)
const DRAWN_MS = Math.ceil(frameActMs('H1', 'idle') / 10) * 10 + 70;
export const IDLE_SPECS: Record<string, Spec> = {
  H1: {
    loopMs: 3250, cycleMs: 6500, actMs: DRAWN_MS, frames: true,
    frame: drawn('H1', DRAWN_MS, 0.03, 0, (l) => pivot(0.02 * Math.sin(TAU * l), -0.3)),
  }, // leather helmet: sways a little about a point above it; the act is drawn — the goggles snap down, the ear flaps fling out
  H2: {
    loopMs: 4000, cycleMs: 8000, actMs: DRAWN_MS, frames: true,
    frame: drawn('H2', DRAWN_MS, 0.025, 0, (l) => ({ dy: -0.003 * Math.sin(TAU * l) })),
  }, // steering wheel: drawn — yanked to the left, then slammed hard over to the right
  H3: {
    loopMs: 5200, cycleMs: 6500, actMs: DRAWN_MS, frames: true,
    frame: drawn('H3', DRAWN_MS, 0.02, 0, (l) => ({ dy: -0.003 * Math.sin(TAU * l) })),
  }, // stopwatch: drawn — the crown is pressed, the case jumps, the hand sweeps round the dial
  H4: {
    loopMs: 2600, cycleMs: 5200, actMs: DRAWN_MS, frames: true,
    frame: drawn('H4', DRAWN_MS, 0.025, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // oil can: drawn — the lid pops off, the can tips over and a drop of oil jumps out
  H5: {
    loopMs: 4000, cycleMs: 6500, actMs: DRAWN_MS, frames: true,
    frame: drawn('H5', DRAWN_MS, 0.03, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // spark plug: drawn — sparks fire from its tip and it kicks upward
  W: {
    loopMs: 4000, cycleMs: 4000, actMs: 900,
    frame: (u, l) => ({ scaleX: 1 + 0.08 * bell(u) + 0.004 * Math.sin(TAU * l), scaleY: 1 - 0.03 * bell(u) }),
  }, // WILD lettering on its road: breathes, and stretches out wide once a cycle
  CAR: {
    loopMs: 650, cycleMs: 5200, actMs: 700,
    frame: (u, l) => {
      const rev = bell(u);
      return {
        dx: 0.035 * rev * Math.sin(u * TAU * 9),
        dy: 0.003 * Math.sin(TAU * l * 2) + 0.015 * rev,
        scaleY: 1 + 0.004 * Math.sin(TAU * l) - 0.03 * rev,
      };
    },
  }, // STRAIGHT DASH car (car_rest.png, drawing 00 of the hand-drawn launch): the engine idles (a small fast
  // shiver, code); the act is a rev — the body rumbles side to side and settles on its springs. A drawn idle
  // act is not delivered yet; the hand-drawn launch itself plays in CarRun (brief 1123B).
  VS: {
    loopMs: 2600, cycleMs: 6500, actMs: DRAWN_MS, frames: true,
    frame: drawn('VS', DRAWN_MS, 0.035, 0.006, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // WHEEL TO WHEEL: drawn — the red car and the blue car lunge forward in turn
  KILL: {
    loopMs: 5200, cycleMs: 8000, actMs: DRAWN_MS, frames: true,
    frame: drawn('KILL', DRAWN_MS, 0.03, 0.005, (l) => ({ scaleX: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // EXTRA LAP: drawn — the chequered flag is whipped hard to the right
  S: {
    loopMs: 5200, cycleMs: 5200, actMs: DRAWN_MS, frames: true,
    frame: drawn('S', DRAWN_MS, 0.025, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  }, // trophy on its starburst: drawn — the trophy is lifted high and rocked from side to side
  // 12-12 round 2: the gems' idle is drawn too (a hop that lands, the light facet turning)
  L1: {
    loopMs: 4000, cycleMs: 6500, actMs: DRAWN_MS, frames: true,
    frame: drawn('L1', DRAWN_MS, 0.02, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  },
  L2: {
    loopMs: 3250, cycleMs: 8000, actMs: DRAWN_MS, frames: true,
    frame: drawn('L2', DRAWN_MS, 0.02, 0, (l) => ({ dy: -0.003 * Math.sin(TAU * l) })),
  },
  L3: {
    loopMs: 2600, cycleMs: 5200, actMs: DRAWN_MS, frames: true,
    frame: drawn('L3', DRAWN_MS, 0.02, 0, (l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) })),
  },
  L4: {
    loopMs: 5200, cycleMs: 6500, actMs: DRAWN_MS, frames: true,
    frame: drawn('L4', DRAWN_MS, 0.02, 0, (l) => ({ scaleX: 1 + 0.004 * Math.sin(TAU * l) })),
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
