import { spraySpinTier } from 'utils-slots';
import _ from 'lodash';
import type { Tween } from 'svelte/motion';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForSpinning } from 'utils-slots';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { uiTheme } from 'components-ui-pixi';
import { barBoost } from '../components/ui/mummyBarGeometry';

import type { GameType, RawSymbol, SymbolState } from './types';
import { stateLayoutDerived } from './stateLayout';
import { winLevelMap } from './winLevelMap';
import { eventEmitter } from './eventEmitter';
import { createReelBeat } from './reelBeat';
import { boardThud } from './boardThud.svelte';
import { rowDown } from './rowDown';
import {
	FRAME_INK_W,
	FRAME_INK_H,
	SYMBOL_SIZE,
	BOARD_ART_DOT,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
	SPIN_OPTIONS_FAST,
	INITIAL_SYMBOL_STATE,
	SCATTER_LAND_SOUND_MAP,
} from './constants';

// ── the reels' rhythm (12-25, reelBeat.ts) ────────────────────────────────
const LAST_REEL = BOARD_DIMENSIONS.x - 1;
const reelBeat = createReelBeat(SYMBOL_SIZE, BOARD_DIMENSIONS.x);
const spinLevel = () => spraySpinTier(stateBet.isTurbo, stateBet.turboLevel);
/** which strips are already running when their result comes in (the pre-spin at the press) */
const running = new Set<number>();

/** A reel down more than this before its beat was stopped by the player: the row drops together, nothing waits. */
const SLAM_MS = 70;
/** performance.now() of the beat a reel is landing on right now, for the sounds of its landing; undefined on a slam */
const landingAt = (reelIndex: number) => {
	const at = reelBeat.stop(reelIndex)?.at;
	return at !== undefined && performance.now() >= at - SLAM_MS ? at : undefined;
};

/** the row lets go: at the press, or for a free spin when its result is already known */
const reelsStart = () => {
	const free = stateGame.gameType === 'freegame';
	eventEmitter.broadcast({ type: 'soundCue', name: 'spin', volume: free ? 0.55 : 0.85, fit: true });
	eventEmitter.broadcast({ type: 'soundReelBed', level: 1 });
	// 12-25: the figure turns to the reels as they let go (it used to be told when the result came back). A SLASH SPIN
	// has its own opening
	if (!stateGame.slashSpin) castCue('watch');
};

const onSymbolLand = ({ rawSymbol, symbolIndex, at }: { rawSymbol: RawSymbol; symbolIndex?: number; at?: number }) => {
	// The padding rows (index 0 and 6) land with the board but are not on it.
	if (symbolIndex !== undefined && (symbolIndex < 1 || symbolIndex > BOARD_DIMENSIONS.y)) return;
	if (rawSymbol.name === 'S') {
		eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		eventEmitter.broadcast({
			type: 'soundOnce',
			name: SCATTER_LAND_SOUND_MAP[scatterLandIndex()],
			at,
		});
	}
};

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const last = reelIndex === LAST_REEL;
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		onReelStopping: () => {
			// Every reel has its own stop, a step up the scale each, the slab last; a teased reel (two scatters down,
			// or every reel of a SLASH SPIN) drops like a gate. `at` puts the sound on the beat this touchdown was
			// aimed at; a slammed row has none and sounds at once.
			const tease = (stateGame.anticipation[reelIndex] ?? 0) > 0;
			const at = landingAt(reelIndex);
			const slam = at === undefined;
			eventEmitter.broadcast({ type: 'soundReelStop', reel: reelIndex, last, tease, at, slam });
			const next = slam ? undefined : reelBeat.stop(reelIndex + 1);
			// fewer reels running, a thinner bed; a tease brings its own (Anticipations.svelte) and a riser to its beat
			eventEmitter.broadcast({ type: 'soundReelBed', level: last || slam ? 0 : next?.teased ? 0.3 : (LAST_REEL - reelIndex) / LAST_REEL });
			if (next?.teased) eventEmitter.broadcast({ type: 'soundTeaseRise', at: next.at });
			if (last || tease) boardThud.hit();
			// the reel's flame frame goes out as it stops (Anticipations.svelte)
			stateGame.teaseFrames[reelIndex] = false;
			if (last) rowDown.fire();
		},
		onSymbolLand: ({ rawSymbol, symbolIndex }) => onSymbolLand({ rawSymbol, symbolIndex, at: landingAt(reelIndex) }),
	});

	const { preSpin, prepareToSpin } = reel;
	reel.preSpin = (options) => {
		if (reelIndex === 0) {
			reelBeat.clear();
			reelsStart();
		}
		running.add(reelIndex);
		return preSpin(options);
	};
	// The engine hands out the results reel by reel, 0 to 4, in one go: each reel's landing is planned from the one
	// before it. The plan has to exist before prepareToSpin sizes the strip from it.
	reel.prepareToSpin = (options) => {
		const fromRest = !running.delete(reelIndex);
		reelBeat.plan({ reel: reelIndex, level: spinLevel(), teased: options.spinType === 'anticipated', fromRest });
		if (reelIndex === 0 && fromRest) reelsStart();
		return prepareToSpin(options);
	};
	// Read from the bet state, not from the reel's spin type: a teased reel spins as 'anticipated' even in turbo.
	reel.reelState.spinOptions = () => ({
		...(stateBet.isTurbo ? SPIN_OPTIONS_FAST : SPIN_OPTIONS_DEFAULT),
		...reelBeat.options(reelIndex, spinLevel()),
	});

	return reel;
});

