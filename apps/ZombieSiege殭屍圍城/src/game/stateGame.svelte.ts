import { barFootprint } from './barFootprint.svelte';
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
import { zombieMoanCue } from './zombieLooks';
import { createReelBeat } from './reelBeat';
import { landCues, landCuesStart } from './landCues';
import { musicClock, delayTo, until } from './musicClock';
import {
	FRAME_INK_W,
	FRAME_INK_H,
	SYMBOL_SIZE,
	BOARD_SIZES,
	INITIAL_BOARD,
	BOARD_DIMENSIONS,
	SPIN_OPTIONS_DEFAULT,
	SPIN_OPTIONS_FAST,
	INITIAL_SYMBOL_STATE,
	REEL_LENGTH,
	artNameOf,
} from './constants';

let zombieLandVoices = 0;
export const prepareZombieLandVoices = (board: RawSymbol[][]) => {
	const visibleZombies = board.flatMap((reel) => reel.slice(1, BOARD_DIMENSIONS.y + 1))
		.filter((cell) => cell.name === 'Z').length;
	zombieLandVoices = visibleZombies > 3 ? 1 : visibleZombies;
};

// ── the reels' rhythm (reelBeat.ts) ───────────────────────────────────────
const LAST_REEL = BOARD_DIMENSIONS.x - 1;
const reelBeat = createReelBeat(SYMBOL_SIZE, BOARD_DIMENSIONS.x, REEL_LENGTH);
const spinLevel = () => (stateBet.isTurbo ? 1 : 0);
/** the strips already running when their result comes in (the pre-spin at the press) */
const running = new Set<number>();
/** A reel down earlier than this before its beat was stopped by the player: nothing waits for the beat. */
const SLAM_MS = 70;
/** a stop is handed over this long before it has to be: a busy page's timers are late */
const TELL_MS = 40;
/** performance.now() of the beat a reel is landing on right now; undefined on a slam */
export const landingAt = (reelIndex: number) => {
	const at = reelBeat.stop(reelIndex)?.at;
	return at !== undefined && Math.abs(performance.now() - at) <= SLAM_MS ? at : undefined;
};
/** the row lets go: what is still due from the last board is not heard over the running reels */
const reelsStart = (fromRest: boolean) => {
	eventEmitter.broadcast({ type: 'soundActsStop' });
	eventEmitter.broadcast({ type: 'soundReelBed', level: 1 });
	landCuesStart();
	told.fill(false);
	flares = 0;
	// the strips are pulled up against the housing and let go: it is felt and heard as they turn
	const turnAt = reelBeat.start(spinLevel(), fromRest);
	const strength = stateBet.isTurbo ? 0.3 : 0.5;
	eventEmitter.broadcast({ type: 'soundCue', name: 'reel_go', volume: stateBet.isTurbo ? 0.5 : 0.8, delay: delayTo(turnAt) });
	void until(turnAt).then(() => eventEmitter.broadcast({ type: 'boardFrameImpact', strength }));
};

