/**
 * Hand-drawn symbol acts: which drawing is up, and for how long.
 *
 * Two atlases. symbolFrames/stop_frames (design/build_symbol_stops.py) has what the nine paying symbols do on every stop
 * (hh<code>s01..s36) and when they pay (w01..w34) and now and then on a standing board (d01..d30): 30 drawings a second, each object acting with its own parts, 116
 * dots round the 42 of the symbol. symbolFrames/sym_frames (design/cels/pack_symbol_frames.py) has the resting art
 * (a00) and the feature symbols' idles (i01..i10) and acts of 13 drawings (a01..a13), which they land and pay with.
 *
 *   stop  every landing: touchdown, the top of the leap on the first beat of the music, down again on the second
 *   win   the crescent strikes, half a beat to the payoff, down on the second beat, at rest half a beat later.
 *   act   the feature symbols' landing (S, KILL, VS): the whole act in two beats; the round waits for it.
 *
 * What moves the drawing as one picture (leaps, squash, shakes) is in symbolLandMotion.ts and symbolWinMotion.ts, on
 * the same clock. No imports: the node gates load this file as it is.
 */

/** a drawing's canvas as a multiple of the resting art's (42 dots; the knight on the reel 56) */
const BIG = 72 / 42;
const CAR_CANVAS = 72 / 56;

const FRAME_MS = 1000 / 60;

/** drawing (1..13, 'p1'..'p8' the gems' extra ones), how many 60 fps frames it stays up */
type Step = readonly [drawing: number | string, frames: number];
type Spec = { keys: readonly string[]; holds: readonly number[]; drawings: readonly (number | string)[]; canvas: number };

const spec = (code: string, kind: string, steps: readonly Step[], canvas = BIG): Spec => ({
	keys: steps.map(([drawing]) => (typeof drawing === 'string' ? `hh${code}p0${drawing.slice(1)}` : `hh${code}${kind}${String(drawing).padStart(2, '0')}`)),
	holds: steps.map(([, frames]) => frames),
	drawings: steps.map(([drawing]) => drawing),
	canvas,
});

// ── landings and wins of the nine paying symbols: one drawing every two frames (design/build_symbol_stops.py) ──────
// 2027-01-01: 36 and 34 drawings of their own, with all the motion in them; until then the 13 below, held long
const STOPS = 36;
const WINS = 34;
const IDLES = 30;
/** a stored drawing is 116 dots square round the 42 dots of the symbol */
const WIDE = 116 / 42;
const PAYING = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4'];
const full = (kind: 's' | 'w' | 'd', drawings: readonly number[]): Record<string, Spec> =>
	Object.fromEntries(PAYING.map((code) => [code, spec(code, kind, drawings.map((n): Step => [n, 2]), WIDE)]));
const upTo = (n: number) => Array.from({ length: n }, (_, i) => i + 1);
/** turbo (the reels are down twice as fast): 16 of them, the touchdown, the top of the leap and the landing among them */
const FAST = [2, 3, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 29, 31, 34];

/** the rows do not leap as one: each sets off two frames after the one above it, once all have touched down */
const TOUCHDOWN = 10;
const ROW_FRAMES = 2;
const LAST_ROW = 4;
/** ms on a landing act's clock, `ms` after the reel touched down; `row` 0 at the top */
export const stopClock = (ms: number, row: number, kind: ActKind) => {
	if (kind !== 'stop') return ms;
	const touch = TOUCHDOWN * FRAME_MS;
	return ms < touch ? ms : Math.max(touch, ms - row * ROW_FRAMES * FRAME_MS);
};

// ── the act's 13 drawings on the win's clock: 14 frames up (half a beat), the payoff, down on the second beat (frame 54),
// 14 to settle. The feature symbols pay with these, and the HTML panels show them (htmlActs.ts) ────────────────────
export const WIN_FRAMES = { up: 14, down: 54, all: 68 };
const UP: readonly Step[] = [[1, 2], [2, 2], [3, 2], [4, 2], [5, 2], [6, 2], [7, 2]];
const ACT: Record<string, readonly Step[]> = {
	H1: [...UP, [8, 22], [9, 8], [10, 4], [11, 6], [12, 7], [13, 7]],
	H2: [...UP, [8, 16], [9, 14], [10, 10], [11, 6], [12, 4], [13, 4]],
	H3: [...UP, [8, 22], [9, 8], [10, 5], [11, 5], [12, 8], [13, 6]],
	H4: [...UP, [8, 20], [9, 12], [10, 4], [11, 4], [12, 8], [13, 6]],
	H5: [...UP, [8, 12], [9, 11], [10, 9], [11, 8], [12, 8], [13, 6]],
	L1: [...UP, [8, 4], ['p1', 3], ['p2', 3], ['p3', 3], ['p4', 3], ['p5', 3], ['p6', 3], ['p7', 3], ['p8', 3], [9, 6], [10, 6], [11, 6], [12, 4], [13, 4]],
	L2: [...UP, [8, 4], ['p1', 3], ['p2', 3], ['p3', 3], ['p4', 3], ['p5', 3], ['p6', 3], ['p7', 3], ['p8', 3], [9, 6], [10, 6], [11, 6], [12, 4], [13, 4]],
	L3: [...UP, [8, 4], ['p1', 3], ['p2', 3], ['p3', 3], ['p4', 3], ['p5', 3], ['p6', 3], ['p7', 3], ['p8', 3], [9, 6], [10, 6], [11, 6], [12, 4], [13, 4]],
	L4: [...UP, [8, 4], ['p1', 3], ['p2', 3], ['p3', 3], ['p4', 3], ['p5', 3], ['p6', 3], ['p7', 3], ['p8', 3], [9, 6], [10, 6], [11, 6], [12, 4], [13, 4]],
	S: [...UP, [8, 22], [9, 8], [10, 5], [11, 5], [12, 7], [13, 7]],
	KILL: [...UP, [8, 24], [9, 8], [10, 4], [11, 4], [12, 8], [13, 6]],
	VS: [...UP, [8, 22], [9, 8], [10, 5], [11, 5], [12, 7], [13, 7]],
};