export type Reel = (typeof board)[number];
export type ReelSymbol = Reel['reelState']['symbols'][number];

export type MultiplierSymbol = {
	initX: number;
	initY: number;
	symbolX: Tween<number>;
	symbolY: Tween<number>;
	rawSymbol: RawSymbol;
	symbolState: SymbolState;
	oncomplete: () => void;
};

export const stateGame = $state({
	board,
	gameType: 'basegame' as GameType,
	multiplierBoard: [] as (MultiplierSymbol | undefined)[][],
	scatterCounter: 0,
	/**
	 * Book-unit total of the win volley currently being presented (100 = 1× bet),
	 * written by the `winInfo` handler. Symbol presentations read it to decide
	 * whether this win is a big one — see SymbolWinAnim's big-win faces.
	 */
	currentWinTotal: 0,
	/**
	 * How many win lines are drawn right now. Debug-only bookkeeping, written by
	 * WinLines.svelte and read by `__HM_LINES__` under ?hmdebug=1 — win lines are
	 * Graphics rather than sprites, so nothing outside the game can otherwise
	 * observe them, and "a line appeared while the reels were spinning" is a bug
	 * that needs measuring rather than eyeballing.
	 */
	debugWinLineCount: 0,
	/**
	 * The cells taking part in the win volley on screen right now, or empty.
	 *
	 * Written by Board.svelte around `boardWithAnimateSymbols`, read by every
	 * symbol so the ones NOT in it can stand down: a winning board dims
	 * everything else instead of leaving twenty equally bright tiles with a thin
	 * line drawn over some of them.
	 *
	 * This is lifted from the reference build the user pointed at (MadLab's
	 * Nights of Miami, the same 5x4/14-line shape on the same engine): its
	 * winning cells stay lit and the rest go dark, which is what makes a win read
	 * as an event rather than as a line being drawn. It costs nothing and it is
	 * the single largest readability difference between the two boards.
	 */
	winningCells: [] as { reel: number; row: number }[],
	paidLineFxCells: [] as { reel: number; row: number }[],
	// Per-reel anticipation magnitude for the spin now on the reels, after
	// bookEventHandlerMap's gate. 0 = no tease, 1 = two scatters already landed,
	// 2+ = three or more (the trigger count), so 2+ means the next scatter pays.
	// The reel itself only carries a boolean (reelState.anticipating) because
	// utils-slots discards the magnitude; this is the Hot Miami-side copy that
	// lets the tease escalate.
	anticipation: [] as number[],
	/**
	 * Per reel: is its flame frame lit right now (SPEC §2.5). Teased reels light
	 * one at a time as the reel before them stops; on a SLASH SPIN all five
	 * light at the start. A reel's frame goes out when it stops.
	 */
	teaseFrames: [false, false, false, false, false] as boolean[],
	/** a seeded generator for this board's cosmetic choices (game/seeded.ts) */
	spinRandom: (() => 0.5) as () => number,
	/** which free game is running: BOUNTY HUNT (FG) or SUPER BOUNTY HUNT (SFG) */
	bonusType: null as null | 'FG' | 'SFG',
	/** SUPER BOUNTY HUNT meter: running road-cell points (the meter shows points % FEATURE_RULES.slashStep) */
	slashPoints: 0,
	/**
	 * Cells whose reel symbol is drawn by CarRun instead (the landed car once CarRun has taken it
	 * over, then every road tile). ReelSymbol draws them at alpha 0 — never unmounted, because a
	 * symbol in the 'win' state resolves the win await from its own oncomplete. Cleared with the
	 * feature reels (featureReelsClear) when the next spin starts.
	 */
	carCells: [] as { reel: number; row: number }[],
	/** true while the extra SLASH SPIN board is on the reels */
	slashSpin: false,
	/** the win of the board on the reels (setWin.amount), for the score preview and tiers */
	boardWin: 0,

	// True while the feature splash is up. Read by Cast.svelte, which stands its
	// figure down for the duration.
	featureSplashShow: false,
	// True for as long as the win banner (BIG / SUPER / MEGA / EPIC / MAX WIN)
	// is on screen: nothing behind it may be dimmed.
	winCelebrationShow: false,
	/** What the side character is asked to do, as a cue (Cast.svelte turns cues into acts, castActs.ts). */
	castReaction: { kind: 'idle', seq: 0 } as CastReaction,
	/** true while the MG <-> FG transition covers the scene (Transition.svelte): an `enter` waits for it to clear */
	sceneCovered: false,
});