// What a stop sounds like is handed over before the reel is down, or it would be heard behind the picture (audioClock.ts).
// Once handed over the reel is as good as down: a quick-stop after that changes nothing. One before it speaks for itself.
/** reels whose stop has been handed over */
const told = [false, false, false, false, false];
/** flares heard so far this spin */
let flares = 0;
const timers: ReturnType<typeof setTimeout>[] = [];
/** the visible symbols' own voices, from the top: a flare on the stop, a zombie a sixteenth after it, clear of the clank */
const symbolVoices = (symbols: readonly RawSymbol[], delay: number) => {
	for (const symbol of symbols) {
		if (symbol.name === 'Z' && zombieLandVoices > 0) {
			zombieLandVoices -= 1;
			eventEmitter.broadcast({ type: 'soundCue', name: zombieMoanCue(symbol.look), volume: 0.55, delay: delay + musicClock.beat() / 4 });
		}
		if (symbol.name === 'S') {
			flares = Math.min(5, flares + 1);
			eventEmitter.broadcast({ type: 'soundCue', name: `flare_${flares as 1 | 2 | 3 | 4 | 5}`, delay });
		}
	}
};
/** `at`: the beat it lands on; undefined: it is down already, off the plan */
const tellStop = (reelIndex: number, symbols: readonly RawSymbol[], at: number | undefined) => {
	if (told[reelIndex]) return;
	told[reelIndex] = true;
	// One click for every reel, a heavier one for a reel that was teased
	const teasing = (stateGame.anticipation[reelIndex] ?? 0) > 0;
	const delay = at === undefined ? 0 : delayTo(at);
	eventEmitter.broadcast({ type: 'soundOnce', name: teasing ? 'sfx_reel_stop_tease' : 'sfx_reel_stop', forcePlay: !stateBet.isTurbo, delay });
	const next = at === undefined ? undefined : reelBeat.stop(reelIndex + 1);
	// fewer reels running, a thinner bed; a tease has its own and a riser to its beat
	eventEmitter.broadcast({ type: 'soundReelBed', level: at === undefined ? 0 : next?.teased ? 0.25 : (LAST_REEL - reelIndex) / LAST_REEL, at });
	if (next?.teased) eventEmitter.broadcast({ type: 'soundTeaseRise', at: next.at });
	symbolVoices(symbols, delay);
	// what the symbols do next (game/landCues.ts)
	for (const cue of landCues(reelIndex, symbols.map(artNameOf), stateBet.isTurbo))
		eventEmitter.broadcast({ type: 'soundCue', name: cue.name, volume: cue.volume, rate: cue.rate, delay: delay + cue.beats * musicClock.beat(), act: true });
};

const onSymbolLand = ({ rawSymbol, symbolIndex }: { rawSymbol: RawSymbol; symbolIndex?: number }) => {
	// The padding rows (index 0 and 5) land with the board but are not on it.
	if (symbolIndex !== undefined && (symbolIndex < 1 || symbolIndex > BOARD_DIMENSIONS.y)) return;
	// its sound went with the reel's stop (tellStop)
	if (rawSymbol.name === 'S') eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
};

const board = _.range(BOARD_DIMENSIONS.x).map((reelIndex) => {
	const reel = createReelForSpinning({
		reelIndex,
		symbolHeight: SYMBOL_SIZE,
		initialSymbols: INITIAL_BOARD[reelIndex],
		initialSymbolState: INITIAL_SYMBOL_STATE,
		heavyLanding: () => reelIndex === BOARD_DIMENSIONS.x - 1,
		onReelStopping: () => {
			clearTimeout(timers[reelIndex]);
			const symbols = reel.reelState.symbols.filter((symbol) => symbol.symbolIndex >= 1 && symbol.symbolIndex <= BOARD_DIMENSIONS.y).map((symbol) => symbol.rawSymbol);
			tellStop(reelIndex, symbols, landingAt(reelIndex));
		},
		onSymbolLand,
	});

	const { preSpin, prepareToSpin } = reel;
	reel.preSpin = (options) => {
		if (reelIndex === 0) {
			reelBeat.clear();
			reelsStart(false);
		}
		running.add(reelIndex);
		return preSpin(options);
	};
	// The engine hands out the results reel by reel, 0 to 4, in one go; the plan has to exist before prepareToSpin
	// sizes the strip from it.
	reel.prepareToSpin = (options) => {
		const fromRest = !running.delete(reelIndex);
		if (reelIndex === 0 && fromRest) reelsStart(true);
		reelBeat.plan({ reel: reelIndex, level: spinLevel(), teased: options.spinType === 'anticipated', fromRest });
		const size = prepareToSpin(options);
		const visible = options.symbols.slice(1, BOARD_DIMENSIONS.y + 1);
		const at = reelBeat.stop(reelIndex)!.at;
		clearTimeout(timers[reelIndex]);
		timers[reelIndex] = setTimeout(() => tellStop(reelIndex, visible, at), at - musicClock.leadMs() - TELL_MS - performance.now());
		return size;
	};
	// Reel FX v1 (constants.ts) on the music's grid. Turbo is read from the bet state, not the reel's spin type: a
	// teased reel spins as 'anticipated' in turbo too.
	reel.reelState.spinOptions = () => ({
		...(stateBet.isTurbo ? SPIN_OPTIONS_FAST : SPIN_OPTIONS_DEFAULT),
		...reelBeat.options(reelIndex, spinLevel()),
	});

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
	currentWinTotal: 0,
	/**
	 * How many win lines are drawn right now. Debug-only bookkeeping, written by
	 * WinLines.svelte and read by `__HM_LINES__` under ?hmdebug=1 — win lines are
	 * Graphics rather than sprites, so nothing outside the game can otherwise
	 * observe them, and "a line appeared while the reels were spinning" is a bug
	 * that needs measuring rather than eyeballing.
	 */
	debugWinLineCount: 0,
	winningCells: [] as { reel: number; row: number }[],
	anticipation: [] as number[],
	/** a seeded generator for this board's cosmetic choices (game/seeded.ts) */
	spinRandom: (() => 0.5) as () => number,
	/** which free games are running: HOLD TILL DAWN, BACKUP ARRIVES, ALL-OUT ASSAULT */
	bonusType: null as null | 'FG' | 'SFG' | 'MFG',
	/** the last free spin's dawn has broken: the scene is the sunrise until the feature ends */
	dawnBroke: false,
	/** the win of the board on the reels (setWin.amount), for the score preview and tiers */
	boardWin: 0,

	// True while the feature splash is up. Read by Cast.svelte, which stands its
	// figure down for the duration.
	featureSplashShow: false,
	// True for as long as the win banner (BIG / SUPER / MEGA / EPIC / MAX WIN)
	// is on screen: nothing behind it may be dimmed.
	winCelebrationShow: false,
	/** what the crew member is asked to do (CrewFigure maps cues to clips) */
	castReaction: { kind: 'idle' as CastCue, seq: 0 },
	/** when the crew member's running act lets go (siegeNow() ms, 0 = none): ZombieStage fires on it */
	castSkillRelease: 0,
	/** the volley being cued: how many rows fire, and the seconds from one shot to the next (bookEventHandlerMap) */
	castVolley: { shots: 1, gap: 0.5, stunt: false },
	/** where the courier catches the box that comes back, in stage coordinates; null when nobody is there to */
	castCatch: null as { x: number; y: number } | null,
	/** where that shot leaves the crew member, in stage coordinates; null when nobody stands beside the board */
	castMuzzle: null as { x: number; y: number } | null,
	/** true while the MG <-> FG transition covers the scene (Transition.svelte): an `enter` waits for it to clear */
	sceneCovered: false,
});

