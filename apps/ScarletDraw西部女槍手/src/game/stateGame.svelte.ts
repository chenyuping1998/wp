import _ from 'lodash';
import { outputLagMs } from './audioClock';
import { musicClock } from './musicClock';
import { reelStops } from './beatPlan';
import { strike } from './impact.svelte';
import { jolt } from './recoil.svelte';
import { teaseDone, teaseRise } from './stage.svelte';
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

const storedHostess = (): 'scarlett' | 'delilah' => {
	if (typeof window === 'undefined') return 'scarlett';
	try {
		const v = new URLSearchParams(window.location.search).get('hostess') ?? window.localStorage.getItem('scarletDraw.hostess');
		return v === 'delilah' ? 'delilah' : 'scarlett';
	} catch {
		return 'scarlett';
	}
};

// What a landing sounds like goes out with the reel's stop (click, below): by the time the strip has settled and the
// symbols report their landing the beat is 50 ms gone. The hook stays for the engine.
const onSymbolLand = (_land: { rawSymbol: RawSymbol; reelIndex?: number; symbolIndex?: number }) => {};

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
 * 2027-01-02 (user: the rhythm): a spin's stops are ONE timetable (game/beatPlan.ts reelStops), worked out at the moment
 * the strips are built: the last reel stands on a beat of the music and the others run up to it in sixteenths; a teased
 * reel stands on a beat of its own. The engine keeps those appointments (utils-slots reelStopSchedule.landAt), and what is
 * heard with a stop (the click, a Scatter, a Wild, a poster) is sent ahead of it by what the speakers take.
 * In turbo, and without music, the same table in fixed times. A stop cut short by the button sounds on landing.
 */
export const musicBeatMs = () => {
	const beat = musicClock.beat();
	return beat === null || stateBet.isTurbo ? null : beat * 1000;
};
/** full speed: a cell takes a sixth of a sixteenth note, close to the v1 speed */
const onTheBeat = <T extends { reelSpinSpeed: number }>(base: T) => {
	const beat = musicBeatMs();
	if (beat === null) return base;
	const speed = SYMBOL_SIZE / (beat / 24);
	return { ...base, reelSpinSpeed: speed, ...('reelSpinSpeedBeforeBounce' in base ? { reelSpinSpeedBeforeBounce: speed } : {}) };
};
/** a teased reel: slower, so its symbols can be read, and it creeps over the last cells */
const TEASED = { msPerCell: 36, approachMs: 620, approachSpeedRatio: 0.16 };
const reelFxV1Schedule = (o: object) => (o as { reelStopSchedule?: { firstMs: number; gapMs: number } }).reelStopSchedule;

/** who spins next and which of them are teased; bookEventHandlerMap says so right before every spin */
let nextSpin: { reels: number[]; teased: boolean[]; planned?: (lastStopAt: number) => void } | null = null;
/** `planned`: told when the last reel will stand, as soon as the spin is timed (what follows can get ready for it) */
export const announceSpin = (reels: number[], anticipation: number[] = [], planned?: (lastStopAt: number) => void) => {
	// one entry a reel, always: a short list would leave reels without a time of their own and drop them all at once
	nextSpin = { reels, teased: reels.map((_reel, i) => (anticipation[i] ?? 0) > 0), planned };
};
type Stop = { at: number; planMs: number; teased: boolean };
const stops: (Stop | undefined)[] = [];
/** the visible symbols a reel is about to show, for the sounds of its landing */
const landing: { scatters: number; wild: boolean; posters: number; heavy: number[] }[] = [];
const clickTimers: (ReturnType<typeof setTimeout> | undefined)[] = [];
const clicked: boolean[] = [];
/** a timer fires up to a frame late, so it goes early and the sound player places the sound itself */
const CLICK_AHEAD_MS = 70;

