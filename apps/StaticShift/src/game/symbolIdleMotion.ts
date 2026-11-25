/**
 * What each symbol does on a SETTLED board — its own idle animation.
 *
 * House rule 2026-10-27 (Turf War review 5.3: "feels too static"): every symbol
 * has an AMBIENT loop in its own physics plus a signature ACT every few seconds,
 * staggered by cell so the board shows one or two acts at a time, never a pulse.
 * Ported from Turf War's symbolIdleMotion.ts with radio-studio moves.
 *
 * Every period divides IDLE_WRAP_MS, or the loop would jump when the clock
 * wraps; design/check_symbol_idle.mjs asserts that plus visibility, distinct
 * moves, staying inside the cell and the spread across a 5×4 board.
 *
 * Imports carry their .ts extension so the gate can still load this file in plain node.
 *
 * The seven premium/feature symbols (H1-H4, W, P, S) have a HAND-DRAWN act since 2026-11-19 (house rule C1b,
 * symbolFrameAct.ts): their spec is `frames: true`, `actMs` is the drawings' length, and `frame` keeps only the
 * ambient loop plus a small pop on the peak drawing. Their old whole-subject acts (nod, lean, shrug, sway,
 * wiggle, clunk) are gone; the drawings are the act.
 */
import { frameActMs, frameActPop } from './symbolFrameAct.ts';

export type IdleFrame = {
  dx: number; // fraction of SYMBOL_SIZE
  dy: number;
  rotation: number; // radians
  scaleX: number;
  scaleY: number;
  alpha: number;
  act: number;
  actU: number;
  /** ms into a hand-drawn frame act (symbolFrameAct.ts), -1 outside it */
  actT: number;
};

type IdleSpec = {
  loopMs: number;
  cycleMs: number;
  actMs: number;
  frame: (u: number, l: number) => Partial<IdleFrame>;
  /** the act is a hand-drawn frame sequence; `frame` only adds the ambient loop and the peak pop */
  frames?: boolean;
};

export const IDLE_WRAP_MS = 104000;

const TAU = Math.PI * 2;
const sin = Math.sin;
const bell = (u: number) => (u < 0 ? 0 : Math.sin(Math.PI * u) ** 2);
const ring = (u: number, n: number) =>
  u < 0 ? 0 : Math.sin(Math.PI * n * u) * (1 - u);
// rotation about a pivot py (fraction of cell, + = below centre)
const pivot = (rot: number, py: number) => ({
  rotation: rot,
  dx: py * Math.sin(rot),
  dy: py * (1 - Math.cos(rot)),
});

// A symbol whose act is DRAWN: keep its ambient loop, add the pop that lands on the peak drawing.
const drawn = (
  name: string,
  loopMs: number,
  cycleMs: number,
  loop: (l: number) => Partial<IdleFrame> = () => ({}),
): IdleSpec => {
  const actMs = Math.round(frameActMs(name));
  return {
    loopMs,
    cycleMs,
    actMs,
    frames: true,
    frame: (u, l) => {
      const base = loop(l);
      const pop = frameActPop(name, u * actMs);
      return {
        ...base,
        scaleX: (base.scaleX ?? 1) + pop,
        scaleY: (base.scaleY ?? 1) + pop,
      };
    },
  };
};

