import _ from 'lodash';

import { stateBet, stateBetDerived, stateModal } from 'state-shared';
import { createEnhanceBoard } from 'utils-slots';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';
import { uiTheme } from 'components-ui-pixi';

import { barBoost } from '../components/ui/mummyBarGeometry';
import { createSwanReel } from './createSwanReel.svelte';
import type { CastCue } from './castActs';
import type { GameType, RawSymbol } from './types';
import { emptyView, type RoundView } from './roundView';
import { stateLayoutDerived } from './stateLayout';
import { winLevelMap } from './winLevelMap';
import { eventEmitter } from './eventEmitter';
import {
	SYMBOL_SIZE,
	SEAT_ROW,
	BOARD_SIZES,
	HOUSING,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	INITIAL_SYMBOL_STATE,
	spinOptions,
} from './constants';

const onSymbolLand = ({ rawSymbol }: { rawSymbol: RawSymbol; reelIndex?: number }) => {
	if (rawSymbol.name !== 'S') return;
	stateGame.scatterCounter += 1;
	eventEmitter.broadcast({ type: 'soundOnce', name: `scatter_land_${Math.min(4, stateGame.scatterCounter) as 1 | 2 | 3 | 4}` });
};

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createSwanReel({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		onReelStopping: () => {
			// One wooden stop for every reel, each a hair higher than the last; a catalogue that lands is heard instead of it.
			const catalogue = stateGame.view.board?.[reelIndex]?.some((cell) => cell.name === 'S');
			if (!catalogue) eventEmitter.broadcast({ type: 'soundOnce', name: `reel_stop_${(reelIndex + 1) as 1 | 2 | 3 | 4 | 5}` });
			if (!stateBet.isTurbo) eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.12 });
		},
		onSymbolLand: ({ rawSymbol }) => onSymbolLand({ rawSymbol, reelIndex }),
	});
	reel.reelState.spinOptions = spinOptions;
	return reel;
});

export type Reel = (typeof board)[number];
export type ReelSymbol = Reel['reelState']['symbols'][number];

/**
 * What the figure beside the board is asked to do (new-games/early-bid/ASSET_SLOTS.md has the clip for each). `amount` is
 * the win the cue belongs to, in bet multiples, where it matters.
 */

export const stateGame = $state({
	board,
	gameType: 'basegame' as GameType,
	/**
	 * The table as the book has it so far (game/roundView.ts), one event ahead of the show while a handler runs; `before`
	 * is the table that handler starts from. Written in one place, the wrapper round every handler (game/utils.ts).
	 */
	view: emptyView() as RoundView,
	before: emptyView() as RoundView,
	/** what the feature's boards show: moves with the show, not with the book */
	reserve: { lowest: 1, start: 1, count: 0, target: 5, show: false, crossing: 0 },
	/** going: 0 nothing said yet, 1 GOING..., 2 GOING... GOING... */
	sale: { count: 0, target: 20, show: false, going: 0 },
	/** lets the scene choose the hall by day, the hall by night or the salon */
	scene: 'mg' as 'mg' | 'fg' | 'sale',
	scatterCounter: 0,
	/** book total of the win volley on screen (100 = 1x bet): the symbols play bigger from BIG_WIN_UNITS */
	currentWinTotal: 0,
	/** how many win lines are drawn right now (?hmdebug=1) */
	debugWinLineCount: 0,
	/** the cells of the volley on screen, or empty: every other cell steps back */
	winningCells: [] as { reel: number; row: number }[],
	/** per reel, for the spin now on the reels: 0 no tease, 1.. = the math's step after the second scatter */
	anticipation: [] as number[],
	/** a seeded generator for this spin's cosmetic choices (game/seeded.ts) */
	spinRandom: (() => 0.5) as () => number,
	// True while a full-screen card is up: the figure and the logo stand down.
	featureSplashShow: false,
	// True for as long as the win banner is on screen: nothing behind it may be dimmed.
	winCelebrationShow: false,
	/** ... and it hides everything behind it */
	winCovers: false,
	castReaction: { kind: 'idle' as CastCue, seq: 0, hitIn: undefined as number | undefined },
});

/** what the figure beside the board does now (game/castActs.ts); `hitIn` = seconds until the gavel lands */
export const cast = (kind: CastCue, hitIn?: number) => {
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1, hitIn };
};

