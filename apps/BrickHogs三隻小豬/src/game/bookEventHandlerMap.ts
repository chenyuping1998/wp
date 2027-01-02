import _ from 'lodash';

import { recordBookEvent, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi, stateUrlDerived } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { stateGame, stateGameDerived, type CastCue, spinTurnSeconds } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS, INITIAL_BOARD, BOARD_NUMBER_MULTIPLE, BIG_WIN_MULTIPLE, SCORE_PREVIEW_MULTIPLES } from './constants';
import { REF_TIMING } from './refTiming';
import { hashString, seededRandom } from './seeded';
import { featureScaled, turboPick } from './timeScale';
import config from './config';
import type { BookHouse } from './typesBookEvent';
import { landActsRemainingMs } from './symbolFrameAct';
import { triggerSpinBreath } from './spinBreath.svelte';
import { heroPick } from './heroPick.svelte';
import { musicClock, delayTo, until } from './musicClock';
import { TRANSITION_MS } from './transitionFlag';
import type { CrewDialogue } from '../components/Sound.svelte';

/**
 * Brick Hogs's book events, in the math's order (math-sdk/games/BrickHogs三隻小豬/gamestate.py):
 *
 *   spin:   reveal -> [houseBuild] -> [winInfo] -> [setWin] -> setTotalWin
 *   base:   spin -> (wolfBlow -> [reveal {respin} -> wins])* up to three breaths, while a house stands
 *   round:  base -> [freeSpinTrigger {bonusType FG|SFG|MFG, houses, multiplier}]
 *           -> (updateFreeSpin -> spin -> [wolfBlow])* -> freeSpinEnd -> finalWin
 *   wincap  may follow a winInfo: the math stops adding, the cap banner shows.
 *
 * Every handler awaits its presentation; an event with no entry here would
 * hang the round silently, so the map and typesBookEvent.ts change together.
 * Timing: REF_TIMING (refTiming.ts) and the houses' own beats (HouseStage.svelte).
 * Neighbouring events are found by `event.index`, never by array position: a resumed round's list starts with one
 * extra snapshot event.
 *
 * Which pig plays it is the front end's choice and never in the book. The houses are drawn by HouseLayer; the cells
 * under them are set to W here.
 */

/** where the bang is in the cues preview, preview_big and trigger_big (the sound order sheet), s */
const PREVIEW_HIT = 1.1;
const TRIGGER_BANG = 1.05;

const sec = (seconds: number) => seconds * 1000;
const pause = (seconds: number) => waitForTimeout(sec(seconds));
// A symbol that just landed finishes its landing drawings before the next spin or the trigger takes its cell over.
// A round the player starts with a press is not held (actor.ts).
const landActsDone = async () => {
	const ms = landActsRemainingMs();
	if (ms > 0) await waitForTimeout(ms + 17);
};

const cue = (kind: CastCue) => {
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1 };
};
const speak = (line: CrewDialogue) =>
	eventEmitter.broadcast({ type: 'soundCrewDialogue', hero: heroPick.hero, line });

// The win lines of the round's last winInfo, kept so the board can keep showing
// them while it sits idle waiting for the next spin. playBet owns the replay.
export type WinLineDatum = {
	lineIndex: number;
	symbol: string;
	positions: { reel: number; row: number }[];
	symbolCount: number;
	win?: number;
	winWithoutMult?: number;
	multiplier?: number;
};
// The idle replay must only ever show the board that is on screen: every
// board change (a reveal, the base board coming back after a feature) clears
// this, so a free spin's lines are never redrawn over the restored base board
// (self-check 2026-11-14 H14). `lastWinTotal` is set only on a capped board,
// whose per-line amounts are not shown (H16): one total instead.
let lastWinLines: WinLineDatum[] = [];
let lastWinTotal: number | undefined;
export const getLastWinLines = () => lastWinLines;
export const getLastWinTotal = () => lastWinTotal;
export const clearLastWinLines = () => {
	lastWinLines = [];
	lastWinTotal = undefined;
};

// The level stings, the haul and the till under them belong to their screens (Win.svelte, FreeSpinOutro.svelte).
const winLevelSoundsStop = () => {
	eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
	eventEmitter.broadcast({
		type: 'soundMusic',
		name: stateGame.gameType === 'freegame' ? 'bgm_freespin' : 'bgm_main',
	});
};

const isVisible = (p: Position) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y;

const animateSymbols = async ({ positions }: { positions: Position[] }) => {
	const visiblePositions = positions.filter(isVisible);
	if (visiblePositions.length === 0) return;
	eventEmitter.broadcast({ type: 'boardShow' });
	await eventEmitter.broadcastAsync({
		type: 'boardWithAnimateSymbols',
		symbolPositions: visiblePositions,
	});
};

