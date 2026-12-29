/**
 * Hand-drawn frame acts (house rule C1b): a symbol whose DRAWING changes, not just its transform.
 *
 * symbolIdleMotion.ts and symbolWinMotion.ts move a card as one picture: it can rock, lift and swell, but the ace
 * cannot laugh and the setter cannot toss her ball. A frame act plays six extra drawings (2..7 of eight; 1 and 8
 * are the resting art itself) on a fixed timing table, then gives the resting art back. Ported 12-17 from the
 * frame acts of a sibling app, with one change in how a drawing is shipped (symbolFramesData.ts):
 *
 *  - 'over' (H1-H4 and the four gilded WILDs): the cards are opaque paintings, so a drawing ships only the part
 *    of the card that moves (transparent everywhere else) and is drawn ON TOP of the symbol's own art, which
 *    stays. The still part is then the symbol's own PNG at every frame: a whole tile compressed lossy shifted the
 *    WILD word's edges by up to 35 levels at the swap, and lossless whole tiles were 14 MB for the set.
 *  - 'swap' (the Scatter): its points pull in past the still's in the later drawings, which a drawing on top
 *    cannot erase, so it ships whole tiles that replace its art, drawn SCALE x the symbol size (the still centred
 *    on that bigger canvas: the points stretch 1.2x past a still that already fills its square).
 *
 * Built by new-games/tan-lines/art/2026-12-17-batch1/tools/build_acts_F.py --game (registration, compose and the
 * texture registry in assets.ts). Used for one-shot beats only — the settled board's signature act
 * (SymbolSprite, on the idle clock's act window), the start of a win (SymbolWinAnim) and the Scatter landing —
 * never as a loop: redrawn frames differ by a hair in every line and a loop shows that as boiling.
 */
import { SYMBOL_FRAME_SETS } from './symbolFramesData';
import { FLOW_WARP_SYMBOLS } from './flowWarpSymbols';
import { warpAt, warpPair, type Warp } from './flowWarp';

const FRAME_MS = 1000 / 60;

type Stem = keyof typeof SYMBOL_FRAME_SETS;
type Spec = {
	/** texture keys of drawings 2..7 (game/assets.ts) */
	keys: readonly string[];
	/** 60 fps frames each drawing is held: the peak of each act is held longest */
	holds: readonly number[];
	mode: 'over' | 'swap';
	scale: number;
	stem: Stem;
	/** the whole act on its clock: the resting art leaning in (LEAD), the drawings, the resting art settling (TAIL) */
	timeline: readonly number[];
};
/**
 * 12-24 flow warp (game/flowWarp.ts): the act no longer cuts from the resting art to drawing 2 on its first frame. The
 * resting art bends toward drawing 2 for LEAD frames, every drawing bends toward the next for up to TRAVEL frames at
 * each end of its hold, and after the last drawing the resting art relaxes into itself over TAIL frames.
 */
const LEAD = 3;
const TAIL = 4;
const TRAVEL = 4;
/**
 * Drawings left out of an act (12-22, review "low quality assets"): h1 5 has a ghost line beside her arm, h4 5 broken
 * edges along the bottom, w_h2 3 and 4 an arm cut off by a soft rectangle, w_h4 4 a stripe above the WILD plate. The
 * drawing before takes over the missing one's time, so the act keeps its length.
 */
const LEFT_OUT: Partial<Record<Stem, readonly number[]>> = { h1: [5], h4: [5], w_h2: [3, 4], w_h4: [4] };
/**
 * Acts whose drawings are not simply played 2..7 (12-28). The Scatter's 4 -> 5 threw the lifebuoy back 35 degrees and
 * flipped the canopy in one frame, by far the act's biggest cut (96 against 61 now): the gust now dies back through 3
 * and 2 first. Its table has one hold per entry here.
 */
const PLAYED: Partial<Record<Stem, readonly number[]>> = { s: [2, 3, 4, 3, 2, 5, 6, 7] };
const spec = (stem: Stem, table: readonly number[]): Spec => {
	const set = SYMBOL_FRAME_SETS[stem];
	const played = PLAYED[stem] ?? Array.from({ length: set.frames }, (_, i) => i + 2);
	if (table.length !== played.length) throw new Error(`${stem}: ${table.length} holds for ${played.length} drawings`);
	const keys: string[] = [];
	const holds: number[] = [];
	played.forEach((drawing, i) => {
		if (LEFT_OUT[stem]?.includes(drawing) && holds.length) holds[holds.length - 1] += table[i];
		else {
			keys.push(`tlAct_${stem}_f${drawing}`);
			holds.push(table[i]);
		}
	});
	const flow = FLOW_WARP_SYMBOLS[stem];
	if (flow.pairs.length !== keys.length + 1 || flow.frames.some((f, i) => `tlAct_${stem}_f${f}` !== keys[i]))
		throw new Error(`flowWarpSymbols.ts is not built for ${stem}'s drawings: rerun flow_mesh.py symbols --game`);
	return {
		keys,
		holds,
		mode: set.mode,
		scale: set.scale,
		stem,
		timeline: [LEAD, ...holds, TAIL],
	};
};

