import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { winLevelMap, withMaxWin, type WinLevel, type WinLevelData } from './winLevelMap';
import { stateGame, stateGameDerived, type CastCue } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS, INITIAL_BOARD, BOARD_NUMBER_MULTIPLE, BIG_WIN_MULTIPLE, SCORE_PREVIEW_MULTIPLES } from './constants';
import { REF_TIMING } from './refTiming';
import { hashString, seededRandom } from './seeded';
import { turboPick } from './timeScale';
import { pickLoserMultiplier, pickDuelWinner } from './duelPick';
import config from './config';
import { FEATURE_RULES } from './featureRules';
import { landActsRemainingMs } from './symbolFrameAct';
import { stateSuperChance, superChanceReels } from './superChance.svelte';
import { CAR_PLATE_DIM } from './carTimeline';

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
// A Scatter / VS / KILL that just landed plays its hand-drawn landing act (symbolFrameAct.ts, 633 ms). Three things
// take that cell over before it can finish, so they wait for it first — at most one act, usually ~350 ms (the reels
// stop ~280 ms after touchdown): the next free spin, the trigger's scatter win, the retrigger's scatter fly.
// Logged in 1124F (actlog, whole bonus): the next free spin cut a VS after drawing 5, and the trigger's win flash
// restarted the last Scatter's act from drawing 2. A round the player starts with a press is not held (actor.ts).
const landActsDone = async () => {
	const ms = landActsRemainingMs();
	if (ms > 0) await waitForTimeout(ms + 17);
};

const cue = (kind: CastCue) => {
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1 };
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

/**
 * Events of the board this event belongs to: from its reveal up to the next one.
 *
 * `index` is an event's number in the maths book, NOT its place in `bookEvents`: a replay and a resumed round play
 * `[createBonusSnapshot, ...events]` (utils.ts), so places are shifted. Compare numbers, never slice by them (Tan Lines
 * self-check 2026-12-22 [171]: every reveal of a replay read the board before it; preflight A29).
 */