// ── where the board stands ───────────────────────────────────────────────────────────────────────────────────────
//
// `boardLayout()` describes the HOUSING, the reels and the row of seats on top of them: 575 x 575 cells' units, a square.
// Inside BoardContainer the reels keep (0, 0) as their top left corner and the seats lie above it, at y -115..0; the
// pivot puts the middle of the housing on x, y. Whatever needs the reels alone uses BOARD_SIZES.

/** wanted size in the game box; both fits below only ever make it smaller */
const BOARD_SHRINK = 1.24;
/** BoardFrame: the frame's ink edge and its opening, as shares of the housing */
export const HOUSING_INK = 1.12;
export const HOUSING_WINDOW = 1.035;

/** LayoutPortrait: WIN plate centre above the standard floor, its half-height (std units). */
const PORTRAIT_WIN_Y = 670;
const PORTRAIT_WIN_HALF = 56;
/** where that plate's top edge really is in this bar (MummyBar's portrait block), std units above the floor */
const PORTRAIT_WIN_TOP = 440;
/** canvas px between the housing ink and the WIN plate */
const PORTRAIT_WIN_GAP = 8;
/** cornerLogo: the clock line + gap above the strip; the strip's minimum height */
const PORTRAIT_TOP_LINE = 38;
export const PORTRAIT_BAND_MIN = 100;

/** portrait: between the strip that holds the logo and the figure and the WIN plate; moved first, then shrunk */
const portraitFit = (y: number, scale: number) => {
	const canvas = stateLayoutDerived.canvasSizes();
	const main = stateLayoutDerived.mainLayout();
	const stdW = 1080;
	const stdH = 1920;
	const stdScale = Math.min(canvas.width / stdW, canvas.height / stdH);
	const stdTop = canvas.height - stdH * stdScale;
	const topLimit = PORTRAIT_TOP_LINE + PORTRAIT_BAND_MIN + 6 + 2;
	const toCanvasY = (v: number) => main.y + (v - main.height * main.anchor) * main.scale;
	const toMainY = (c: number) => (c - main.y) / main.scale + main.height * main.anchor;
	const housingHalf = (HOUSING.height * scale * HOUSING_INK * main.scale) / 2;
	// the frame stays inside the screen with a sliver of the room on both sides
	const byWidth = (canvas.width * 0.975) / (HOUSING.width * scale * HOUSING_INK * main.scale);
	// A tall phone keeps the room between the board and WIN, where the audience sits. On a short one (320x568, 375x667) that
	// room goes to the board, as much of it as the board can use, so that the strip above it still holds the name and the figure.
	const wanted = topLimit + housingHalf * 2 * Math.min(1, byWidth);
	const above = (units: number) => stdTop + (stdH - units) * stdScale - PORTRAIT_WIN_GAP;
	const bottomLimit = Math.max(above(PORTRAIT_WIN_Y + PORTRAIT_WIN_HALF), Math.min(wanted, above(PORTRAIT_WIN_TOP)));
	const avail = bottomLimit - topLimit;
	if (avail <= 0) return { y, scale: scale * Math.min(1, byWidth) };
	// Never so small that a side band opens beside it: the figure switches to the landscape place once 15 % of the
	// standard width is free right of the frame (+4 % margin).
	const minHalf = (0.5 - 0.15) * stdW * stdScale * 1.04;
	const k = Math.min(1, byWidth, Math.max(avail / (housingHalf * 2), minHalf / housingHalf));
	const half = housingHalf * k;
	let centre = toCanvasY(y);
	centre = Math.max(centre, topLimit + half);
	// the WIN plate wins any conflict: never under it, even if the strip thins
	centre = Math.min(centre, bottomLimit - half);
	return { y: toMainY(centre), scale: scale * k };
};