/**
 * Crew cues:
 *   enter     the board first appears, or the scene changed
 *   watch     the reels run, or a respin starts (held until watchEnd)
 *   sigh      a tease that came to nothing
 *   winSmall  a win under 10x is drawn, once per board
 *   winBig    any board of 10x and more
 *   shoot / reshoot   the survivors on the board fire (reshoot when a sticky W in the row climbs)
 *   dawn      the last free spin's sunrise
 */
export type CastCue = 'idle' | 'enter' | 'watch' | 'watchEnd' | 'winSmall' | 'winBig' | 'sigh' | 'shoot' | 'reshoot' | 'dawn';

const BOARD_SHRINK = 1.12;

// ── portrait: fit the housing between the top strip and the WIN plate ──────
//
// Portrait draws the board in the CENTRED game box and the shared controls in
// the standard box aligned to the screen's BOTTOM (LayoutPortrait), with the
// WIN plate at 670 above the standard floor. On a tall phone (390x844) the two
// boxes leave a gap between them; at 9:16 (320x568) they coincide and the WIN
// plate sat on the bottom row of symbols, and at 425x812 on the housing's lower
// edge (QA 11-11 B4/B5). The strip above the housing (cornerLogo.portraitBand:
// logo + cast in the base game, the free-game HUD in the feature) needs
// PORTRAIT_BAND_MIN px or nothing is drawn there — which is how 320x568 lost the
// flask, the points and the ladder.
//
// So in portrait the housing is kept inside [strip floor, WIN plate top − gap]:
// moved up first, and shrunk only by what does not fit, but never below the
// width at which a side band would open (Cast.svelte's 15% test). 390x844 is
// unchanged (it already fits); 425x812 shrinks ~5%; 320x568 ~19% — there the
// strip stays too thin for logo + cast. The same size in both games,
// so the feature still opens at the base game's board size.
const HOUSING_INK = FRAME_INK_H;
const BOARD_MAX_W = 0.58; // 2026-11-15: 0.66 left the figure too small (Stone); 0.58 gives ~0.5 of the screen's height, like the sibling's
/** canvas fraction kept between the frame's bottom and the bar's top (the sibling's board almost stands on its bar) */
const BOARD_BAR_GAP = 0.025;
/** LayoutPortrait: WIN plate centre above the standard floor, its half-height (std units). */
// bar v5 upright: the tiles' top edge (floor 50 + up 122 + tile 226) and the menu square over the buy tile (96 + 18)
const PORTRAIT_WIN_Y = 512;
const PORTRAIT_WIN_HALF = 10;
/** canvas px between the housing ink and the WIN plate */
const PORTRAIT_WIN_GAP = 8;
/** cornerLogo: the clock line + gap above the strip; the strip's minimum height */
const PORTRAIT_TOP_LINE = 38;
export const PORTRAIT_BAND_MIN = 100;

