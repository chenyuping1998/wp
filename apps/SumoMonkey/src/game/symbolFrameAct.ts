/**
 * Hand-drawn frame acts (house rule C1b, 2026-11-20): the symbol's DRAWING changes, not just its transform.
 *
 * 2026-11-26: the five royals (L1-L5) twirl on their rope too (twelve acts).
 *
 * Copied from Pickle Panic (wp-banandit/apps/PicklePanic/src/game/symbolFrameAct.ts). Each of the seven premium /
 * feature symbols (H1-H4, W, S, P) swaps its sprite through six extra drawings, 2..7 of eight; 1 and 8 are the
 * resting art itself, so the act starts and ends on the picture the reel shows. Each drawing is HELD for a number of
 * 60 fps frames (no in-betweens).
 *
 * Played one-shot only, never looped (redrawn frames differ by a hair in every line; a loop boils):
 *   - the settled-board signature act: when the cell's turn comes round on symbolIdleMotion.ts's slot clock (one cell
 *     at a time), only while no round is in progress and only if it ends before the idle win-line replay next lights
 *     the board (winReplayClock.ts). It replaces the code-side act of symbolIdleMotion.ts for these seven;
 *   - the start of a fresh win on the symbol (SymbolWinAnim plays the drawings inside its win move). Not on the idle
 *     replay of last round's lines: that would replay the act every 3 s on a resting board;
 *   - S / W / P as they land in view.
 *
 * While a drawing is shown NOTHING else of the symbol is drawn on that cell: SymbolSprite / SymbolWinAnim hide the
 * resting sprite (and the win flash takes the drawing too); P's SackBadge follows the plate (P_BADGE).
 *
 * Art: design/圖騰逐格_20261120/ (process.py -> export_game_frames.py; numbers in work/export/export_report.json).
 * Method: wp/.claude/skills/game-reskin/references/frame-animation.md. Gate: design/check_symbol_frames.mjs.
 *
 * No svelte / xstate imports here: the gate imports this file in node.
 */

const FRAME_MS = 1000 / 60;

/**
 * Where a frame file sits on the resting sprite: the file covers the sprite-pixel rectangle `rect` of the 512 px
 * sprite (the paper tile h{n}_tile.png for H1-H4, w.png / s.png / p.png for the rest). It may reach outside 0..512
 * where the act leaves the square (H1's lid). Drawn at the resting sprite's scale, so `w`/`h` are the file size over
 * 512 and `ax`/`ay` put the sprite's centre (256, 256) on the cell centre.
 */
export type FrameCanvas = { w: number; h: number; ax: number; ay: number };
const rect = (x0: number, y0: number, x1: number, y1: number): FrameCanvas => ({
	w: (x1 - x0) / 512,
	h: (y1 - y0) / 512,
	ax: (256 - x0) / (x1 - x0),
	ay: (256 - y0) / (y1 - y0),
});

type Spec = {
	/** asset keys of drawings 2..7 (assets.ts) */
	keys: readonly string[];
	/** how many 60 fps frames each drawing is held: anticipation short, through fast, the peak held longest */
	holds: readonly number[];
	/** index into `holds` of the peak drawing: the code-side pop starts when it comes up */
	peak: number;
	/** size of that pop, as extra scale on the whole sprite */
	pop: number;
	canvas: FrameCanvas;
};

const six = (sym: string) => [2, 3, 4, 5, 6, 7].map((n) => `sm${sym}f${n}`);

// FRAME_RECTS is written from export_game_frames.py's report (rect_sprite_px); the gate checks they agree.
export const FRAME_RECTS: Record<string, readonly [number, number, number, number]> = {
	H1: [12, -166, 502, 502], // the lid pops up to 166 tile px (0.32 of a cell) above the paper tile
	H2: [12, 12, 502, 502], // the belt's cloth unrolls inside the tile
	H3: [12, 12, 502, 502],
	H4: [12, 12, 502, 502],
	W: [18, 8, 466, 482], // the topknot jumps (still inside the 512 square: W is drawn at 0.88 of a cell)
	S: [24, 50, 488, 462],
	P: [32, 42, 480, 470],
	// the royals' twirl (review 2026-11-26, design/圖騰逐格_20261126_小圖/process_royals.py): the plaque turns about its
	// rope; files at half the art resolution, sized here by the rectangle
	L1: [12, 49, 504, 455],
	L2: [11, 25, 493, 477],
	L3: [78, 31, 424, 477],
	L4: [9, 52, 477, 454],
	L5: [57, 26, 451, 478],
};
/** acts whose rectangle leaves the 512 sprite square: the cell is lifted out of the board mask while they play */
export const OVERFLOW_ACTS: ReadonlySet<string> = new Set(
	Object.entries(FRAME_RECTS)
		.filter(([, r]) => r[0] < 0 || r[1] < 0 || r[2] > 512 || r[3] > 512)
		.map(([s]) => s),
);
const act = (sym: string, holds: readonly number[], pop: number, peak = 3): Spec => ({
	keys: six(sym),
	holds,
	peak,
	pop,
	canvas: rect(...FRAME_RECTS[sym]),
});

