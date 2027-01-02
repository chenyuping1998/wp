import { reelLandOptions, reelOvershootMotion, spraySpinOptions, spraySpinTier, strikeSprayReel } from 'utils-slots';
import _ from 'lodash';
import type { Tween } from 'svelte/motion';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForSpinning } from 'utils-slots';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { uiTheme } from 'components-ui-pixi';

import type { GameType, RawSymbol, SymbolState } from './types';
import { stateLayoutDerived } from './stateLayout';
import { winLevelMap } from './winLevelMap';
import { eventEmitter } from './eventEmitter';
import { gridMs, msToBeat } from './musicClock';
import { MS_PER_CELL, createReelBeat } from './reelBeat';
import {
	SYMBOL_SIZE,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
	SPIN_OPTIONS_FAST,
	SPIN_OPTIONS_TURBO_FREEGAME,
	SPIN_OPTIONS_FAST_T2,
	SPIN_OPTIONS_TURBO_FREEGAME_T2,
	INITIAL_SYMBOL_STATE,
	SCATTER_LAND_SOUND_MAP,
} from './constants';

// Every row is planned on the music's beat (reelBeat.ts). `at` is the moment a reel's sounds are due; a row cut short by
// the stop button has none, and sounds as it falls.
export const reelBeat = createReelBeat(SYMBOL_SIZE, BOARD_DIMENSIONS.x, { beatMs: () => gridMs(1), toBeat: () => msToBeat() });
const spinLevel = () => spraySpinTier(stateBet.isTurbo, stateBet.turboLevel);
const SLAM_MS = 60;
const landingAt = (reel: number) => {
	const at = reelBeat.stop(reel)?.at;
	return at === undefined || at - performance.now() > SLAM_MS ? undefined : at;
};
// The stop is given to the audio clock SLAM_MS ahead, not when the strip is seen to arrive (a frame or two after its
// time, more on a slow phone). A reel the player stops earlier has its sound then.
const stopCues: (ReturnType<typeof setTimeout> | undefined)[] = [];
const soundStop = (reel: number, at?: number) => {
	const stop = reelBeat.stop(reel), last = reel === BOARD_DIMENSIONS.x - 1;
	eventEmitter.broadcast({ type: 'soundReelStop', reel, last, at, accent: last || !!stop?.teased || (at !== undefined && !!stop?.onBeat) });
};
const dropStopCue = (reel: number) => {
	if (stopCues[reel] === undefined) return false;
	clearTimeout(stopCues[reel]);
	stopCues[reel] = undefined;
	return true;
};
const cueStops = () => {
	for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
		dropStopCue(reel);
		const at = reelBeat.stop(reel)?.at;
		if (at === undefined) continue;
		stopCues[reel] = setTimeout(() => {
			stopCues[reel] = undefined;
			soundStop(reel, at);
		}, Math.max(0, at - SLAM_MS - performance.now()));
	}
};

const onSymbolLand = ({ rawSymbol, at }: { rawSymbol: RawSymbol; at?: number }) => {
	if (rawSymbol.name === 'S') {
		eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		eventEmitter.broadcast({
			type: 'soundOnce',
			name: SCATTER_LAND_SOUND_MAP[scatterLandIndex()],
			at,
		});
		// each flag lands harder than the last (2026-11-06): the frame takes a
		// knock that grows with the count, so the third reads as an arrival
		if (landImpactAllowed()) {
			eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.2 + 0.08 * Math.min(4, scatterLandIndex()) });
		}
	}

	// a Sushi Plate set down on the reels — quiet, it lands often
	if (rawSymbol.name === 'P') eventEmitter.broadcast({ type: 'soundSackLand', at });

	if (rawSymbol.name === 'W') {
		// No suppression here, unlike gen-2. A sticky expanded wild filled its whole
		// reel with W on every reveal, so the landing pluck had to be silenced or it
		// fired five times for symbols that were already there. A SPLIT reel is not
		// like that: the symbols on it are ordinary symbols that genuinely land, and
		// only their COUNT toward the ways is doubled. So a Wild landing on a split
		// reel is a real landing and should be heard.
		eventEmitter.broadcast({
			type: 'soundOnce',
			name: 'sfx_multiplier_landing',
			at,
		});
		if (landImpactAllowed()) eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.3 });
	}
};

// the same gate as the reel stop's recoil below: five recoils inside half a
// second in base-game turbo would just be noise
const landImpactAllowed = () => !stateBet.isTurbo || stateGame.gameType === 'freegame';