// Timing per act (art/2026-12-17-batch1, batch F). Index 2 is drawing 4, index 3 drawing 5.
// the ace: her head tips back into a laugh (drawing 4), a wink on the way down (5)
const ACE = [5, 5, 12, 7, 5, 5] as const;
// the setter: the ball leaves her shoulder (2-3), hangs at the top of the toss (4), drops back (5-7)
const SETTER = [4, 4, 11, 4, 5, 5] as const;
// the redhead and the brunette: the hair swings out (3-5) with a wink at its widest (4-5)
const SWING = [5, 5, 8, 8, 6, 5] as const;
// the Scatter: the starburst's points stretch out (3-4), the canopy ripples and the lifebuoy swings, back through 3 and
// 2 (PLAYED), past the middle (5-6) and still (7)
const BURST = [4, 4, 8, 3, 3, 3, 4, 5] as const;

/** by the symbol's texture key, so each WILD plays its own person's act */
export const FRAME_ACTS: Record<string, Spec> = {
	hmH1: spec('h1', ACE),
	hmH2: spec('h2', SETTER),
	hmH3: spec('h3', SWING),
	hmH4: spec('h4', SWING),
	hmW: spec('w_h1', ACE),
	waWH1: spec('w_h1', ACE),
	waWH2: spec('w_h2', SETTER),
	waWH3: spec('w_h3', SWING),
	waWH4: spec('w_h4', SWING),
	hmS: spec('s', BURST),
};

const sum = (a: readonly number[]) => a.reduce((x, y) => x + y, 0);

export const hasFrameAct = (assetKey: string) => assetKey in FRAME_ACTS;
/** ms the act takes at its own pace */
export const frameActMs = (assetKey: string) => (FRAME_ACTS[assetKey] ? sum(FRAME_ACTS[assetKey].timeline) * FRAME_MS : 0);

/**
 * A swap between two drawings is a CUT: only one drawing is ever on screen. `alpha` is always 1 and `under` always null;
 * they are what is left of a blended swap (12-20: the next drawing faded in over the one before across 4 frames),
 * withdrawn 12-21 because for those frames both drawings showed (two balls, two faces). What makes the cut small is
 * `warp`: the drawing on show is bent toward its neighbour (game/flowWarp.ts).
 *
 * `key` null: the symbol's own resting art is on show, bent by `warp` (the act's lead-in and its settle).
 */
export type FrameActDraw = {
	key: string | null;
	mode: 'over' | 'swap';
	scale: number;
	alpha: number;
	under: { key: string; alpha: number } | null;
	warp: Warp | null;
};

/**
 * The drawing to show `ms` into a symbol's act, or null when only its own art should be drawn (no act for this
 * symbol, before it, after it). `pace` > 1 plays it faster (a turbo win shorter than the act); every drawing keeps
 * at least one frame.
 */
export const frameActAt = (assetKey: string, ms: number | undefined, pace = 1): FrameActDraw | null => {
	const s = FRAME_ACTS[assetKey];
	if (!s || ms === undefined || !(ms >= 0)) return null;
	const own = sum(s.timeline);
	const total = pace > 1 ? Math.max(s.timeline.length, Math.round(own / pace)) : own;
	const exact = ms / FRAME_MS;
	const f = Math.floor(exact + 1e-6);
	if (f >= total) return null;
	// position on the act's own clock, in 60 fps frames
	const at = pace > 1 ? Math.min(own - 1e-3, (exact / total) * own) : exact;
	const w = warpAt(s.timeline, at, TRAVEL);
	const last = s.timeline.length - 1;
	const flow = FLOW_WARP_SYMBOLS[s.stem];
	const sizeOf = (i: number): [number, number] => (i === 0 || i === last ? [flow.rest, flow.rest] : [flow.size, flow.size]);
	let warp: Warp | null = null;
	if (w.pair >= 0 && w.amount > 1e-3) {
		const pair = warpPair(flow.pairs[w.pair], sizeOf(w.pair), sizeOf(w.pair + 1));
		warp = { grid: w.side === 'fwd' ? pair.fwd : pair.back, amount: w.amount };
	}
	const key = w.index === 0 || w.index === last ? null : s.keys[w.index - 1];
	return { key, mode: s.mode, scale: s.scale, alpha: 1, under: null, warp };
};

/**
 * Acts in flight, per board cell. The Scatter's landing act can still be running when its trigger win starts: the
 * win continues that act instead of cutting back to drawing 2 (SymbolWinAnim).
 */
const running = new Map<string, { key: string; at: number }>();
const cellId = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;
export const noteFrameActStart = (cell: { reel: number; row: number }, assetKey: string, at: number) =>
	running.set(cellId(cell), { key: assetKey, at });
export const clearFrameAct = (cell: { reel: number; row: number }) => running.delete(cellId(cell));
/** when this cell's act started, if the same symbol's act is still running at `now` */
export const frameActRunningSince = (cell: { reel: number; row: number } | undefined, assetKey: string, now: number) => {
	const r = cell ? running.get(cellId(cell)) : undefined;
	return r && r.key === assetKey && now - r.at >= 0 && now - r.at < frameActMs(assetKey) ? r.at : null;
};

/** how much faster than its own pace an act must run to finish inside `windowMs` (1 when it fits) */
export const frameActPace = (assetKey: string, windowMs: number) => {
	const ms = frameActMs(assetKey);
	return ms > 0 && windowMs > 0 && windowMs < ms ? ms / windowMs : 1;
};
