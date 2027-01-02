import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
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
import type { BookMech } from './typesBookEvent';
import { landActsRemainingMs } from './symbolFrameAct';
import { triggerSpinBreath } from './spinBreath.svelte';
import { heroPick } from './heroPick.svelte';
import { musicClock, delayTo, until } from './musicClock';
import { TRANSITION_MS } from './transitionFlag';
import type { CrewDialogue } from '../components/Sound.svelte';

/**
 * Mecha Squad's book events, in the math's order (math-sdk/games/MechaSquad機甲小隊/gamestate.py):
 *
 *   board:  reveal -> [mechMove] -> [winInfo] -> [setWin] -> setTotalWin
 *   round:  base board -> [freeSpinTrigger {bonusType FG|SFG|MFG, mech}]
 *           -> (updateFreeSpin -> board)* -> freeSpinEnd -> finalWin
 *   wincap  may follow a winInfo: the math stops adding, the cap banner shows.
 *
 * Every handler awaits its presentation; an event with no entry here would
 * hang the round silently, so the map and typesBookEvent.ts change together.
 * Timing: REF_TIMING (refTiming.ts) and the mech's own beats (MechStage.svelte).
 * Neighbouring events are found by `event.index`, never by array position: a resumed round's list starts with one
 * extra snapshot event.
 *
 * Which pilot and robot play it is the front end's choice and never in the book. The robot is drawn by MechLayer; the
 * cells it stands on and walks over are set to W here.
 */

/** where the bang is in the cues preview, preview_big and trigger_big (design/build_mecha_squad_audio.py), s */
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

/** Set one cell of the board on the reels (a cell under the mech's foot becoming W). */
export const setBoardCell = (position: Position, rawSymbol: RawSymbol) => {
	const symbol = stateGame.board[position.reel]?.reelState.symbols[position.row];
	if (symbol) symbol.rawSymbol = rawSymbol;
};

/** the pilot's small-win nod plays once per board */
let castWinCuedThisBoard = false;
/** the mech absorbed a core on this board: its pay gets the big reaction, not the nod */
let fedThisBoard = false;

/** Whether the mech still moves on this board: the pilot keeps watching. */
const featureAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some((event) => event.index > index && event.type === 'mechMove');

/** The free games' mech, as the book has told it so far. */
let mech: BookMech | null = null;
const WILD = { name: 'W', wild: true } as RawSymbol;
const paveWild = (position: Position) => setBoardCell(position, WILD);
/** the math draws the board under the mech; the cells it stands on are WILD */
const paveBody = ({ reel, row, size }: { reel: number; row: number; size: number }) => {
	for (let r = reel; r < reel + size; r++) for (let w = row; w < row + size; w++) paveWild({ reel: r, row: w });
};
/** free spins shown so far in the total: a growth adds to it while the mech is still walking */
let spinsTotal = 0;

const showSpinCount = (current: number, total: number) => {
	stateUi.freeSpinCounterShow = true;
	stateUi.freeSpinCounterCurrent = current;
	stateUi.freeSpinCounterTotal = total;
	spinsTotal = total;
	eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
	eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current, total });
};

