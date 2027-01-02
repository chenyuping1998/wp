import { flashScene, kickLand } from './boardKick.svelte';
import { waveBoard } from './boardWave.svelte';
import { pulseCell } from './symbolPulse.svelte';
import { sceneCue } from './sceneEvents';
import { BPM, moment, musicClock } from './musicClock';
import symbolManifest from './artBriefSymbols.json';
import { reelRhythm } from './reelRhythm';
import { lastBefore, neighbour } from './bookPlace';
import { startSpraySpinPush } from 'utils-slots';
import { armWinFly, disarmWinFly, flyProbes } from './winFly.svelte';
import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { winLevelMap, withMaxWin, type WinLevel, type WinLevelData } from './winLevelMap';
import { stateGame, stateGameDerived, type CastCue } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext, RevealBar } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS, INITIAL_BOARD, SCATTER_LAND_SOUND_MAP, SYMBOL_SIZE } from './constants';
import { LINE_LEAD, REF_TIMING, WINDUP_S, WIN_PLATE_FALL_S } from './refTiming';
import { boardSeed, seededRandom } from './seeded';
import { planMerge } from './mergePath';
import { featureScaled } from './timeScale';
import config from './config';

/**
 * Every beat here is timed from the reference game's own settings
 * (game/refTiming.ts, SPEC §2). The order of events inside a spin is the
 * math's (gamestate.py):
 *
 *   base:  reveal -> [wildTransfer] -> [winInfo -> setWin] -> setTotalWin
 *          -> [freeSpinTrigger -> updateGlobalMult]
 *   free:  updateFreeSpin -> reveal -> [wildTransfer] -> [bloodPoints]
 *          -> [updateGlobalMult -> freeSpinRetrigger]* -> [winInfo -> setWin]
 *          -> setTotalWin ... freeSpinEnd -> finalWin
 *
 * The reveal board is POST-conversion (the math has already turned the
 * successful persons into WILD), so the reels land the persons instead and
 * the real board is swapped in under the fog. The reveal handler reads one
 * event ahead to know whether this spin converts, because the character
 * raises its hand 0.4 s into the spin — before anything has landed.
 */

const LADDER = [1, 2, 3, 5, 8, 12];

// Turbo does not shorten presentation in this game (timeScale.ts: the
// reference's turbo only changes the reel stop interval and round delays).
const scaled = (ms: number) => featureScaled(ms);
const pause = (ms: number) => waitForTimeout(scaled(ms));
const featurePause = (ms: number) => waitForTimeout(featureScaled(ms));
const sec = (seconds: number) => seconds * 1000;

const cue = (kind: CastCue) => {
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1 };
};

/**
 * 12-25 (user: the rhythm tighter on the beat): what follows the reels comes in on the music. The last reel now
 * lands on a beat (reelRhythm.ts), and the pay used to start after two fixed pauses, 1.8 s later and anywhere in the
 * bar; now its first line is the first beat after the board has settled — the very next one at normal speed — so
 * landing and pay are one phrase. Turbo takes the half beats.
 */
const afterReels = () => (stateBet.isTurbo ? { min: 0.36, beats: 0.5 } : { min: 0.55, beats: 1 });
/** seconds to the beat the next act of the round comes in on: straight from the reels, or after a conversion or the ladder */
const untilNextAct = (fromReels: boolean) => {
	const { min, beats } = afterReels();
	return fromReels ? reelRhythm.untilBeatAfterLastHit(min, beats) : 0.25 + musicClock.untilNextAfter(0.25, beats);
};
/** the board alone on screen before the round goes on, when nothing on it pays or converts (s) */
const quietBoard = () => (stateBet.isTurbo ? 0.12 : 0.26);

/** the free-game trigger's phrase, in beats of the base tune from its bell; flourish: when the figure's gesture peaks (s into its clip) */
const TRIGGER = { answers: 5, burst: 3, curtain: 2, flourish: 1.98 };
/** what starts before the big win's slam (s): the figure's cheer up to its peak, the plate's fall */
const WIN_RUN_UP = { cheer: 0.4, plate: WIN_PLATE_FALL_S };

