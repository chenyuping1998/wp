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
	/** knocked off (the card hook's old symbol): turns `spin` radians, ends at `endScale` of its size, fading out */
	spin?: number;
	endScale?: number;
	/** set free small (the cork at the bottle's mouth): starts at this share of `size` */
	startScale?: number;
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
 * A beat the presentation hands the cast (Cast.svelte maps each to a clip). Yacht Party 2026-12-05: the
 * approved motion table (new-games/yacht-party/art/2026-12-04-cast-full/需求單.md), nothing else:
 *   host (base game)   nod      a line win: tips his hat (react_small, once a hand)
 *                      card     the card hook: throws the card (gaze; `throwAt` = the card leaves his fingers)
 *                      trigger  three scatters: throws a card at them (gaze from its start, `onRelease`)
 *                      shrug    a pair with no third (gaze_dud)
 *                      big_win  a base big win (win_big -> loop -> end)
 *                      panel    the entry panel (nothing: the trigger's throw already played)
 *   captain (features) level_up a level up x2 / x3 / x10: opens the champagne (gaze from its start; `onRelease`
 *                               = the cork pops)
 *                      nod      the collect done, the fireworks, a booth filled (react_small)
 *                      shrug    a champagne tower topples (gaze_dud)
 *                      panel    the settlement panel: raises her cap (win_big -> loop) until the panel leaves
 * `onRelease(from)`: called as the prop leaves the hand (the drawing's release point, castDrawnData `release`),
 * `from` in the base board's units, null when the figure could not play the throw (a big win under way).
 */
export type CastActName = 'nod' | 'card' | 'trigger' | 'shrug' | 'big_win' | 'panel' | 'level_up';
/** where the prop leaves the hand; `size` (board units across) and `turn` (radians) as it was held, where the rig knows them */
export type Release = Point & { size?: number; turn?: number };
export type CastAct = { act: CastActName; start: number; end: number; throwAt?: number; onRelease?: (from: Release | null) => void };
/** what the live figures offer the handlers (set by Cast.svelte while a figure is on screen) */
export const castHooks: {
	/** the release point of the drawing the figure shows now, base board units; null unless it is throwing */
	releaseOnBoard: (() => Release | null) | null;
	/** seconds from the start of the figure's throw (gaze) to the prop leaving the hand */
	releaseDelay: number | null;
} = { releaseOnBoard: null, releaseDelay: null };
/**
 * A prop let go by a whole figure (12-29): `at` when it was let go, `out` once the flying one is on the stage (FxLayer).
 * The one in the hand goes at that very draw, so there is always exactly one, whichever of the frame's callbacks runs first.
 */
export const handOff = { at: 0, out: false };

export const fx = $state({
	flies: [] as Fly[],
	bursts: [] as Burst[],
	/** the card hook's flight (a pair topped up to three) */
	spark: null as null | { from: Release; to: Point; start: number; end: number },
	/** the scatter popping into the card hook's cell */
	pop: null as null | { reel: number; row: number; start: number },
	/** scatter respin: the cells that spin again ("reel,row") and when each stops; the held
	 *  scatters stay. `moves`: the pairs sliding one row down first. */
	respin: null as null | { cells: string[]; start: number; stops: Record<string, number>; moves: { reel: number; row: number; toRow: number; symbol: string }[]; moveStart: number; moveEnd: number },
	/** the FREE GAME's balloon pick: `picks` pop in order (auto-picked; a tap only hurries it) */
	balloons: null as null | { count: number; start: number; picks: { slot: number; prize: string; at: number }[]; doneAt?: number; countdownEnd?: number },
	/** a FREE GAME special: the reel-in, the spotlight or the fireworks show, cells it changes. The reel-in's reel
	 *  spins from `spinAt` (before it: the omen, its frame lit and the line dropping in) */
	special: null as null | { kind: 'reelIn' | 'spotlight' | 'fireworks'; reel?: number; cells: { reel: number; row: number; at: number; multiplier?: number }[]; start: number; end: number; spinAt?: number },
	/** the trigger's scatters changing (SPEC §2.2): each cell turns edge-on at `at` - flip / 2; from `at` a love letter
	 *  comes back as a balloon (FREE), an invitation turns on once round as itself over `turn`, growing, and comes
	 *  square in a gold burst (BONUS); the invitations fly to the board's middle from `flyAt`, the balloons float off
	 *  from `riseAt` (the balloon pick opening). The scatters stay hidden until it is cleared. */
	morph: null as null | { kind: 'FREE' | 'BONUS'; cells: { reel: number; row: number; at: number }[]; flip: number; turn: number; flyAt: number; fly: number; riseAt?: number },
	/** the respin track (a hand with scatterRespin): the cells the pairs will drop into, framed, and the row lamps
	 *  on the housing's left rope. `row`: the row the deciding scatter stands on (lamps above it off, it white,
	 *  below it gold); `closedAt`: no drop left (frames gone, lamps all off); `fadeAt`: the hand is over */
	respinTrack: null as null | { row: number; frames: { reel: number; row: number }[]; start: number; at: number; closedAt?: number; fadeAt?: number },
	/** a FREE GAME spin ending with a tier-3 / tier-4 guest and no collect: those cells held in a pool of light over
	 *  the dimmed board; their plaques drift up and fade (and stay off until the next spin) */
	plaqueMiss: null as null | { cells: { reel: number; row: number; multiplier: number; tier: number }[]; start: number; hold: number; float: number },
	/** a BONUS column filling its booth: that column and its booth lit, the rest dimmed, from start to end */
	boothLit: null as null | { reel: number; start: number; end: number },
	/** a screen shake that is not a big win's (the x10 level stamp), px at 1440 wide */
	shake: null as null | { start: number; seconds: number; px: number },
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
	/** the BONUS seats spinning for a round: every seat stops at stops[col]. `late`: the columns with two seated,
	 *  their empty seat framed in gold and their booth lit, stopping last (stops[col] already says when); `filled`:
	 *  a guest sits down there this round (else the frame fades out from the stop) */
	bonusSpin: null as null | { start: number; stops: number[]; cells: string[]; late?: { col: number; row: number; filled: boolean }[] },
	cast: { basegame: null as CastAct | null, freegame: null as CastAct | null },
	/** the crouch while the reels run (12-14, Stone: 「轉輪時人物也要有蓄力動態像相撲猴」; Sumo's 'ready'): when this
	 *  scene's reels started (performance.now()), 0 once the last one has landed. Every hand, round and spin has it (the
	 *  12-13 rule, v12 rejected "Poor animations": every hand gets a move from the cast); it took the place of the hat
	 *  tip there. Cast.svelte: down (ready_in -> ready) from rest, up (ready_up) as it ends */
	charge: { basegame: 0, freegame: 0 },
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
	fx.morph = null;
	fx.boothLit = null;
	fx.shake = null;
	fx.respinTrack = null;
	fx.plaqueMiss = null;
};

// ── the panel's START / BACK button ────────────────────────────────────────
let skipPanel: (() => void) | null = null;
/** true while the panel's button can cut the wait short */
/** when the BONUS's heartbeat loop last started (performance.now(), Sound.svelte): the coral RESPINS plate beats in
 *  phase with it (BonusBoard.svelte) */
export const heartbeatClock = $state({ at: 0 });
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
