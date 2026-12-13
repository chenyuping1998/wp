/**
 * Hand-drawn frame acts (house rule C1b): a symbol whose DRAWING changes, not just its transform.
 *
 * symbolIdleMotion.ts and symbolMotion.ts move a symbol as one picture: it can lift, swell and lean, but the
 * stiletto cannot turn and the choker cannot rise out of its box. A frame act swaps the symbol's texture through six
 * extra drawings (2..7 of eight; 1 and 8 are the resting art itself) on a fixed timing table, then gives the
 * resting art back.
 *
 * Each drawing is the WHOLE tile (tier plate, carved frame, the subject's shadow, the subject; for S the stone
 * and the SCATTER ribbon) with exactly the geometry of the shipped symbol file, so a swap is one texture for
 * another on the same sprite: nothing of the resting subject can show behind a drawing, and the frame and
 * ribbon never move. Built by new-games/fishnet-fatale/art/2026-12-13-batch1/tools/build_acts.py --game.
 *
 * Used for one-shot beats only — the settled board's signature act (symbolIdleMotion.ts), the start of a win,
 * and the Scatter landing — never as a loop: redrawn frames differ by a hair in every line and a slow
 * loop shows that as boiling.
 *
 * Method: wp/.claude/skills/game-reskin/references/frame-animation.md 「圖騰也可以用」.
 */

const FRAME_MS = 1000 / 60;

type Spec = {
	/** texture keys of drawings 2..7 (game/assets.ts) */
	keys: readonly string[];
	/** 60 fps frames each drawing is held: slow in, fast through, hold the peak */
	holds: readonly number[];
	/** index into `holds` of the peak drawing (drawing 5): the code-side pop lands on it */
	peak: number;
};
const six = (prefix: string) => [2, 3, 4, 5, 6, 7].map((n) => `${prefix}f${n}`);
const HOLDS = [5, 4, 5, 12, 6, 6] as const;

export const FRAME_ACTS: Record<string, Spec> = {
	// Fishnet Fatale (12-13, art/2026-12-13-batch1 tools/build_acts.py; picks in 收圖紀錄.md)
	// rhinestone stiletto: swivels on its toe tip to a front three-quarter view, heel high, and turns back
	H1: { keys: six('mgH1'), holds: HOLDS, peak: 3 },
	// diamond choker: the velvet box's lid opens, the choker rises above it, the pendant swings, it settles back
	H2: { keys: six('mgH2'), holds: HOLDS, peak: 3 },
	// perfume atomizer: the bulb is squeezed flat, the tassel swings out, the perfume ripples, the bulb refills
	H3: { keys: six('mgH3'), holds: HOLDS, peak: 3 },
	// stage spotlight: the lamp head swivels to face the viewer (drawing 5: the lens as a full circle) and back
	H4: { keys: six('mgH4'), holds: HOLDS, peak: 3 },
	// neon starburst: the points stretch out and the centre star turns a tenth (drawing 5 is the open look,
	// s_open); the ribbon, its SCATTER word and the points behind it are the still's own pixels in every drawing
	S: { keys: six('mgS'), holds: HOLDS, peak: 3 },
};

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

export const hasFrameAct = (name: string) => name in FRAME_ACTS;
/** ms the act takes at its own pace */
export const frameActMs = (name: string) => (FRAME_ACTS[name] ? sum(FRAME_ACTS[name].holds) * FRAME_MS : 0);
/** ms into the act at which the peak drawing comes up */
export const frameActPeakMs = (name: string) => (FRAME_ACTS[name] ? sum(FRAME_ACTS[name].holds, FRAME_ACTS[name].peak) * FRAME_MS : 0);
/** exponential fall-off after the peak, 0 before it and outside the act: the shape of the code-side pop */
export const frameActHit = (name: string, ms: number, decayMs = 117) => {
	const since = ms - frameActPeakMs(name);
	return ms >= 0 && since >= 0 ? Math.exp(-since / decayMs) : 0;
};

/**
 * The texture key to draw `ms` into a symbol's act, or null when the symbol's own art should be drawn (no act
 * for this symbol, before it, after it). `pace` > 1 plays it faster (a turbo win mark is shorter than the act);
 * every drawing keeps at least one frame.
 */
export const frameActKey = (name: string, ms: number, pace = 1): string | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return null;
	const own = sum(spec.holds);
	// squeezed (pace > 1): the act is `total` frames long and each frame shows the drawing its share of the
	// timing table falls in; at pace 1 this is exactly the table
	const total = pace > 1 ? Math.max(spec.holds.length, Math.round(own / pace)) : own;
	const f = Math.floor(ms / FRAME_MS + 1e-6);
	if (f >= total) return null;
	const at = pace > 1 ? Math.min(own - 1, Math.floor(((f + 0.5) / total) * own)) : f;
	let acc = 0;
	for (let i = 0; i < spec.holds.length; i++) {
		acc += spec.holds[i];
		if (at < acc) return spec.keys[i];
	}
	return null;
};

/** how much faster than its own pace an act must run to finish inside `windowMs` (1 when it fits) */
export const frameActPace = (name: string, windowMs: number) => {
	const ms = frameActMs(name);
	return ms > 0 && windowMs > 0 && windowMs < ms ? ms / windowMs : 1;
};

/**
 * Acts in flight, per reel symbol (the RawSymbol object is the same while a cell goes land → static → win).
 * The sun stone's landing act is still running when its trigger win can start: the win continues that act
 * instead of cutting back to drawing 2 (see SymbolWinAnim).
 */
const running = new WeakMap<object, number>();
export const noteFrameActStart = (symbol: object, startedAt: number) => running.set(symbol, startedAt);
export const clearFrameAct = (symbol: object) => running.delete(symbol);
/** when the act on this symbol started, if it is still running at `now` */
export const frameActRunningSince = (symbol: object, name: string, now: number): number | null => {
	const at = running.get(symbol);
	return at !== undefined && now - at >= 0 && now - at < frameActMs(name) ? at : null;
};
