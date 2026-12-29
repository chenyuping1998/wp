/**
 * Hand-drawn frame acts (house rule C1b, 2026-11-19): the symbol's DRAWING changes, not just its transform.
 *
 * The part layers (symbolLayers.ts / LayeredSymbol.svelte) can lift a bun or swing a lid, but the burger cannot pop
 * apart, the wild cannot chomp and the rings cannot be tossed out of the basket. A frame act swaps the whole symbol
 * sprite through six extra drawings, 2..7 of eight; 1 and 8 are the resting art itself, so the act starts and ends on
 * the picture the reel shows. Each drawing is HELD for a number of 60 fps frames (no in-betweens).
 *
 * Played one-shot only: the settled-board signature act (it replaces the old part-layer fidget, idleLife.svelte.ts),
 * the start of a win on the symbol, and S / W / P landing. Never as a loop: redrawn frames differ by a hair in every
 * line, and a slow loop shows that as boiling. The 1% breath stays as the ambient loop between acts.
 *
 * While a drawing is shown NOTHING else of the symbol is drawn on that cell (no part layer, no rest sprite): the
 * drawing replaces the resting sprite in SymbolSprite / LayeredSymbol (one visible sprite either way).
 *
 * Art: design/圖騰逐格_20261119/ (process.py -> prep_frames.py -> size_check.py -> export_game_frames.py; proof and
 * numbers in work/export/export_report.json). Method: wp/.claude/skills/game-reskin/references/frame-animation.md.
 */

const FRAME_MS = 1000 / 60;

/**
 * Where a frame file sits on the resting sprite: the file covers the art-pixel rectangle `rect` of the 512 px symbol
 * art (it may reach outside 0..512 where the act leaves the square: a bun popping up, rings tossed, a lid flipping).
 * Drawn at the resting sprite's scale, so `w`/`h` are the file size over 512 and `ax`/`ay` put the art's centre
 * (256, 256) on the cell centre.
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

const six = (sym: string) => [2, 3, 4, 5, 6, 7].map((n) => `pp${sym}f${n}`);

// FRAME_RECTS is written from export_game_frames.py's report (rect_art_px); the gate checks they agree.
export const FRAME_RECTS: Record<string, readonly [number, number, number, number]> = {
	H1: [32, -112, 476, 462], // the top bun and pickles pop up to 112 px above the art square
	H2: [34, 98, 496, 386],
	H3: [34, -224, 490, 448], // the rings are tossed up to 224 px (0.44 of a cell) above it
	H4: [42, 40, 470, 438],
	W: [38, -8, 472, 472], // the hat jumps
	S: [36, -6, 458, 486],
	P: [46, -58, 468, 472], // the lid flips up
	L1: [62, 52, 442, 400], // low act (design/圖騰逐格_20261206_小圖/process_lows.py)
	L2: [102, 58, 432, 420], // low act (design/圖騰逐格_20261206_小圖/process_lows.py)
	L3: [82, 68, 446, 408], // low act (design/圖騰逐格_20261206_小圖/process_lows.py)
	L4: [84, 32, 398, 420], // low act (design/圖騰逐格_20261206_小圖/process_lows.py)
	L5: [84, 96, 446, 402], // low act (2-4 sheet from candidate b, 5-7 from a: each repainted the purple ring cream once)
};
const act = (sym: string, holds: readonly number[], pop: number): Spec => ({
	keys: six(sym),
	holds,
	peak: 3,
	pop,
	canvas: rect(...FRAME_RECTS[sym]),
});

export const FRAME_ACTS: Record<string, Spec> = {
	H1: act('H1', [5, 4, 5, 12, 6, 6], 0.04), // burger: squashes, pops apart into the air, drops back together
	H2: act('H2', [5, 4, 5, 12, 6, 6], 0.04), // hot dog: the bun squeezes, the pickle bulges, the mustard squirts
	H3: act('H3', [5, 4, 5, 13, 6, 6], 0.03), // onion rings: tossed up out of the basket, caught again
	H4: act('H4', [5, 4, 5, 12, 6, 6], 0.04), // pickle spears: fan up out of the tray, settle
	W: act('W', [5, 4, 4, 13, 6, 6], 0.05), // wild pickle: winces, CHOMPS (hat jumps), settles
	S: act('S', [4, 4, 5, 13, 6, 6], 0.05), // bell: knob hit, DING (flag snaps out, ticket flutters)
	P: act('P', [5, 4, 5, 12, 6, 6], 0.05), // pickle jar: the lid pops off, the pickles rise, the lid drops back on
	// LOW symbols (2026-12-06, Stone 「擷取前面新上線的那幾款的優點」: the approved Sumo Monkey and Tunnel Teller
	// have hand-drawn low wins). Played on a WIN only: lows are not idle-fidget candidates (idleLife) nor land acts.
	L1: act('L1', [4, 4, 5, 11, 6, 5], 0.04), // mustard A: squashes, squirts a mustard arc over its foot, stretches tall, the drop falls
	L2: act('L2', [4, 4, 5, 11, 6, 5], 0.04), // ketchup K: squashes, stretches tall and leans, the bottle flips off and splashes, drips settle
	L3: act('L3', [4, 4, 5, 11, 6, 5], 0.04), // pickle-slice Q: squashes, turns edge-on, comes round big, wobbles back flat
	L4: act('L4', [4, 4, 5, 11, 6, 5], 0.04), // pickle J: squashes, stretches tall, the fork jabs up, settles
	L5: act('L5', [4, 4, 5, 11, 6, 5], 0.04), // purple 10: squashes, the 1 leans and the 0 bulges, stands tall, settles
};

/** symbols whose drawn act plays on a WIN only: the low drawings are the generator's whole redraw (no shipped pixels),
 *  so the swaps rest -> 2 and 7 -> rest change every line; in a win the card pop covers that, on a still board nothing
 *  would. Their settled-board fidget stays the part-layer one (LayeredSymbol mode="idle"). */
export const WIN_ONLY_ACTS: ReadonlySet<string> = new Set(['L1', 'L2', 'L3', 'L4', 'L5']);

/** feature symbols that play the act as they land (config.ts: W wild, S scatter, P prize) */
export const LAND_ACTS: ReadonlySet<string> = new Set(['S', 'W', 'P']);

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
// Kept OUTSIDE the components and keyed to the board cell (the reel's ReelSymbol object): a winning cell is drawn
// by a different component instance (SymbolWrap moves it to the unmasked win layer), and the landing act must carry
// on through land -> static -> win without restarting.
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

// Three things used to cut a landing or win act before its last drawing, each by clearing the acts or covering the cell
// a few tenths of a second after the reels stop (filmed 11-19/20):
//   - the next free spin's reveal, after a free spin that paid nothing (book 11, a Wild cut at drawing 4);
//   - the next round under autoplay or Space-hold (actor.ts onNewGameStart; book 36007 held, a win cut at drawing 6);
//   - the base game's collection, which lifts a copy of every jar (a jar cut at drawing 4).
// Each of them waits this long first. Idle acts do not count: a new round may always interrupt those.
let busyUntil = 0;
/** ms until every landing / win act started so far has shown its last drawing (0 when none is running) */
export const actsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
