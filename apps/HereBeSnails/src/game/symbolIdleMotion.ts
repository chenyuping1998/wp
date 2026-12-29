/** Settled-board motion (house-rules C7): every cell sways a little all the time (`loopMs`), each in the way that thing would,
 * and now and then one plays its drawn act (C1b): `actMs` is that act's length, components/SymbolSprite.svelte mounts it.
 * The drawings do all of the act, so nothing here turns or squeezes the picture on top of it.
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
  loopU: number;
};
type Spec = {
  loopMs: number;
  cycleMs: number;
  actMs: number;
  frame: (u: number, l: number) => Partial<IdleFrame>;
  /** the act window plays the symbol's drawn act (game/actTimeline.ts `idle`) */
  drawn?: boolean;
};
const TAU = Math.PI * 2;
const bell = (u: number) => (u < 0 ? 0 : Math.sin(Math.PI * u) ** 2);
/** `frames` at 60 fps: as long as the act's own track */
const drawn = (frames: number) => ({ drawn: true, actMs: (frames * 1000) / 60 });
// Rotation about (0, py) measured in cell units, not the artwork's centre.
const pivot = (r: number, py: number) => ({
  rotation: r,
  dx: py * Math.sin(r),
  dy: py * (1 - Math.cos(r)),
});
export const IDLE_SPECS: Record<string, Spec> = {
  // the sword stands on its point and leans a little
  H1: {
    ...drawn(60),
    loopMs: 3250,
    cycleMs: 10400,
    frame: (_, l) => pivot(0.012 * Math.sin(TAU * l), 0.4),
  },
  // the lantern hangs still, its light breathes
  H2: {
    ...drawn(64),
    loopMs: 5200,
    cycleMs: 10400,
    frame: (_, l) => ({ scaleX: 1 + 0.004 * Math.sin(TAU * l) }),
  },
  M1: {
    ...drawn(64),
    loopMs: 4000,
    cycleMs: 13000,
    frame: (_, l) => ({ dy: -0.003 * Math.sin(TAU * l) }),
  },
  M2: {
    ...drawn(62),
    loopMs: 5200,
    cycleMs: 13000,
    frame: (_, l) => ({ dy: -0.004 * Math.sin(TAU * l) }),
  },
  // the carrot's leaves nod
  L1: {
    ...drawn(64),
    loopMs: 4000,
    cycleMs: 13000,
    frame: (_, l) => ({ scaleX: 1 + 0.008 * Math.sin(TAU * l) }),
  },
  L2: {
    ...drawn(64),
    loopMs: 2600,
    cycleMs: 13000,
    frame: (_, l) => ({ scaleY: 1 + 0.004 * Math.sin(TAU * l) }),
  },
  // the gilded letter lifts
  W: {
    ...drawn(64),
    loopMs: 4000,
    cycleMs: 8000,
    frame: (_, l) => ({ dy: 0.003 * Math.sin(TAU * l) }),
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
  loopU: 0,
};
export const symbolIdleFrame = (
  name: string,
  t: number,
  phase: number,
): IdleFrame => {
  const spec = IDLE_SPECS[name];
  if (!spec) return REST;
  const offset = phase / TAU;
  const c =
    (((t + offset * spec.cycleMs) % spec.cycleMs) + spec.cycleMs) %
    spec.cycleMs;
  const u = c < spec.actMs ? c / spec.actMs : -1;
  const l =
    ((((t + offset * spec.loopMs) % spec.loopMs) + spec.loopMs) % spec.loopMs) /
    spec.loopMs;
  return { ...REST, ...spec.frame(u, l), act: bell(u), actU: u, loopU: l };
};
