import { SYMBOL_MOTION, type MotionRow } from './symbolMotion';
import { musicClock } from './musicClock.ts';

/**
 * Mecha Squad's symbol acts: every drawing is on the art grid (design/cels/mecha_symbol_motion.py), build_mecha_game.py writes them into game/symbolMotion.ts as
 * 30 fps rows. Code only picks and places: no scaling, no rotation.
 *
 *   <name>            the win (1.6 s)        <name>_land        the reel stop (1.3 s, down again at 760 ms; every stop, pay or no pay)
 *   <name>_idle       the settled board      <name>_land_fast   the reel stop in Turbo (every other drawing)
 */
const STEP_MS = 1000 / 30;

type Spec = { rows: readonly MotionRow[]; stepMs: number };

/** ms a winning cell stays lit: the act and a beat on the resting art */
export const HOLD_MS = 1600;

export const OBJECTS = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'CORE', 'W'] as const;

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
/** ms into a landing act at which the object is at rest again: lines and the next round need not wait for what is left. */
export const LAND_DOWN_MS = 760;
/**
 * Every act runs on the music's tempo: its landing (LAND_DOWN_MS) is one and a half beats after its start, so a symbol that
 * touches down on an eighth is down again on one, in all three tempos. ms on the clock per ms of an act.
 */
export const actPace = () => (musicClock.beatMs() * 1.5) / LAND_DOWN_MS;

export const landingFrameAct = (name: string, turbo: boolean) => `${name}_land${turbo ? '_fast' : ''}`;

export const frameActMs = (name: string) => (FRAME_ACTS[name] ? FRAME_ACTS[name].rows.length * FRAME_ACTS[name].stepMs : 0);

/** the drawing, its size and centre in art px, and where the travel has it now (art px) */
export type FrameActState = { key: string; w: number; h: number; ax: number; ay: number; dx: number; dy: number };

/** what to draw `ms` into a symbol's act, or null when the flat art should be drawn */
export const frameActAt = (name: string, ms: number): FrameActState | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return null;
	const at = ms / spec.stepMs + 1e-6;
	const i = Math.floor(at);
	if (i >= spec.rows.length) return null;
	const [key, w, h, ax, ay, dx, dy] = spec.rows[i];
	const next = spec.rows[Math.min(i + 1, spec.rows.length - 1)];
	const u = at - i;
	// travel settles on half art pixels: smooth on screen, and a symbol at rest is exactly on the grid
	const half = (v: number) => Math.round(v * 2) / 2;
	return { key: `ms${key}`, w, h, ax, ay, dx: half(dx + (next[5] - dx) * u), dy: half(dy + (next[6] - dy) * u) };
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