/**
 * Side-character cues (Cast.svelte says which act each one is, castActs.ts):
 *   enter      the board first appears, or the character changes (FG entry / exit)
 *   watch      the reels let go; a tease or a car / duel / finish-line reel starts (held until something else)
 *   watchEnd   the board brings nothing, or those reels are over and nothing is won
 *   teaseLost  a scatter tease came to nothing
 *   winSmall   a line win: the stroke that throws the crescents (winPhrase.ts)
 *   winBig     3x to 10x: right after the stroke, landing on the last amount; after a car or a duel instead of the
 *              stroke; 10x to 25x: landing on the board's number; the free games' trigger
 *   dash       a dash sets off, its key on the first stride
 *   duel       a duel reel opens: on guard until it is decided
 *   duelWon    … and the knight has it (the boss beside the board takes it his own way) / duelLost: the boss has it
 *   nothing    the third board in a row without a win
 */
export type CastCue =
	| 'idle' | 'enter' | 'watch' | 'watchEnd' | 'teaseLost' | 'winSmall' | 'winBig' | 'dash' | 'duel' | 'duelWon' | 'duelLost' | 'nothing';
/**
 * 12-25: a reaction can have an appointment: `at` is the performance.now() its key drawing belongs on (the cut, the
 * landing), `then` the act that follows with its own. The wind-ups are laid out backwards from there (castActs.ts).
 */
export type CastReaction = { kind: CastCue; seq: number; at?: number; quick?: boolean; then?: { kind: CastCue; at: number }; /** counts the big reactions: each is another one than the last */ turn?: number };
let bigTurn = 0;
/** ask the side character for something */
export const castCue = (kind: CastCue, options: Omit<CastReaction, 'kind' | 'seq'> = {}) => {
	if (kind === 'winBig' || options.then?.kind === 'winBig') bigTurn += 1;
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1, quick: stateBet.isTurbo, turn: bigTurn, ...options };
};