// The win lines of the round's last winInfo, kept so the board can keep showing
// them while it sits idle waiting for the next spin. playBet owns the replay.
export type WinLineDatum = {
	lineIndex: number;
	positions: { reel: number; row: number }[];
	symbolCount: number;
	win?: number;
	winWithoutMult?: number;
	multiplier?: number;
};
let lastWinLines: WinLineDatum[] = [];
export const getLastWinLines = () => lastWinLines;
export const clearLastWinLines = () => {
	lastWinLines = [];
};

const winLevelSoundsPlay = ({ winLevelData, delay = 0 }: { winLevelData: WinLevelData; delay?: number }) => {
	if (winLevelData?.alias === 'max') eventEmitter.broadcastAsync({ type: 'uiHide' });
	if (winLevelData?.sound?.sfx) {
		eventEmitter.broadcast({ type: 'soundOnce', name: winLevelData.sound.sfx, delay });
	}
	if (winLevelData?.type === 'big' || (winLevelData?.presentDuration ?? 0) > 0) {
		eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
	}
};

const winLevelSoundsStop = () => {
	eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
	eventEmitter.broadcast({
		type: 'soundMusic',
		name: stateGame.gameType === 'freegame' ? 'bgm_freespin' : 'bgm_main',
	});
	eventEmitter.broadcastAsync({ type: 'uiShow' });
};

/** The reels land the persons; the fog later reveals what they became. */
const preTransferBoard = (board: RawSymbol[][]): RawSymbol[][] =>
	board.map((reel) =>
		reel.map((cell) => (cell.name === 'W' && cell.from ? ({ name: cell.from } as RawSymbol) : cell)),
	);
// 2026-11-28 (user: the cards must not turn gold before the figure converts them): a bar's W carries no
// `from` (only the board's does), so the bars went to the reels with the WILDs already in them and the cards
// landed gold. The person is taken from the board cell the bar symbol covers (row = k·size − offset).
const preTransferBars = (bars: RevealBar[], board?: RawSymbol[][]): RevealBar[] =>
	bars.map((bar) => ({
		...bar,
		symbols: bar.symbols.map((symbol, k) => {
			if (symbol.name !== 'W') return symbol;
			if (symbol.from) return { name: symbol.from } as RawSymbol;
			// a block cut by the top edge: its first row on the board
			const cell = board?.[bar.reel]?.[Math.max(0, k * bar.size - bar.offset)];
			return cell?.name === 'W' && cell.from ? ({ name: cell.from } as RawSymbol) : symbol;
		}),
	}));

/**
 * 2026-11-30 (user: a big symbol that turned WILD showed another symbol's gold card): a bar's W carries no
 * `from`, and a W without one is drawn with the default gold art (constants symbolInfoOf), so after the
 * conversion swapped the blocks in, a 2x2 H3 could come up as the gold H1. Every bar W takes its person from
 * the board cell it covers, as preTransferBars does for the cards before the conversion.
 */
const barsWithFrom = (bars: RevealBar[], board?: RawSymbol[][]): RevealBar[] =>
	bars.map((bar) => ({
		...bar,
		symbols: bar.symbols.map((symbol, k) => {
			if (symbol.name !== 'W' || symbol.from) return symbol;
			const cell = board?.[bar.reel]?.[Math.max(0, k * bar.size - bar.offset)];
			return cell?.name === 'W' && cell.from ? ({ ...symbol, from: cell.from } as RawSymbol) : symbol;
		}),
	}));