const LANDSCAPE_TOP_MARGIN = 6;
/** landscape: the whole frame on screen, above the bar */
const landscapeFit = (y: number, scale: number) => {
	const canvas = stateLayoutDerived.canvasSizes();
	const main = stateLayoutDerived.mainLayout();
	const stdScale = Math.min(canvas.width / 1920, canvas.height / 1080);
	const bottomLimit = canvas.height - uiTheme.barHeight * barBoost(canvas) * stdScale;
	const topLimit = LANDSCAPE_TOP_MARGIN * stdScale;
	const toCanvasY = (v: number) => main.y + (v - main.height * main.anchor) * main.scale;
	const toMainY = (c: number) => (c - main.y) / main.scale + main.height * main.anchor;
	const half = (HOUSING.height * scale * HOUSING_INK * main.scale) / 2;
	const avail = bottomLimit - topLimit;
	if (avail <= 0) return { y, scale };
	const k = Math.min(1, avail / (half * 2));
	let centre = toCanvasY(y);
	centre = Math.min(Math.max(centre, topLimit + half * k), bottomLimit - half * k);
	return { y: toMainY(centre), scale: scale * k };
};

const boardLayout = () => {
	const layout = stateLayoutDerived.mainLayout();
	const portrait = stateLayoutDerived.layoutType() === 'portrait';
	const barFraction = uiTheme.barHeight / stateLayoutDerived.mainLayoutStandard().height;
	const centre = layout.height * (0.5 - barFraction * 0.5);
	const fit = portrait ? portraitFit(centre, BOARD_SHRINK) : landscapeFit(centre, BOARD_SHRINK);
	return {
		x: layout.width * 0.5,
		y: fit.y,
		scale: fit.scale,
		anchor: { x: 0.5, y: 0.5 },
		pivot: { x: HOUSING.width / 2, y: HOUSING.height / 2 - SEAT_ROW },
		...HOUSING,
	};
};

const boardRaw = () => board.map((reel) => reel.reelState.symbols.map((reelSymbol) => reelSymbol.rawSymbol));


const { enhanceBoard } = createEnhanceBoard();
const enhancedBoard = enhanceBoard({ board: stateGame.board });

export const { getWinLevelDataByWinLevelAlias } = createGetWinLevelDataByWinLevelAlias({ winLevelMap });

export const stateGameDerived = {
	onSymbolLand,
	boardLayout,
	boardRaw,
	enhancedBoard,
	getWinLevelDataByWinLevelAlias,
};

// ── debug probes ─────────────────────────────────────────────────────────────────────────────────────────────────
// Only with ?hmdebug=1. They read the show or set the page's own switches; none of them can touch the wallet or a book.
if (typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search)) {
	const probe = window as unknown as Record<string, unknown>;
	probe.__HM_REELS__ = () =>
		stateGame.board.map((reel, index) => ({
			reel: index,
			motion: reel.reelState.motion,
			pushing: reel.reelState.pushing,
			spinType: reel.reelState.spinType,
			anticipating: reel.reelState.anticipating,
			symbolState: reel.reelState.symbols[1]?.symbolState,
			names: reel.reelState.symbols.map((symbol) => symbol.rawSymbol?.name),
		}));
	probe.__HM_GAME__ = () => ({
		gameType: stateGame.gameType,
		scene: stateGame.scene,
		isTurbo: stateBet.isTurbo,
		turboLevel: stateBet.turboLevel,
		betMode: stateBet.activeBetModeKey,
		dimmedBy: stateGame.winningCells.length,
		anticipation: [...stateGame.anticipation],
		reserve: { ...stateGame.reserve },
		sale: { ...stateGame.sale },
	});
	probe.__HM_BETMODE__ = (key: string) => {
		stateBet.activeBetModeKey = key as typeof stateBet.activeBetModeKey;
		return stateBet.activeBetModeKey;
	};
	// 0 normal, 1 turbo, 2 super turbo
	probe.__HM_TURBO__ = (tier: boolean | number) => {
		// through the switch's own door: a bet puts an unlocked turbo back to off
		stateBetDerived.updateIsTurbo(!!tier, { persistent: true });
		stateBet.turboLevel = tier === 2 ? 2 : 1;
		return [stateBet.isTurbo, stateBet.turboLevel];
	};
	probe.__SWAN_TURBO__ = probe.__HM_TURBO__;
	probe.__HM_EMIT__ = (event: unknown) => eventEmitter.broadcast(event as Parameters<typeof eventEmitter.broadcast>[0]);
	probe.__SWAN_PANEL__ = (modal: typeof stateModal.modal) => {
		stateModal.modal = modal;
	};
	probe.__HM_CAST__ = (kind: CastCue) => cast(kind);
	probe.__HM_LINES__ = () => ({ count: stateGame.debugWinLineCount });
}
