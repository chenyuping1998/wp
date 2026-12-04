/**
 * Hand-drawn frame acts (house rule C1b, 2026-11-20): the symbol's DRAWING changes, not just its transform.
 *
 * Copied from Pickle Panic (wp-banandit/apps/PicklePanic/src/game/symbolFrameAct.ts). Each of the six premium /
 * feature symbols (H1-H5, S; this game has no Wild) swaps its sprite through six extra drawings, 2..7 of eight;
 * 1 and 8 are the resting art itself, so the act starts and ends on the picture the reel shows. Each drawing is
 * HELD for a number of 60 fps frames (no in-betweens).
 *
 * Played one-shot only, never looped (redrawn frames differ by a hair in every line; a loop boils):
 *   - the settled-board signature act, one cell at a time (frameActIdle.svelte.ts), replacing the code-side act of
 *     symbolIdleMotion.ts for these six (the ambient sway / breathing loop stays);
 *   - S as it lands, in view;
 *   - a WIN (Stone 2026-11-20): a winning H1-H5 / S plays its drawings INSTEAD of SymbolWinAnim's mesh warp, centred
 *     in the 1.30 s mark at normal speed (winActDelayMs), at once in turbo; then the light-ball burst exactly as before.
 *     An act already running on the cell (a Scatter still landing when it pays) is NOT restarted: the win carries it
 *     on to its last drawing, so nothing jumps back to drawing 2. L1-L4 keep the warp.
 *
 * While a drawing is shown NOTHING else of the symbol is drawn on that cell (SymbolSprite hides the resting sprite and
 * the H3 ink motes).
 *
 * Art: design/圖騰逐格_20261120/ (process.py -> export_game_frames.py; numbers in work/export/export_report.json).
 * Method: wp/.claude/skills/game-reskin/references/frame-animation.md.
 */

const FRAME_MS = 1000 / 60;

/**
 * Where a frame file sits on the resting sprite: the file covers the art-pixel rectangle `rect` of the 512 px symbol
 * art (it may reach outside 0..512 where the act leaves the square: the hat crown, the banana). Drawn at
 * the resting sprite's scale, so `w`/`h` are the file size over 512 and `ax`/`ay` put the art's centre (256, 256) on
 * the cell centre.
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

const six = (sym: string) => [2, 3, 4, 5, 6, 7].map((n) => `mg${sym}f${n}`);

// FRAME_RECTS is written from export_game_frames.py's report (rect_art_px); the gate checks they agree.
export const FRAME_RECTS: Record<string, readonly [number, number, number, number]> = {
	H1: [24, -30, 484, 454], // the crown springs up to 30 art px above the square
	H2: [62, 6, 482, 486],
	H3: [60, 36, 452, 486],
	H4: [40, 32, 468, 500],
	H5: [34, -38, 494, 482], // the banana stretches 38 art px above the square
	S: [28, 44, 468, 424],
};
const act = (sym: string, holds: readonly number[], pop: number, peak = 3): Spec => ({
	keys: six(sym),
	holds,
	peak,
	pop,
	canvas: rect(...FRAME_RECTS[sym]),
});

export const FRAME_ACTS: Record<string, Spec> = {
	H1: act('H1', [5, 4, 5, 12, 6, 6], 0.04), // top hat: crown squashes, springs up to its tallest (drawing 5), settles
	H2: act('H2', [5, 4, 5, 12, 6, 6], 0.04), // lollipop: the stick bends like a spring, the disc whips up-right, boings back
	H3: act('H3', [5, 5, 5, 13, 6, 6], 0.03), // crystal ball: a wisp rises, curls into a big swirl (drawing 5), fades
	H4: act('H4', [4, 4, 4, 12, 6, 6], 0.04), // hand bell: the body jiggles, the clapper swings out of the mouth
	H5: act('H5', [5, 4, 5, 12, 6, 6], 0.04), // banana: the peel flops open, the fruit stretches up (drawing 5), snaps shut
	S: act('S', [4, 4, 5, 13, 6, 6], 0.05), // scatter paddle: the swirl shrinks, winds tight and bulges (drawing 5), unwinds
};

/** raw symbols that have played their landing act (one per arrival; Symbol.svelte) */
export const landedRaws = new WeakSet<object>();