// The reel housing fills 94% of the box height (BOARD_SIZES is 590 tall and
// BoardFrame draws it at FRAME_SCALE 1.28 → 755 of 800), so a strip along the
// bottom cannot simply be laid over it. Nor can the board just be pushed up: the
// game box maps exactly onto the canvas, so anything past the top edge is
// clipped rather than spilling into the background. It is scaled down instead,
// and lifted by half of what the strip took so it stays centred in what is left.
//
// Measured rather than guessed: at 0.96 the housing landed within 2px of both
// the canvas top and the strip — visually fine but no margin at all, and a
// different viewport aspect would have pushed it under. Now that the strip is a
// framed panel rather than a flat band it is taller, and the board gives up a
// little more again. Raising this is what to try first if the board ever needs
// to be bigger; the housing bottom against uiTheme.barHeight is the limit.
//
// 2026-08-11, 0.89 → 1.12. The paragraph above reasons about the housing *box*,
// which is the wrong quantity: the box is mostly transparent margin. What the
// player sees is the ink, and every limit below is measured against that.
//
//   housing box  = BOARD_SIZES * shrink * BoardFrame's FRAME_SCALE (1.28)
//   visible ink  = housing box * 0.938   (frame_edge.png's alpha bbox fills
//                  0.938 of its 1280 square — GoBananas' fills 0.970, so the two
//                  games' shrink values are NOT comparable as raw numbers)
//   board centre = (711, 330);  available height = 800 - uiTheme.barHeight = 660
//
// Two things bind, and the vertical one is the looser of the two:
//
//   BOTTOM  ink reaches the bet bar at shrink 1.16.
//   LEFT    Buy Bonus is pinned at railWidth/2 = x 200 and drawn UI_BASE_SIZE
//           (150) * uiTheme.buyBonusRailScale wide, with buybonus_plate.png
//           filling 0.981 of its square. At the shared default scale 2.4 that
//           plate ends at x 376, while the board's ink edge is 711 - 354.2 *
//           shrink — x 397 at 0.89. Twenty pixels. THAT is what pinned the board
//           at 0.89, not the bet bar, and it is why 0.94 (tried earlier the same
//           day) was already 1px inside the plate.
//
// buyBonusRailScale is therefore 1.35 in uiTheme.ts, ending the plate at x 299.
//
// Sized against GoBananas, the only in-repo reference that matters here: it
// fills 98.8% of its available height, with 4px top and bottom. 1.12 fills 96.2%
// with 13px, and holds 15px off Buy Bonus. 1.16 would reach 99.6% but leaves 1px
// on all three limits, which is not a margin. So 1.12 is the last value with
// somewhere to fall.
//
// Cell size runs 105px at 0.89 -> 132px at 1.12, +58% in area. GoBananas' cells
// are 105px, but it is 5x5 against this game's 5x4 — filling the same height
// with one fewer row necessarily means bigger cells, so 132 vs 105 is the
// expected result of matching it, not an overshoot.
//
// Moving the board means re-checking all three together: bar below, Buy Bonus
// left, and FreeSpinCounter — which tracks the housing width in
// FreeSpinCounter.svelte precisely so it cannot be forgotten again.
//
// None of this removes the left/right whitespace, and nothing can. The board is
// 5x4 inside a 1.78 box, so it is height-bound and can never fill the width.
// Content *beside* the reels is what fills that — the backgrounds' edge
// subjects — not a bigger board.
const BOARD_SHRINK = 1.12;

// ── portrait: fit the housing between the top strip and the WIN plate ──────
//
// Portrait draws the board in the CENTRED game box and the shared controls in
// the standard box aligned to the screen's BOTTOM (LayoutPortrait), with the
// WIN plate at 670 above the standard floor. On a tall phone (390x844) the two
// boxes leave a gap between them; at 9:16 (320x568) they coincide and the WIN
// plate sat on the bottom row of symbols, and at 425x812 on the housing's lower
// edge (QA 11-11 B4/B5). The strip above the housing (cornerLogo.portraitBand:
// logo + cast in the base game, the free-game HUD in the feature) needs
// PORTRAIT_BAND_MIN px or nothing is drawn there — which is how 320x568 lost the
// flask, the points and the ladder.
//
// So in portrait the housing is kept inside [strip floor, WIN plate top − gap]:
// moved up first, and shrunk only by what does not fit, but never below the
// width at which a side band would open (Cast.svelte's 15% test). 390x844 is
// unchanged (it already fits); 425x812 shrinks ~5%; 320x568 ~19% — there the
// strip stays too thin for logo + cast, and the free-game HUD takes it as one
// row instead (hudLayout.portraitCompactStrip). The same size in both games,
// so the feature still opens at the base game's board size.
const HOUSING_INK = FRAME_INK_H;
/**
 * Landscape (Stone 2026-11-15, "look at Wild Alchemy: board, bar and figure"):
 * the board is centred like the sibling's, so the bet bar (centred on the
 * screen) stands right under it, and the side character gets the band from the
 * frame's right edge to the screen's. This board is wide (5 reels of 1.5:1), so
 * its ink width is capped at BOARD_MAX_W of the screen: each side band keeps
 * ~21 % of the width, enough for a figure about half the screen tall, like the
 * sibling's. A board that the cap made
 * shorter than the free height stands just above the bar (BOARD_BAR_GAP), as
 * the sibling's does, not floating in the middle (it was left of centre with a
 * 28 % share before).
 */