/** reels that were set going by the press; the others start from rest when their result comes */
const running = new Set<number>();

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const last = reelIndex === BOARD_DIMENSIONS.x - 1;
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		heavyLanding: () => last,
		// the stop button cuts a tease short like any other spin
		getAnticipationIsStoppable: () => true,
		onReelStopping: () => {
			// Every reel stops audibly, each a step up the scale (Sound.svelte
			// soundReelStop), on the beat it was planned for.
			const at = landingAt(reelIndex);
			if (dropStopCue(reelIndex)) soundStop(reelIndex, at);
			// what the reel brought, in the visible rows
			for (const { rawSymbol, symbolIndex } of reel.reelState.symbols) {
				if (symbolIndex >= 1 && symbolIndex <= BOARD_DIMENSIONS.y) onSymbolLand({ rawSymbol, at });
			}
			// The housing takes the hit too — a much lighter version of the win
			// recoil, so a symbol landing reads as weight arriving in the frame
			// rather than a sprite appearing. Skipped in turbo, where five recoils
			// inside half a second would just be noise.
			// Same reasoning as the reel-stop click above.
			if (last) strikeSprayReel(reelIndex, 1, 0.7);
			if (last || !stateBet.isTurbo || stateGame.gameType === 'freegame') {
				// a little heavier reel by reel, toward the last one (2026-11-06)
				eventEmitter.broadcast({ type: 'boardFrameImpact', strength: last ? 0.7 : 0.1 + 0.025 * reelIndex });
			}
		},
		// heard with the stop itself (onReelStopping), not when the overshoot has turned round
		onSymbolLand: () => {},
	});

	const baseSpinOptions = () => {
		// Checked BEFORE spinType: the free game asks for a
		// NORMAL spin even in turbo (see the reveal handler), so keying its profile
		// off spinType would have handed it the base-game timings — turbo would
		// have had no effect in the feature at all rather than too much.
		const turbo2 = stateBet.isTurbo && stateBet.turboLevel === 2;
		if (stateGame.gameType === 'freegame' && stateBet.isTurbo) return turbo2 ? SPIN_OPTIONS_TURBO_FREEGAME_T2 : SPIN_OPTIONS_TURBO_FREEGAME;
		if (reel.reelState.spinType !== 'fast') return SPIN_OPTIONS_DEFAULT;
		return turbo2 ? SPIN_OPTIONS_FAST_T2 : SPIN_OPTIONS_FAST;
	};

	// The engine hands the results out reel by reel, 0 to 4, in one go: the first of them plans the row, before any
	// strip is sized from it.
	const { preSpin, prepareToSpin } = reel;
	reel.preSpin = (options) => {
		dropStopCue(reelIndex);
		if (reelIndex === 0) reelBeat.clear();
		running.add(reelIndex);
		return preSpin(options);
	};
	reel.prepareToSpin = (options) => {
		const fromRest = !running.delete(reelIndex);
		if (reelIndex === 0) {
			reelBeat.plan({ level: spinLevel(), fromRest, feature: stateGame.gameType === 'freegame' });
			cueStops();
		}
		return prepareToSpin(options);
	};
	reel.reelState.spinOptions = () => {
		const level = spinLevel(), landing = reelLandOptions(level);
		return {
			...baseSpinOptions(),
			...spraySpinOptions(SYMBOL_SIZE, level),
			...reelBeat.options(reelIndex, level, last ? reelOvershootMotion(SYMBOL_SIZE, SYMBOL_SIZE / MS_PER_CELL[level], landing).peakMs : 0),
			reelLandOvershoot: landing,
		};
	};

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
	// The free-spin Chef meter, straight from the last banditMeter event (full
	// state, never a delta). level 0 = before the first rung; mult is what the
	// next collection is multiplied by. Reset by freeSpinTrigger.
	banditMeter: { count: 0, level: 0, mult: 1, nextAt: 4 as number | null },
	// The cells a win presentation keeps lit, as "reel,row" keys, or null when
	// nothing is being presented. WinWays decides it; WinScrim draws it, from
	// inside Board, because the dimming has to sit BETWEEN the resting tiles and
	// the winning ones — see WinScrim for why that could not stay in WinWays.
	winLitCells: null as string[] | null,
	winActStarts: {} as Record<string, number>,
	winActHits: {} as Record<string, number>,
	winDimAlpha: 0.62,
	winMotionRates: {} as Record<string, number>,


	// Where the mascot's hand is at the moment he lets go of a grenade, in
	// MAIN-LAYOUT coordinates — or null when he is not on screen at all, which is
	// every layout too narrow to stand him beside the board (see Mascot.svelte).
	//
	// Published by Mascot and read by TransitionAnimation. It goes through state
	// rather than an event because the transition needs it at the instant it
	// starts, not whenever the mascot last happened to broadcast.
	mascotThrowOrigin: null as { x: number; y: number } | null,
});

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
		scale: usesBar ? BOARD_SHRINK : 1,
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