export const IDLE_SPECS: Record<string, IdleSpec> = {
  // Tape Deck: drawn — hits PLAY, the deck bucks and the reels kick round. Ambient: the reel discs keep
  // turning (RadioSymbolArt), hidden while a drawing is up because the drawings carry their own reels.
  S: drawn('S', 2000, 4000),
  // Relay mast: drawn — the beacon flares and the waves pulse out. Ambient: the slow sway on its base.
  W: drawn('W', 4000, 5200, (l) => pivot(0.03 * sin(TAU * l), 0.45)),
  // Signal Pack: drawn — the handle hops, the antenna and cable whip. Ambient: the breath.
  P: drawn('P', 2600, 6500, (l) => ({ scaleY: 1 + 0.01 * sin(TAU * l) })),
  // The DJ: drawn — squints, throws his head back laughing, settles.
  H1: drawn('H1', 2000, 5200),
  // The Selector: drawn — lowers her shades for a look over them, grins, pushes them back.
  H2: drawn('H2', 3250, 6500, (l) => pivot(0.008 * sin(TAU * l), 0.4)),
  // The Caller: drawn — shouts down the phone, mohawk flung back.
  H3: drawn('H3', 2600, 5200),
  // The Matriarch: drawn — peers over her glasses, "hmph".
  H4: drawn('H4', 4000, 8000),
  // Coffee: steam-fed wobble; act = a hop on the saucer.
  L1: {
    loopMs: 1600,
    cycleMs: 4160,
    actMs: 640,
    frame: (u, l) => {
      const air = u < 0 ? 0 : u < 0.55 ? sin((Math.PI * u) / 0.55) : 0;
      const sq = u < 0.55 ? 0 : ring((u - 0.55) / 0.45, 2);
      return {
        dy: -0.08 * air,
        scaleX: 1 + 0.08 * sq,
        scaleY: 1 - 0.08 * sq + 0.005 * sin(TAU * l),
      };
    },
  },
  // Headphones: bass leaks out — the cups pump wide.
  L2: {
    loopMs: 2600,
    cycleMs: 3250,
    actMs: 720,
    frame: (u, l) => {
      const p = u < 0 ? 0 : Math.abs(sin(Math.PI * 4 * u)) * (1 - u * 0.5);
      return { ...pivot(0.06 * ring(u, 2), 0.2), dy: -0.03 * p };
    },
  },
  // Microphone: "one, two" — tapped, tips and rings back on its stand.
  L3: {
    loopMs: 3250,
    cycleMs: 5200,
    actMs: 1000,
    frame: (u, l) => pivot(0.02 * sin(TAU * l) + 0.15 * ring(u, 3), 0.42),
  },
  // Cassette: rigid shell tilts as the separately drawn tape reels turn.
  L4: {
    loopMs: 2000,
    cycleMs: 4000,
    actMs: 700,
    frame: (u, l) => {
      return { ...pivot(0.065 * bell(u), 0.25), dy: -0.012 * bell(u) };
    },
  },
  // Sneaker: taps its toe — heel planted, toe lifts twice.
  L5: {
    loopMs: 4000,
    cycleMs: 6500,
    actMs: 900,
    frame: (u, l) => {
      const tap = u < 0 ? 0 : Math.max(0, sin(TAU * 2 * u));
      return {
        ...pivot(-0.12 * tap, 0.3),
        dx: -0.02 * tap + 0.004 * sin(TAU * l),
      };
    },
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
};

/** Cell phase 0..2π, 20 evenly spaced slots on the 5×4 board, neighbours far apart. */
export const idlePhase = (reel: number, row: number) =>
  ((((((reel * 4 + row) * 7) % 20) + 20) % 20) / 20) * TAU;

export const symbolIdleFrame = (
  name: string,
  t: number,
  phase: number,
  // false = the ambient loop only, no signature act (Symbol.svelte: a drawn act that may not start now)
  act = true,
): IdleFrame => {
  const spec = IDLE_SPECS[name];
  if (!spec) return REST;
  const off = (phase / TAU) * spec.cycleMs;
  const c = (((t + off) % spec.cycleMs) + spec.cycleMs) % spec.cycleMs;
  const u = act && c < spec.actMs ? c / spec.actMs : -1;
  const l =
    ((((t + (phase / TAU) * spec.loopMs) % spec.loopMs) + spec.loopMs) %
      spec.loopMs) /
    spec.loopMs;
  return {
    ...REST,
    ...spec.frame(u, l),
    act: bell(u),
    actU: u,
    actT: spec.frames && u >= 0 ? c : -1,
  };
};