/** Events of the board this event belongs to: from its reveal up to the next one. */
const boardEvents = (bookEvents: BookEvent[], index: number) => {
	const start = _.findLast(bookEvents, (event) => event.type === 'reveal' && event.index <= index)?.index ?? -1;
	const rest = bookEvents.filter((event) => event.type !== 'createBonusSnapshot' && event.index > start);
	const end = rest.findIndex((event) => event.type === 'reveal' || event.type === 'updateFreeSpin');
	return end < 0 ? rest : rest.slice(0, end);
};

/**
 * The seed of a board's cosmetic choices . The client is never told the book id, so
 * the round is identified by its own content: the first board and the final win. A replay plays identically.
 */
const boardSeed = (bookEvents: BookEvent[], index: number) => {
	const first = bookEvents.find((event) => event.type === 'reveal') as BookEventOfType<'reveal'> | undefined;
	const final = bookEvents.find((event) => event.type === 'finalWin') as BookEventOfType<'finalWin'> | undefined;
	const roundId = hashString(
		`${first ? first.board.map((reel) => reel.map((cell) => cell.name).join(',')).join('/') : ''}|${final?.amount ?? 0}`,
	);
	return (roundId ^ Math.imul(index + 1, 0x9e3779b1)) >>> 0;
};

/** The win of this board, in book units: its winInfo total (setWin is absent on a capped board). */
const boardWinOf = (bookEvents: BookEvent[], index: number) => {
	const win = boardEvents(bookEvents, index).find((event) => event.type === 'winInfo') as
		| BookEventOfType<'winInfo'>
		| undefined;
	return win?.totalWin ?? 0;
};

/** Book units -> bet multiples. */
const multiple = (amount: number) => amount / 100;

/** the pig's small-win nod plays once per board */
let castWinCuedThisBoard = false;
/** a house went up on this board: its pay gets the big reaction, not the nod */
let builtThisBoard = false;

/** Whether a house still goes up on this board: the pig keeps watching. */
const featureAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some((event) => event.index > index && event.type === 'houseBuild');

const WILD = { name: 'W', wild: true } as RawSymbol;
/** the math draws the board under the houses; the cells they stand on are WILD */
const pave = (houses: readonly Position[]) =>
	houses.forEach((p) => {
		const symbol = stateGame.board[p.reel]?.reelState.symbols[p.row];
		if (!symbol || symbol.rawSymbol === WILD || symbol.rawSymbol.name === 'W') return;
		lifted.push({ symbol, rawSymbol: symbol.rawSymbol });
		symbol.rawSymbol = WILD;
	});
/** what the houses stand on, put back before one falls or the reels run, so no house shows under a house */
let lifted: { symbol: { rawSymbol: RawSymbol }; rawSymbol: RawSymbol }[] = [];
export const liftHouses = () => {
	lifted.forEach(({ symbol, rawSymbol }) => (symbol.rawSymbol = rawSymbol));
	lifted = [];
};

/**
 * A base-game respin is a second `reveal` in the book, and the shared checkIsMultipleRevealEvents takes that for a
 * feature: here only the free games are one.
 */
export const isFeatureRound = (bookEvents: readonly BookEvent[]) => bookEvents.some((event) => event.type === 'freeSpinTrigger' || (event.type === 'createBonusSnapshot' && event.bookEvents.some((e) => e.type === 'freeSpinTrigger')));

const showSpinCount = (current: number, total: number) => {
	stateUi.freeSpinCounterShow = true;
	stateUi.freeSpinCounterCurrent = current;
	stateUi.freeSpinCounterTotal = total;
	eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
	eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current, total });
};

/** the free games' scene, count and empty stage; also how a round resumed half way comes back */
const enterFreeGames = (trigger: BookEventOfType<'freeSpinTrigger'>, current = 0) => {
	stateGame.gameType = 'freegame';
	stateGame.bonusType = trigger.bonusType;
	cue('enter');
	eventEmitter.broadcast({ type: 'houseClear' });
	showSpinCount(current, trigger.totalFs);
};

