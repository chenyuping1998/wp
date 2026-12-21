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

const storedHostess = (): 'vesper' | 'isolde' => {
	if (typeof window === 'undefined') return 'vesper';
	try {
		const v = new URLSearchParams(window.location.search).get('hostess') ?? window.localStorage.getItem('midnightBloom.hostess');
		return v === 'isolde' ? 'isolde' : 'vesper';
	} catch {
		return 'vesper';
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
 * 2026-12-12 (user: the sounds must sit on the beat — reel stops, wins, the count's moves): the reels STOP on the
 * BGM's eighth notes. The engine's stop schedule (utils-slots reelStopSchedule) lands reel k at firstMs + k·gapMs
 * after the slide starts; the reveal handler starts the slide on an eighth (bookEventHandlerMap toGrid), the gap is
 * one eighth of the music that is playing (a third of the 6/8 dotted-quarter pulse: .20 s base, .167 s free
 * spins, .187 s hold & spin) and the reel speed is set so one cell takes a sixth of that gap — the engine rounds the
 * travel to whole cells, and whole cells are then whole sixths of an eighth, so the rounding never pulls a stop off
 * the grid. The stop click (sfx_reel_stop_n) plays from onReelStopping, so picture and sound hit the beat together.
 * Without music (no audio yet) the base timings are left alone; turbo (SPIN_OPTIONS_FAST) is never scheduled.
 */
const onTheBeat = <T extends { reelSpinSpeed: number }>(base: T) => {
	const beat = musicClock.beat();
	if (!beat) return base;
	// 12-20 Midnight Bloom's 4/4 BGM: one sixteenth (a quarter of the pulse: .179 s base, .156 s free spins), close to
	// the old 6/8 eighth; an eighth (.357 s) would have made the reels drag
	const gapMs = (beat / 4) * 1000;
	// 12-12 with reel FX v1: its table (first stop 260 ms, then every 235 ms) moves onto the grid — the first stop at
	// the first eighth after 260 ms (two eighths: .40 s base), then one per eighth; the v1 speed (34 ms a cell) is
	// almost exactly a sixth of the base eighth already
	const first = (reelFxV1Schedule(base)?.firstMs ?? gapMs * 3);
	const speed = SYMBOL_SIZE / (gapMs / 6);
	return {
		...base,
		reelSpinSpeed: speed,
		...('reelSpinSpeedBeforeBounce' in base ? { reelSpinSpeedBeforeBounce: speed } : {}),
		reelStopSchedule: { firstMs: Math.ceil(first / gapMs) * gapMs, gapMs },
	};
};
const reelFxV1Schedule = (o: object) => (o as { reelStopSchedule?: { firstMs: number; gapMs: number } }).reelStopSchedule;

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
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
		if (reel.reelState.spinType !== 'fast') return onTheBeat(SPIN_OPTIONS_DEFAULT);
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
	entryReady: false,
	board,
	gameType: 'basegame' as GameType,
	multiplierBoard: [] as (MultiplierSymbol | undefined)[][],
	scatterCounter: 0,
	// The cells a win presentation keeps lit, as "reel,row" keys, or null when
	// nothing is being presented. WinWays decides it; WinScrim draws it, from
	// inside Board, because the dimming has to sit BETWEEN the resting tiles and
	// the winning ones — see WinScrim for why that could not stay in WinWays.
	winLitCells: null as string[] | null,
	// The one settled tile playing its idle act right now (IdleSheen picks it, Symbol plays it), or null.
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
	// played — game/hostessPlay.svelte.ts). Stored in localStorage by the pick cards; ?hostess=isolde overrides.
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
