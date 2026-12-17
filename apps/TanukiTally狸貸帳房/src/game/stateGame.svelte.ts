import _ from 'lodash';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForSpinning } from 'utils-slots';

import type { BonusCell, GameType, RawSymbol, SymbolState } from './types';
import { stateLayoutDerived } from './stateLayout';
import { eventEmitter } from './eventEmitter';
import { kick, dust, KICK } from './impact';
import { stageLayout, bonusStage, type Stage, type BonusStage } from './stageLayout';
import config from './config';
import {
	SYMBOL_SIZE,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
	SPIN_OPTIONS_TURBO,
	INITIAL_SYMBOL_STATE,
} from './constants';

// ── the base reels ──────────────────────────────────────────────────────────
let dynamiteLanded = 0;
export const resetDynamiteCount = () => (dynamiteLanded = 0);

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning<RawSymbol, SymbolState>({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		heavyLanding: () => reelIndex === BOARD_DIMENSIONS.x - 1,
		// the stop button cuts a tease short like any other spin
		getAnticipationIsStoppable: () => true,
		onReelStopping: () => {
			eventEmitter.broadcast({ type: 'soundOnce', name: `reel_stop_${reelIndex + 1}` });
			// the housing takes the reel's weight, and grit comes off its floor (impact.ts)
			kick(KICK.reelStop);
			dust(reelIndex);
		},
		onSymbolLand: ({ rawSymbol, symbolIndex }) => {
			// padding symbols land too; only the three visible rows count
			if (symbolIndex < 1 || symbolIndex > BOARD_DIMENSIONS.y) return;
			if (rawSymbol.name === 'S') {
				dynamiteLanded += 1;
				eventEmitter.broadcast({ type: 'soundOnce', name: `dynamite_land_${Math.min(3, dynamiteLanded)}` });
				kick(dynamiteLanded >= 3 ? KICK.dynamiteThird : KICK.dynamite, true);
				dust(reelIndex, 1.5);
			}
			if (rawSymbol.name === 'POT') eventEmitter.broadcast({ type: 'soundOnce', name: 'sack_land' });
			if (rawSymbol.name === 'C') eventEmitter.broadcast({ type: 'soundOnce', name: 'ore_land' });
		},
	});
	reel.reelState.spinOptions = () =>
		stateBet.isTurbo || reel.reelState.spinType === 'fast' ? SPIN_OPTIONS_TURBO : SPIN_OPTIONS_DEFAULT;
	return reel;
});

export type Reel = (typeof board)[number];
export type ReelSymbol = Reel['reelState']['symbols'][number];

const cellKey = (reel: number, row: number) => `${reel},${row}`;
export { cellKey };

/** The walking Teller (Tanuki Tally). */
export type WalkerState = {
	reel: number;
	value: number;
	fromReel?: number;
	moveStart?: number;
	moveEnd?: number;
	at?: number;
	steps?: { at: number; value: number }[];
	/** drawn acts (game/kotanuki.ts): +1 walking / facing right, -1 left; the landing; the collect beat */
	facing?: 1 | -1;
	landAt?: number;
	collectAt?: number;
	collectEnd?: number;
};

/** One open/locked vault under a BONUS column. */
export type VaultState = {
	open: boolean;
	value: number;
	/** presentation only: when it opened; a count from value to target between countFrom and countTo */
	openedAt?: number;
	target?: number;
	countFrom?: number;
	countTo?: number;
};

const emptyGrid = (): BonusCell[][] =>
	_.range(config.bonus.reels).map(() =>
		_.range(config.bonus.rows).map((row) => ({ name: row < config.bonus.openRows ? ('EMPTY' as const) : ('LOCKED' as const) })),
	);

