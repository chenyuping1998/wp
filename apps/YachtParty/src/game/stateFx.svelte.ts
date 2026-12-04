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

/** a sprite travelling from one point to another (guests to the hosts, a seat to its booth...) */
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
 * A beat the presentation hands the cast (Cast.svelte maps each to a clip). GREYBOX: the
 * figures on screen are the source app's, greyed, until this game's two characters
 * arrive; the beat names stay so the clips map 1:1 when they do.
 *   base game:  strike  a respin / the card hook lands   nod     an ordinary win
 *               light_fuse  the card hook flies            shrug   a pair with no third
 *               trigger three scatters (the glow)          panel   the entry panel
 *               big_win a big win (winLevel 2+)
 *   features:   arrive  a feature starts                   collect the hosts collect
 *               stamp   a level up / a booth fills         panel   the settlement panel
 */
export type CastActName = 'strike' | 'nod' | 'light_fuse' | 'shrug' | 'trigger' | 'panel' | 'big_win' | 'arrive' | 'collect' | 'stamp';
export type CastAct = { act: CastActName; start: number; end: number; throwAt?: number };
/** what the live figures offer the handlers (set by Cast.svelte while a figure is on screen) */
export const castHooks: { fuseTip: (() => Point | null) | null } = { fuseTip: null };

export const fx = $state({
	flies: [] as Fly[],
	bursts: [] as Burst[],
	/** the card hook's flight (a pair topped up to three) */
	spark: null as null | { from: Point; to: Point; start: number; end: number },
	/** the scatter popping into the card hook's cell */
	pop: null as null | { reel: number; row: number; start: number },
	/** scatter respin: the cells that spin again ("reel,row") and when each stops; the held
	 *  scatters stay. `moves`: the pairs sliding one row down first. */
	respin: null as null | { cells: string[]; start: number; stops: Record<string, number>; moves: { reel: number; row: number; toRow: number; symbol: string }[]; moveStart: number; moveEnd: number },
	/** the FREE GAME's balloon pick: `picks` pop in order (auto-picked; a tap only hurries it) */
	balloons: null as null | { count: number; start: number; picks: { slot: number; prize: string; at: number }[]; doneAt?: number },
	/** a FREE GAME special: the reel-in, the spotlight or the fireworks show, cells it changes */
	special: null as null | { kind: 'reelIn' | 'spotlight' | 'fireworks'; reel?: number; cells: { reel: number; row: number; at: number; multiplier?: number }[]; start: number; end: number },
	/** the hosts' collect: the running figure under the board ("Σ × level × hosts") */
	collect: null as null | { sum: number; guests: number; level: number; hosts: number; win: number; start: number; doneAt: number; hold: { at: number; reel: number; row: number } | null },
	/** the champagne tower on a BONUS column */
	tower: null as null | { reel: number; success: boolean; start: number },
	/** base-game win lines on show */
	lines: null as null | { wins: WinLineDatum[]; start: number },
	/** the hosts' collect said on the board (amount and the cells) */
	cellPrize: null as null | { amount: number; positions: Position[]; start: number },
	/** the round's win figure under the lines (an ordinary win) */
	winAmount: null as null | { amount: number; start: number },
	/** the big-win screen: count from zero through each tier. `skippedAt`: the player's tap / Space
	 *  jumped the count to the final figure and the last tier's plate (winLevelMap bigWinClock) */
	bigWin: null as null | { amount: number; level: number; start: number; fromFlash?: boolean; skippedAt?: number },
	/** the housing taking a hit (impact.ts kick): the base housing or the BONUS board moves down and back */
	kick: null as null | { start: number; strength: number },
	/** grit and dust off a reel's floor as it lands (base board units; ReelDust.svelte) */
	dust: [] as { id: number; reel: number; start: number; size: number }[],
	/** the reveal after the loading screen's START (EntryReveal.svelte, impact.ts ENTRY) */
	entry: null as null | { start: number },
	/** CONGRATULATIONS panels */
	panel: null as null | { kind: 'entry' | 'settlement'; feature: 'FREE' | 'BONUS'; amount?: number; spins?: number; level?: number; start: number; outAt: number | null },
	transition: null as null | { dir: 'toBonus' | 'toBase'; start: number; total: number; switchAt: number },
	/** short text banner over the board (MAX WIN) */
	banner: null as null | { text: string; start: number; end: number },
	/** the screen-wide white as a BONUS ends: rises start -> end, then hands over to the big
	 *  win's own flash, or fades by itself (fadeOut) */
	flash: null as null | { start: number; end: number; fadeOut?: boolean },
	/** the BONUS seats spinning for a round: every seat stops at stops[col] */
	bonusSpin: null as null | { start: number; stops: number[]; cells: string[] },
	cast: { basegame: null as CastAct | null, freegame: null as CastAct | null },
});

let nextId = 1;
export const fxId = () => nextId++;

/** drop finished flies and bursts so a long BONUS does not accumulate them */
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
	fx.cellPrize = null;
	fx.winAmount = null;
	fx.banner = null;
	fx.flash = null;
	fx.bonusSpin = null;
	fx.respin = null;
	fx.balloons = null;
	fx.special = null;
	fx.collect = null;
	fx.tower = null;
	fx.dust = [];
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

// ── tap / Space skips the big-win count (bookEventHandlerMap bigWin owns it) ──
let skipBigWin: (() => void) | null = null;
/** true while the big-win count can still be cut short (once per screen; not in its hold or end) */
export const bigWinSkip = $state({ live: false });
export const setBigWinSkip = (skip: (() => void) | null) => {
	skipBigWin = skip;
	bigWinSkip.live = !!skip;
};
export const pressBigWinSkip = () => skipBigWin?.();

// ── the balloon pick: a tap pops a balloon now; with no tap they pop by themselves ──
let tapBalloon: ((slot: number) => void) | null = null;
/** true while a tap on a balloon is taken */
export const balloonButton = $state({ live: false });
/** resolves with the tapped slot, or null when `seconds` run out first */
export const balloonWait = (seconds: number) =>
	new Promise<number | null>((resolve) => {
		const timer = setTimeout(() => done(null), seconds * 1000);
		function done(slot: number | null) {
			clearTimeout(timer);
			tapBalloon = null;
			balloonButton.live = false;
			resolve(slot);
		}
		tapBalloon = done;
		balloonButton.live = true;
	});
export const pressBalloon = (slot: number) => tapBalloon?.(slot);
