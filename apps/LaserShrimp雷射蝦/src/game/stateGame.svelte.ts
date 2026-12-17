import { reelLandOptions, spraySpinOptions, spraySpinTier, strikeSprayReel } from 'utils-slots';
import _ from 'lodash';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForSpinning } from 'utils-slots';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { uiTheme } from 'components-ui-pixi';

import type { GameType, Position, RawSymbol } from './types';
import { stateLayoutDerived } from './stateLayout';
import { winLevelMap } from './winLevelMap';
import { eventEmitter } from './eventEmitter';
import { materialOf, type Pose } from './motion';
import {
	SYMBOL_SIZE,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
	SPIN_OPTIONS_FAST,
	SPIN_OPTIONS_TURBO_FREEGAME,
	turbo2Options,
	INITIAL_SYMBOL_STATE,
	SYMBOL_ART,
} from './constants';

const landingLead = (column: RawSymbol[]) => column.slice(1, -1).reduce((lead, symbol, i) => {
	const contact = (materialOf(symbol.name).settle.contact ?? 100) + i * 11;
	return contact < lead.contact ? { row: i + 1, contact } : lead;
}, { row: 1, contact: Infinity }).row;

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const last = reelIndex === BOARD_DIMENSIONS.x - 1;
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		heavyLanding: () => last,
		onReelStopping: () => {
			if (!last) return;
			strikeSprayReel(reelIndex, 1, 0.7);
			eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.7 });
		},
		onSymbolLand: () => {},
	});

	const baseSpinOptions = () => {
		// The free game asks for a normal spin even in turbo (see the actor), so
		// its turbo profile is chosen before spinType.
		if (stateGame.gameType === 'freegame' && stateBet.isTurbo) {
			return stateBet.turboLevel === 2 ? turbo2Options(SPIN_OPTIONS_TURBO_FREEGAME) : SPIN_OPTIONS_TURBO_FREEGAME;
		}
		if (reel.reelState.spinType !== 'fast') return SPIN_OPTIONS_DEFAULT;
		return stateBet.turboLevel === 2 ? turbo2Options(SPIN_OPTIONS_FAST) : SPIN_OPTIONS_FAST;
	};

	reel.reelState.spinOptions = () => {
		const options = baseSpinOptions();
		const { spinType } = reel.reelState;
		const tier = spraySpinTier(spinType === 'fast', stateBet.turboLevel);
		const landingTier = spraySpinTier(stateBet.isTurbo, stateBet.turboLevel);
		// Anticipation keeps its authored pace. Feature reels that deliberately
		// run at normal speed in Turbo keep their own cadence and land quickly.
		if (spinType === 'anticipated' || (stateGame.gameType === 'freegame' && stateBet.isTurbo && spinType === 'normal')) {
			return { ...options, reelLandOvershoot: reelLandOptions(landingTier) };
		}
		return { ...options, ...spraySpinOptions(SYMBOL_SIZE, tier) };
	};

	return reel;
});

export type Reel = (typeof board)[number];
export type ReelSymbol = Reel['reelState']['symbols'][number];

export const cellKey = ({ reel, row }: Position) => `${reel},${row}`;

export const stateGame = $state({
	board,
	gameType: 'basegame' as GameType,
	scatterCounter: 0,
	// Live cell multipliers on the visible board, "reel,row" → ×2..×16. Base-game
	// charges reset every spin; locked free-game Wilds keep theirs.
	cellFactors: {} as Record<string, number>,
	// Free-game Wilds held in place, "reel,row" → multiplier.
	locks: {} as Record<string, number>,
	// Beacons banked toward the next +2 free spins (0..2).
	beaconBank: 0,
	// Cells a win presentation keeps lit ("reel,row"), or null.
	winLitCells: null as string[] | null,
	// ms since the current win lines started; -1 when none are showing.
	winClock: -1,
	// Running win of the spin in progress (book units).
	spinWin: 0,
	spinWinOnCard: false,
	landedBeacons: [] as Position[],
	landingLeads: INITIAL_BOARD.map(landingLead),
	weightedLanding: false,
	shotPose: null as { key: string; pose: Pose; glow: number; wake?: number } | null,
	flightKey: null as string | null,
	// Ammunition fired this spin, shown in the log box beside the board (reset on every reveal).
	ammoLog: [] as string[],
	idleTime: 0,
});