const portraitFit = (y: number, scale: number) => {
	if (stateLayoutDerived.layoutType() !== 'portrait') return { y, scale };
	const canvas = stateLayoutDerived.canvasSizes();
	const main = stateLayoutDerived.mainLayout();
	const stdW = 1080;
	const stdH = 1920;
	const stdScale = Math.min(canvas.width / stdW, canvas.height / stdH);
	const stdTop = canvas.height - stdH * stdScale;
	const bottomLimit =
		stdTop + (stdH - PORTRAIT_WIN_Y - PORTRAIT_WIN_HALF) * stdScale - PORTRAIT_WIN_GAP;
	// strip floor = housing top − 6 (cornerLogo GAP); +2 so it clears the minimum
	const topLimit = PORTRAIT_TOP_LINE + PORTRAIT_BAND_MIN + 6 + 2;
	const toCanvasY = (v: number) => main.y + (v - main.height * main.anchor) * main.scale;
	const toMainY = (c: number) => (c - main.y) / main.scale + main.height * main.anchor;
	const housingHalf = (BOARD_SIZES.height * scale * HOUSING_INK * main.scale) / 2;
	const avail = bottomLimit - topLimit;
	if (avail <= 0) return { y, scale };
	// Never so small that a side band opens beside it: Cast.svelte and
	// cornerLogo.castTopStd switch to the landscape side figure once 15% of the
	// standard width is free right of the housing ink (+4% margin).
	const minHalf = (0.5 - 0.15) * stdW * stdScale * 1.04;
	// the frame (3:2 cells: wider than tall) must also fit the screen's width
	// (2026-11-14: at 390x844 the height fit alone ran three reels off the side)
	const kWidth = (canvas.width - 8) / (BOARD_SIZES.width * scale * FRAME_INK_W * main.scale);
	const k = Math.min(1, kWidth, Math.max(avail / (housingHalf * 2), minHalf / housingHalf));
	const half = housingHalf * k;
	let centre = toCanvasY(y);
	centre = Math.max(centre, topLimit + half);
	// the WIN plate wins any conflict: never under it, even if the strip thins
	centre = Math.min(centre, bottomLimit - half);
	return { y: toMainY(centre), scale: scale * k };
};

const LANDSCAPE_TOP_MARGIN = 6;
/** bar v5 keeps the bottom centre almost clear (only WIN): the board may stand lower than the tiles' tops */
const BAR_OVERLAP = 0.72;

const landscapeFit = (y: number, scale: number) => {
	if (stateLayoutDerived.layoutType() === 'portrait') return { y, scale };
	const canvas = stateLayoutDerived.canvasSizes();
	const main = stateLayoutDerived.mainLayout();
	// the bar stands on the screen's bottom edge in the standard box
	const stdScale = Math.min(canvas.width / 1920, canvas.height / 1080);
	const bottomLimit = canvas.height - uiTheme.barHeight * BAR_OVERLAP * stdScale;
	const topLimit = LANDSCAPE_TOP_MARGIN * stdScale;
	const toMainY = (c: number) => (c - main.y) / main.scale + main.height * main.anchor;
	const half = (BOARD_SIZES.height * scale * HOUSING_INK * main.scale) / 2;
	const avail = bottomLimit - topLimit;
	if (avail <= 0) return { y, scale };
	const inkW = BOARD_SIZES.width * scale * FRAME_INK_W * main.scale;
	const k = Math.min(1, avail / (half * 2), (canvas.width * BOARD_MAX_W) / inkW);
	// stand just above the bar (never above the top margin)
	const centre = Math.max(topLimit + half * k, bottomLimit - canvas.height * BOARD_BAR_GAP - half * k);
	return { y: toMainY(centre), scale: scale * k };
};