export const FRAME_ACTS: Record<string, Spec> = {
	H1: act('H1', [5, 4, 5, 12, 6, 6], 0.04), // trophy: the cup squashes, the lid pops up and tilts (5), drops back askew
	H2: act('H2', [5, 4, 5, 12, 6, 6], 0.04), // belts: the black belt's end unrolls into an S-wave (5), rolls back up
	H3: act('H3', [5, 4, 4, 12, 6, 6], 0.03), // gunbai: the fan turns on its staff to edge-on (5) and back
	H4: act('H4', [5, 4, 5, 12, 6, 6], 0.04), // zori: the front sandal rocks up on its heel (5) and slaps down
	W: act('W', [5, 4, 4, 13, 6, 6], 0.05), // rikishi: eyes shut, gathers, KIAI with the mouth wide (5), grins again
	S: act('S', [4, 4, 5, 13, 6, 6], 0.04), // torii: the scroll rolls up under the rope (5), drops and bounces open
	P: act('P', [5, 4, 5, 12, 6, 6], 0.03), // prize plate: tips like a dropped coin, wobbles round, lies flat
	// review 2026-11-26 ("Board/symbol animations could be improved"): the royals - nine wins in ten - had no drawing of
	// their own. Each plaque twirls once on its rope: front turned (2), edge-on (3), the back (4, 5 flat, 6), the front
	// from the other side (7). The shipped lettering is laid on drawings 2 and 7.
	L1: act('L1', [5, 4, 5, 8, 5, 6], 0.03), // A ema
	L2: act('L2', [5, 4, 5, 8, 5, 6], 0.03), // K board
	L3: act('L3', [5, 4, 5, 8, 5, 6], 0.03), // Q disc
	L4: act('L4', [5, 4, 5, 8, 5, 6], 0.03), // J tag
	L5: act('L5', [5, 4, 5, 8, 5, 6], 0.03), // 10 card
};

/** feature symbols that play the act as they land (config.ts: W Rikishi, S torii, P Prize Medallion) */
export const LAND_ACTS: ReadonlySet<string> = new Set(['S', 'W', 'P']);

/**
 * P's SackBadge (Symbol.svelte) on drawings 2..7: it follows the plate's inner field, measured per drawing by an
 * ellipse fit (design/圖騰逐格_20261120/process.py badge_table -> work/badge_P.json). dx, dy: shift of the badge
 * centre in cells; rot: the plate's tilt (rad); sx along the badge's width, sy along its height (the plate's squash).
 * Checked there: no corner of the moved badge reaches further outside the plate than it does at rest.
 */
export type BadgePose = { dx: number; dy: number; rot: number; sx: number; sy: number };
export const P_BADGE: Record<string, BadgePose> = {
	smPf2: { dx: -0.0008, dy: -0.0143, rot: -0.0086, sx: 1.0088, sy: 0.877 },
	smPf3: { dx: -0.0007, dy: -0.051, rot: 0.0019, sx: 1.0027, sy: 0.6748 },
	smPf4: { dx: -0.0186, dy: -0.0523, rot: 0.2838, sx: 1.0104, sy: 0.6892 },
	smPf5: { dx: 0.0168, dy: -0.0704, rot: -0.1768, sx: 0.9982, sy: 0.6159 },
	smPf6: { dx: 0.0038, dy: -0.0442, rot: -0.0262, sx: 0.9927, sy: 0.7398 },
	smPf7: { dx: -0.0013, dy: -0.0264, rot: 0.0195, sx: 0.9845, sy: 0.8902 },
};
const BADGE_REST: BadgePose = { dx: 0, dy: 0, rot: 0, sx: 1, sy: 1 };
/** the badge pose for the drawing on show (null / any other key: at rest) */
export const badgePose = (actKey: string | null | undefined): BadgePose => (actKey && P_BADGE[actKey]) || BADGE_REST;