export function setLandingBoard(board: RawSymbol[][], weighted: boolean) {
	stateGame.landingLeads = board.map(landingLead);
	stateGame.weightedLanding = weighted;
}

export function symbolContact(name: RawSymbol['name'], reel: number, row: number, seat: boolean) {
	if (row < 1 || row > BOARD_DIMENSIONS.y || (stateGame.landingLeads[reel] !== row && name !== 'S')) return;
	const art = SYMBOL_ART[name];
	if (seat) {
		if (!stateBet.isTurbo && stateGame.landingLeads[reel] === row) eventEmitter.broadcast({ type: 'soundCue', cue: 'seat', variant: art });
		return;
	}
	if (stateGame.landingLeads[reel] === row) {
		eventEmitter.broadcast({ type: 'soundCue', cue: stateGame.weightedLanding ? 'reelWeighted' : 'reel', variant: reel });
		if (reel !== BOARD_DIMENSIONS.x - 1) {
			eventEmitter.broadcast({ type: 'boardFrameImpact', strength: stateGame.weightedLanding ? .30 : .17 });
		}
	}
	if (name === 'S') {
		stateGame.landedBeacons.push({ reel, row });
		eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		eventEmitter.broadcast({ type: 'soundCue', cue: 'beacon', variant: Math.min(4, stateGame.scatterCounter) });
	} else if (!stateGame.weightedLanding && !stateBet.isTurbo) {
		eventEmitter.broadcast({ type: 'soundCue', cue: 'reelContact', variant: art });
	}
}

// The board sits to the right of the shrimp on wide screens and under him in
// portrait. Everything on the board shares this one transform (BoardContainer).
const boardLayout = () => {
	const layout = stateLayoutDerived.mainLayout();
	const portrait = layout.height > layout.width;
	const usesBar = uiTheme.betBarLayout === 'compactBottom';
	const barFraction = usesBar ? uiTheme.barHeight / stateLayoutDerived.mainLayoutStandard().height : 0;
	const framed = { width: BOARD_SIZES.width * 1.16, height: BOARD_SIZES.height * 1.26 };
	if (portrait) {
		const scale = Math.min((layout.width * 0.97) / framed.width, (layout.height * 0.4) / framed.height);
		return {
			x: layout.width * 0.5,
			y: layout.height * 0.495,
			scale,
			anchor: { x: 0.5, y: 0.5 },
			pivot: { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 },
			...BOARD_SIZES,
		};
	}
	const room = layout.height * (1 - barFraction);
	const scale = Math.min((room * 0.9) / framed.height, (layout.width * 0.563) / framed.width);
	return {
		x: layout.width * 0.545,
		y: room * 0.5 + layout.height * 0.01,
		scale,
		anchor: { x: 0.5, y: 0.5 },
		pivot: { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 },
		...BOARD_SIZES,
	};
};

const boardRaw = () => board.map((reel) => reel.reelState.symbols.map((reelSymbol) => reelSymbol.rawSymbol));

const scatterLandIndex = () => {
	if (stateGame.scatterCounter > 5) return 5;
	if (stateGame.scatterCounter < 1) return 1;
	return stateGame.scatterCounter as 1 | 2 | 3 | 4 | 5;
};

const { enhanceBoard } = createEnhanceBoard();
const enhancedBoard = enhanceBoard({ board: stateGame.board });

export const { getWinLevelDataByWinLevelAlias } = createGetWinLevelDataByWinLevelAlias({ winLevelMap });

export const stateGameDerived = {
	boardLayout,
	boardRaw,
	scatterLandIndex,
	enhancedBoard,
	getWinLevelDataByWinLevelAlias,
};
