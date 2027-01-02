import _ from 'lodash';
import { musicClock } from './musicClock';
import type { Tween } from 'svelte/motion';

import { stateBet } from 'state-shared';
import { createEnhanceBoard, createReelForSpinning } from 'utils-slots';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { uiTheme } from 'components-ui-pixi';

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
	SPIN_OPTIONS_FAST,
	SPIN_OPTIONS_TURBO_FREEGAME,
	INITIAL_SYMBOL_STATE,
	SCATTER_LAND_SOUND_MAP,
} from './constants';

const storedHostess = (): 'roxy' | 'jade' => {
	if (typeof window === 'undefined') return 'roxy';
	try {
		const v = new URLSearchParams(window.location.search).get('hostess') ?? window.localStorage.getItem('hotLap.hostess');
		return v === 'jade' ? 'jade' : 'roxy';
	} catch {
		return 'roxy';
	}
};

const onSymbolLand = ({ rawSymbol, symbolIndex }: { rawSymbol: RawSymbol; reelIndex?: number; symbolIndex?: number }) => {
	// 2026-12-19 (user: one Scatter rang twice, and a spin with none rang once): the reel reports a landing for
	// its two hidden padding rows too (index 0 above the board, BOARD_DIMENSIONS.y + 1 below), so a Scatter in
	// the off-screen buffer was heard and counted. Only the visible rows 1..BOARD_DIMENSIONS.y count.
	if (symbolIndex !== undefined && (symbolIndex < 1 || symbolIndex > BOARD_DIMENSIONS.y)) return;
	if (rawSymbol.name === 'S') {
		eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		eventEmitter.broadcast({
			type: 'soundOnce',
			name: SCATTER_LAND_SOUND_MAP[scatterLandIndex()],
		});
	}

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

/**
 * The reels stop on the music's eighth notes (.268 s at 112 BPM, .238 s at 126; reel FX v1's own gap is 235 ms).
 * 2026-12-27: the row is planned at the moment the result goes onto the reels, not when the button was pressed - the
 * wind-up takes however long it takes, and measuring from the press left every stop somewhere else in the beat. The first
 * reel takes the first eighth at least FIRST_STOP_MS away, the others follow an eighth apart, and each strip gets that
 * moment as an appointment (utils-slots reelStopSchedule.landAt), AIM_MS early because a tween ends on the frame after.
 * Teased reels and those behind them keep the engine's own rule; turbo keeps v1's quick table; no music, no plan.
 */
const FIRST_STOP_MS = 210;
const AIM_MS = 13;
let row: { at: number; firstMs: number; gapMs: number } | null = null;
const planRow = () => {
	const now = performance.now();
	if (row && now - row.at < 150) return; // the other reels of the same row
	const beat = musicClock.beat();
	row = beat ? { at: now, firstMs: FIRST_STOP_MS + musicClock.shiftFor(1 / 2, FIRST_STOP_MS / 1000, 0) * 1000, gapMs: beat * 500 } : null;
};
const onTheBeat = <T extends object>(base: T, reelIndex: number, free: boolean) =>
	row
		? { ...base, reelStopSchedule: { firstMs: row.firstMs, gapMs: row.gapMs, ...(free ? { landAt: row.at + row.firstMs + row.gapMs * reelIndex - AIM_MS } : {}) } }
		: base;

import { seatGear } from './garageMotion.svelte';
const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		onReelStopping: () => {
			seatGear(reelIndex);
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
				// Superspin forces the click through in turbo as well: its stops are
				// the event, and a dropped reel-stop there is a missing beat rather
				// than one less click in a rapid sequence.
				// The free game joins hold and spin here: its reels now land one at a
				// time under turbo, and a stop you can see but not hear is worse
				// than either.
				forcePlay:
					!stateBet.isTurbo ||
					stateGame.gameType === 'freegame',
			});
			// The housing takes the hit too — a much lighter version of the win
			// recoil, so a symbol landing reads as weight arriving in the frame
			// rather than a sprite appearing. Skipped in turbo, where five recoils
			// inside half a second would just be noise.
			// Same reasoning as the reel-stop click above — hold and spin keeps the weight
			// in its stops no matter what turbo is set to.
			if (
				!stateBet.isTurbo ||
				stateGame.gameType === 'freegame'
			) {
				eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.12 });
			}
		},
		onSymbolLand: ({ rawSymbol, symbolIndex }) => onSymbolLand({ rawSymbol, reelIndex, symbolIndex }),
	});

	reel.reelState.spinOptions = () => {
		// Checked BEFORE spinType, which is the whole point: turbo sets spinType to
		// 'fast' and every other mode obeys it. The hold-and-spin round does not —
		// it is a reveal the player is meant to read cell by cell, and at turbo
		// speed the three respins were over before that was possible.
		// Also before spinType, and for the same reason. The free game asks for a
		// NORMAL spin even in turbo (see the reveal handler), so keying its profile
		// off spinType would have handed it the base-game timings — turbo would
		// have had no effect in the feature at all rather than too much.
		// turbo keeps reel FX v1's own quick table (half the base gaps), off the beat
		if (stateGame.gameType === 'freegame' && stateBet.isTurbo) return SPIN_OPTIONS_TURBO_FREEGAME;
		if (reel.reelState.spinType !== 'fast') return onTheBeat(SPIN_OPTIONS_DEFAULT, reelIndex, free);
		return SPIN_OPTIONS_FAST;
	};

	// free: no teased reel at or before this one (createEnhanceBoardSpin's noStop)
	let free = true;
	const prepareToSpin = reel.prepareToSpin;
	reel.prepareToSpin = (options) => {
		free = !options.noStop;
		planRow();
		return prepareToSpin(options);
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
	entryReady: false,
	performOnStop: false,
	board,
	gameType: 'basegame' as GameType,
	multiplierBoard: [] as (MultiplierSymbol | undefined)[][],
	scatterCounter: 0,
	// The cells a win presentation keeps lit, as "reel,row" keys, or null when
	// nothing is being presented. WinWays decides it; WinScrim draws it, from
	// inside Board, because the dimming has to sit BETWEEN the resting tiles and
	// the winning ones — see WinScrim for why that could not stay in WinWays.
	featureCloseup: false,
	winShade: 0,
	winLitCells: null as string[] | null,
	// Board selects one resting tile at a time. Symbol clears it when its animation finishes.
	idleAct: null as { reel: number; row: number; key: number } | null,


	// hold and spin: coins stuck to the board, evaluated at the end of the round
	// (row includes the padding offset, prize is in book cents)
	stickyPrizes: [] as { reel: number; row: number; prize: number }[],
	// Where the mascot's hand is at the moment he lets go of a grenade, in
	// MAIN-LAYOUT coordinates — or null when he is not on screen at all, which is
	// every layout too narrow to stand him beside the board (see Mascot.svelte).
	//
	// Published by Mascot and read by TransitionAnimation. It goes through state
	// rather than an event because the transition needs it at the instant it
	// starts, not whenever the mascot last happened to broadcast.
	mascotThrowOrigin: null as { x: number; y: number } | null,
	// 2026-12-20 the hostess the player plays with (SPEC §5: she decides the gameplay and which maths mode is
	// played — game/hostessPlay.svelte.ts). Stored in localStorage by the pick cards; ?hostess=jade overrides.
	hostess: storedHostess(),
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
