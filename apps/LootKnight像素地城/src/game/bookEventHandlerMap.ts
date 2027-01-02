import _ from 'lodash';
import { tick } from 'svelte';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { winLevelMap, withMaxWin, type WinLevel, type WinLevelData } from './winLevelMap';
import { castCue, stateGame, stateGameDerived } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS, INITIAL_BOARD, BOARD_NUMBER_MULTIPLE, BIG_WIN_MULTIPLE, SCORE_PREVIEW_MULTIPLES } from './constants';
import { REF_TIMING } from './refTiming';
import { hashString, seededRandom } from './seeded';
import { turboPick } from './timeScale';
import { pickLoserMultiplier, pickDuelWinner } from './duelPick';
import config from './config';
import { FEATURE_RULES } from './featureRules';
import { frameActMs, landActsRemainingMs, stopActKind, stopActMs } from './symbolFrameAct';
import { rowDown } from './rowDown';
import { castStage } from './castStage';
import { musicClock, until } from './musicClock';
import { lineGroups, planWinPhrase, type WinPhrase } from './winPhrase';

/**
 * Hairpin Heat's book events, in the math's order (SPEC §6; the board is still Bounty Blade's
 * dress, only the car line is new — brief 1123A):
 *
 *   board:  reveal -> carReel* (left to right, at most 2) -> duelReel* -> [winInfo] -> [setWin]
 *           -> setTotalWin
 *   round:  base board -> [freeSpinTrigger {bonusType FG|SFG}]
 *           -> (updateFreeSpin -> board
 *               -> [freeSpinRetrigger +2/+4]                       FG
 *               -> [duelProgress -> (freeSpinRetrigger +3          SFG
 *                   -> duelSpin -> SLASH SPIN board)*])*
 *           -> freeSpinEnd -> finalWin
 *   wincap  may follow a winInfo: the math stops adding, the cap banner shows.
 *
 * Every handler awaits its presentation; an event with no entry here would
 * hang the round silently, so the map and typesBookEvent.ts change together.
 * Timing: REF_TIMING (refTiming.ts), DUEL_TIME (duelTimeline.ts), CAR_TIME (carTimeline.ts).
 */

const sec = (seconds: number) => seconds * 1000;
const pause = (seconds: number) => waitForTimeout(sec(seconds));
// A Scatter / VS / KILL that just landed plays its hand-drawn landing act (symbolFrameAct.ts, two beats). Three things
// take that cell over before it can finish, so they wait for it first — at most one act, usually ~350 ms (the reels
// stop ~280 ms after touchdown): the next free spin, the trigger's scatter win, the retrigger's scatter fly.
// Logged in 1124F (actlog, whole bonus): the next free spin cut a VS after drawing 5, and the trigger's win flash
// restarted the last Scatter's act from drawing 2. A round the player starts with a press is not held (actor.ts).
const landActsDone = async () => {
	const ms = landActsRemainingMs();
	if (ms > 0) await waitForTimeout(ms + 17);
};

/** The figure's leap, coming down on the first beat (turbo: eighth) at least `leadMs` away that leaves it time to wind up; that moment. */
const leapOnBeat = (leadMs: number) => {
	const at = musicClock.next(Math.max(leadMs, castStage.current?.leadMs('jump', stateBet.isTurbo) ?? 0), stateBet.isTurbo ? 2 : 1);
	castCue('winBig', { at });
	return at;
};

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