const animateSymbols = async ({ positions }: { positions: Position[] }) => {
	const visiblePositions = positions.filter((p) => p.row >= 0 && p.row < BOARD_DIMENSIONS.y);
	if (visiblePositions.length === 0) return;
	eventEmitter.broadcast({ type: 'boardShow' });
	await eventEmitter.broadcastAsync({
		type: 'boardWithAnimateSymbols',
		symbolPositions: visiblePositions,
	});
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		// This game never teases: the reference has no anticipation at all.
		stateGame.anticipation = bookEvent.anticipation.map(() => 0);
		stateGame.bars = bookEvent.bars;
		stateGame.spinRandom = seededRandom(boardSeed(bookEvent.board));
		// last spin's blocks ride the strip off the board (Blocks.svelte); in the
		// base game the press already started that, in the free game this does
		eventEmitter.broadcast({ type: 'blocksLeave' });
		eventEmitter.broadcast({ type: 'wildTransferClear' });

		// One event ahead: does this spin convert? (SPEC §2.3 — the forecast IS
		// the promise of a WILD, so it can only be shown when one is coming.)
		const next = neighbour(bookEvents, bookEvent, 1);
		const transfer = next && next.type === 'wildTransfer' ? next.positions : null;
		stateGame.pendingTransfer = transfer;

		let forecastFired = false;
		const forecast = transfer
			? setTimeout(() => {
					forecastFired = true;
					cue('transIn');
					eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_anticipation' });
				}, scaled(sec(stateBet.isTurbo ? 0.1 : REF_TIMING.transStart)))
			: undefined;

		// Blocks merge DURING the spin (SPEC §2.2): the path is seeded by the
		// previous round's board, the frames light on the reference's schedule and
		// the block's reels are told to spin on until the merge is done.
		const merge = planMerge(
			bookEvent.bars,
			seededRandom(boardSeed(stateGame.lastBoard ?? bookEvent.board)),
			BOARD_DIMENSIONS.x,
		);
		stateGame.mergeExtra = merge.extraCells;
		// the wide strip spins into exactly what blocksSet draws after the stop
		eventEmitter.broadcast({ type: 'mergeShow', plan: merge, bars: transfer ? preTransferBars(bookEvent.bars, bookEvent.board) : barsWithFrom(bookEvent.bars, bookEvent.board) });

		const padding = config.paddingReels[bookEvent.gameType];
		// Reference books carry no padding rows (SPEC §3.4): fill them from the
		// padding reels with a seeded pick so a replay looks the same twice.
		const paddingPositions =
			bookEvent.paddingPositions?.length === padding.length
				? bookEvent.paddingPositions
				: (() => {
						const pick = seededRandom(boardSeed(bookEvent.board) + 1);
						return padding.map((reel) => Math.floor(pick() * reel.length));
					})();
		// round 26: the figure watches the reels while they run (castSpine43 lookAt, toward the lower middle
		// of the board) and looks back up once they have all landed
		const watch = flyProbes.board?.((BOARD_DIMENSIONS.x * SYMBOL_SIZE) / 2, BOARD_DIMENSIONS.y * SYMBOL_SIZE * 0.6).p ?? null;
		if (watch) stateGame.castFocus = watch;
		// 12-25: a free spin starts like a press does — the push and the whoosh with its reels' own wind-up
		// (stateGame COLD_START). They used to be at full speed in one frame, without a sound.
		if (isBonusGame && bookEvent.gameType === 'freegame') {
			startSpraySpinPush(stateBet.isTurbo);
			eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_btn_spin', gain: 0.8 });
		}
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: {
				...bookEvent,
				board: preTransferBoard(bookEvent.board),
				...(transfer ? { bars: preTransferBars(bookEvent.bars, bookEvent.board) } : {}),
				paddingPositions,
				// 1 on block reels only: the engine's 'anticipated' spin is what
				// carries the extra travel; there is no tease in this game
				anticipation: merge.anticipation,
			},
			paddingBoard: padding.map((reel) => reel.map((symbol) => ({ ...symbol }))),
		});
		eventEmitter.broadcast({ type: 'mergeHide' });
		if (watch && stateGame.castFocus === watch) stateGame.castFocus = null;
		stateGame.mergeExtra = [];
		stateGame.lastBoard = bookEvent.board;
		// One short of the feature: the figure leans in (only when it is not busy
		// with a conversion, and only in the base game, where the count matters).
		if (!transfer && bookEvent.gameType === 'basegame') {
			const scatterCells = bookEvent.board.reduce((n, reel) => n + reel.filter((s) => s.name === 'S').length, 0);
			if (scatterCells >= 4) cue('tease');
		}
		if (forecast && !forecastFired) {
			clearTimeout(forecast);
			cue('transIn');
		}

		// Big symbols over the landed cells (persons still, if a conversion follows).
		eventEmitter.broadcast({
			type: 'blocksSet',
			bars: transfer ? preTransferBars(bookEvent.bars, bookEvent.board) : barsWithFrom(bookEvent.bars, bookEvent.board),
		});
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		// a win or a conversion waits for its own beat (winInfo / wildTransfer below)
		if (next?.type !== 'winInfo' && next?.type !== 'wildTransfer') await pause(sec(quietBoard()));
	},

	wildTransfer: async (bookEvent: BookEventOfType<'wildTransfer'>, { bookEvents }: BookEventContext) => {
		if (bookEvent.positions.length === 0) return;
		// Reels stopped: the character leaps and dissolves into the swarm, the
		// swarm covers every person cell from a (seeded) random one outward.
		// 12-25: timed backwards from the beat it lands on. The light needs 0.36-0.56 s to the board; what is left over
		// goes into the wind-up (CastAlchemy draws it out), never into a pause after the throw.
		const throwS = REF_TIMING.transOutDissolve;
		const quickest = throwS + 0.36;
		let impact = quickest + (musicClock.running() ? musicClock.untilNextAfter(quickest, stateBet.isTurbo ? 0.5 : 1) : 0.1);
		if (impact > 1.2) impact = quickest + musicClock.untilNextAfter(quickest, 0.5);
		const release = Math.max(throwS, impact - 0.56);
		const thrownAt = performance.now();
		stateGame.castThrow = { at: thrownAt, release };
		cue('transOut');
		// 12-25: it opened with a bang while the figure was still winding up. A swell now, ending where the light leaves
		// the lamp; the bang is the light striking the board, on the beat (CastStream).
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_windup', delay: Math.max(0, release - WINDUP_S) });
		// round 28: the cards about to be touched pop once together as the figure casts, so the player
		// sees which ones the magic is for before the cover lands on them (symbolPulse)
		for (const p of bookEvent.positions)
			for (let i = 0; i < p.size; i++)
				for (let j = 0; j < p.size; j++)
					if (p.row + j >= 0 && p.row + j < BOARD_DIMENSIONS.y) pulseCell(p.reel + i, p.row + j);
		await waitForTimeout(release * 1000);
		// the light leaves from where the lamp really is: wait for the figure's own release (a frame or two)
		for (let n = 0; n < 5 && !(stateGame.castRelease && stateGame.castRelease.at >= thrownAt); n++) await waitForTimeout(12);
		const flight = Math.max(0.2, impact - (performance.now() - thrownAt) / 1000);

		// 11-29 (user: the cast should not hit just one of the cards — it hits the board's centre, and the
		// conversions start from there one by one): the cast lands mid-board and leaves its hub there (CastStream);
		// the cover and the reveal run outward from that point, each card linked from the hub as it gathers
		const centre = { reel: (BOARD_DIMENSIONS.x - 1) / 2, row: (BOARD_DIMENSIONS.y - 1) / 2 };
		// the swarm flies from the prop to that cell first, and only then spreads:
		// the player sees the character cause the conversion (11-23)
		await eventEmitter.broadcastAsync({ type: 'wildTransferCast', centre, flight });

		await eventEmitter.broadcastAsync({ type: 'wildTransferCover', positions: bookEvent.positions, centre });

		// Everything is hidden: put the real (converted) board under the fog.
		const reveal = lastBefore(bookEvents, bookEvent as BookEvent, 'reveal');
		if (reveal) {
			stateGameDerived.enhancedBoard.settle(reveal.board);
			eventEmitter.broadcast({ type: 'blocksSwap', bars: barsWithFrom(reveal.bars, reveal.board) });
		}
		await eventEmitter.broadcastAsync({ type: 'wildTransferReveal' });
		// the figure answers the outcome at once, out of its conducting stance (CastAlchemy)
		// round 24: the answer scales with the haul — three or more WILDs and the nod runs on into the cheer
		const wilds = bookEvent.positions.filter((p) => p.success).length;
		const outcome: CastCue = wilds >= 3 ? 'convertGreat' : wilds > 0 ? 'convertYes' : 'convertNo';
		// a big haul stirs the whole room too (sceneEvents.sceneCue, round 25)
		if (wilds >= 3) sceneCue();
		cue(outcome);
		stateGame.pendingTransfer = null;
		await pause(sec(REF_TIMING.wildOut[stateGame.gameType === 'freegame' ? 'freegame' : 'basegame']));
	},

	bloodPoints: async (bookEvent: BookEventOfType<'bloodPoints'>) => {
		stateGame.ladder.points = bookEvent.points;
		await eventEmitter.broadcastAsync({
			type: 'pointsFly',
			positions: bookEvent.positions,
			points: bookEvent.points,
		});
	},

	updateGlobalMult: async (bookEvent: BookEventOfType<'updateGlobalMult'>) => {
		stateGame.ladder.mult = bookEvent.globalMult;
		stateGame.ladder.step = Math.max(0, LADDER.indexOf(bookEvent.globalMult));
		// At feature entry this only sets the ladder (x1, or x2 for the super
		// buy); inside the feature it is the step beat: the vial bursts and the
		// giant "xN" rises (SPEC §2.5).
		if (!stateGame.featureStarted) return;
		cue('ladder');
		await eventEmitter.broadcastAsync({ type: 'ladderStep', mult: bookEvent.globalMult });
	},

	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>) => {
		// +3 spins from the ladder, never from scatters: "+3 FREE SPINS" over the
		// board, the fireball hits the ladder, the vial resets (SPEC §2.5).
		await eventEmitter.broadcastAsync({ type: 'ladderPlus', totalFs: bookEvent.totalFs });
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: stateUi.freeSpinCounterCurrent,
			total: bookEvent.totalFs,
		});
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		// the line values fly into the WIN meter, never past what these lines pay (game/winFly.svelte.ts)
		armWinFly(bookEvent.wins.reduce((sum, win) => sum + (win.win ?? 0), 0));
		stateGame.currentWinTotal = bookEvent.totalWin;

		// The character's reaction is tiered on the RAW line total, before the
		// ladder (SPEC §2.4). 25x and up is left to the banner.
		const odds = bookEvent.wins.reduce((sum, win) => sum + win.meta.winWithoutMult, 0) / 100;
		const random = stateGame.spinRandom;
		let reaction: CastCue | null = null;
		if (stateGame.gameType === 'basegame') {
			if (odds > 15 && odds < 25) reaction = random() < 0.5 ? 'win01' : 'win02';
			else if (odds >= 2 && odds <= 15) reaction = 'winSmall';
		} else if (odds <= 10) reaction = 'win01';
		else if (odds <= 15) reaction = random() < 0.5 ? 'win025' : 'win02';
		else if (odds < 25) reaction = random() < 0.5 ? 'win025' : 'win03';

		const beat = untilNextAct(neighbour(bookEvents, bookEvent, -1)?.type === 'reveal');
		// the first line's light needs its run-up before that beat (WinLines)
		const lead = (LINE_LEAD * (musicClock.beat() ?? REF_TIMING.scoreShowDuration)) / (stateBet.isTurbo && stateBet.turboLevel !== 2 ? 2 : 1);
		await pause(sec(Math.max(0, beat - lead)));
		if (reaction) cue(reaction);
		else if (odds < 2) stateGame.castImpulse = { kind: 'nod', seq: stateGame.castImpulse.seq + 1 };

		const winLineData = bookEvent.wins.map((win) => ({
			lineIndex: win.meta.lineIndex,
			positions: win.positions,
			symbolCount: win.positions.length,
			win: win.win,
			winWithoutMult: win.meta.winWithoutMult,
			multiplier: win.meta.multiplier,
		}));
		const isFreeGame = stateGame.gameType === 'freegame';
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, fast: isFreeGame });
		eventEmitter.broadcast({ type: 'winLinesHide' });
		lastWinLines = stateGame.gameType === 'basegame' ? winLineData : [];
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		disarmWinFly();
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>, { bookEvents }: BookEventContext) => {
		lastWinLines = [];
		// 12-25 (user: tighter on the beat, stronger): the trigger is one phrase in the music's own time, as long as before.
		// On a beat the tune stops dead, the hall's bell is struck and the rest of the board steps back. The Scatters
		// answer one after another on the half beats, each a step higher and harder than the last. Three beats after the
		// bell they all go off together, on the peak of the figure's flourish; two beats later the curtain.
		const beat = 1000 * (musicClock.beat() ?? 60 / (BPM[symbolManifest.theme] ?? BPM.gallery).base);
		const bellAt = performance.now() + 1000 * untilNextAct(neighbour(bookEvents, bookEvent, -1)?.type === 'reveal');
		const burstAt = bellAt + TRIGGER.burst * beat;
		const scatters = bookEvent.positions
			.filter((p) => p.row >= 0 && p.row < BOARD_DIMENSIONS.y)
			.sort((a, b) => a.reel - b.reel || a.row - b.row);

		const toBell = await moment(bellAt);
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell', delay: toBell });
		stateGame.spotCells = scatters.map(({ reel, row }) => ({ reel, row }));
		void moment(burstAt - TRIGGER.flourish * 1000).then(() => cue('trigger'));

		const steps = Math.min(TRIGGER.answers, scatters.length);
		for (let k = 0; k < steps; k++) {
			const left = await moment(burstAt - ((steps - k) * beat) / 2);
			eventEmitter.broadcast({ type: 'soundOnce', name: SCATTER_LAND_SOUND_MAP[(TRIGGER.answers - steps + k + 1) as 1 | 2 | 3 | 4 | 5], delay: left });
			eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.1 + 0.05 * k });
			scatters.forEach(({ reel, row }, i) => {
				if (Math.floor((i * steps) / scatters.length) !== k) return;
				// its own landing act once more (SymbolSprite), a pop, and the cards beside it feel it
				const card = stateGame.board[reel]?.reelState.symbols[row];
				if (card?.symbolState === 'static') card.symbolState = 'land';
				pulseCell(reel, row);
				kickLand(reel, row, 1, 0.3 + 0.08 * k);
			});
		}

		const toBurst = await moment(burstAt);
		stateGame.spotCells = [];
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_tier_hit', delay: toBurst });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2', delay: toBurst });
		eventEmitter.broadcast({ type: 'scatterBurst', positions: scatters });
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.8 });
		// the room lights with the trigger (round 20)
		flashScene(1.5);
		waveBoard(1);
		const [, toCurtain] = await Promise.all([animateSymbols({ positions: scatters }), moment(burstAt + TRIGGER.curtain * beat)]);
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin', delay: toCurtain });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// Returns at FULL BLACK (Transition.svelte): the scene becomes the feature
		// where the player cannot see it.
		await eventEmitter.broadcastAsync({ type: 'transition' });

		stateGame.gameType = 'freegame';
		stateGame.featureStarted = false;
		stateGame.ladder = { points: 0, step: 0, mult: 1 };
		eventEmitter.broadcast({ type: 'blocksClear' });
		eventEmitter.broadcast({ type: 'boardFrameGlowShow' });

		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'jng_intro_fs' });
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinIntroUpdate',
			totalFreeSpins: bookEvent.totalFs,
		});
		eventEmitter.broadcast({ type: 'freeSpinIntroHide' });
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current: 0, total: bookEvent.totalFs });
		stateUi.freeSpinCounterCurrent = 0;
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		eventEmitter.broadcast({ type: 'ladderShow' });
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerButtonShow' });
		eventEmitter.broadcast({ type: 'drawerFold' });
		// SPEC §2.6: the feature scene is on screen at 10.5 s and the first spin
		// starts at 11.5 s (castle landing = 0). Measured without this hold the
		// first spin came 1.2 s early (qa/runs/ref_bonus_1b: panel 4.7, spin 10.3);
		// with a 0.8 s hold it was still 0.6 s early (ref_bonus_1c: 10.9).
		await featurePause(sec(REF_TIMING.enterFeature.firstSpin - REF_TIMING.enterFeature.scene + 0.2));
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		stateGame.featureStarted = true;
		stateGame.winningCells = [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		// 1-based already (the reference counts from 1)
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: bookEvent.amount,
			total: bookEvent.total,
		});
		stateUi.freeSpinCounterCurrent = bookEvent.amount;
		stateUi.freeSpinCounterTotal = bookEvent.total;
	},

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>) => {
		const winLevelData = withMaxWin(winLevelMap[bookEvent.winLevel as WinLevel], bookEvent.amount);

		stateGame.winningCells = [];
		stateGame.debugWinLineCount = 0;
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGameDerived.enhancedBoard.settle(stateGameDerived.boardRaw());
		eventEmitter.broadcast({ type: 'boardShow' });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// the panel comes in on a beat, and its count ends on one (FreeSpinOutro)
		const delay = await moment(musicClock.nextAt(1));
		eventEmitter.broadcast({ type: 'boardFrameGlowHide' });
		eventEmitter.broadcast({ type: 'ladderHide' });
		eventEmitter.broadcast({ type: 'freeSpinOutroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel', delay });
		winLevelSoundsPlay({ winLevelData, delay });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroCountUp',
			amount: bookEvent.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'freeSpinOutroHide' });
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
		await eventEmitter.broadcastAsync({ type: 'transition', exit: true });
		// In the black: back to the base game with a fresh board.
		stateGame.gameType = 'basegame';
		// winLevelSoundsStop() above ran while gameType was still 'freegame', so
		// it re-armed the feature music; switch back to the base-game score here,
		// where the screen actually returns to the base game.
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
		stateGame.winningCells = [];
		stateGame.ladder = { points: 0, step: 0, mult: 1 };
		eventEmitter.broadcast({ type: 'blocksClear' });
		stateGameDerived.enhancedBoard.settle(INITIAL_BOARD);
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerUnfold' });
		eventEmitter.broadcast({ type: 'drawerButtonHide' });
	},

	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		const winLevelData = withMaxWin(winLevelMap[bookEvent.winLevel as WinLevel], bookEvent.amount);
		// Nothing under BIG gets a banner or a count-up (SPEC §2.7).
		if (winLevelData.type !== 'big') return;
		// Bring the whole board back up before the banner goes over it.
		stateGame.winningCells = [];
		// 12-25 (user: tighter on the beat): the slam is a beat of the music (a half beat in turbo), and everything runs
		// up to it: the figure is already on its way into the cheer that peaks there, and the plate is on its way down
		// and lands there. It used to start falling on the beat and hang there a third of a second later. Then it climbs
		// from BIG, two beats a tier (Win.svelte).
		const slamAt = musicClock.nextAt(stateBet.isTurbo ? 0.5 : 1, WIN_RUN_UP.cheer);
		await moment(slamAt - WIN_RUN_UP.cheer * 1000);
		cue('winBig');
		await moment(slamAt - WIN_RUN_UP.plate * 1000);
		if (winLevelData.alias === 'max') void eventEmitter.broadcastAsync({ type: 'uiHide' });
		eventEmitter.broadcast({ type: 'winShow' });
		await eventEmitter.broadcastAsync({
			type: 'winUpdate',
			amount: bookEvent.amount,
			winLevelData,
			slamAt,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'winHide' });
		// 12-25: the plate takes 0.4 s to fade; in the free games and on autoplay the next reels were already turning behind it
		await waitForTimeout(240);
	},

	finalWin: async () => {
		if (stateUi.freeSpinCounterShow) {
			eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
			stateUi.freeSpinCounterShow = false;
		}
		eventEmitter.broadcast({ type: 'ladderHide' });
		if (stateGame.gameType !== 'basegame') stateGame.gameType = 'basegame';
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_end' });
	},

	createBonusSnapshot: async (bookEvent: BookEventOfType<'createBonusSnapshot'>) => {
		const { bookEvents } = bookEvent;

		function findLastBookEvent<T>(type: T) {
			return _.findLast(bookEvents, (event) => event.type === type) as BookEventOfType<T> | undefined;
		}

		const lastFreeSpinTriggerEvent = findLastBookEvent('freeSpinTrigger' as const);
		const lastUpdateFreeSpinEvent = findLastBookEvent('updateFreeSpin' as const);
		const lastSetTotalWinEvent = findLastBookEvent('setTotalWin' as const);
		const lastGlobalMult = findLastBookEvent('updateGlobalMult' as const);
		const lastPoints = findLastBookEvent('bloodPoints' as const);

		if (lastFreeSpinTriggerEvent) await playBookEvent(lastFreeSpinTriggerEvent, { bookEvents });
		if (lastUpdateFreeSpinEvent) playBookEvent(lastUpdateFreeSpinEvent, { bookEvents });
		if (lastSetTotalWinEvent) playBookEvent(lastSetTotalWinEvent, { bookEvents });

		// A replay (and a round resumed in the base game) starts before any free spin: no ladder and no flask yet. They used
		// to come up over the base game (12-25), and the feature counted as already running when its trigger came.
		if (!lastFreeSpinTriggerEvent) return;

		// Rebuild the ladder a resumed round left off at.
		const mult = lastGlobalMult?.globalMult ?? 1;
		stateGame.ladder = {
			points: lastPoints?.points ?? 0,
			step: Math.max(0, LADDER.indexOf(mult)),
			mult,
		};
		stateGame.featureStarted = true;
		eventEmitter.broadcast({ type: 'ladderShow' });
	},
};
