import { spraySpinTier, strikeSprayReel } from 'utils-slots';
import _ from 'lodash';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForCascading } from 'utils-slots';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { uiTheme } from 'components-ui-pixi';

import type { GameType, RawSymbol } from './types';
import { stateLayoutDerived } from './stateLayout';
import { winLevelMap } from './winLevelMap';
import { eventEmitter } from './eventEmitter';
import { createReelContactSchedule, reelFallIn, reelFallOut, reelSeat } from './reelMotion';
import { gauntletRiseMs } from './gauntletAnticipation';
import {
	SYMBOL_SIZE,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
	SPIN_OPTIONS_ANTICIPATED,
	SPIN_OPTIONS_FAST,
	SPIN_OPTIONS_FAST_FREEGAME,
	turbo2Options,
	INITIAL_SYMBOL_STATE,
	SCATTER_LAND_SOUND_MAP,
} from './constants';

let gauntlet: {won:boolean;started:boolean}|undefined;
let scheduleReelContact = createReelContactSchedule(BOARD_DIMENSIONS.x);

function armGauntlet(result?:{won:boolean}){
 gauntlet=result&&{...result,started:false};
}

function resolveGauntlet(cancelled=false){
 const current=gauntlet;
 gauntlet=undefined;
 if(current?.started)eventEmitter.broadcast({type:'gauntletResolve',won:!cancelled&&current.won,turbo:stateBet.isTurbo,cancelled});
}

const onSymbolLand = ({ rawSymbol }: { rawSymbol: RawSymbol; reelIndex?: number }) => {
	if (rawSymbol.name === 'S') {
		eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		eventEmitter.broadcast({
			type: 'soundOnce',
			name: SCATTER_LAND_SOUND_MAP[scatterLandIndex()],
		});
	}
};

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	// Cascading, not spinning: the board drops in and tumbles.
	const reel = createReelForCascading({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		fallOutEasing: reelFallOut,
		fallInEasing: reelFallIn,
		settleEasing: reelSeat,
		offscreenPaddingRows: .78,
		fastFallInStep: () => stateGame.gameType === 'basegame' ? (stateBet.turboLevel === 2 ? 29 : 37) : 0,
		prepareContact: (reelContact, spinType) => {
			const fast = spinType === 'fast';
			const gap = fast ? (stateBet.turboLevel === 2 ? 23 : 29) : 42;
			return scheduleReelContact(reelIndex, reelContact, gap, fast ? 24 : 34);
		},
		onReelStopping: () => {
			const fast = reel.reelState.spinType === 'fast';
			const last = reelIndex === BOARD_DIMENSIONS.x - 1;
			// The approach has completed. Give compression one frame to reach the seat.
			eventEmitter.broadcast({
				type: 'soundCue', cue: last ? 'reelStopEnd' : 'reelStop', pan: (reelIndex - 2.5) * .14,
				rate: .95 + .022 * reelIndex, turbo: fast, level: fast ? .73 : .88,
				timing: { at: performance.now() + (fast ? 13 : 18) },
			});
			if (reelIndex === BOARD_DIMENSIONS.x - 2 && gauntlet && !gauntlet.started) {
				gauntlet.started = true;
				const turbo = stateBet.isTurbo;
				const rise = gauntletRiseMs(turbo);
				eventEmitter.broadcast({ type: 'gauntletCharge', rise });
				eventEmitter.broadcast({
					type: 'soundCue', cue: 'coilCharge', turbo: false, pan: .18, level: .38,
					rate: 530 / (rise + (turbo ? 58 : 102)),
				});
			}
			// A light knock on the frame so symbols landing read as weight arriving.
			// Skipped in turbo, where six knocks inside half a second are noise.
			if (last) strikeSprayReel(reelIndex, 1, 0.7);
			if (last || !stateBet.isTurbo) {
				eventEmitter.broadcast({ type: 'boardFrameImpact', strength: last ? 0.7 : 0.1 });
			}
		},
		onSymbolLand: ({ rawSymbol }) => onSymbolLand({ rawSymbol, reelIndex }),
	});

	reel.reelState.spinOptions = () => {
		// Checked before the turbo branch on purpose: a tease is worth watching even
		// in turbo, and it is the one thing in the game a player has asked to see.
		if (reel.reelState.spinType === 'anticipated') return SPIN_OPTIONS_ANTICIPATED;
		if (reel.reelState.spinType !== 'fast') return SPIN_OPTIONS_DEFAULT;
		const fast = stateGame.gameType === 'freegame' ? SPIN_OPTIONS_FAST_FREEGAME : SPIN_OPTIONS_FAST;
		const tier = spraySpinTier(true, stateBet.turboLevel);
		const options = tier === 2 ? turbo2Options(fast) : fast;
		return {
			...options,
			symbolFallInBounceSizeMulti: options.symbolFallInBounceSizeMulti * (tier === 2 ? 0.62 : 0.77),
			symbolFallInBounceSpeed: options.symbolFallInBounceSpeed * 1.12,
		};
	};

	return reel;
});

export type Reel = (typeof board)[number];
export type ReelSymbol = Reel['reelState']['symbols'][number];

export const stateGame = $state({
	board,
	gameType: 'basegame' as GameType,
	scatterCounter: 0,
	volume: 1,
	pulseAxis: null as null | 'warm' | 'cold',
	encored: false,
	encoreResult: null as null | boolean,
	spinWin: 0,
	postEncoreWin: 0,
	platinum: null as null | {mult:number;applied:boolean;baseWin:number;totalWin:number},
	// Running total of the tumble sequence in progress, in book cents.
	tumbleWin: 0,
	// How many links the current tumble chain has resolved (1 = first win).
	tumbleChain: 0,
	// Punches thrown this spin, for the log box beside the board (reset on every reveal).
	punchLog: [] as string[],
	tumbleClearStep: 0,
});

// The reel housing fills 94% of the box height, so a strip along the bottom
// cannot simply be laid over it, and the board cannot just be pushed up either:
// the game box maps exactly onto the canvas, so anything past the top edge is
// clipped rather than spilling into the background. It is scaled down instead and
// lifted by half of what the strip took so it stays centred in what is left.
const BOARD_SHRINK = 0.89;

const boardLayout = () => {
	const layout = stateLayoutDerived.mainLayout();
	const usesBar = uiTheme.betBarLayout === 'compactBottom';
	// Derived from the bar's own height rather than duplicated, so the two cannot
	// drift apart: the game box and the standard box cover the same screen, so the
	// strip occupies the same fraction of each.
	const barFraction = usesBar
		? uiTheme.barHeight / stateLayoutDerived.mainLayoutStandard().height
		: 0;
	return {
		x: layout.width * 0.5,
		// centred in the area above the strip, not in the whole box
		y: layout.height * (0.5 - barFraction * 0.5),
		scale: stateLayoutDerived.layoutType()==='portrait' ? 1.18 : usesBar ? BOARD_SHRINK : 1,
		anchor: { x: 0.5, y: 0.5 },
		pivot: { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 },
		...BOARD_SIZES,
	};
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
const spin = enhancedBoard.spin;
enhancedBoard.spin = (options) => {
	scheduleReelContact = createReelContactSchedule(BOARD_DIMENSIONS.x);
	return spin(options);
};

export const { getWinLevelDataByWinLevelAlias } = createGetWinLevelDataByWinLevelAlias({
	winLevelMap,
});

export const stateGameDerived = {
	armGauntlet,
	resolveGauntlet,
	onSymbolLand,
	boardLayout,
	boardRaw,
	scatterLandIndex,
	enhancedBoard,
	getWinLevelDataByWinLevelAlias,
};
