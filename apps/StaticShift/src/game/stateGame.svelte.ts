import _ from 'lodash';
import type { Tween } from 'svelte/motion';

import { stateBet } from 'state-shared';
import { createEnhanceBoard } from 'utils-slots';
import { createReelForSpinning } from './reelForSpinning.svelte';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import type { GameType, RawSymbol, SymbolState } from './types';
import { stateLayoutDerived } from './stateLayout';
import { winLevelMap } from './winLevelMap';
import { eventEmitter } from './eventEmitter';
import {
	SYMBOL_SIZE,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
 SPIN_OPTIONS_FREEGAME,
	SPIN_OPTIONS_FAST,
	SPIN_OPTIONS_TURBO_FREEGAME,
	INITIAL_SYMBOL_STATE,
	SCATTER_LAND_SOUND_MAP,
} from './constants';
import { boardPlacement, type BoardPlacement } from './stageLayout';

const onSymbolLand = ({ rawSymbol, reelIndex }: { rawSymbol: RawSymbol; reelIndex?: number }) => {
	if (rawSymbol.name === 'S') {
		eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		eventEmitter.broadcast({
			type: 'soundOnce',
			name: SCATTER_LAND_SOUND_MAP[scatterLandIndex()],
		});
	}

	// a Signal Pack set down on the reels — quiet, it lands often
	if (rawSymbol.name === 'P') eventEmitter.broadcast({ type: 'soundSackLand' });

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
		});
	}
};

// Listed rather than built with a template literal: `sfx_reel_stop_${n}` widens
// to plain string, losing the SoundEffectName check, and would silently produce
// a name that does not exist if the reel count ever changed. The index fallback
// below covers that case too.
const REEL_STOP_SOUNDS = [
	'sfx_reel_stop_1',
	'sfx_reel_stop_2',
	'sfx_reel_stop_3',
	'sfx_reel_stop_4',
	'sfx_reel_stop_5',
] as const;

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		// the stop button cuts a tease short like any other spin
		getAnticipationIsStoppable: () => true,
		// cells on screen stay mounted through a spin's strip exchanges (BoardBase is keyed by id; Hairpin Heat
		// review-1211, ported 12-13; this game's own reel copy reelForSpinning.svelte.ts carries the option;
		// guard design/check_board_keyed.mjs)
		keepCellsMounted: true,
		onReelStopping: () => {
			// Every reel stops audibly, including split ones — see the note in
			// onSymbolLand. Gen-2 silenced locked reels because they were a wall of
			// Wild that had not moved; a split reel spins and lands like any other.
			//
			// Each reel plays its own stop, pitched a step higher than the last
			// (see SPRITE_TO_CN in Sound.svelte). This used to be hardcoded to _1,
			// so all five reels landed on one identical click and _2.._5 were dead.
			eventEmitter.broadcast({
				type: 'soundOnce',
				name: REEL_STOP_SOUNDS[reelIndex] ?? 'sfx_reel_stop_1',
				// The free game forces the click through in turbo: its reels land one
				// at a time under turbo, and a stop you can see but not hear is worse
				// than either.
				forcePlay: !stateBet.isTurbo || stateGame.gameType === 'freegame',
			});
			// The housing takes the hit too — a much lighter version of the win
			// recoil, so a symbol landing reads as weight arriving in the frame
			// rather than a sprite appearing. Skipped in turbo, where five recoils
			// inside half a second would just be noise.
			// Same reasoning as the reel-stop click above.
			if (!stateBet.isTurbo || stateGame.gameType === 'freegame') {
				eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.0 });
			}
		},
		onSymbolLand: ({ rawSymbol, symbolIndex }) => {
 if (symbolIndex < 1 || symbolIndex > 4) return;
 onSymbolLand({ rawSymbol, reelIndex });
 if (rawSymbol.name === 'W' || rawSymbol.name === 'S') eventEmitter.broadcast({type:'boardFrameImpact', strength: rawSymbol.name === 'W' ? 1 : 0.7});
},
	});

	reel.reelState.spinOptions = () => {
		// Checked BEFORE spinType: the free game asks for a
		// NORMAL spin even in turbo (see the reveal handler), so keying its profile
		// off spinType would have handed it the base-game timings — turbo would
		// have had no effect in the feature at all rather than too much.
		if (stateGame.gameType === 'freegame') return stateBet.isTurbo ? SPIN_OPTIONS_TURBO_FREEGAME : SPIN_OPTIONS_FREEGAME;
		if (reel.reelState.spinType !== 'fast') return SPIN_OPTIONS_DEFAULT;
		return SPIN_OPTIONS_FAST;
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
 winCelebrationShow: false,
	multiplierBoard: [] as (MultiplierSymbol | undefined)[][],
	scatterCounter: 0,
	// The free-spin Relay meter, straight from the last banditMeter event (full
	// state, never a delta). level 0 = before the first rung; mult is what the
	// next collection is multiplied by. Reset by freeSpinTrigger.
	banditMeter: { count: 0, level: 0, mult: 1, nextAt: 4 as number | null },
	// The cells a win presentation keeps lit, as "reel,row" keys, or null when
	// nothing is being presented. WinWays decides it; WinScrim draws it, from
	// inside Board, because the dimming has to sit BETWEEN the resting tiles and
	// the winning ones — see WinScrim for why that could not stay in WinWays.
	winLitCells: null as string[] | null,


	// Where the mascot's hand is at the moment he lets go of a grenade, in
	// MAIN-LAYOUT coordinates — or null when he is not on screen at all, which is
	// every layout too narrow to stand him beside the board (see Mascot.svelte).
	//
	// Published by Mascot and read by TransitionAnimation. It goes through state
	// rather than an event because the transition needs it at the instant it
	// starts, not whenever the mascot last happened to broadcast.
	mascotThrowOrigin: null as { x: number; y: number } | null,
});

// Where the board stands: sized to the room the game's own bet bar (bar v3,
// components/ui/MummyBar.svelte) leaves on the SCREEN, with the cast's strip
// kept beside it — see stageLayout.ts. Before the bar it was centred above the
// shared strip at a fixed 0.89 inside the letterboxed game box. Memoised per
// canvas size: frame, reels, wins and the cast all ask for it every frame.
let boardMemo: { key: string; board: BoardPlacement } | null = null;
const boardLayout = () => {
	const canvas = stateLayoutDerived.canvasSizes();
	const layoutType = stateLayoutDerived.layoutType();
	const key = `${canvas.width}x${canvas.height}:${layoutType}`;
	if (boardMemo?.key !== key) {
		boardMemo = {
			key,
			board: boardPlacement({ canvas, main: stateLayoutDerived.mainLayout(), standard: stateLayoutDerived.mainLayoutStandard(), layoutType }),
		};
	}
	const { board } = boardMemo;
	return {
		x: board.x,
		y: board.y,
		scale: board.scale,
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