const BOARD_MAX_W = 0.58; // 2026-11-15: 0.66 left the figure too small (Stone); 0.58 gives ~0.5 of the screen's height, like the sibling's
/** canvas fraction kept between the frame's bottom and the bar's top (the sibling's board almost stands on its bar) */
const BOARD_BAR_GAP = 0.025;
/** LayoutPortrait: WIN plate centre above the standard floor, its half-height (std units). */
const PORTRAIT_WIN_Y = 670;
const PORTRAIT_WIN_HALF = 56;
/** canvas px between the housing ink and the WIN plate */
const PORTRAIT_WIN_GAP = 8;
/** cornerLogo: the clock line + gap above the strip; the strip's minimum height */
const PORTRAIT_TOP_LINE = 38;
export const PORTRAIT_BAND_MIN = 100;

const portraitFit = (y: number, scale: number) => {
	if (stateLayoutDerived.layoutType() !== 'portrait') return { y, scale };
	const canvas = stateLayoutDerived.canvasSizes();
	const main = stateLayoutDerived.mainLayout();
	const stdW = 1080;
	const stdH = 1920;
	const stdScale = Math.min(canvas.width / stdW, canvas.height / stdH);
	const stdTop = canvas.height - stdH * stdScale;
	const bottomLimit =
		stdTop + (stdH - PORTRAIT_WIN_Y - PORTRAIT_WIN_HALF) * stdScale - PORTRAIT_WIN_GAP;
	// strip floor = housing top − 6 (cornerLogo GAP); +2 so it clears the minimum
	const topLimit = PORTRAIT_TOP_LINE + PORTRAIT_BAND_MIN + 6 + 2;
	const toCanvasY = (v: number) => main.y + (v - main.height * main.anchor) * main.scale;
	const toMainY = (c: number) => (c - main.y) / main.scale + main.height * main.anchor;
	const housingHalf = (BOARD_SIZES.height * scale * HOUSING_INK * main.scale) / 2;
	const avail = bottomLimit - topLimit;
	if (avail <= 0) return { y, scale };
	// Never so small that a side band opens beside it: Cast.svelte and
	// cornerLogo.castTopStd switch to the landscape side figure once 15% of the
	// standard width is free right of the housing ink (+4% margin).
	const minHalf = (0.5 - 0.15) * stdW * stdScale * 1.04;
	// the frame (3:2 cells: wider than tall) must also fit the screen's width
	// (2026-11-14: at 390x844 the height fit alone ran three reels off the side)
	const kWidth = (canvas.width - 8) / (BOARD_SIZES.width * scale * FRAME_INK_W * main.scale);
	const k = Math.min(1, kWidth, Math.max(avail / (housingHalf * 2), minHalf / housingHalf));
	const half = housingHalf * k;
	let centre = toCanvasY(y);
	centre = Math.max(centre, topLimit + half);
	// the WIN plate wins any conflict: never under it, even if the strip thins
	centre = Math.min(centre, bottomLimit - half);
	return { y: toMainY(centre), scale: scale * k };
};

// ── landscape: the whole housing on screen, above the bar ────────────────
//
// BOARD_SHRINK (1.12) was set for a 5x4 board. The 6x6 housing at that size is
// taller than a 16:9 screen minus the bar: at 1920x1080 its ink ran from y -51
// to 945, so the frame's top edge was off the screen and bar v3 had to shrink to
// 0.61x to clear the bottom (Dragon Tide's bar is full size). So in landscape the
// housing is kept between a small top margin and the bar's strip — moved first,
// shrunk only by what does not fit. 16:10 and 4:3 already fit and do not change.
const LANDSCAPE_TOP_MARGIN = 6;

const landscapeFit = (y: number, scale: number) => {
	if (stateLayoutDerived.layoutType() === 'portrait') return { y, scale };
	const canvas = stateLayoutDerived.canvasSizes();
	const main = stateLayoutDerived.mainLayout();
	// the bar stands on the screen's bottom edge in the standard box
	const stdScale = Math.min(canvas.width / 1920, canvas.height / 1080);
	const bottomLimit = canvas.height - uiTheme.barHeight * barBoost(canvas) * stdScale;
	const topLimit = LANDSCAPE_TOP_MARGIN * stdScale;
	const toMainY = (c: number) => (c - main.y) / main.scale + main.height * main.anchor;
	const half = (BOARD_SIZES.height * scale * HOUSING_INK * main.scale) / 2;
	const avail = bottomLimit - topLimit;
	if (avail <= 0) return { y, scale };
	const inkW = BOARD_SIZES.width * scale * FRAME_INK_W * main.scale;
	const k = Math.min(1, avail / (half * 2), (canvas.width * BOARD_MAX_W) / inkW);
	// stand just above the bar (never above the top margin)
	const centre = Math.max(topLimit + half * k, bottomLimit - canvas.height * BOARD_BAR_GAP - half * k);
	return { y: toMainY(centre), scale: scale * k };
};