const click = (reelIndex: number, at?: number) => {
	if (clicked[reelIndex]) return;
	clicked[reelIndex] = true;
	// Each reel plays its own stop, pitched a step higher than the last (Sound.svelte spriteMap).
	eventEmitter.broadcast({
		type: 'soundOnce',
		name: REEL_STOP_SOUNDS[reelIndex] ?? 'sfx_reel_stop_1',
		forcePlay: !stateBet.isTurbo || stateGame.gameType === 'freegame',
		at,
	});
	const shown = landing[reelIndex];
	if (!shown) return;
	for (let i = 0; i < shown.scatters; i++) eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
	if (shown.scatters) eventEmitter.broadcast({ type: 'soundOnce', name: SCATTER_LAND_SOUND_MAP[scatterLandIndex()], at });
	else if (shown.wild) eventEmitter.broadcast({ type: 'soundBloom', cue: 'wildLand', n: reelIndex, at });
	else if (shown.posters) eventEmitter.broadcast({ type: 'soundBloom', cue: 'posterLand', n: reelIndex, at });
};

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		onReelStopping: () => {
			clearTimeout(clickTimers[reelIndex]);
			stops[reelIndex] = undefined;
			teaseDone(reelIndex);
			click(reelIndex);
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
				jolt(reelIndex === BOARD_DIMENSIONS.x - 1 ? 1.8 : 0.8);
				// a silver dollar or a watch is heavy: the reels that stand already feel it land
				for (const row of landing[reelIndex]?.heavy ?? []) strike(reelIndex, row, 0.34 + 0.06 * reelIndex);
			}
		},
		onSymbolLand,
	});

	const timings = () => {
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
	reel.reelState.spinOptions = () => {
		const options = timings(), stop = stops[reelIndex];
		if (!stop || !reelFxV1Schedule(options)) return options;
		const reelStopSchedule = { firstMs: stop.planMs, gapMs: 0, anticipated: true, landAt: stop.at };
		if (!stop.teased) return { ...options, reelStopSchedule };
		const land = (options as { reelLandOvershoot?: object }).reelLandOvershoot;
		return {
			...options, reelStopSchedule, reelSpinSpeed: SYMBOL_SIZE / TEASED.msPerCell,
			...(land ? { reelLandOvershoot: { ...land, approachMs: TEASED.approachMs, approachSpeedRatio: TEASED.approachSpeedRatio } } : {}),
		} as typeof options;
	};
	const { prepareToSpin, spin } = reel;
	reel.prepareToSpin = (options) => {
		const order = nextSpin?.reels ?? _.range(BOARD_DIMENSIONS.x);
		if (reelIndex === order[0]) {
			// the strips are about to be built: this is the moment the whole spin is timed from
			const now = performance.now();
			reel.reelState.spinType = options.spinType;
			const table = reelFxV1Schedule(timings());
			const at = table && reelStops({
				now, teased: nextSpin?.teased ?? order.map(() => false), beat: musicBeatMs(), grid: (beats, from) => musicClock.nextAt(beats, from), table,
			});
			order.forEach((k, i) => {
				clearTimeout(clickTimers[k]);
				clicked[k] = false;
				stops[k] = at ? { at: at[i], planMs: at[i] - now, teased: nextSpin?.teased[i] ?? false } : undefined;
			});
			if (at) {
				// what a teased reel does to the picture, and the drum run that stops with it
				const beat = musicBeatMs();
				order.forEach((k, i) => {
					if (!nextSpin?.teased[i]) return;
					const from = at[i - 1] ?? now, last = i === order.length - 1;
					teaseRise(k, BOARD_DIMENSIONS.x, from, at[i], beat, last);
					if (beat !== null) eventEmitter.broadcast({ type: 'soundBloom', cue: 'teaseRun', n: Math.max(1, Math.min(4, Math.round((at[i] - from) / beat))), at: at[i] });
				});
				nextSpin?.planned?.(at[at.length - 1]);
			}
		}
		const seen = (options.symbols as RawSymbol[]).slice(1, BOARD_DIMENSIONS.y + 1).filter((_s, i) => !stateGame.heldCells.includes(`${reelIndex},${i + 1}`));
		landing[reelIndex] = { scatters: seen.filter((x) => x.name === 'S').length, wild: seen.some((x) => x.name === 'W'), posters: seen.filter((x) => x.name === 'B').length,
			heavy: (options.symbols as RawSymbol[]).flatMap((x, row) => (row >= 1 && row <= BOARD_DIMENSIONS.y && (x.name === 'S' || x.name === 'W') && !stateGame.heldCells.includes(`${reelIndex},${row}`) ? [row] : [])) };
		if (reelIndex === order[order.length - 1]) nextSpin = null;
		return prepareToSpin(options);
	};
	reel.spin = () => {
		const at = stops[reelIndex]?.at;
		if (at !== undefined) clickTimers[reelIndex] = setTimeout(() => click(reelIndex, at), at - outputLagMs() - CLICK_AHEAD_MS - performance.now());
		return spin();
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
	// Second Shot: cells ("reel,row") that stay put while the others spin, so they do not land again
	heldCells: [] as string[],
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
	// played — game/hostessPlay.svelte.ts). Stored in localStorage by the pick cards; ?hostess=delilah overrides.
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
