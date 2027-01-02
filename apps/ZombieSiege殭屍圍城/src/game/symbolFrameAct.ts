import { SYMBOL_MOTION, type MotionRow } from './symbolMotion';
import { musicClock } from './musicClock.ts';

/**
 * Zombie Siege's symbol acts. The drawings and their travel are written by design/cels/zombie_symbol_motion.py into
 * game/symbolMotion.ts: whole 30 fps drawings on the art-pixel grid (turns, squash and bends are in the drawing), and the
 * travel as an offset per drawing that is eased between drawings at the screen's own rate. Code only picks and places.
 *
 *   <name>            the win (1.3 s)        <name>_land        the reel stop (1.3 s, every stop, pay or no pay)
 *   <name>_idle       the settled board      <name>_land_fast   the reel stop in Turbo (every other drawing)
 *
 * Most acts take the object apart (design/cels/zombie_symbol_parts.py): then the travel, smoke and shells are in the
 * drawing too and the row's offset is 0.
 *
 * The hand-drawn acts ZombieStage plays itself (survivor's shot `a`, zombie hit `h` / block `b`, WILD pinned `p`) stay in
 * sprites/zombieSiege/symbols/acts.json as `zs<art><tag><n>`. Symbols are named by their ART (constants.ts artNameOf).
 */
const STEP_MS = 1000 / 30;

type Spec = { rows: readonly MotionRow[]; stepMs: number };

export const actKeys = (name: string, tag: string, from: number, to: number) =>
	Array.from({ length: to - from + 1 }, (_, i) => `zs${name}${tag}${from + i}`);

/** ms a winning cell stays lit: the act and a beat on the resting art */
export const HOLD_MS = 1340;

export const OBJECTS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'S'] as const;
export const SURVIVORS = ['SVSH', 'SVCH', 'SVCR'] as const;
export const ZOMBIES = ['ZO', 'ZC', 'ZJ'] as const;

export const FRAME_ACTS: Record<string, Spec> = {};
for (const [id, rows] of Object.entries(SYMBOL_MOTION)) {
	const [name, tag] = id.split('_');
	if (tag === 'w') FRAME_ACTS[name] = { rows, stepMs: STEP_MS };
	if (tag === 'j') FRAME_ACTS[`${name}_idle`] = { rows, stepMs: STEP_MS };
	if (tag === 'd') {
		FRAME_ACTS[`${name}_land`] = { rows, stepMs: STEP_MS };
		FRAME_ACTS[`${name}_land_fast`] = { rows: rows.filter((_, i) => i % 2 === 0 || i === rows.length - 1), stepMs: STEP_MS };
	}
}

/** a reel lands from its bottom row up: each row above starts this much later, close enough to be one hit on the beat */
export const LAND_ROW_MS = 16;
/**
 * A landing act on its own clock: pressed flat and wound up while the reel still springs back (0.45 s), the leap, and
 * down again here (DOWN in design/cels/zombie_symbol_motion.py). What is left after it is small and stays in the cell, so
 * shots, lines and the next round need not wait for it.
 */
export const LAND_DOWN_MS = 760;
/**
 * Every act runs on the music's tempo: its landing (LAND_DOWN_MS) is one and a half beats after its start, so a symbol that
 * touches down on an eighth is down again on one, in all three tempos. ms on the clock per ms of an act.
 */
export const actPace = () => (musicClock.beatMs() * 1.5) / LAND_DOWN_MS;

export const landingFrameAct = (name: string, turbo: boolean) => `${name}_land${turbo ? '_fast' : ''}`;

export const frameActMs = (name: string) => (FRAME_ACTS[name] ? FRAME_ACTS[name].rows.length * FRAME_ACTS[name].stepMs : 0);

/** the drawing, its size and centre in art px, and where the travel has it now (art px) */
export type FrameActState = { key: string; w: number; h: number; ax: number; ay: number; dx: number; dy: number; /** dots off the card that are already in the drawing */ lift: number };

/** what to draw `ms` into a symbol's act, or null when the flat art should be drawn */
export const frameActAt = (name: string, ms: number): FrameActState | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return null;
	const at = ms / spec.stepMs + 1e-6;
	const i = Math.floor(at);
	if (i >= spec.rows.length) return null;
	const [key, w, h, ax, ay, dx, dy, lift = 0] = spec.rows[i];
	// a row with an 8th column has its travel in the drawing: nothing to ease into or out of it
	const after = spec.rows[Math.min(i + 1, spec.rows.length - 1)];
	const next = after.length === spec.rows[i].length ? after : spec.rows[i];
	const u = at - i;
	// travel settles on half art pixels: smooth on screen, and a symbol at rest is exactly on the grid
	const half = (v: number) => Math.round(v * 2) / 2;
	return { key: `zs${key}`, w, h, ax, ay, dx: half(dx + (next[5] - dx) * u), dy: half(dy + (next[6] - dy) * u), lift };
};

// A landing act must finish under autoplay / Space-hold: SymbolSprite reports each one here and actor.ts
// onNewGameStart waits `landActsRemainingMs()` (at most one act) when the round was not started by a press.
let downAt = 0;
let overAt = 0;
export const noteLandAct = (name: string, now = performance.now()) => {
	if (!FRAME_ACTS[name]) return;
	downAt = Math.max(downAt, now + LAND_DOWN_MS * actPace() * (name.endsWith('_fast') ? 0.5 : 1));
	overAt = Math.max(overAt, now + frameActMs(name) * actPace());
};
/** ms until every symbol is back on its card (`whole`: until the last act has shown its last drawing) */
export const landActsRemainingMs = (whole = false, now = performance.now()) => Math.max(0, Math.ceil((whole ? overAt : downAt) - now));