/** the houses and the multiplier after everything that followed `from` (a reveal or the trigger) */
const housesAfter = (bookEvents: readonly BookEvent[], from: { index: number; houses: BookHouse[]; multiplier: number }) => {
	let houses = from.houses;
	let multiplier = from.multiplier;
	for (const event of bookEvents) {
		if (event.index <= from.index) continue;
		if (event.type === 'houseBuild') {
			const built = new Set(event.built.map((h) => `${h.reel}:${h.row}`));
			houses = [...houses.filter((h) => !built.has(`${h.reel}:${h.row}`)), ...event.built.map(({ reel, row, tier }) => ({ reel, row, tier }))];
			multiplier = event.built[event.built.length - 1].multiplier;
		}
		if (event.type === 'wolfBlow') ({ houses, multiplier } = event);
	}
	return { houses, multiplier };
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = isFeatureRound(bookEvents);
		// a free spin or a respin (not the round's first board): the last board's landing acts finish first
		const firstReveal = bookEvents.find((event) => event.type === 'reveal')?.index === bookEvent.index && !bookEvents.some((event) => event.type === 'createBonusSnapshot');
		if (!firstReveal) {
			await landActsDone();
			// nobody pressed for this spin: the strips can turn on an eighth
			await waitForTimeout(musicClock.untilNextAfter(spinTurnSeconds(), 2) * 1000);
		}
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		stateGame.spinRandom = seededRandom(boardSeed(bookEvents, bookEvent.index));
		stateGame.boardWin = boardWinOf(bookEvents, bookEvent.index);
		castWinCuedThisBoard = false;
		builtThisBoard = false;
		// a new board: the last board's lines are no longer what is on screen
		clearLastWinLines();
		// the houses stay where they are and the reels run behind them
		eventEmitter.broadcast({ type: 'houseSet', houses: bookEvent.houses, multiplier: bookEvent.multiplier });
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];
		liftHouses();

		stateGame.anticipation = [...bookEvent.anticipation];
		cue('watch');
		// a live bet's push started at the press (actor.ts); later reveals and replays start theirs here
		if (!firstReveal || stateUrlDerived.replay()) triggerSpinBreath();
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: bookEvent,
			paddingBoard: config.paddingReels[bookEvent.gameType] as unknown as RawSymbol[][],
		});
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		pave(bookEvent.houses);
		const events = boardEvents(bookEvents, bookEvent.index);
		const pays = events.some((event) => event.type === 'winInfo');
		if (!featureAhead(bookEvents, bookEvent.index) && !pays) {
			// a tease that came to nothing: the shoulders drop; otherwise the figure just stands down
			const triggered = events.some((event) => event.type === 'freeSpinTrigger');
			const fellShort = !triggered && bookEvent.anticipation.some((value) => value > 0);
			cue(fellShort ? 'sigh' : 'watchEnd');
			if (fellShort) speak('sigh');
		}
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		await landActsDone();

		// Score preview (SPEC §0 ④): a big board burns the frame after the reels
		// stop and before any reel feature. >= 100x one grade, >= 500x a bigger
		// one with a short shake. The book has no field for it: the board's win.
		const boardMultiple = multiple(stateGame.boardWin);
		const grade = SCORE_PREVIEW_MULTIPLES.filter((threshold) => boardMultiple >= threshold).length;
		if (grade > 0) {
			// the preview sting plays in turbo too (house-rules A7: an anticipation beat keeps its show)
			// its bang is 1.1 s in, and comes on a beat
			const beat = musicClock.beat();
			await waitForTimeout(musicClock.untilNextAfter(PREVIEW_HIT, 1) * 1000);
			eventEmitter.broadcast({ type: 'soundCue', name: grade >= 2 ? 'preview_big' : 'preview' });
			await eventEmitter.broadcastAsync({
				type: 'scorePreview',
				grade: grade as 1 | 2,
				hit: PREVIEW_HIT,
				seconds: PREVIEW_HIT + beat * (stateBet.isTurbo ? 0.5 : 1),
			});
		}
	},

	houseBuild: async (bookEvent: BookEventOfType<'houseBuild'>) => {
		builtThisBoard = true;
		speak('act');
		await eventEmitter.broadcastAsync({ type: 'houseBuild', built: bookEvent.built });
		pave(bookEvent.built);
	},

	wolfBlow: async (bookEvent: BookEventOfType<'wolfBlow'>) => {
		// the lines of the board he blows at are over
		clearLastWinLines();
		stateGame.winningCells = [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		await landActsDone();
		liftHouses();
		await eventEmitter.broadcastAsync({ type: 'houseBlow', houses: bookEvent.houses, multiplier: bookEvent.multiplier });
		// the book is the truth: whatever was cut short stands as it says
		eventEmitter.broadcast({ type: 'houseSet', houses: bookEvent.houses, multiplier: bookEvent.multiplier });
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		// (12-12: the line chime plays as the lead strike arrives, on the music: WinLines)
		stateGame.currentWinTotal = bookEvent.totalWin;
		// A board the cap cuts short (a wincap follows this winInfo) pays the
		// capped total, not the sum of its lines (self-check H16). Such a board shows its
		// lines without per-line amounts and one total: the capped amount.
		const capped = boardEvents(bookEvents, bookEvent.index).some(
			(event) => event.type === 'wincap' && event.index > bookEvent.index,
		);
		// the whole board's multiplier, on every line
		const lineMultiplier = (meta: (typeof bookEvent.wins)[number]['meta']) => meta.multiplier ?? meta.lineMultiplier;
		const winLineData: WinLineDatum[] = bookEvent.wins.map((win) => ({
			lineIndex: win.meta.lineIndex,
			symbol: win.symbol,
			positions: win.positions,
			symbolCount: win.positions.length,
			win: capped ? undefined : win.win,
			winWithoutMult: capped ? undefined : win.meta.winWithoutMult,
			multiplier: lineMultiplier(win.meta),
		}));
		const total = capped ? bookEvent.totalWin : undefined;
		// a line win under 10x, once per board, as the lines are drawn: a small nod — or the big reaction
		// when a house went up on this board. A board of 10x and more gets it from setWin's number instead
		if (multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE && bookEvent.totalWin > 0 && !castWinCuedThisBoard) {
			castWinCuedThisBoard = true;
			cue(builtThisBoard ? 'winBig' : 'winSmall');
			if (builtThisBoard) speak('cheer');
		}
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, total });
		lastWinLines = winLineData;
		lastWinTotal = total;
	},

	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		stateGame.boardWin = bookEvent.amount;
		const x = multiple(bookEvent.amount);
		// < 10x: lines only (SPEC §2.7)
		if (x < BOARD_NUMBER_MULTIPLE) return;
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];
		if (x < BIG_WIN_MULTIPLE) {
			// 10x-25x: the number counts up in the middle of the board
			cue('winBig');
			speak('cheer');
			await eventEmitter.broadcastAsync({ type: 'boardNumber', amount: bookEvent.amount, to: bookEvent.amount, hold: true });
			return;
		}
		// >= 25x: count to 25x on the board, then the big-win screen, one level
		// per boundary (BIG / SUPER / MEGA), the number stopping on each.
		cue('winBig');
		await eventEmitter.broadcastAsync({ type: 'boardNumber', amount: bookEvent.amount, to: BIG_WIN_MULTIPLE * 100, hold: false });
		speak('win');
		stateGame.winCelebrationShow = true;
		await eventEmitter.broadcastAsync({ type: 'bigWinShow', amount: bookEvent.amount });
		stateGame.winCelebrationShow = false;
		winLevelSoundsStop();
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>) => {
		clearLastWinLines();
		eventEmitter.broadcast({ type: 'winLinesHide' });
		// the music stops, its beat goes on: everything up to the page falls on it
		const beat = musicClock.beatMs();
		musicClock.solo(60000 / beat, musicClock.next(0, 1));
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundCue', name: 'feature_bell', delay: musicClock.untilNext(4) });
		// the open books turn (their last landing act first), the scene changes under the cover
		await landActsDone();
		await until(musicClock.next(0, 1));
		cue('winBig');
		speak('cheer');
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		await Promise.all([animateSymbols({ positions: bookEvent.positions }), pause((2 * beat) / 1000)]);
		// a long breath and a bang; the page is down on the bang
		const bang = musicClock.next(TRIGGER_BANG * 1000, 1);
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin', delay: delayTo(bang - TRIGGER_BANG * 1000) });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// returns at full cover: the scene becomes the feature where the player cannot see it
		await until(bang - featureScaled(TRANSITION_MS.in) - 30);
		await eventEmitter.broadcastAsync({ type: 'transition' });
		musicClock.tutti();
		enterFreeGames(bookEvent);
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		speak('feature');
		await eventEmitter.broadcastAsync({ type: 'freeSpinIntroShow', bonusType: bookEvent.bonusType, totalFs: bookEvent.totalFs });
		// the feature's first brick houses go up
		await eventEmitter.broadcastAsync({ type: 'houseArrive', houses: bookEvent.houses, multiplier: bookEvent.multiplier });
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerButtonShow' });
		eventEmitter.broadcast({ type: 'drawerFold' });
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		// turbo: let the last free-spin board stand before the next one spins (2026-11-15)
		const gap = turboPick(REF_TIMING.freeSpinGap);
		if (gap > 0 && bookEvent.amount > 1) await pause(gap);
		stateGame.winningCells = [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		showSpinCount(bookEvent.amount, bookEvent.total);
	},

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>, { bookEvents }: BookEventContext) => {
		// The outro's total is the whole round: math-sdk's freeSpinEnd.amount is the free spins only and leaves out the
		// trigger spin's win (Stake flagged this on Go Bananas Boat 2026-10-04; here about 1 bonus book in 4, e.g. 64.00x
		// shown against 64.60x). The last setTotalWin is the round total; the level is re-derived from it with the maths'
		// own thresholds (game_config.get_win_level: <25x, <50x, <100x, else 4).
		const lastTotal = [...bookEvents].reverse().find((event) => event.type === 'setTotalWin' && event.index < bookEvent.index) as
			| { amount: number }
			| undefined;
		const outroAmount = Math.max(bookEvent.amount, lastTotal?.amount ?? 0);
		// The last free spin's lines belong to the feature's board, not to the
		// base board that comes back below: nothing of them may be replayed
		// (self-check 2026-11-14 H14).
		clearLastWinLines();
		stateGame.winningCells = [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		// ended by the cap: the outro quotes no spin count that was not played (H15)
		const capped = bookEvents.some((event) => event.type === 'wincap' && event.index < bookEvent.index);
		eventEmitter.broadcast({ type: 'boardShow' });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		if (multiple(outroAmount) >= BOARD_NUMBER_MULTIPLE) cue('winBig');
		// the figure steps out while the outro card is up
		stateGame.featureSplashShow = true;
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroShow',
			amount: outroAmount,
			capped,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
		await eventEmitter.broadcastAsync({ type: 'transition' });
		// in the cover: back to the base game with a fresh board
		stateGame.gameType = 'basegame';
		stateGame.bonusType = null;
		stateGame.featureSplashShow = false;
		cue('enter');
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
		liftHouses();
		eventEmitter.broadcast({ type: 'houseClear' });
		stateGame.wolf = { act: 'idle', seconds: 1, seq: stateGame.wolf.seq + 1 };
		stateGameDerived.enhancedBoard.settle(INITIAL_BOARD);
		// the base board is back: no win state of the feature survives the swap
		clearLastWinLines();
		stateGame.winningCells = [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerUnfold' });
		eventEmitter.broadcast({ type: 'drawerButtonHide' });
	},

	finalWin: async (bookEvent: BookEventOfType<'finalWin'>) => {
		if (stateUi.freeSpinCounterShow) {
			eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
			stateUi.freeSpinCounterShow = false;
		}
		if (stateGame.gameType !== 'basegame') stateGame.gameType = 'basegame';
		// the authoritative round total: the WIN field lands on it
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		// the cap (config max_win) is reached: the math adds nothing after this. Cap banner, then the
		// round closes through the events that follow (setTotalWin, freeSpinEnd).
		stateBet.winBookEventAmount = bookEvent.amount;
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];
		stateGame.winCelebrationShow = true;
		await eventEmitter.broadcastAsync({ type: 'wincapShow', amount: bookEvent.amount });
		stateGame.winCelebrationShow = false;
		winLevelSoundsStop();
	},

	createBonusSnapshot: async (bookEvent: BookEventOfType<'createBonusSnapshot'>) => {
		const { bookEvents } = bookEvent;

		function findLastBookEvent<T>(type: T) {
			return _.findLast(bookEvents, (event) => event.type === type) as BookEventOfType<T> | undefined;
		}

		const trigger = findLastBookEvent('freeSpinTrigger' as const);
		const spin = findLastBookEvent('updateFreeSpin' as const);
		const total = findLastBookEvent('setTotalWin' as const);
		// a round left inside the free games comes back where it stood: no opening again
		if (trigger) {
			enterFreeGames(trigger, spin?.amount ?? 0);
			eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
			// the board as it was: the last one dealt, with the houses as the last event that carries them tells
			const board = findLastBookEvent('reveal' as const);
			if (board) stateGameDerived.enhancedBoard.settle(board.board);
			const dealt = board?.gameType === 'freegame' ? board : undefined;
			const last = housesAfter(bookEvents, dealt ?? trigger);
			pave(last.houses);
			eventEmitter.broadcast({ type: 'houseSet', ...last });
			if (spin) showSpinCount(spin.amount, spin.total);
		} else {
			// left between two breaths of the wolf in the base game
			const board = findLastBookEvent('reveal' as const);
			if (board) {
				stateGameDerived.enhancedBoard.settle(board.board);
				const last = housesAfter(bookEvents, board);
				pave(last.houses);
				eventEmitter.broadcast({ type: 'houseSet', ...last });
			}
		}
		if (total) playBookEvent(total, { bookEvents });
	},
};