const boardLayout = () => {
	const layout = stateLayoutDerived.mainLayout();
	const usesBar = uiTheme.betBarLayout === 'compactBottom';
	// Derived from the bar's own height rather than duplicated, so the two cannot
	// drift apart: the game box and the standard box cover the same screen, so the
	// strip occupies the same fraction of each.
	const barFraction = usesBar
		? uiTheme.barHeight / stateLayoutDerived.mainLayoutStandard().height
		: 0;
	const centre = layout.height * (0.5 - barFraction * 0.5);
	const shrink = usesBar ? BOARD_SHRINK : 1;
	// centred in the area above the strip, not in the whole box
	const fit = stateLayoutDerived.layoutType() === 'portrait' ? portraitFit(centre, shrink) : landscapeFit(centre, shrink);
	// an art dot is a whole number of the screen's own pixels wherever that costs the board less than a fifth of its size
	// (12-26: counted in screen pixels, not css ones, and a hair over the fit is taken: 2.98 becomes 3)
	const ratio = typeof window === 'undefined' ? 1 : window.devicePixelRatio || 1;
	const artPixel = BOARD_ART_DOT * fit.scale * layout.scale * ratio;
	const whole = Math.floor(artPixel * 1.012);
	const scale = whole > 0 && whole / artPixel >= 0.8 ? whole / (BOARD_ART_DOT * layout.scale * ratio) : fit.scale;
	return {
		x: layout.width * (stateLayoutDerived.layoutType() === 'portrait' ? 0.5 : 0.46),
		y: fit.y,
		scale,
		anchor: { x: 0.5, y: 0.5 },
		pivot: { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 },
		...BOARD_SIZES,
	};
};

/** MainContainer x of the frame's right ink edge (Cast.svelte: the band starts here). */
export const housingInkRight = () => {
	const b = boardLayout();
	return b.x + (BOARD_SIZES.width * b.scale * FRAME_INK_W) / 2;
};

/** MainContainer y of the frame's bottom ink edge (Cast.svelte: the figure may pass behind the frame above it). */
export const housingInkBottom = () => {
	const b = boardLayout();
	return b.y + (BOARD_SIZES.height * b.scale * FRAME_INK_H) / 2;
};

const boardRaw = () =>
	board.map((reel) => reel.reelState.symbols.map((reelSymbol) => reelSymbol.rawSymbol));

const scatterLandIndex = () => {
	if (stateGame.scatterCounter > 5) return 5;
	if (stateGame.scatterCounter < 1) return 1;
	return stateGame.scatterCounter as 1 | 2 | 3 | 4 | 5;
};

const { enhanceBoard } = createEnhanceBoard();
const enhancedBoard = enhanceBoard({ board: stateGame.board });

export const { getWinLevelDataByWinLevelAlias } = createGetWinLevelDataByWinLevelAlias({
	winLevelMap,
});

export const stateGameDerived = {
	onSymbolLand,
	boardLayout,
	boardRaw,
	scatterLandIndex,
	enhancedBoard,
	getWinLevelDataByWinLevelAlias,
};

