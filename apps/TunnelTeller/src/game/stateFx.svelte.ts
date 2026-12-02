import type { Position } from './types';

/**
 * What the presentation is drawing right now. The book-event handlers own the
 * clock: they put a beat here with its start time (performance.now()), wait the
 * beat's length from refTiming.ts, and take it down. Components only draw what
 * is here at the current frame, so a component that is missing or slow can
 * never hold a round up, and every beat's length is the number in refTiming.
 */
export type Space = 'base' | 'bonus';
export type Point = { x: number; y: number };

/** a sprite travelling from one point to another (coins into a sack, a key to its rock...) */
export type Fly = {
	id: number;
	space: Space;
	key: string;
	label?: string;
	from: Point;
	to: Point;
	/** ms timestamps */
	start: number;
	end: number;
	size: number;
	arc?: number;
};
export type Burst = { id: number; space: Space; at: Point; start: number; end: number; size: number };
export type WinLineDatum = {
	lineIndex: number;
	symbol: string;
	kind: number;
	win: number;
	multiplier: number;
	positions: Position[];
};
/**
 * A beat the presentation hands the cast (Cast.svelte maps each to a clip).
 *   miner (base game):  strike   the ores turn            -> react_small } at most one react_small a hand
 *                       nod      an ordinary win           -> react_small } (11-28 books: 16.6% / 29.0% of hands)
 *                       light_fuse  two dynamite topped up -> gaze; its `throw` lands on `throwAt`,
 *                                the moment the spark leaves his fuse
 *                       shrug    two dynamite, no third    -> gaze_dud
 *                       trigger  three dynamite (the glow) -> win_big -> loop -> win_big_end by `end`
 *                       panel    the BONUS GAME panel      -> nothing (the trigger just celebrated)
 *                       big_win  a big win (winLevel 2+)   -> win_big -> loop -> win_big_end by `end`
 *   teller (BONUS):     arrive   her cell lands            -> nothing (in the books her first collect
 *                                follows straight away, and that one points)
 *                       collect  a collect round           -> gaze; `throw` on `throwAt`, the coins leave
 *                       stamp    a sack shows its value / a vault opens -> react_small
 *                       panel    the settlement panel      -> react_small unless a big win plays
 *                       big_win  the BONUS ends on a big win -> win_big -> loop -> win_big_end by `end`
 */
export type CastActName = 'strike' | 'nod' | 'light_fuse' | 'shrug' | 'trigger' | 'panel' | 'big_win' | 'arrive' | 'collect' | 'stamp';
export type CastAct = { act: CastActName; start: number; end: number; throwAt?: number };
/** what the live figures offer the handlers (set by Cast.svelte while a figure is on screen) */
export const castHooks: { fuseTip: (() => Point | null) | null } = { fuseTip: null };

export const fx = $state({
	flies: [] as Fly[],
	bursts: [] as Burst[],
	/** the spark comet (two dynamite topped up to three) */
	spark: null as null | { from: Point; to: Point; start: number; end: number },
	/** the dynamite popping into the spark's cell */
	pop: null as null | { reel: number; row: number; start: number },
	/** base-game win lines on show */
	lines: null as null | { wins: WinLineDatum[]; start: number },
	/** the ore prize said on the board */
	orePrize: null as null | { amount: number; positions: Position[]; start: number },
	/** the round's win figure under the lines (an ordinary win) */
	winAmount: null as null | { amount: number; start: number },
	/** the big-win screen: count from zero through each tier */
	bigWin: null as null | { amount: number; level: number; start: number; fromFlash?: boolean },
	/** CONGRATULATIONS panels */
	panel: null as null | { kind: 'entry' | 'settlement'; amount?: number; start: number; outAt: number | null },
	transition: null as null | { dir: 'toBonus' | 'toBase'; start: number; total: number; switchAt: number },
	/** short text banner over the board (MAX WIN) */
	banner: null as null | { text: string; start: number; end: number },
	/** the screen-wide white as a BONUS ends: rises start -> end, then hands over to the big
	 *  win's own flash, or fades by itself (fadeOut) */
	flash: null as null | { start: number; end: number; fadeOut?: boolean },
	/** the lower grid's open cells spinning with the upper row; each column stops at stops[col] */
	bonusSpin: null as null | { start: number; stops: number[]; cells: string[] },
	/** an upper icon giving its multiplier down to a coin: it swells from `start` */
	giving: [] as { col: number; start: number }[],
	dimAt: 0,
	spentUpper: [] as number[],
	potBeat: null as null | { reel: number; row: number; start: number; phase: 'show' | 'collect' | 'drop'; steps: { at: number; value: number }[]; total: number },
	/** the BONUS upper row moving: out to the left, then in from the right */
	upperSlide: null as null | { phase: 'out' | 'in'; start: number; end: number },
	cast: { basegame: null as CastAct | null, freegame: null as CastAct | null },
});

let nextId = 1;
export const fxId = () => nextId++;

/** drop finished flies and bursts so a 76-round BONUS does not accumulate them */
export const pruneFx = (now = performance.now()) => {
	if (fx.flies.some((f) => f.end < now)) fx.flies = fx.flies.filter((f) => f.end >= now);
	if (fx.bursts.some((b) => b.end < now)) fx.bursts = fx.bursts.filter((b) => b.end >= now);
};

export const clearFx = () => {
	fx.flies = [];
	fx.bursts = [];
	fx.spark = null;
	fx.pop = null;
	fx.lines = null;
	fx.orePrize = null;
	fx.winAmount = null;
	fx.banner = null;
	fx.flash = null;
	fx.upperSlide = null;
	fx.bonusSpin = null;
	fx.giving = [];
	fx.potBeat = null;
	fx.spentUpper = [];
	fx.dimAt = 0;
};

// ── the panel's START / BACK button ────────────────────────────────────────
let skipPanel: (() => void) | null = null;
/** true while the panel's button can cut the wait short */
export const panelButton = $state({ live: false });
/** resolves after `seconds`, or at once when the player presses the panel's button */
export const panelWait = (seconds: number) =>
	new Promise<void>((resolve) => {
		const timer = setTimeout(done, seconds * 1000);
		function done() {
			clearTimeout(timer);
			skipPanel = null;
			panelButton.live = false;
			resolve();
		}
		skipPanel = done;
		panelButton.live = true;
	});
export const pressPanelButton = () => skipPanel?.();
