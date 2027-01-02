import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi, stateUrlDerived } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { startSpraySpinPush } from 'utils-slots';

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
import config from './config';
import type { BookHoldCell } from './typesBookEvent';
import { heroPick } from './heroPick.svelte';
import { frameActMs, landActsRemainingMs } from './symbolFrameAct';


const sec = (seconds: number) => seconds * 1000;
const pause = (seconds: number) => waitForTimeout(sec(seconds));
/** `early`: this much of it may still be up, when the next thing takes at least that long to reach the board */
const landActsDone = async (early = 0) => {
	const ms = landActsRemainingMs() - early;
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
	// by the event's own index: a resumed round's list starts with a snapshot, so positions are shifted
	const start = _.findLastIndex(bookEvents, (event) => event.type === 'reveal' && event.index <= index);
	const rest = bookEvents.slice(start + 1);
	const end = rest.findIndex((event) => event.type === 'reveal');
	return end < 0 ? rest : rest.slice(0, end);
};

/**
 * The seed of a board's cosmetic choices. The client is never told the book id, so the round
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

/** Set one cell of the board on the reels. */
export const setBoardCell = (position: Position, rawSymbol: RawSymbol) => {
	const symbol = stateGame.board[position.reel]?.reelState.symbols[position.row];
	if (symbol) symbol.rawSymbol = rawSymbol;
};

/** the side character's small-win nod plays once per board */
let castWinCuedThisBoard = false;

/** Did this board open HOLD & SPIN: the crew member keeps watching instead of standing down. */
const holdAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some((event) => event.index > index && event.type === 'holdSpinTrigger');