// `sting: false` where Win.svelte plays the level stings itself (bigWinShow plays
// BIG / SUPER / MEGA as each level starts, wincapShow plays MAX): sounding the
// final level here as well stacked two stings at the same instant (BIG doubled,
// +6 dB; MEGA over BIG) and broke the measured ladder (audio pass 1125I).
const winLevelSoundsPlay = (winLevelData: WinLevelData, { sting = true }: { sting?: boolean } = {}) => {
	if (sting && winLevelData?.sound?.sfx) eventEmitter.broadcast({ type: 'soundOnce', name: winLevelData.sound.sfx });
	if (winLevelData?.type === 'big') eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
};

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
	const start = _.findLastIndex(bookEvents.slice(0, index + 1), (event) => event.type === 'reveal');
	const rest = bookEvents.slice(start + 1);
	const end = rest.findIndex((event) => event.type === 'reveal' || event.type === 'updateFreeSpin');
	return end < 0 ? rest : rest.slice(0, end);
};

/**
 * The seed of a board's cosmetic choices (who wins a DUEL, the loser's
 * multiplier, knife arcs). The client is never told the book id, so the round
 * is identified by its own content: the first board and the final win. With the
 * board's index inside the round, a replay of the same book plays identically.
 */
const boardSeed = (bookEvents: BookEvent[], index: number) => {
	const first = bookEvents.find((event) => event.type === 'reveal') as BookEventOfType<'reveal'> | undefined;
	const final = bookEvents.find((event) => event.type === 'finalWin') as BookEventOfType<'finalWin'> | undefined;
	const roundId = hashString(
		`${first ? first.board.map((reel) => reel.map((cell) => cell.name).join(',')).join('/') : ''}|${final?.amount ?? 0}`,
	);
	const boardIndex = bookEvents.slice(0, index + 1).filter((event) => event.type === 'reveal').length;
	return (roundId ^ Math.imul(boardIndex, 0x9e3779b1)) >>> 0;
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

/** Set one cell of the board on the reels (a cell a car drove becoming W). */
export const setBoardCell = (position: Position, rawSymbol: RawSymbol) => {
	const symbol = stateGame.board[position.reel]?.reelState.symbols[position.row];
	if (symbol) symbol.rawSymbol = rawSymbol;
};

/** The DUEL / SLASH reels of a board already played (for the second one's lead-in). */
let featuresPlayedThisBoard = 0;
/** a car drove, or a duel was raced, on this board: what it pays gets the figure's leap, however small (brief 1125G) */
let castRaceThisBoard = false;
/** this board's lines, planned when the last reel came down (rowIsDown); winInfo plays them */
let boardPhrase: WinPhrase | undefined;
/**
 * when the scatters burst (free games won or added), planned at the same moment: the figure leaps as the last of them
 * lands and comes down with the burst two beats later. 12-25: it only began to crouch when their landing act was over,
 * so the board stood still for five beats
 */
let boardLeap: number | undefined;
const scatterLeap = () => {
	const at = boardLeap ?? leapOnBeat(landActsRemainingMs());
	boardLeap = undefined;
	return at;
};

/**
 * Whether another reel presentation (a car, or an expanded DUEL / SLASH)
 * follows this event on the same board: the side character keeps watching
 * through all of them and lets go once, after the last.
 */
const featureAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some(
		(event) => event.index > index && (event.type === 'carReel' || (event.type === 'duelReel' && event.expanded)),
	);

/** the reel presentations are over: the figure lets go, unless a win on this board has its next move */
const standDown = (bookEvents: BookEvent[], index: number) => {
	const won = boardEvents(bookEvents, index).some((event) => event.type === 'winInfo' && event.totalWin > 0);
	if (!won && !featureAhead(bookEvents, index)) castCue('watchEnd');
};

/** from here on the stroke for the lines is followed by the leap */
const LEAP_MULTIPLE = 3;
/**
 * The board's lines as a phrase of the music (winPhrase.ts), and the figure's part in it. The crescent is always the
 * figure's stroke (使用者 12-19：「得分時連線搭配角色揮劍」); what follows goes by what the board pays:
 *   under 3x      a laugh
 *   3x to 10x     the leap, coming down on the last amount (any amount after a car or a duel)
 *   10x and more  the leap, coming down on the board's number (setWin)
 * `landMs`: the winning cells are still landing for so long, and are not hit before that.
 */
const planLines = (win: BookEventOfType<'winInfo'>, landMs = 0): WinPhrase => {
	const turbo = stateBet.isTurbo;
	const { cells } = lineGroups(win.wins);
	const x = multiple(win.totalWin);
	const figure = castStage.current;
	const phrase = planWinPhrase({
		cells,
		turbo,
		strikeMs: figure?.leadMs('cut', turbo),
		stampMs: landMs > 0 ? landMs + (musicClock.beatMs() * (turbo ? 0.5 : 1)) / 2 : 0,
	});
	const leaps = (castRaceThisBoard || x >= LEAP_MULTIPLE) && x < BOARD_NUMBER_MULTIPLE;
	if (figure) castCue('winSmall', { at: phrase.cut, then: leaps ? { kind: 'winBig', at: phrase.end } : undefined });
	// a shout on the stroke, or words as the leap comes down; under a bigger win its own moment speaks (setWin)
	if (leaps) eventEmitter.broadcast({ type: 'soundVoice', cue: 'leap', at: phrase.end, delay: 120 });
	else if (x < BOARD_NUMBER_MULTIPLE) eventEmitter.broadcast({ type: 'soundVoice', cue: 'cut', at: phrase.cut, delay: -60 });
	return phrase;
};

/**
 * The last reel is down (rowDown.ts) and what the board brings is known: the figure answers right then, a second
 * sooner than before 12-25. A plain line win gets its phrase from here, so its first beat is this touchdown.
 */
/** boards in a row that brought nothing: every third one is worth a shrug (the boss: a snicker) */
let emptyBoards = 0;
const rowIsDown = (bookEvent: BookEventOfType<'reveal'>, bookEvents: BookEvent[]) => {
	const events = boardEvents(bookEvents, bookEvent.index);
	// a car, a duel or a finish line comes first: the figure keeps watching
	if (featureAhead(bookEvents, bookEvent.index)) return;
	const win = events.find((event): event is BookEventOfType<'winInfo'> => event.type === 'winInfo' && event.totalWin > 0);
	if (win) {
		emptyBoards = 0;
		// (100x and more: the frame burns first, then winInfo plans the lines)
		if (multiple(stateGame.boardWin) < SCORE_PREVIEW_MULTIPLES[0]) boardPhrase = planLines(win, stopActMs(stateBet.isTurbo));
		return;
	}
	if (events.some((event) => event.type === 'freeSpinTrigger' || (event.type === 'freeSpinRetrigger' && event.positions.length > 0))) {
		boardLeap = leapOnBeat(frameActMs('S', stopActKind(stateBet.isTurbo)));
		return;
	}
	const tease = !stateGame.slashSpin && bookEvent.anticipation.some((value) => value > 0);
	emptyBoards += 1;
	const shrug = !tease && !stateBet.isTurbo && emptyBoards % 3 === 0;
	castCue(tease ? 'teaseLost' : shrug ? 'nothing' : 'watchEnd');
	if (tease) eventEmitter.broadcast({ type: 'soundVoice', cue: 'teaseLost', delay: 700 });
	else if (shrug) eventEmitter.broadcast({ type: 'soundVoice', cue: 'nothing', delay: 350 });
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		// a free spin (not the round's first board): the last board's landing acts finish first
		if (isBonusGame && bookEvents.findIndex((event) => event.type === 'reveal') !== bookEvent.index) {
			await landActsDone();
			// 12-25: free spins go round on the music: the reels let go on an eighth, a beat before the first one lands
			await until(musicClock.next(0, 2));
		}
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		stateGame.spinRandom = seededRandom(boardSeed(bookEvents, bookEvent.index));
		stateGame.boardWin = boardWinOf(bookEvents, bookEvent.index);
		featuresPlayedThisBoard = 0;
		castRaceThisBoard = false;
		boardPhrase = undefined;
		boardLeap = undefined;
		// a new board: the last board's lines are no longer what is on screen
		clearLastWinLines();
		// last board's expanded reels stay until this spin (SPEC §2.2)
		eventEmitter.broadcast({ type: 'featureReelsClear' });
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];

		// SLASH SPIN: all five reels framed from the start, each frame removed as
		// its reel stops, at the ordinary cadence (the book's [1,2,3,4,5] is the
		// framing, not five 1.5 s teases; decision 2026-11-14, HANDOFF.md).
		// Otherwise the book's tease: two scatters down, every later reel framed
		// one at a time and spun 1.5 s longer (turbo: 0.9 s, house-rules A7).
		const slash = stateGame.slashSpin;
		const anticipation = slash ? bookEvent.anticipation.map(() => 0) : bookEvent.anticipation;
		stateGame.anticipation = slash ? bookEvent.anticipation.map(() => 1) : [...bookEvent.anticipation];
		stateGame.teaseFrames = bookEvent.board.map(() => slash);

		const padding = config.paddingReels[bookEvent.gameType];
		// 12-02 (audit qa/1202-vs-bounty: on 57-67 % of spins nothing pays and the side figure only idled; Sumo's
		// 11-30 review named the characters): the figure leans in to watch every spin while the reels run (reelsStart,
		// stateGame.svelte.ts), and answers as the last one lands
		rowDown.arm(() => rowIsDown(bookEvent, bookEvents));
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation },
			paddingBoard: padding.map((reel) => reel.map((symbol) => ({ ...symbol }) as RawSymbol)),
		});
		rowDown.fire();
		// 12-18: every symbol plays its stop act from touchdown (SymbolSprite); win lines and features wait for the
		// last one to finish (Hero Squad's order), so a win never cuts a landing short (the win phrase counts that in)
		await tick();
		if (!boardPhrase && !boardLeap) await landActsDone();
		stateGame.teaseFrames = bookEvent.board.map(() => false);
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });

		// Score preview (SPEC §0 ④): a big board burns the frame after the reels
		// stop and before any reel feature. >= 100x one grade, >= 500x a bigger
		// one with a short shake. The book has no field for it: the board's win.
		const boardMultiple = multiple(stateGame.boardWin);
		const grade = SCORE_PREVIEW_MULTIPLES.filter((threshold) => boardMultiple >= threshold).length;
		if (grade > 0) {
			// the preview sting plays in turbo too (house-rules A7: an anticipation beat keeps its show)
			eventEmitter.broadcast({ type: 'soundCue', name: grade >= 2 ? 'score_preview_big' : 'score_preview' });
			await eventEmitter.broadcastAsync({
				type: 'scorePreview',
				grade: grade as 1 | 2,
				seconds: turboPick(REF_TIMING.scorePreview),
			});
		}

		// Special symbols that will expand on this board are shown off first (Stone 2026-11-16:
		// "don't expand so fast, let the player see they landed it, especially in turbo").
		// A car is not: its own red omen frame is the first beat of CarRun (brief 1123A).
		const specials = boardEvents(bookEvents, bookEvent.index).flatMap((event) => {
			if (!(event.type === 'duelReel' && event.expanded)) return [];
			const name = event.symbol;
			const row = stateGame.board[event.reel].reelState.symbols.findIndex((symbol) => symbol.rawSymbol.name === name);
			return [{ reel: event.reel, row: row < 1 ? 3 : row }];
		});
		if (specials.length > 0) {
			eventEmitter.broadcast({ type: 'soundCue', name: 'wild_charge', volume: 0.9 });
			await eventEmitter.broadcastAsync({ type: 'specialReveal', cells: specials, seconds: turboPick(REF_TIMING.specialReveal) });
		}
	},

	carReel: async (bookEvent: BookEventOfType<'carReel'>, { bookEvents }: BookEventContext) => {
		// STRAIGHT DASH (brief 1123A, carTimeline.ts): omen, launch, drive down turning every cell
		// it covers into a WILD road tile (on the board too, as W), out under the board, the
		// multiplier plate. A second car on the board plays after the first, with a shorter start.
		castCue('watch');
		castRaceThisBoard = true;
		const second = boardEvents(bookEvents, bookEvent.index).some(
			(event) => event.type === 'carReel' && event.index < bookEvent.index,
		);
		await eventEmitter.broadcastAsync({
			type: 'carPlay',
			reel: bookEvent.reel,
			row: bookEvent.row,
			multiplier: bookEvent.multiplier,
			cells: bookEvent.cells,
			second,
			onCell: (position: Position) => setBoardCell(position, { name: 'W', wild: true } as RawSymbol),
		});
		standDown(bookEvents, bookEvent.index);
	},

	duelReel: async (bookEvent: BookEventOfType<'duelReel'>, { bookEvents }: BookEventContext) => {
		// Not inside a winning run: nothing plays, the symbol stays small (SPEC §1).
		if (!bookEvent.expanded) return;
		// (the result's reaction is DuelReel's: it knows the moment)
		castCue(bookEvent.symbol === 'VS' ? 'duel' : 'watch');
		if (bookEvent.symbol === 'VS') eventEmitter.broadcast({ type: 'soundVoice', cue: 'duel', delay: 260 });
		const row = stateGame.board[bookEvent.reel].reelState.symbols.findIndex(
			(symbol) => symbol.rawSymbol.name === bookEvent.symbol,
		);
		const first = featuresPlayedThisBoard === 0;
		featuresPlayedThisBoard += 1;
		if (bookEvent.symbol === 'VS') {
			castRaceThisBoard = true;
			if (!first) await pause(turboPick(REF_TIMING.duel.gap));
			// The book carries the winner's multiplier only; which side wins and
			// what the loser showed are drawn here, seeded (replays identical).
			const random = stateGame.spinRandom;
			const winner = pickDuelWinner(random);
			await eventEmitter.broadcastAsync({
				type: 'duelPlay',
				reel: bookEvent.reel,
				row: row < 1 ? 3 : row,
				multiplier: bookEvent.multiplier,
				winner,
				loserMultiplier: pickLoserMultiplier(random, bookEvent.multiplier),
			});
			standDown(bookEvents, bookEvent.index);
			return;
		}
		await eventEmitter.broadcastAsync({
			type: 'slashPlay',
			reel: bookEvent.reel,
			row: row < 1 ? 3 : row,
			multiplier: bookEvent.multiplier,
			lead: first ? turboPick(REF_TIMING.slash.expandAt) : 0,
		});
		standDown(bookEvents, bookEvent.index);
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		stateGame.currentWinTotal = bookEvent.totalWin;
		// A board the cap cuts short (a wincap follows this winInfo) pays the
		// capped total, not the sum of its lines (19 lines of 3,000 would read
		// 57,000 against a 20,000 win, self-check H16). Such a board shows its
		// lines without per-line amounts and one total: the capped amount.
		const capped = boardEvents(bookEvents, bookEvent.index).some(
			(event) => event.type === 'wincap' && event.index > bookEvent.index,
		);
		// the line's multiplier is the sum of the multiplier cells it touches (reelMultipliers now
		// lists only those: a car's road where the line runs over it, a DUEL / SLASH reel it crosses)
		const lineMultiplier = (meta: (typeof bookEvent.wins)[number]['meta']) =>
			meta.reelMultipliers?.length
				? meta.reelMultipliers.reduce((sum, cell) => sum + cell.multiplier, 0)
				: (meta.lineMultiplier ?? meta.multiplier);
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
		const phrase = bookEvent.totalWin > 0 ? (boardPhrase ?? planLines(bookEvent)) : undefined;
		boardPhrase = undefined;
		await eventEmitter.broadcastAsync({
			type: 'winLinesShow',
			wins: winLineData,
			total,
			phrase,
			// 10x and more is counted out on the board next (setWin): the total flies to the WIN field only without that
			bank: multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE,
		});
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
		const { count, turboCount } = REF_TIMING.boardNumber;
		const countMs = sec(stateBet.isTurbo ? turboCount : count) - 200;
		if (x < BIG_WIN_MULTIPLE) {
			// 10x-25x: the number counts up in the middle of the board; the figure comes down from its leap as it stops
			const landAt = leapOnBeat(countMs);
			eventEmitter.broadcast({ type: 'soundVoice', cue: 'haul', at: landAt, delay: 180 });
			await eventEmitter.broadcastAsync({ type: 'boardNumber', amount: bookEvent.amount, to: bookEvent.amount, hold: true, landAt });
			return;
		}
		// >= 25x: count to 25x on the board, then the big-win screen, one level
		// per boundary (BIG / SUPER / MEGA), the number stopping on each.
		// (the screen brings its own figure: the one beside the board only follows the number)
		castCue('watch');
		await eventEmitter.broadcastAsync({ type: 'boardNumber', amount: bookEvent.amount, to: BIG_WIN_MULTIPLE * 100, hold: false, landAt: musicClock.next(countMs) });
		const winLevelData = withMaxWin(winLevelMap[bookEvent.winLevel as WinLevel] ?? winLevelMap[4], bookEvent.amount);
		winLevelSoundsPlay(winLevelData, { sting: false });
		stateGame.winCelebrationShow = true;
		await eventEmitter.broadcastAsync({ type: 'bigWinShow', amount: bookEvent.amount });
		stateGame.winCelebrationShow = false;
		castCue('watchEnd');
		winLevelSoundsStop();
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>) => {
		clearLastWinLines();
		eventEmitter.broadcast({ type: 'winLinesHide' });

		// SPEC §2.6: the scatters flash about 1 s, one flies to the centre, the
		// full-screen transition, the panel waits for START, the scene changes.
		// The last Scatter's landing act first (its win flash would replay the drawings from 2).
		// 12-25: then everything at once, on a beat: the figure comes down from its leap, the scatters burst, the bell
		// rings and the music stops
		await until(scatterLeap());
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		eventEmitter.broadcast({ type: 'soundVoice', cue: bookEvent.bonusType === 'SFG' ? 'gateLair' : 'gate', who: 'driver', delay: 260 });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		eventEmitter.broadcast({ type: 'scatterBurst', positions: bookEvent.positions });
		await Promise.all([animateSymbols({ positions: bookEvent.positions }), pause(REF_TIMING.enter.flash)]);
		const flyFrom = bookEvent.positions.find(isVisible);
		if (flyFrom) await eventEmitter.broadcastAsync({ type: 'scatterFly', from: flyFrom, to: 'centre' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// returns at full cover: the scene becomes the feature where the player cannot see it
		await eventEmitter.broadcastAsync({ type: 'transition' });

		stateGame.gameType = 'freegame';
		stateGame.bonusType = bookEvent.bonusType;
		// the free games' figure takes the driver's place under the cover (the rival enters as it clears;
		// until her rig is exported nobody does — the driver simply left with the transition)
		castCue('enter');
		stateGame.slashPoints = 0;
		stateGame.slashSpin = false;
		eventEmitter.broadcast({ type: 'featureReelsClear' });
		eventEmitter.broadcast({ type: 'boardFrameGlowShow' });

		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		// the music first: the fanfare is played in the key of the track it opens
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'jng_intro_fs' });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinIntroUpdate',
			totalFreeSpins: bookEvent.totalFs,
			bonusType: bookEvent.bonusType,
		});
		eventEmitter.broadcast({ type: 'freeSpinIntroHide' });
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current: 0, total: bookEvent.totalFs });
		stateUi.freeSpinCounterCurrent = 0;
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		if (bookEvent.bonusType === 'SFG') eventEmitter.broadcast({ type: 'slashMeterShow', points: 0 });
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerButtonShow' });
		eventEmitter.broadcast({ type: 'drawerFold' });
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		// turbo: let the last free-spin board stand before the next one spins (2026-11-15)
		const gap = turboPick(REF_TIMING.freeSpinGap);
		if (gap > 0) await pause(gap);
		// back from a SLASH SPIN board: the free-game loop returns (no-op when it is already playing)
		if (stateGame.slashSpin) eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		stateGame.slashSpin = false;
		stateGame.winningCells = [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: bookEvent.amount,
			total: bookEvent.total,
		});
		stateUi.freeSpinCounterCurrent = bookEvent.amount;
		stateUi.freeSpinCounterTotal = bookEvent.total;
	},

	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>, { bookEvents }: BookEventContext) => {
		const added = Math.max(0, bookEvent.totalFs - stateUi.freeSpinCounterTotal);
		if (bookEvent.positions.length > 0) {
			// BOUNTY HUNT: the scatters glow and fly to the spin counter, +2 / +4 (after the last one's landing act).
			await until(scatterLeap());
			eventEmitter.broadcast({ type: 'soundVoice', cue: 'more', delay: 260 });
			eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
			eventEmitter.broadcast({ type: 'scatterBurst', positions: bookEvent.positions });
			await Promise.all(
				bookEvent.positions
					.filter(isVisible)
					.map((from) => eventEmitter.broadcastAsync({ type: 'scatterFly', from, to: 'counter' })),
			);
		} else {
			// SUPER BOUNTY HUNT: a SLASH SPIN unlock. The reward panel grows in,
			// holds 2 s, shrinks into the meter; the counter takes +3 (SPEC §2.4).
			// Another unlock in the same spin keeps the meter full; otherwise it
			// settles on the remainder (points % FEATURE_RULES.slashStep, 10).
			const after = bookEvents.slice(bookEvent.index + 1);
			const until = after.findIndex((event) => event.type === 'reveal' || event.type === 'updateFreeSpin' || event.type === 'freeSpinEnd');
			const more = (until < 0 ? after : after.slice(0, until)).some(
				(event) => event.type === 'freeSpinRetrigger' && event.positions.length === 0,
			);
			eventEmitter.broadcast({ type: 'soundCue', name: 'slash_unlock' });
			eventEmitter.broadcast({ type: 'soundVoice', cue: 'slash', delay: 300 });
			await eventEmitter.broadcastAsync({
				type: 'slashUnlock',
				added,
				after: more ? FEATURE_RULES.slashStep : stateGame.slashPoints % FEATURE_RULES.slashStep,
			});
		}
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: stateUi.freeSpinCounterCurrent,
			total: bookEvent.totalFs,
			added,
		});
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		await pause(REF_TIMING.unlock.counter);
	},

	duelProgress: async (bookEvent: BookEventOfType<'duelProgress'>, { bookEvents }: BookEventContext) => {
		// Each cell a car drove this spin is a point (positions = those cells); the meter shows
		// points % FEATURE_RULES.slashStep (10). When this spin unlocks, the meter fills and the unlock
		// (freeSpinRetrigger with no positions) drains it.
		const after = bookEvents.slice(bookEvent.index + 1);
		const until = after.findIndex((event) => event.type === 'reveal' || event.type === 'updateFreeSpin' || event.type === 'freeSpinEnd');
		const unlocks = (until < 0 ? after : after.slice(0, until)).filter(
			(event) => event.type === 'freeSpinRetrigger' && event.positions.length === 0,
		).length;
		stateGame.slashPoints = bookEvent.points;
		await eventEmitter.broadcastAsync({
			type: 'slashMeterAdd',
			positions: bookEvent.positions,
			points: bookEvent.points,
			full: unlocks > 0,
		});
	},

	duelSpin: async (bookEvent: BookEventOfType<'duelSpin'>) => {
		// The next board is the extra SLASH SPIN: only KILL symbols, no spin
		// taken off the counter, the five reels framed from the start.
		stateGame.slashSpin = true;
		eventEmitter.broadcast({ type: 'winLinesHide' });
		await eventEmitter.broadcastAsync({ type: 'slashSpinStart', kills: bookEvent.kills, count: bookEvent.count });
	},

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>, { bookEvents }: BookEventContext) => {
		const winLevelData = withMaxWin(winLevelMap[bookEvent.winLevel as WinLevel] ?? winLevelMap[1], bookEvent.amount);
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
		eventEmitter.broadcast({ type: 'boardFrameGlowHide' });
		eventEmitter.broadcast({ type: 'slashMeterHide' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel' });
		// a capped feature already played MAX on its wincap card (Win.svelte wincapShow) 3.4 s earlier
		// (1126K): the outro keeps the coin loop but not a second MAX sting
		winLevelSoundsPlay(winLevelData, { sting: !capped });
		// the outro card shows the rival herself (CardCast): the side-strip rival
		// steps out until the scene swap under the transition cover (1126J)
		stateGame.featureSplashShow = true;
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroShow',
			amount: bookEvent.amount,
			bonusType: stateGame.bonusType ?? 'FG',
			capped,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
		await eventEmitter.broadcastAsync({ type: 'transition' });
		// in the cover: back to the base game with a fresh board
		stateGame.gameType = 'basegame';
		stateGame.bonusType = null;
		stateGame.slashSpin = false;
		stateGame.featureSplashShow = false;
		// the driver is back: he slides in as the cover clears
		castCue('enter');
		eventEmitter.broadcast({ type: 'soundVoice', cue: 'back', who: 'driver', delay: 1500 });
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'featureReelsClear' });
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
		eventEmitter.broadcast({ type: 'slashMeterHide' });
		if (stateGame.gameType !== 'basegame') stateGame.gameType = 'basegame';
		// the authoritative round total: the WIN field lands on it
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		// 20,000x reached: the math adds nothing after this. Cap banner, then the
		// round closes through the events that follow (setTotalWin, freeSpinEnd).
		stateBet.winBookEventAmount = bookEvent.amount;
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];
		winLevelSoundsPlay(winLevelMap.max, { sting: false });
		castCue('watchEnd');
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

		const lastFreeSpinTriggerEvent = findLastBookEvent('freeSpinTrigger' as const);
		const lastUpdateFreeSpinEvent = findLastBookEvent('updateFreeSpin' as const);
		const lastSetTotalWinEvent = findLastBookEvent('setTotalWin' as const);
		const lastProgress = findLastBookEvent('duelProgress' as const);
		const lastRetrigger = findLastBookEvent('freeSpinRetrigger' as const);

		if (lastFreeSpinTriggerEvent) await playBookEvent(lastFreeSpinTriggerEvent, { bookEvents });
		if (lastUpdateFreeSpinEvent) playBookEvent(lastUpdateFreeSpinEvent, { bookEvents });
		if (lastRetrigger && lastUpdateFreeSpinEvent && lastRetrigger.totalFs > lastUpdateFreeSpinEvent.total) {
			stateUi.freeSpinCounterTotal = lastRetrigger.totalFs;
			eventEmitter.broadcast({
				type: 'freeSpinCounterUpdate',
				current: stateUi.freeSpinCounterCurrent,
				total: lastRetrigger.totalFs,
			});
		}
		if (lastSetTotalWinEvent) playBookEvent(lastSetTotalWinEvent, { bookEvents });
		if (lastFreeSpinTriggerEvent?.bonusType === 'SFG') {
			stateGame.slashPoints = lastProgress?.points ?? 0;
			eventEmitter.broadcast({ type: 'slashMeterShow', points: stateGame.slashPoints });
		}
	},
};
