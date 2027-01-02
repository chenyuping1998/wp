import { SYMBOL_MOTION, type MotionRow } from './symbolMotion';

/**
 * Pixel Heist's symbol acts (2027-01-02): the loot tries to get away. Every symbol is taken apart and plays its own trick
 * (design/cels/heist_capers.py → sprites/pixelHeist/symbols/motion.json and game/symbolMotion.ts): whole 30 fps drawings on
 * the art-pixel grid, travel, turns and squash all in the drawing. Code only picks and places.
 *
 *   <name>        the win (1.3 s)         <name>_land        the reel stop (1.3 s, every stop, pay or no pay)
 *   <name>_idle   the settled board       <name>_land_fast   the reel stop in Turbo (every other drawing)
 *
 * The drawings HOLD & SPIN plays itself (vault lock `k`, opening `o`, idle `i`, key, dynamite, siren) stay in
 * symbols/acts.json as `ph<art><set><n>`. Symbols are named by their ART: the vault (V in the books) is V1 / V2 / V3 by its
 * cash (constants.ts artNameOf).
 */
const STEP_MS = 1000 / 30;
type Spec = { rows: readonly MotionRow[]; stepMs: number };

/** ms a winning cell stays lit: the act and a beat on the resting art */
export const HOLD_MS = 1340;
export const OBJECTS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4'] as const;
export const VAULTS = ['V1', 'V2', 'V3'] as const;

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

/** k1..3 drop a new vault into an EMPTY socket and move its plate; an already priced door winds up with its dial instead (HoldSpinStage) */
export const lockInPlace = (name: string) => [1, 2].map((n) => `ph${name}i${n}`).concat([4, 5, 6, 7, 8].map((n) => `ph${name}k${n}`));

/** a reel lands from its bottom row up: each row above starts this much later */
export const LAND_ROW_MS = 16;
/** off the card after the reel's own spring-back, and down again here (DOWN in heist_capers.py). The rest is small and stays
 *  in the cell: shots, wins and the next round need not wait for it. */
export const LAND_DOWN_MS = 760;

export const landingFrameAct = (name: string, turbo: boolean) => `${name}_land${turbo ? '_fast' : ''}`;
export const frameActMs = (name: string) => (FRAME_ACTS[name] ? FRAME_ACTS[name].rows.length * FRAME_ACTS[name].stepMs : 0);

/** the drawing, its size and centre in art px, and how far the object is off its card (for the shadow) */
export type FrameActState = { key: string; w: number; h: number; ax: number; ay: number; lift: number };
/** what to draw `ms` into a symbol's act, or null when the flat art should be drawn */
export const frameActAt = (name: string, ms: number): FrameActState | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return null;
	const row = spec.rows[Math.floor(ms / spec.stepMs + 1e-6)];
	return row ? { key: row[0], w: row[1], h: row[2], ax: row[3], ay: row[4], lift: row[5] } : null;
};

// SymbolSprite reports each landing act; whoever needs the board back on its cards (actor.ts under autoplay, the reveal
// handler) waits `landActsRemainingMs()`.
let downAt = 0;
export const noteLandAct = (name: string, now = performance.now()) => {
	if (FRAME_ACTS[name]) downAt = Math.max(downAt, now + LAND_DOWN_MS * (name.endsWith('_fast') ? 0.5 : 1));
};
export const landActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(downAt - now));