// ── the feature symbols' landing: the payoff on the next beat, over on the one after it ────────────────────────────
const FEATURE: readonly Step[] = [[1, 4], [2, 5], [3, 3], [4, 4], [5, 3], [6, 4], [7, 4], [8, 11], [9, 4], [10, 3], [11, 4], [12, 3], [13, 2]];
const IDLE: readonly Step[] = [[1, 6], [2, 6], [3, 6], [4, 8], [5, 10], [6, 10], [7, 8], [8, 6], [9, 6], [10, 6]];
/** the WILD lettering and the knight on the reel: five touchdown drawings (design/symbol_stop_cels.py) */
const TOUCH: readonly Step[] = [[1, 2], [2, 3], [3, 5], [4, 3], [5, 2]];

const table = (steps: Record<string, readonly Step[]>, kind: string) =>
	Object.fromEntries(Object.entries(steps).map(([code, list]) => [code, spec(code, kind, list)]));

export type ActKind = 'win' | 'act' | 'idle' | 'stop' | 'stopFast';
const touches = { W: spec('W', 'l', TOUCH), CAR: spec('CAR', 'l', TOUCH, CAR_CANVAS) };
export const ACTS: Record<ActKind, Record<string, Spec>> = {
	win: { ...table(ACT, 'a'), ...full('w', upTo(WINS)) },
	act: table({ S: FEATURE, KILL: FEATURE, VS: FEATURE }, 'a'),
	idle: { ...table({ S: IDLE, KILL: IDLE, VS: IDLE }, 'i'), ...full('d', upTo(IDLES)) },
	stop: { ...full('s', upTo(STOPS)), ...touches },
	stopFast: { ...full('s', FAST), ...touches },
};

/** the panels' version of a win: drawings of the 72 dot atlas */
export const PANEL_ACTS = table(ACT, 'a');

/** the symbols with drawn acts (all but the WILD lettering and the knight) */
export const isDrawn = (name: string) => name in ACTS.win;
export const hasStopAct = (name: string) => name in ACTS.stop;
export const stopActKind = (turbo: boolean): ActKind => (turbo ? 'stopFast' : 'stop');

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

/** ms the whole act takes, 0 when the symbol has none */
export const frameActMs = (name: string, kind: ActKind) => sum(ACTS[kind][name]?.holds ?? []) * FRAME_MS;
/** ms into the act at which a drawing comes up (the one after it, if this timing leaves it out) */
export const drawingMs = (name: string, kind: ActKind, drawing: number | string) => {
	const act = ACTS[kind][name];
	if (!act) return 0;
	const at = act.drawings.findIndex((d) => (typeof drawing === 'string' ? d === drawing : typeof d === 'number' && d >= drawing));
	return sum(act.holds, at < 0 ? act.holds.length : at) * FRAME_MS;
};
/** ms until the last row's landing act is over: a win phrase does not hit a cell before (bookEventHandlerMap) */
export const stopActMs = (turbo: boolean) => (turbo ? FAST.length * 2 : STOPS * 2 + LAST_ROW * ROW_FRAMES) * FRAME_MS;

export type FrameActState = { key: string; canvas: number };

/** a drawn symbol at rest (the same picture its acts begin and end on) */
export const restDrawing = (name: string): FrameActState => ({ key: `hh${name}a00`, canvas: BIG });

/** What to draw `ms` into an act, or null when that is the resting art (no act, before it, after it). */
export const frameActAt = (name: string, ms: number, kind: ActKind): FrameActState | null => {
	const act = ACTS[kind][name];
	if (!act || !(ms >= 0)) return null;
	let left = Math.floor(ms / FRAME_MS + 1e-6);
	for (let i = 0; i < act.holds.length; i++) {
		if (left < act.holds[i]) return { key: act.keys[i], canvas: act.canvas };
		left -= act.holds[i];
	}
	return null;
};

// ── landing acts must finish under autoplay / Space-hold (2026-11-20, from Pickle Panic) ──────────────────────
// Logged on front v14 with Space held: the next round starts the moment the last one ends and its reels blur at
// once (no wind-up), which drops a landing act (SymbolSprite) after 0.1-0.4 s: 3 Scatters, 2 Wilds and a FIRE in
// three rounds. SymbolSprite reports each landing act here; actor.ts onNewGameStart waits `landActsRemainingMs()`
// (at most one act) when the round was not started by a press.
let busyUntil = 0;
/** 12-19 only these landings hold up what comes next; the ordinary ones (up to 1.35 s) play on under it */
const BLOCKING_LANDINGS = new Set(['S', 'VS', 'KILL', 'W', 'CAR']);
export const noteLandAct = (name: string, now: number, kind: ActKind) => {
	if (BLOCKING_LANDINGS.has(name)) busyUntil = Math.max(busyUntil, now + frameActMs(name, kind));
};
/** ms until every landing act reported so far has shown its last drawing (0 when none is running) */
export const landActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
