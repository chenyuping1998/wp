/** Settled-board motion (house-rules C7): now and then one cell does something, each in the way that
 * thing would, and once it has one it plays its drawn act (C1b): `actMs` is that act's length, components/SymbolSprite.svelte mounts it.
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
const bell = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 2);
/** `frames` at 60 fps: as long as the act's own track */
export const drawn = (frames: number) => ({ drawn: true, actMs: (frames * 1000) / 60 });
const DEG = Math.PI / 180;
/** its drawings do all of it */
const plain = () => ({});
/** as `scaleY`, with the foot where it is (`foot`: cells under the middle) */
const tall = (k: number, foot = 0.38) => ({ scaleY: 1 + k, dy: -foot * k });
// Between two acts there is only the breath of the whole board (game/idleBreathe.ts). The five large ones, the part and the instructions
// have drawn acts: their frames are the length of `idle` in game/actTimeline.ts. The bag of screws has drawings too, but those are
// for the moment it bursts (components/JamSpray.svelte): standing there, something in it kicks.
const still = { loopMs: 2600 };
export const IDLE_SPECS: Record<string, Spec> = {
  // handle, hinge, key, bolt, dowels
  H1: { ...still, ...drawn(60), cycleMs: 6500, frame: plain },
  H2: { ...still, ...drawn(62), cycleMs: 8000, frame: plain },
  H3: { ...still, ...drawn(56), cycleMs: 8000, frame: plain },
  H4: { ...still, ...drawn(55), cycleMs: 6500, frame: plain },
  H5: { ...still, ...drawn(53), cycleMs: 5200, frame: plain },
  // the letters of a type case: only the letter moves, never its plate
  L1: { ...still, actMs: 900, cycleMs: 8000, frame: (u) => tall(-0.05 * bell(u), 0.3) },
  L2: { ...still, actMs: 900, cycleMs: 8000, frame: (u) => ({ rotation: -3.5 * DEG * bell(u) }) },
  L3: { ...still, actMs: 900, cycleMs: 8000, frame: (u) => ({ rotation: 3.5 * DEG * bell(u) }) },
  L4: { ...still, actMs: 900, cycleMs: 8000, frame: (u) => ({ dy: -0.035 * bell(u) }) },
  L5: { ...still, actMs: 900, cycleMs: 8000, frame: (u) => ({ scaleX: 1 - 0.05 * bell(u) }) },
  // the part, a door that has been left in the damp; under it its number stands still
  B: { ...still, ...drawn(57), cycleMs: 6500, frame: plain },
  // the bag: something in it kicks, twice
  J: { ...still, actMs: 800, cycleMs: 5200, frame: (u) => ({ ...tall(0.05 * bell(u / 0.45) + 0.03 * bell((u - 0.5) / 0.4)), rotation: 1.5 * DEG * (bell(u / 0.45) - bell((u - 0.5) / 0.4)) }) },
  // the instructions
  S: { ...still, ...drawn(66), cycleMs: 5000, frame: plain },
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