/** the free games' scene, count and empty stage; also how a round resumed half way comes back */
const enterFreeGames = (trigger: BookEventOfType<'freeSpinTrigger'>, current = 0) => {
	stateGame.gameType = 'freegame';
	stateGame.bonusType = trigger.bonusType;
	cue('enter');
	eventEmitter.broadcast({ type: 'mechClear' });
	showSpinCount(current, trigger.totalFs);
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		// a free spin (not the round's first board): the last board's landing acts finish first
		const firstReveal = bookEvents.find((event) => event.type === 'reveal')?.index === bookEvent.index && !bookEvents.some((event) => event.type === 'createBonusSnapshot');
		if (isBonusGame && !firstReveal) {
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
		fedThisBoard = false;
		// a new board: the last board's lines are no longer what is on screen
		clearLastWinLines();
		// the base game's robot leaves with its board; the free games' stays and the reels run behind it
		eventEmitter.broadcast({ type: 'mechSpinEnd' });
		mech = bookEvent.mech;
		if (mech) eventEmitter.broadcast({ type: 'mechSet', mech });
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];

		stateGame.anticipation = [...bookEvent.anticipation];
		cue('watch');
		// a live bet's push started at the press (actor.ts); later reveals and replays start theirs here
		if (!firstReveal || stateUrlDerived.replay()) triggerSpinBreath();
		if (mech) eventEmitter.broadcast({ type: 'mechBrace' });
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: bookEvent,
			paddingBoard: config.paddingReels[bookEvent.gameType] as unknown as RawSymbol[][],
		});
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		if (mech) paveBody(mech);
		else {
			// the robot that came down with reel 3 stands on a WILD plate of its own
			const row = bookEvent.board[2].findIndex((cell, i) => cell.name === 'MECH' && i >= 1 && i <= BOARD_DIMENSIONS.y);
			if (row > 0) paveWild({ reel: 2, row });
		}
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

	mechMove: async (bookEvent: BookEventOfType<'mechMove'>) => {
		// the mech walks to every core in turn (or takes one step on patrol), and leaves WILD behind it
		const free = stateGame.gameType === 'freegame';
		fedThisBoard = bookEvent.steps.some((step) => step.core);
		if (fedThisBoard) speak('act');
		const before = spinsTotal;
		await eventEmitter.broadcastAsync({
			type: 'mechGo',
			steps: bookEvent.steps,
			free,
			onCell: paveWild,
			onSpin: () => showSpinCount(stateUi.freeSpinCounterCurrent, Math.min(before + bookEvent.addedSpins, spinsTotal + 1)),
		});
		// the book is the truth: whatever was cut short stands as it says
		const last = bookEvent.steps[bookEvent.steps.length - 1];
		mech = { reel: last.reel, row: last.row, size: last.size, multiplier: last.multiplier, charge: last.charge };
		eventEmitter.broadcast({ type: 'mechSet', mech });
		bookEvent.footprints.forEach(paveWild);
		paveBody(mech);
		if (free && bookEvent.addedSpins) showSpinCount(stateUi.freeSpinCounterCurrent, before + bookEvent.addedSpins);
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
		// the line's multiplier: the mech's when its run goes through the body, else 1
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
		// when the mech fed on this board. A board of 10x and more gets it from setWin's number instead
		if (multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE && bookEvent.totalWin > 0 && !castWinCuedThisBoard) {
			castWinCuedThisBoard = true;
			cue(fedThisBoard ? 'winBig' : 'winSmall');
			if (fedThisBoard) speak('scout');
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
			speak('scout');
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
		// the music stops, its beat goes on: everything up to the shutter falls on it
		const beat = musicClock.beatMs();
		musicClock.solo(60000 / beat, musicClock.next(0, 1));
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundCue', name: 'feature_bell', delay: musicClock.untilNext(4) });
		// the launch buttons go in (their last landing act first), the scene changes under the cover
		await landActsDone();
		await until(musicClock.next(0, 1));
		cue('winBig');
		speak('scout');
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		await Promise.all([animateSymbols({ positions: bookEvent.positions }), pause((2 * beat) / 1000)]);
		// a long breath and a bang; the shutter is down on the bang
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
		// the feature's robot comes down from the gantry: 1x1, 2x2 or the merged titan
		mech = bookEvent.mech;
		await eventEmitter.broadcastAsync({ type: 'mechArrive', mech, onCell: paveWild });
		paveBody(mech);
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
		eventEmitter.broadcast({ type: 'mechClear' });
		mech = null;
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
			// the board as it was: the last one dealt, then the mech as the last event that carries it tells
			const board = findLastBookEvent('reveal' as const);
			if (board) stateGameDerived.enhancedBoard.settle(board.board);
			const moved = findLastBookEvent('mechMove' as const);
			const dealt = board?.gameType === 'freegame' ? board : undefined;
			mech = dealt?.mech ?? trigger.mech;
			let added = 0;
			if (dealt && moved && moved.index > dealt.index) {
				const last = moved.steps[moved.steps.length - 1];
				mech = { reel: last.reel, row: last.row, size: last.size, multiplier: last.multiplier, charge: last.charge };
				moved.footprints.forEach(paveWild);
				added = moved.addedSpins;
			}
			paveBody(mech);
			eventEmitter.broadcast({ type: 'mechSet', mech });
			if (spin) showSpinCount(spin.amount, spin.total + added);
		}
		if (total) playBookEvent(total, { bookEvents });
	},
};
