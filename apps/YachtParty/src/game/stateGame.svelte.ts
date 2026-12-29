import _ from 'lodash';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForSpinning } from 'utils-slots';

import type { BonusCell, Feature, GameType, RawSymbol, SymbolState } from './types';
import { stateLayoutDerived } from './stateLayout';
import { eventEmitter } from './eventEmitter';
import { kick, dust, KICK } from './impact';
import { stageLayout, bonusStage, type Stage, type BonusStage } from './stageLayout';
import config from './config';
import { TIMING, paced, ms } from './refTiming';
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
/** scatters landed this spin, by kind (S1 love letter / S2 VIP card) */
const scattersLanded = { S1: 0, S2: 0 };
export const resetScatterCount = () => {
	scattersLanded.S1 = 0;
	scattersLanded.S2 = 0;
};

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning<RawSymbol, SymbolState>({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		// the stop button cuts a tease short like any other spin
		getAnticipationIsStoppable: () => true,
		// cells on screen stay mounted through a spin's strip exchanges (BoardBase is keyed by id; review-1211 port)
		keepCellsMounted: true,
		onReelStopping: () => {
			eventEmitter.broadcast({ type: 'soundOnce', name: `reel_stop_${reelIndex + 1}` });
			// the housing takes the reel's weight, and grit comes off its floor (impact.ts)
			kick(KICK.reelStop);
			dust(reelIndex);
		},
		onSymbolLand: ({ rawSymbol, symbolIndex }) => {
			// padding symbols land too; only the three visible rows count
			if (symbolIndex < 1 || symbolIndex > BOARD_DIMENSIONS.y) return;
			if (rawSymbol.name === 'S1' || rawSymbol.name === 'S2') {
				const n = (scattersLanded[rawSymbol.name] += 1);
				// the letter and the invitation each count their own (Sound.svelte: letter_land_N / invite_land_N)
				if (rawSymbol.name === 'S1') eventEmitter.broadcast({ type: 'soundOnce', name: `letter_land_${Math.min(3, n)}` });
				else eventEmitter.broadcast({ type: 'soundOnce', name: `invite_land_${Math.min(3, n)}` });
				kick(n >= 3 ? KICK.scatterThird : KICK.scatter, true);
				dust(reelIndex, 1.5);
			}
			if (rawSymbol.name === 'W') {
				eventEmitter.broadcast({ type: 'soundOnce', name: 'host_land' });
				// the host ladder: a light flies from him to the next dot as his reel stops (not when all five have)
				launchDot(reelIndex, symbolIndex - 1);
			}
			if (rawSymbol.name === 'F' && rawSymbol.multiplier) eventEmitter.broadcast({ type: 'soundOnce', name: 'guest_land' });
		},
	});
	reel.reelState.spinOptions = () => (stateBet.isTurbo ? SPIN_OPTIONS_TURBO : SPIN_OPTIONS_DEFAULT);
	return reel;
});

export type Reel = (typeof board)[number];
export type ReelSymbol = Reel['reelState']['symbols'][number];

const cellKey = (reel: number, row: number) => `${reel},${row}`;
export { cellKey };

/** the BONUS board: grid[col][row], rows 0..2 the seats, row 3 the booth row (EVENTS.md) */
const emptyGrid = (): BonusCell[][] =>
	_.range(config.bonus.reels).map(() => _.range(config.bonus.seats + 1).map(() => ({ name: 'EMPTY' as const })));

const freshFg = () => ({
	/** this spin / the spins in all (updateFreeSpin, freeSpinRetrigger) */
	spin: 0,
	total: 0,
	/** hosts collected so far (levelUp.wilds is the authority when it comes) */
	wilds: 0,
	/** the collect multiplier from the ladder (x1 / x2 / x3 / x10) */
	level: 1,
	/** the level beat on show: the ladder's next step charges from `start`, the stamp lands at `stampAt` */
	levelBeat: null as null | { multiplier: number; start: number; stampAt: number },
	/** the ladder's dots (YachtFx): `dotBase` lit for good; each spark a light flying from a host's cell to dot
	 *  `dot`, lit once it arrives (`end`). foldDots moves the arrived ones into dotBase at each spin's start. */
	dotBase: 0,
	sparks: [] as { reel: number; row: number; dot: number; start: number; end: number }[],
});