export const stateGame = $state({
	board,
	/** the maths' game type of the event being played */
	gameType: 'basegame' as GameType,
	/** the scene on screen; changes only at a transition's cover */
	scene: 'basegame' as GameType,

	// ── base-game overlays, keyed "reel,row" with book rows (0..2) ──
	/** flipped ores: a gold-nugget WILD or a prize ore with its multiplier */
	coins: {} as Record<string, { type: 'wild' | 'multiplier' | 'key'; multiplier?: number; flippedAt: number }>,
	/** sack WILDs and the multiplier printed on them */
	pots: {} as Record<string, { multiplier: number; at: number }>,
	/** dynamite glowing (the two-dynamite hold, the trigger) */
	glow: [] as { reel: number; row: number }[],
	/** reels teased after two dynamite */
	teaseReels: [] as number[],
	/** the cells a win presentation keeps lit (null: nothing presented) */
	winLit: null as string[] | null,

	// ── BONUS ──
	bonus: {
		upper: _.range(config.bonus.reels).map(() => ({ name: 'COINS', multiplier: 1 }) as BonusCell),
		/** grid[col][row-1] for the reveal's rows 1..4 */
		grid: emptyGrid(),
		vaults: _.range(config.bonus.reels).map(() => ({ open: false, value: 0 }) as VaultState),
		respins: config.bonus.respins,
		total: 0,
		round: 0,
		/** upper row slide offset, design units (0 at rest) */
		slide: 0,
		/** columns whose upper cell brought nothing this round */
		dim: _.range(config.bonus.reels).map(() => false),
		/** the cap was reached */
		capped: false,
		/** cells hidden while a copy of them flies (pot/teller/vault collection), "col,row" */
		hidden: [] as string[],
		/** the Teller on the walkway under the grid (Tanuki Tally): the column she stands on, her value,
		 *  presentation only: a walk from `fromReel` between moveStart and moveEnd, a count by `steps` */
		walker: null as null | WalkerState,
	},
});

export const resetBonus = () => {
	stateGame.bonus.upper = _.range(config.bonus.reels).map(() => ({ name: 'COINS', multiplier: 1 }) as BonusCell);
	stateGame.bonus.grid = emptyGrid();
	stateGame.bonus.vaults = _.range(config.bonus.reels).map(() => ({ open: false, value: 0 }));
	stateGame.bonus.respins = config.bonus.respins;
	stateGame.bonus.total = 0;
	stateGame.bonus.round = 0;
	stateGame.bonus.slide = 0;
	stateGame.bonus.dim = _.range(config.bonus.reels).map(() => false);
	stateGame.bonus.capped = false;
	stateGame.bonus.hidden = [];
	stateGame.bonus.walker = null;
};

export const clearBaseOverlays = () => {
	stateGame.coins = {};
	stateGame.pots = {};
	stateGame.glow = [];
	stateGame.teaseReels = [];
	stateGame.winLit = null;
};

// ── layout ──────────────────────────────────────────────────────────────────
// Where the board stands: sized to the room the bar v3 console leaves, with the
// cast placed beside it (stageLayout.ts). Memoised per canvas size: everything
// that reads the board asks for it every frame.
let stageMemo: { key: string; stage: Stage } | null = null;
const stage = (): Stage => {
	const canvas = stateLayoutDerived.canvasSizes();
	const key = `${canvas.width}x${canvas.height}`;
	if (stageMemo?.key === key) return stageMemo.stage;
	const value = stageLayout({
		canvas,
		main: stateLayoutDerived.mainLayout(),
		standard: stateLayoutDerived.mainLayoutStandard(),
		layoutType: stateLayoutDerived.layoutType(),
	});
	stageMemo = { key, stage: value };
	return value;
};

const boardLayout = () => {
	const { board } = stage();
	return {
		x: board.x,
		y: board.y,
		scale: board.scale,
		anchor: { x: 0.5, y: 0.5 },
		pivot: { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 },
		...BOARD_SIZES,
	};
};

/** the BONUS board (design units BONUS.width x BONUS.height) and, in portrait, the teller's spot (stageLayout bonusStage) */
let bonusMemo: { key: string; value: BonusStage } | null = null;
const bonusStaged = (): BonusStage => {
	const canvas = stateLayoutDerived.canvasSizes();
	const key = `${canvas.width}x${canvas.height}`;
	if (bonusMemo?.key === key) return bonusMemo.value;
	const input = {
		canvas,
		main: stateLayoutDerived.mainLayout(),
		standard: stateLayoutDerived.mainLayoutStandard(),
		layoutType: stateLayoutDerived.layoutType(),
	};
	bonusMemo = { key, value: bonusStage(input, stage().board) };
	return bonusMemo.value;
};
const bonusLayout = () => bonusStaged().board;
const bonusCast = () => bonusStaged().cast;

const { enhanceBoard } = createEnhanceBoard();
const enhancedBoard = enhanceBoard({ board: stateGame.board });

export const stateGameDerived = {
	boardLayout,
	bonusLayout,
	bonusCast,
	stage,
	enhancedBoard,
};