const boardEvents = (bookEvents: BookEvent[], index: number) => {
	const start = _.findLastIndex(bookEvents, (event) => event.type === 'reveal' && event.index <= index);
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
	const boardIndex = bookEvents.filter((event) => event.type === 'reveal' && event.index <= index).length;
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
/** the side character's small-win nod plays once per board */
let castWinCuedThisBoard = false;
/**
 * a car drove, or a duel was raced, on this board: its pay is the driver's big reaction (win_big),
 * not the small nod (brief 1125G: "賽車和對決贏：win_big")
 */
let castRaceThisBoard = false;

/**
 * Whether another reel presentation (a car, or an expanded DUEL / SLASH)
 * follows this event on the same board: the side character keeps watching
 * through all of them and lets go once, after the last.
 */
const featureAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some(
		(event) => event.index > index && (event.type === 'carReel' || (event.type === 'duelReel' && event.expanded)),
	);

/** this board wins free games, or more of them by scatters (12-09 B1: a held tease carries on into the trigger move) */
const triggerAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some(
		(event) =>
			event.index > index &&
			(event.type === 'freeSpinTrigger' || (event.type === 'freeSpinRetrigger' && event.positions.length > 0)),
	);

/**
 * 12-09 (Stone): the side figure's hand-drawn win plays for a base-game line win of 1x-10x with no car / duel on
 * the board, and for every free-game line win under 10x; a base-game win under 1x (94 % of small wins: less than
 * the bet came back) kept the rig's short nod, so a loss was not celebrated.
 * 12-16 (Stone, after the fifth "Poor animations"): that one gets the same drawn fist pump on shorter holds (cue
 * winShort, with the nod's quiet sound instead of the crowd's "hey"): the figure answers every win, like Sumo Monkey's.
 */
const drawnWin = (totalWin: number) => stateGame.gameType === 'freegame' || multiple(totalWin) >= 1;

/** 12-09 B1 tease miss / B4 car without a line: the tease car comes off the throttle and coughs twice (12-10
 *  recorded cue tease_miss; at 0.8 it sits about 2 dB under line_win) */
export const SPUTTER_SOUND = { name: 'tease_miss', volume: 0.8, rate: 1 } as const;

/**
 * 12-09 B4: the cars of CAR_PLATE_DIM.from (10x) and up on this board whose road no paying line runs over (a line's
 * meta.reelMultipliers lists the car road it ran over by reel) get a grey plate and one engine sputter for the board.
 * Called as the lines are drawn (winInfo) or, when the board pays nothing, once its last reel presentation is over.
 * Broadcast only: nothing waits on it.
 */
const dimDryCarPlates = (bookEvents: BookEvent[], index: number) => {
	const events = boardEvents(bookEvents, index);
	const win = events.find((event) => event.type === 'winInfo') as BookEventOfType<'winInfo'> | undefined;
	const used = new Set(
		(win?.wins ?? []).flatMap((line) => (line.meta.reelMultipliers ?? []).filter((cell) => cell.multiplier > 0).map((cell) => cell.reel)),
	);
	const reels = events
		.filter((event): event is BookEventOfType<'carReel'> => event.type === 'carReel')
		.filter((car) => car.multiplier >= CAR_PLATE_DIM.from && !used.has(car.reel))
		.map((car) => car.reel);
	if (reels.length === 0) return;
	eventEmitter.broadcast({ type: 'carPlateDim', reels });
	eventEmitter.broadcast({ type: 'soundCue', name: SPUTTER_SOUND.name, volume: SPUTTER_SOUND.volume, rate: SPUTTER_SOUND.rate });
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		// a free spin (not the round's first board): the last board's landing acts finish first
		if (isBonusGame && bookEvents.find((event) => event.type === 'reveal')?.index !== bookEvent.index) await landActsDone();
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		stateGame.spinRandom = seededRandom(boardSeed(bookEvents, bookEvent.index));
		stateGame.boardWin = boardWinOf(bookEvents, bookEvent.index);
		featuresPlayedThisBoard = 0;
		castWinCuedThisBoard = false;
		castRaceThisBoard = false;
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
		// 12-09 B2: a reel teased with three SCATTERs already down chases SUPER free games (gold chequered frame, higher revs)
		stateSuperChance.reels = superChanceReels(bookEvent.board, bookEvent.anticipation, { basegame: bookEvent.gameType === 'basegame', slash });

		const padding = config.paddingReels[bookEvent.gameType];
		// 12-02 (audit qa/1202-vs-bounty: on 57-67 % of spins nothing pays and the side figure only idled; Sumo's
		// 11-30 review named the characters): the figure leans in to watch every spin while the reels run.
		// 12-14 (Stone 「轉輪時人物也要有蓄力動態像相撲猴」): it crouches into Sumo Monkey's charge instead (cue
		// `ready`, rig ready → ready_loop), held until the board's result takes it out (watchEnd / a win / a tease)
		if (!slash) cue('ready');
		// 12-09 B5: a free spin starts (not the SLASH SPIN board, which moves no meter): the lap meter revs if it stands 1-2 short
		if (bookEvent.gameType === 'freegame' && !slash) eventEmitter.broadcast({ type: 'slashMeterSpin' });
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation },
			paddingBoard: padding.map((reel) => reel.map((symbol) => ({ ...symbol }) as RawSymbol)),
		});
		stateGame.teaseFrames = bookEvent.board.map(() => false);
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		// the scatter tease (cued as it starts, Anticipations.svelte: the figure holds its goggles) is over with the
		// reels: a trigger / retrigger on this board carries the move on (its handler cues `trigger`); otherwise the
		// hand comes back down with an engine sputter (12-09 B1), and a win or reel presentation after it takes over
		const teased = !slash && bookEvent.anticipation.some((value) => value > 0);
		if (teased) {
			if (!triggerAhead(bookEvents, bookEvent.index)) {
				cue('teaseMiss');
				eventEmitter.broadcast({ type: 'soundCue', name: SPUTTER_SOUND.name, volume: SPUTTER_SOUND.volume, rate: SPUTTER_SOUND.rate });
			}
		}
		// ...and the figure stands down when the board brings nothing (a win's cue or a reel presentation takes over otherwise)
		else if (!slash && !featureAhead(bookEvents, bookEvent.index) && !boardEvents(bookEvents, bookEvent.index).some((event) => event.type === 'winInfo')) cue('watchEnd');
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
		cue('watch');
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
		if (!featureAhead(bookEvents, bookEvent.index)) cue('watchEnd');
		// 12-09 B4: a board that pays nothing draws no lines: its 10x+ plates go grey now, when the lines would have been
		if (!featureAhead(bookEvents, bookEvent.index) && !boardEvents(bookEvents, bookEvent.index).some((event) => event.type === 'winInfo')) {
			dimDryCarPlates(bookEvents, bookEvent.index);
		}
	},

	duelReel: async (bookEvent: BookEventOfType<'duelReel'>, { bookEvents }: BookEventContext) => {
		// Not inside a winning run: nothing plays, the symbol stays small (SPEC §1).
		if (!bookEvent.expanded) return;
		cue('watch');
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
			if (!featureAhead(bookEvents, bookEvent.index)) cue('watchEnd');
			return;
		}
		await eventEmitter.broadcastAsync({
			type: 'slashPlay',
			reel: bookEvent.reel,
			row: row < 1 ? 3 : row,
			multiplier: bookEvent.multiplier,
			lead: first ? turboPick(REF_TIMING.slash.expandAt) : 0,
		});
		if (!featureAhead(bookEvents, bookEvent.index)) cue('watchEnd');
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_small' });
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
		// a line win under 10x, once per board, as the lines are drawn: the drawn fist pump (short under 1x) — or the big reaction
		// when a car drove or a duel was raced on this board. A board of 10x and more gets win_big from
		// setWin's number instead (cueing it here too played it twice, 0.15 s apart: bigWin book, 1125G)
		if (multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE && bookEvent.totalWin > 0 && !castWinCuedThisBoard) {
			castWinCuedThisBoard = true;
			cue(castRaceThisBoard ? 'winBig' : drawnWin(bookEvent.totalWin) ? 'winDrawn' : 'winShort');
		}
		// 12-09 B4: as the lines are drawn, a 10x+ car road none of them runs over goes grey
		dimDryCarPlates(bookEvents, bookEvent.index);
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
			eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_nice' });
			await eventEmitter.broadcastAsync({ type: 'boardNumber', amount: bookEvent.amount, to: bookEvent.amount, hold: true });
			return;
		}
		// >= 25x: count to 25x on the board, then the big-win screen, one level
		// per boundary (BIG / SUPER / MEGA), the number stopping on each.
		cue('winBig');
		await eventEmitter.broadcastAsync({ type: 'boardNumber', amount: bookEvent.amount, to: BIG_WIN_MULTIPLE * 100, hold: false });
		const winLevelData = withMaxWin(winLevelMap[bookEvent.winLevel as WinLevel] ?? winLevelMap[4], bookEvent.amount);
		winLevelSoundsPlay(winLevelData, { sting: false });
		stateGame.winCelebrationShow = true;
		await eventEmitter.broadcastAsync({ type: 'bigWinShow', amount: bookEvent.amount });
		stateGame.winCelebrationShow = false;
		winLevelSoundsStop();
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>) => {
		// the driver's drawn trigger move (12-09; on from the held goggles after a tease): it plays out over the
		// scatter flash and fly, before the cover (1.6 s+), and the cover's `enter` ends it if it ran long
		cue('trigger');
		clearLastWinLines();
		eventEmitter.broadcast({ type: 'winLinesHide' });
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });

		// SPEC §2.6: the scatters flash about 1 s, one flies to the centre, the
		// full-screen transition, the panel waits for START, the scene changes.
		// The last Scatter's landing act first (its win flash would replay the drawings from 2).
		await landActsDone();
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		eventEmitter.broadcast({ type: 'scatterBurst', positions: bookEvent.positions });
		await Promise.all([animateSymbols({ positions: bookEvent.positions }), pause(REF_TIMING.enter.flash)]);
		const flyFrom = bookEvent.positions.find(isVisible);
		if (flyFrom) await eventEmitter.broadcastAsync({ type: 'scatterFly', from: flyFrom, to: 'centre' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// returns at full cover: the scene becomes the feature where the player cannot see it
		eventEmitter.broadcast({ type: 'soundCue', name: 'poster_tear', volume: 0.8 });
		await eventEmitter.broadcastAsync({ type: 'transition' });

		stateGame.gameType = 'freegame';
		stateGame.bonusType = bookEvent.bonusType;
		// the free games' figure takes the driver's place under the cover (the rival enters as it clears;
		// until her rig is exported nobody does — the driver simply left with the transition)
		cue('enter');
		stateGame.slashPoints = 0;
		stateGame.slashSpin = false;
		eventEmitter.broadcast({ type: 'featureReelsClear' });
		eventEmitter.broadcast({ type: 'boardFrameGlowShow' });

		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'jng_intro_fs' });
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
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
		// the rival's drawn 加局 move (12-09): scatter retrigger (on from a held tease) and EXTRA LAP unlock alike
		cue('trigger');
		const added = Math.max(0, bookEvent.totalFs - stateUi.freeSpinCounterTotal);
		if (bookEvent.positions.length > 0) {
			// BOUNTY HUNT: the scatters glow and fly to the spin counter, +2 / +4 (after the last one's landing act).
			await landActsDone();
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
			const after = bookEvents.filter((event) => event.index > bookEvent.index);
			const until = after.findIndex((event) => event.type === 'reveal' || event.type === 'updateFreeSpin' || event.type === 'freeSpinEnd');
			const more = (until < 0 ? after : after.slice(0, until)).some(
				(event) => event.type === 'freeSpinRetrigger' && event.positions.length === 0,
			);
			eventEmitter.broadcast({ type: 'soundCue', name: 'slash_unlock' });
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
		const after = bookEvents.filter((event) => event.index > bookEvent.index);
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
		if (multiple(bookEvent.amount) >= BOARD_NUMBER_MULTIPLE) cue('winBig');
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
		cue('enter');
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