const boardLayout = () => {
	const layout = stateLayoutDerived.mainLayout();
	const usesBar = uiTheme.betBarLayout === 'compactBottom';
	// Derived from the bar's own height rather than duplicated, so the two cannot
	// drift apart: the game box and the standard box cover the same screen, so the
	// strip occupies the same fraction of each.
	const barFraction = usesBar
		? uiTheme.barHeight / stateLayoutDerived.mainLayoutStandard().height
		: 0;
	const centre = layout.height * (0.5 - barFraction * 0.5);
	const shrink = usesBar ? BOARD_SHRINK : 1;
	// centred in the area above the strip, not in the whole box
	const fit = stateLayoutDerived.layoutType() === 'portrait' ? portraitFit(centre, shrink) : landscapeFit(centre, shrink);
	const artPixel = 3.5 * fit.scale * layout.scale;
	const whole = Math.floor(artPixel);
	const scale = whole > 0 && whole / artPixel >= 0.8 ? whole / (3.5 * layout.scale) : fit.scale;
	let x = layout.width * (stateLayoutDerived.layoutType() === 'portrait' ? 0.5 : 0.54);
	if (stateLayoutDerived.layoutType() !== 'portrait' && barFootprint.right > 0) {
		// small windows: the spin tile keeps its touch size, so the cells step left of it
		const tile = (barFootprint.right - 4 - layout.x) / layout.scale + layout.width * layout.anchor;
		x = Math.max(layout.width * 0.49, Math.min(x, tile - (BOARD_SIZES.width * scale) / 2));
	}
	return {
		x,
		y: fit.y,
		scale,
		anchor: { x: 0.5, y: 0.5 },
		pivot: { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 },
		...BOARD_SIZES,
	};
};

/** MainContainer x of the frame's right ink edge (Cast.svelte: the band starts here). */
export const housingInkRight = () => {
	const b = boardLayout();
	return b.x + (BOARD_SIZES.width * b.scale * FRAME_INK_W) / 2;
};

/** MainContainer x of the frame's left ink edge (the crew's band ends here). */
export const housingInkLeft = () => {
	const b = boardLayout();
	return b.x - (BOARD_SIZES.width * b.scale * FRAME_INK_W) / 2;
};