/** symbols that play the act as they land (config.ts: S is the only feature symbol; there is no Wild) */
export const LAND_ACTS: ReadonlySet<string> = new Set(['S']);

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
// Kept OUTSIDE the components and keyed to the board cell (the reel's ReelSymbol object, which the cascading reel
// keeps for the whole session and only re-points at new raw symbols): a cell lifted out of the board mask for its act
// is drawn by a different component instance (the unmasked layer), and the act must carry on without restarting.
export type ActRun = { name: string; raw: unknown; start: number; turbo: boolean; kind: 'idle' | 'land' | 'win'; epoch: number };
const runs = new WeakMap<object, ActRun>();
// clearAllActs() bumps it: every run started before is dropped at once (there is no list of cells to walk)
let epoch = 0;

/** ms left of the cell's running act (0 when none) */
export const actLeftMs = (cell: object, raw: unknown, now: number) => {
	const a = actOf(cell, raw, now);
	return a ? Math.max(0, frameActMs(a.run.name, a.run.turbo) - a.ms) : 0;
};

/** the cell's act and how far into it, or null when it has none running at `now` */
export const actOf = (cell: object, raw: unknown, now: number): { run: ActRun; ms: number } | null => {
	const run = runs.get(cell);
	if (!run || run.raw !== raw || run.epoch !== epoch) return null;
	const ms = now - run.start;
	return ms >= 0 && ms < frameActMs(run.name, run.turbo) ? { run, ms } : null;
};

/**
 * Where a tumble winner's act sits in the mark (Stone 11-20): CENTRED at normal speed — the winner swells (winScale
 * pop), acts, holds a beat, bursts — so it starts (mark - act) / 2 in (H1/H2/H5 333 ms, H3 317, H4 350 of the 1300 ms
 * mark). Turbo: at once (the 240 ms mark is shorter than the act; the tumble waits for the rest).
 */
export const winActDelayMs = (name: string, turbo: boolean, markMs: number) =>
	turbo || !FRAME_ACTS[name] ? 0 : Math.max(0, Math.round((markMs - frameActMs(name, false)) / 2));

/** a run that has been started but whose first drawing is still ahead (a centred win act waiting for its moment) */
export const actPending = (cell: object, raw: unknown, now: number) => {
	const run = runs.get(cell);
	return !!run && run.raw === raw && run.epoch === epoch && now < run.start;
};

/** start an act on a cell unless one is already running there (a win does not restart a landing act: it carries it).
 *  `delayMs` puts its first drawing later (winActDelayMs); the game is held back until its last. */
export const startAct = (cell: object, raw: unknown, name: string, kind: ActRun['kind'], turbo: boolean, now: number, delayMs = 0) => {
	const running = actOf(cell, raw, now);
	if (running) {
		// a win taking over a running landing act: the act is now the win's, and it still holds the game back
		if (kind === 'win' && running.run.kind === 'land') running.run.kind = 'win';
		return false;
	}
	if (!FRAME_ACTS[name] || actPending(cell, raw, now)) return false;
	runs.set(cell, { name, raw, start: now + delayMs, turbo, kind, epoch });
	if (kind !== 'idle') busyUntil = Math.max(busyUntil, now + delayMs + frameActMs(name, turbo));
	return true;
};

export const clearAct = (cell: object) => runs.delete(cell);

/** drop every act (the board is about to move): called before the reels fall out (actor.ts, bookEventHandlerMap.ts) */
export const clearAllActs = () => {
	epoch++;
	busyUntil = 0;
};

// A landing or WIN act must show its last drawing before anything that follows covers or moves the cell. In this
// tumble game that is: the tumble (the winners turn to light and burst; a Scatter above a winner falls), the feature
// trigger, a big-win plaque, the free-game end plaque, the next free spin's reveal (the board falls out), and the
// next round under autoplay / Space-hold. Each of them waits this long first, never more than one act. (The scatter
// pay itself does not wait: a Scatter still landing wins by carrying its act on, startAct does not restart it.)
// Idle acts do not count: a new round may always interrupt those, and a round the player starts with a press is
// never held back.
//
// Turbo cost of the win act (measured from the code, 11-20): the turbo mark is 120 + 60 + 60 = 240 ms and the turbo
// act 25-29 frames (417-483 ms), so a turbo tumble step with a drawn winner waits 177-243 ms longer at tumbleBoard
// (H4 +177, H1/H2/H5/S +210, H3 +243). Normal: the 1300 ms mark holds the 600-667 ms act, no change.
let busyUntil = 0;
/** ms until every landing / win act started so far has shown its last drawing (0 when none is running) */
export const actsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