/** Turbo (house rule A7, turbo keeps highlights): every drawing still shows, in order, held 0.7x (min 2 frames). */
export const TURBO_HOLD_SCALE = 0.7;
export const actHolds = (name: string, turbo = false): readonly number[] => {
	const spec = FRAME_ACTS[name];
	if (!spec) return [];
	return turbo ? spec.holds.map((h) => Math.max(2, Math.round(h * TURBO_HOLD_SCALE))) : spec.holds;
};

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

/** ms the whole act takes (0 for a symbol without one) */
export const frameActMs = (name: string, turbo = false) => sum(actHolds(name, turbo)) * FRAME_MS;
/** ms into the act at which the peak drawing comes up */
export const frameActPeakMs = (name: string, turbo = false) =>
	FRAME_ACTS[name] ? sum(actHolds(name, turbo), FRAME_ACTS[name].peak) * FRAME_MS : 0;

/** asset key of the drawing to show `ms` into the act, or null for the resting art (no act, before, after) */
export const frameActAt = (name: string, ms: number, turbo = false): string | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return null;
	let f = Math.floor(ms / FRAME_MS + 1e-6);
	const holds = actHolds(name, turbo);
	for (let i = 0; i < holds.length; i++) {
		if (f < holds[i]) return spec.keys[i];
		f -= holds[i];
	}
	return null;
};

/**
 * Extra whole-sprite scale `ms` into the act: a kick when the peak drawing comes up, decaying, and faded to EXACTLY
 * zero over the last 120 ms of the act, so the swap back to the resting sprite cannot show a step.
 */
export const frameActPop = (name: string, ms: number, turbo = false) => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return 0;
	const total = frameActMs(name, turbo);
	const since = ms - frameActPeakMs(name, turbo);
	if (since < 0 || ms >= total) return 0;
	const fade = Math.min(1, (total - ms) / 120);
	const rise = Math.min(1, since / 50);
	return spec.pop * rise * Math.exp(-since / 160) * fade * fade;
};

// ── the act clock ─────────────────────────────────────────────────────────────────────────────────────
// Kept OUTSIDE the components and keyed to the board cell (the reel's ReelSymbol object): a winning cell, or a cell
// lifted out of the board mask for its act, is drawn by a different component instance (SymbolWrap's unmasked layer),
// and the act must carry on through land -> static -> win without restarting.
export type ActRun = { name: string; raw: unknown; start: number; turbo: boolean; kind: 'idle' | 'land' | 'win' };
const runs = new WeakMap<object, ActRun>();

/** the cell's act and how far into it, or null when it has none running at `now` */
export const actOf = (cell: object, raw: unknown, now: number): { run: ActRun; ms: number } | null => {
	const run = runs.get(cell);
	if (!run || run.raw !== raw) return null;
	const ms = now - run.start;
	return ms >= 0 && ms < frameActMs(run.name, run.turbo) ? { run, ms } : null;
};

/** start an act on a cell unless one is already running there (a landing act still running is not restarted) */
export const startAct = (cell: object, raw: unknown, name: string, kind: ActRun['kind'], turbo: boolean, now: number) => {
	if (!FRAME_ACTS[name] || actOf(cell, raw, now)) return false;
	runs.set(cell, { name, raw, start: now, turbo, kind });
	if (kind !== 'idle') busyUntil = Math.max(busyUntil, now + frameActMs(name, turbo));
	return true;
};

export const clearAct = (cell: object) => runs.delete(cell);

/** the start time of the idle slot in which a cell last played its settled-board act (Symbol.svelte) */
export const idleSlotTaken = new WeakMap<object, number>();

// What would cut a landing or win act before its last drawing, a few tenths of a second after the reels stop (the
// list Pickle Panic filmed 11-19/20, plus what this game adds): the next free spin's reveal after a free spin that
// paid nothing; the next round under autoplay or Space-hold (actor.ts onNewGameStart); the collection, which lifts a
// copy of every Prize Medallion over its cell (BanditCollect); the Rikishi meter's level-up cut-in and the dohyo
// rising (banditMeter); the free-spins outro plaque; the big-win scrim (setWin). Each of them waits this long first.
// Idle acts do not count: a new round may always interrupt those.
let busyUntil = 0;
/** ms until every landing / win act started so far has shown its last drawing (0 when none is running) */
export const actsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