/** MainContainer y of the frame's bottom ink edge (Cast.svelte: the figure may pass behind the frame above it). */
export const housingInkBottom = () => {
	const b = boardLayout();
	return b.y + (BOARD_SIZES.height * b.scale * FRAME_INK_H) / 2;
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

// ── debug probes ────────────────────────────────────────────────────────────
// Only attached when the page is opened with `?hmdebug=1`.
//
// Both of these earn their keep — the reel probe is what proved a stuck round
// was stuck before `motion` ever became 'spinning', and the emitter is the only
// way to summon a presentation beat that the maths produces once in thousands of
// rounds. Deleting them would mean rediscovering both the next time something is
// wrong.
//
// But a submission build is not a development build. `__HM_EMIT__` can broadcast
// any presentation event, and while it cannot touch the wallet or the maths (the
// books come from the RGS; the emitter only drives animation), a reviewer with a
// console open should not be able to make the game do arbitrary things. Behind a
// flag they are absent unless asked for, and the play shell just adds
// `&hmdebug=1` to its URL.
//
//     window.__HM_REELS__()               // motion / spinType / anticipating
//     window.__HM_EMIT__({ type: '...' }) // fire any emitter event
//     window.__HM_LINES__()               // win lines on screen right now
//     window.__HM_GAME__()                // gameType / isTurbo
//     window.__HM_TURBO__(true)           // set turbo (the toggle is canvas, not DOM)
if (typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search)) {
	(window as unknown as { __HM_REELS__: () => unknown }).__HM_REELS__ = () =>
		stateGame.board.map((reel, index) => ({
			reel: index,
			motion: reel.reelState.motion,
			spinType: reel.reelState.spinType,
			anticipating: reel.reelState.anticipating,
			// The symbols' own state, which is what actually drives the landing
			// squash. Reading it from outside is the only way to time the gap
			// between a reel arriving and its symbols reacting: measuring the
			// squash from the rendered transform cannot separate it from the
			// motion blur's vertical stretch, which is still decaying at that
			// moment and pulls the aspect ratio the other way.
			symbolState: reel.reelState.symbols[1]?.symbolState,
			names: reel.reelState.symbols.map((symbol) => symbol.rawSymbol?.name),
		}));

	// Which game is on screen, and whether turbo is on. `__HM_REELS__` returns an
	// array and probes map over it, so this is a second hook rather than a field
	// on that one. Needed because reel timing is only meaningful per game type:
	// base-game turbo lands the board as a block on purpose, feature turbo does
	// not (SPIN_OPTIONS_FAST_FREEGAME.reelStaggerInTurbo), and a probe that
	// cannot tell them apart cannot check either.
	(window as unknown as { __HM_GAME__: () => unknown }).__HM_GAME__ = () => ({
		gameType: stateGame.gameType,
		isTurbo: stateBet.isTurbo,
		betMode: stateBet.activeBetModeKey,
		// How many cells are currently holding the rest of the board dim. Anything
		// other than 0 on a settled, idle board is the leak that left the screen
		// half-dark after a free game.
		dimmedBy: stateGame.winningCells.length,
		anticipation: [...stateGame.anticipation],
	});

	// The scene behind the board on demand (QA): ('basegame' | 'freegame', 'FG' | 'SFG' | 'MFG', dawn)
	(window as unknown as { __HM_SCENE__: (game: GameType, bonus?: 'FG' | 'SFG' | 'MFG', dawn?: boolean) => void }).__HM_SCENE__ = (game, bonus, dawn = false) => {
		stateGame.gameType = game;
		stateGame.bonusType = bonus ?? null;
		stateGame.dawnBroke = dawn;
	};

	// Bet mode, settable — the same argument as __HM_TURBO__ below: the buy menu
	// is a Pixi overlay, and "a bought round must not tease" cannot be checked
	// from outside without being able to enter one.
	(window as unknown as { __HM_BETMODE__: (key: string) => string }).__HM_BETMODE__ = (key) => {
		stateBet.activeBetModeKey = key as typeof stateBet.activeBetModeKey;
		return stateBet.activeBetModeKey;
	};

	// Turbo, settable. The toggle is a Pixi button on the canvas, so nothing
	// outside the game can find it by label and every probe that wanted to
	// measure turbo timing had to guess at its coordinates — which is how one of
	// them ended up reporting "0 spins measured" after the button moved.
	(window as unknown as { __HM_TURBO__: (on: boolean) => boolean }).__HM_TURBO__ = (on) => {
		stateBet.isTurbo = on;
		return stateBet.isTurbo;
	};

	(window as unknown as { __HM_EMIT__: (event: unknown) => void }).__HM_EMIT__ = (event) =>
		eventEmitter.broadcast(event as Parameters<typeof eventEmitter.broadcast>[0]);

	// Side-character cues on demand (QA): a big win or a tease is a matter of
	// luck in the stub, so each reaction could not be looked at deliberately.
	//     __HM_CAST__('enter' | 'watch' | 'watchEnd' | 'winSmall' | 'winBig')
	(window as unknown as { __HM_CAST__: (kind: string) => void }).__HM_CAST__ = (kind) => {
		stateGame.castReaction = { kind: kind as CastCue, seq: stateGame.castReaction.seq + 1 };
	};

	// Win lines are Graphics, not sprites, so nothing outside the game can see
	// them — a screenshot catches one instant and the scene-graph probe reads
	// transforms. This counter is what makes "no line was ever drawn while a reel
	// was spinning" a measurement instead of an impression.
	(window as unknown as { __HM_LINES__: () => unknown }).__HM_LINES__ = () => ({
		count: stateGame.debugWinLineCount,
	});

	console.info('[hmdebug] __HM_REELS__, __HM_GAME__, __HM_TURBO__, __HM_EMIT__, __HM_CAST__ and __HM_LINES__ attached (audio: __HM_AUDIO__, __HM_REELSTOP__)');
}