/** the music of the round: HS its own, SHS / MHS the heavier one (the scene goes by holdKind) */
const shownBonusType = (bonusType: 'HS' | 'SHS' | 'MHS') => (bonusType === 'HS' ? 'FG' : 'SFG') as 'FG' | 'SFG';

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		// a free spin (not the round's first board): the last board's landing acts finish first
		const firstReveal = bookEvents.find((event) => event.type === 'reveal')?.index === bookEvent.index;
		if (isBonusGame && !firstReveal) await landActsDone();
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		stateGame.spinRandom = seededRandom(boardSeed(bookEvents, bookEvent.index));
		stateGame.boardWin = boardWinOf(bookEvents, bookEvent.index);
		castWinCuedThisBoard = false;
		// a new board: the last board's lines are no longer what is on screen
		clearLastWinLines();
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];

		// the book's tease: enough vaults down, every later reel is framed one at a time and spins longer
		const anticipation = bookEvent.anticipation;
		stateGame.anticipation = [...anticipation];

		const padding = config.paddingReels[bookEvent.gameType];
		// the crew member leans in to watch every spin while the reels run
		cue('watch');
		// A live bet starts the first pulse during pre-spin. Subsequent reveals and replays start here.
		if (!firstReveal || stateUrlDerived.replay()) startSpraySpinPush(stateBet.isTurbo);
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation },
			paddingBoard: padding.map((reel) => reel.map((symbol) => ({ ...symbol }) as RawSymbol)),
		});
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		// the tease is over with the reels: a sigh when it brought nothing, else stand down; a win's cue or
		// HOLD & SPIN takes over otherwise
		const pays = boardEvents(bookEvents, bookEvent.index).some((event) => event.type === 'winInfo');
		if (!holdAhead(bookEvents, bookEvent.index)) {
			if (bookEvent.anticipation.some((value) => value > 0)) cue(pays ? 'watchEnd' : 'sigh');
			else if (!pays) cue('watchEnd');
		}
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		// the crew member winds up and throws (0.5 s and more) while the last loot comes down
		await landActsDone(pays && multiple(stateGame.boardWin) < SCORE_PREVIEW_MULTIPLES[0] ? (stateBet.isTurbo ? 200 : 400) : 0);

		// Score preview (SPEC §0 ④): a big board burns the frame after the reels
		// stop and before any reel feature. >= 100x one grade, >= 500x a bigger
		// one with a short shake. The book has no field for it: the board's win.
		const boardMultiple = multiple(stateGame.boardWin);
		const grade = SCORE_PREVIEW_MULTIPLES.filter((threshold) => boardMultiple >= threshold).length;
		if (grade > 0) {
			// the preview sting plays in turbo too (house-rules A7: an anticipation beat keeps its show)
			eventEmitter.broadcast({ type: 'soundCue', name: grade >= 2 ? 'preview_big' : 'preview' });
			await eventEmitter.broadcastAsync({
				type: 'scorePreview',
				grade: grade as 1 | 2,
				seconds: turboPick(REF_TIMING.scorePreview),
			});
		}
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		// (12-12: the line chime plays as the lead strike arrives, on the music: WinLines)
		stateGame.currentWinTotal = bookEvent.totalWin;
		// A board the cap cuts short (a wincap follows this winInfo) pays the
		// capped total, not the sum of its lines (19 lines of 3,000 would read
		// 57,000 against a 10,000 win, self-check H16). Such a board shows its
		// lines without per-line amounts and one total: the capped amount.
		const capped = boardEvents(bookEvents, bookEvent.index).some(
			(event) => event.type === 'wincap' && event.index > bookEvent.index,
		);
		// ways: no multiplier in Pixel Heist (always 1); each paying symbol is one "line" drawn through its cells
		const lineMultiplier = (meta: (typeof bookEvent.wins)[number]['meta']) => meta.multiplier ?? meta.lineMultiplier;
		const winLineData: WinLineDatum[] = bookEvent.wins.map((win, i) => ({
			lineIndex: i,
			symbol: win.symbol,
			positions: win.positions,
			symbolCount: win.positions.length,
			win: capped ? undefined : win.win,
			winWithoutMult: capped ? undefined : win.meta.winWithoutMult,
			multiplier: lineMultiplier(win.meta),
		}));
		const total = capped ? bookEvent.totalWin : undefined;
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, total });
		// The crew finishes the collection before celebrating. A trigger goes straight into the unlock.
		if (multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE && bookEvent.totalWin > 0 && !castWinCuedThisBoard && !holdAhead(bookEvents,bookEvent.index)) {
			castWinCuedThisBoard = true;
			cue('winSmall');
		}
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
		eventEmitter.broadcast({ type: 'crewVoice', hero: heroPick.hero, line: 'big' });
		await eventEmitter.broadcastAsync({ type: 'bigWinShow', amount: bookEvent.amount });
		stateGame.winCelebrationShow = false;
		winLevelSoundsStop();
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	holdSpinTrigger: async (bookEvent: BookEventOfType<'holdSpinTrigger'>) => {
		// Only a real trigger opens the lobby. A restore resumes inside the vault.
		clearLastWinLines();
		eventEmitter.broadcast({ type: 'winLinesHide' });
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		await landActsDone();
		const positions = bookEvent.vaults.map(({ reel, row }) => ({ reel, row }));
		await eventEmitter.broadcastAsync({type:'crewStrike', skill:'key', targets:positions});
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		await Promise.all([animateSymbols({ positions }), pause(REF_TIMING.enter.flash / (stateBet.isTurbo ? 2 : 1))]);
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// React to the guard as the bolts leave the vaults. The skill has already recovered.
		cue('alarm');
		await eventEmitter.broadcastAsync({ type: 'transition', vaults: positions });

		stateGame.gameType = 'freegame';
		stateGame.bonusType = shownBonusType(bookEvent.bonusType);
		stateGame.holdKind = bookEvent.bonusType;
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({
			type: 'holdSpinStart',
			kind: bookEvent.bonusType,
			vaults: bookEvent.vaults.map((v) => ({ ...v, name: 'V' as const })),
			respins: bookEvent.respins,
		});
		await eventEmitter.broadcastAsync({ type: 'drawerButtonShow' });
		eventEmitter.broadcast({ type: 'drawerFold' });
	},

	respin: async (bookEvent: BookEventOfType<'respin'>) => {
		const gap = turboPick(REF_TIMING.freeSpinGap);
		if (gap > 0) await pause(gap * 0.5);
		cue('watch');
		const { index: _index, type: _type, ...respin } = bookEvent;
		await eventEmitter.broadcastAsync({ type: 'holdSpinRespin', respin });
	},

	holdSpinEnd: async (bookEvent: BookEventOfType<'holdSpinEnd'>) => {
		const { index: _index, type: _type, ...end } = bookEvent;
		await eventEmitter.broadcastAsync({ type: 'holdSpinFinish', end });
	},

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>, { bookEvents }: BookEventContext) => {
		const lastTotal = [...bookEvents].reverse().find((event) => event.type === 'setTotalWin' && event.index < bookEvent.index) as
			| { amount: number }
			| undefined;
		const outroAmount = Math.max(bookEvent.amount, lastTotal?.amount ?? stateBet.winBookEventAmount);
		const m = multiple(outroAmount);
		const outroLevel = (m < 25 ? 1 : m < 50 ? 2 : m < 100 ? 3 : 4) as WinLevel;
		const winLevelData = withMaxWin(winLevelMap[outroLevel] ?? winLevelMap[1], outroAmount);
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
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel' });
		winLevelSoundsPlay(winLevelData, { sting: !capped });
		// the result page has its own figure: the one beside the board steps out until the scene has changed
		stateGame.featureSplashShow = true;
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroShow',
			amount: outroAmount,
			capped,
		});
		winLevelSoundsStop();
		await eventEmitter.broadcastAsync({ type: 'transition' });
		// in the cover: back to the base game with a fresh board
		stateGame.gameType = 'basegame';
		stateGame.bonusType = null;
		stateGame.holdKind = null;
		stateGame.featureSplashShow = false;
		cue('idle');
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'holdSpinClear' });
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
		if (stateGame.gameType !== 'basegame') stateGame.gameType = 'basegame';
		// the authoritative round total: the WIN field lands on it
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		// 10,000x reached: the math adds nothing after this. Cap banner, then the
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

		const lastSetTotalWinEvent = findLastBookEvent('setTotalWin' as const);
		if (lastSetTotalWinEvent) playBookEvent(lastSetTotalWinEvent, { bookEvents });
		// the vault room as it stood: the trigger's vaults, then every respin's landings, blasts and keys
		const trigger = findLastBookEvent('holdSpinTrigger' as const);
		if (trigger) {
			const start = bookEvents.indexOf(trigger);
			const cells = new Map<string, BookHoldCell>();
			const at = (p: { reel: number; row: number }) => `${p.reel}:${p.row}`;
			for (const v of trigger.vaults) cells.set(at(v), { ...v, name: 'V' });
			let respinsLeft = trigger.respins;
			for (const event of bookEvents.slice(start + 1)) {
				if (event.type !== 'respin') continue;
				for (const l of event.landed) cells.set(at(l), { ...l });
				for (const d of event.dynamite) for (const c of d.cells) cells.set(at(c), { ...(cells.get(at(c)) ?? { name: 'V' as const }), ...c });
				for (const k of event.keys) cells.set(at(k), { ...k, name: 'K' });
				respinsLeft = event.respinsLeft;
			}
			stateGame.gameType = 'freegame';
			stateGame.bonusType = shownBonusType(trigger.bonusType);
			stateGame.holdKind = trigger.bonusType;
			eventEmitter.broadcast({ type: 'holdSpinRestore', kind: trigger.bonusType, cells: [...cells.values()], respinsLeft });
		}
	},
};