/** a host landed in a FREE GAME spin (his reel stopping, or the reel-in's): a light flies to the ladder's next dot
 *  and the dot lights with a short sound as it arrives */
export const launchDot = (reel: number, row: number) => {
	if (stateGame.scene !== 'freegame' || stateGame.feature !== 'FREE') return;
	const fg = stateGame.fg;
	const start = performance.now();
	const flight = ms(paced(TIMING.yacht.dotFly));
	const dot = fg.dotBase + fg.sparks.length;
	fg.sparks = [...fg.sparks, { reel, row, dot, start, end: start + flight }];
	// the dot's place in its group (4 / 4 / 4 hosts between plates): its sound a semitone up a dot
	const n = Math.min(4, (dot % 4) + 1);
	setTimeout(() => eventEmitter.broadcast({ type: 'soundOnce', name: `dot_light_${n}` }), flight);
};
/** the dots lit now (the arrived sparks included) */
export const dotsLit = (now = performance.now()) => stateGame.fg.dotBase + stateGame.fg.sparks.filter((s) => s.end <= now).length;
/** fold the arrived sparks into dotBase (a new spin starts); returns lit and still in flight */
export const foldDots = (now = performance.now()) => {
	const fg = stateGame.fg;
	const arrived = fg.sparks.filter((s) => s.end <= now).length;
	if (arrived) {
		fg.dotBase += arrived;
		fg.sparks = fg.sparks.filter((s) => s.end > now);
	}
	return { lit: fg.dotBase, inFlight: fg.sparks.length };
};

export const stateGame = $state({
	board,
	/** the maths' game type of the event being played */
	gameType: 'basegame' as GameType,
	/** the scene on screen; changes only at a transition's cover ('freegame' = inside a feature) */
	scene: 'basegame' as GameType,
	/** which feature the scene holds (freeSpinTrigger.bonusType); null in the base game */
	feature: null as Feature | null,

	/** scatters glowing (a pair on hold, the trigger) */
	glow: [] as { reel: number; row: number }[],
	/** reels teased after two scatters of a kind */
	teaseReels: [] as number[],
	/** the cells a win presentation keeps lit (null: nothing presented) */
	winLit: null as string[] | null,

	// ── FREE GAME ──
	fg: freshFg(),

	// ── BONUS ──
	bonus: {
		grid: emptyGrid(),
		respins: config.bonus.respins,
		/** the booths' sum, for show (the settlement lands on the maths' figure) */
		total: 0,
		round: 0,
		/** the cap was reached */
		capped: false,
		/** cells hidden while a copy of them flies (booth collect), "col,row" */
		hidden: [] as string[],
		/** 12-10 (self-check A2): when the BONUS's settlement began (performance.now(); 0 = not yet). From then the guests
		 *  still on the seats and their plaques are dimmed (BonusBoard.svelte): only the booths are awarded */
		endedAt: 0,
	},
});

export const resetFg = () => {
	stateGame.fg = freshFg();
};

export const resetBonus = () => {
	stateGame.bonus.grid = emptyGrid();
	stateGame.bonus.respins = config.bonus.respins;
	stateGame.bonus.total = 0;
	stateGame.bonus.round = 0;
	stateGame.bonus.capped = false;
	stateGame.bonus.hidden = [];
	stateGame.bonus.endedAt = 0;
};

export const clearBaseOverlays = () => {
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

/** the BONUS board (design units BONUS.width x BONUS.height) and, in portrait, the captain's spot (stageLayout bonusStage) */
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