// ── debug probes ────────────────────────────────────────────────────────────
// Only attached when the page is opened with `?hmdebug=1`.
//
// Both of these earn their keep — the reel probe is what proved a stuck round
// was stuck before `motion` ever became 'spinning', and the emitter is the only
// way to summon a presentation beat that the maths produces once in thousands of
// rounds. Deleting them would mean rediscovering both the next time something is
// wrong.
//
// But a submission build is not a development build. `__HM_EMIT__` can broadcast
// any presentation event, and while it cannot touch the wallet or the maths (the
// books come from the RGS; the emitter only drives animation), a reviewer with a
// console open should not be able to make the game do arbitrary things. Behind a
// flag they are absent unless asked for, and the play shell just adds
// `&hmdebug=1` to its URL.
//
//     window.__HM_REELS__()               // motion / spinType / anticipating
//     window.__HM_EMIT__({ type: '...' }) // fire any emitter event
//     window.__HM_LINES__()               // win lines on screen right now
//     window.__HM_GAME__()                // gameType / isTurbo
//     window.__HM_TURBO__(true)           // set turbo (the toggle is canvas, not DOM)
if (typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search)) {
	(window as unknown as { __HM_REELS__: () => unknown }).__HM_REELS__ = () =>
		stateGame.board.map((reel, index) => ({
			reel: index,
			motion: reel.reelState.motion,
			spinType: reel.reelState.spinType,
			anticipating: reel.reelState.anticipating,
			// The symbols' own state, which is what actually drives the landing
			// squash. Reading it from outside is the only way to time the gap
			// between a reel arriving and its symbols reacting: measuring the
			// squash from the rendered transform cannot separate it from the
			// motion blur's vertical stretch, which is still decaying at that
			// moment and pulls the aspect ratio the other way.
			symbolState: reel.reelState.symbols[1]?.symbolState,
			states: reel.reelState.symbols.map((symbol) => symbol.symbolState),
			// What this reel is showing. Added while checking that a teasing reel
			// scrolls the ordinary strip: the question "is there a scatter on the
			// reels that already stopped" cannot be answered from a screenshot of a
			// board mid-spin, and reading it off the rendered sprites means reading
			// motion-blurred art. Names only, and only under ?hmdebug=1.
			names: reel.reelState.symbols.map((symbol) => symbol.rawSymbol?.name),
		}));

	// Which game is on screen, and whether turbo is on. `__HM_REELS__` returns an
	// array and probes map over it, so this is a second hook rather than a field
	// on that one. Needed because reel timing is only meaningful per game type:
	// base-game turbo lands the board as a block on purpose, feature turbo does
	// not (SPIN_OPTIONS_FAST_FREEGAME.reelStaggerInTurbo), and a probe that
	// cannot tell them apart cannot check either.
	(window as unknown as { __HM_GAME__: () => unknown }).__HM_GAME__ = () => ({
		gameType: stateGame.gameType,
		isTurbo: stateBet.isTurbo,
		betMode: stateBet.activeBetModeKey,
		// How many cells are currently holding the rest of the board dim. Anything
		// other than 0 on a settled, idle board is the leak that left the screen
		// half-dark after a free game.
		dimmedBy: stateGame.winningCells.length,
		anticipation: [...stateGame.anticipation],
	});

	// Bet mode, settable — the same argument as __HM_TURBO__ below: the buy menu
	// is a Pixi overlay, and "a bought round must not tease" cannot be checked
	// from outside without being able to enter one.
	(window as unknown as { __HM_BETMODE__: (key: string) => string }).__HM_BETMODE__ = (key) => {
		stateBet.activeBetModeKey = key as typeof stateBet.activeBetModeKey;
		return stateBet.activeBetModeKey;
	};

	// Turbo, settable. The toggle is a Pixi button on the canvas, so nothing
	// outside the game can find it by label and every probe that wanted to
	// measure turbo timing had to guess at its coordinates — which is how one of
	// them ended up reporting "0 spins measured" after the button moved.
	(window as unknown as { __HM_TURBO__: (on: boolean) => boolean }).__HM_TURBO__ = (on) => {
		stateBet.isTurbo = on;
		return stateBet.isTurbo;
	};

	(window as unknown as { __HM_EMIT__: (event: unknown) => void }).__HM_EMIT__ = (event) =>
		eventEmitter.broadcast(event as Parameters<typeof eventEmitter.broadcast>[0]);

	// Side-character cues on demand (QA): a big win or a tease is a matter of
	// luck in the stub, so each reaction could not be looked at deliberately.
	//     __HM_CAST__('enter' | 'watch' | 'watchEnd' | 'winSmall' | 'winBig')
	(window as unknown as { __HM_CAST__: (kind: string) => void }).__HM_CAST__ = (kind) => {
		castCue(kind as CastCue);
	};

	// Win lines are Graphics, not sprites, so nothing outside the game can see
	// them — a screenshot catches one instant and the scene-graph probe reads
	// transforms. This counter is what makes "no line was ever drawn while a reel
	// was spinning" a measurement instead of an impression.
	(window as unknown as { __HM_LINES__: () => unknown }).__HM_LINES__ = () => ({
		count: stateGame.debugWinLineCount,
	});

	console.info('[hmdebug] __HM_REELS__, __HM_GAME__, __HM_TURBO__, __HM_EMIT__, __HM_CAST__ and __HM_LINES__ attached (audio: __HM_AUDIO__, __HM_REELSTOP__)');
}
