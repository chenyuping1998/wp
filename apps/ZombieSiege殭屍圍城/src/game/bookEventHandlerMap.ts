import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi, stateUrlDerived } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { prepareZombieLandVoices, stateGame, stateGameDerived, type CastCue } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS, INITIAL_BOARD, BOARD_NUMBER_MULTIPLE, BIG_WIN_MULTIPLE, SCORE_PREVIEW_MULTIPLES } from './constants';
import { REF_TIMING } from './refTiming';
import { hashString, seededRandom } from './seeded';
import { featureScaled, turboPick } from './timeScale';
import config from './config';
import type { BookStickyWild } from './typesBookEvent';
import { landActsRemainingMs } from './symbolFrameAct';
import { triggerSpinBreath } from './spinBreath.svelte';
import { dealZombieLooks } from './zombieLooks';
import { blockedZombie } from './blockedLine';
import { heroPick } from './heroPick.svelte';
import { musicClock, delayTo, until } from './musicClock';
import { TRANSITION_MS } from './transitionFlag';
import type { CrewDialogue } from '../components/Sound.svelte';

/**
 * Zombie Siege's book events, in the math's order (math-sdk/games/ZombieSiege殭屍圍城/gamestate.py):
 *
 *   board:  reveal -> [survivorShot] -> [dawn (last free spin)] -> [winInfo] -> [setWin] -> setTotalWin
 *   round:  base board -> [freeSpinTrigger {bonusType FG|SFG|MFG, stickyWilds}]
 *           -> (updateFreeSpin -> board)* -> freeSpinEnd -> finalWin
 *   wincap  may follow a winInfo: the math stops adding, the cap banner shows.
 *
 * Every handler awaits its presentation; an event with no entry here would
 * hang the round silently, so the map and typesBookEvent.ts change together.
 * Timing: REF_TIMING (refTiming.ts) and the shots' own beats (ZombieStage.svelte).
 * Neighbouring events are found by `event.index`, never by array position: a resumed round's list starts with one
 * extra snapshot event.
 *
 * Who fires is the front end's choice and never in the book (SPEC §3): the player's survivor pick plays every
 * shot. Board W (a shot's W, sticky W) are drawn by ZombieLayer; the cells themselves are set to W here.
 */

/** where the bang is in the cues preview, preview_big and trigger_big (design/build_zombie_siege_audio.py), s */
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
 * The seed of a board's cosmetic choices (which zombie wears which look). The client is never told the book id, so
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

/** Set one cell of the board on the reels (a shot zombie becoming W). */
export const setBoardCell = (position: Position, rawSymbol: RawSymbol) => {
	const symbol = stateGame.board[position.reel]?.reelState.symbols[position.row];
	if (symbol) symbol.rawSymbol = rawSymbol;
};

/** the survivor's small-win nod plays once per board */
let castWinCuedThisBoard = false;
/** the survivors fired on this board: its pay gets the big reaction, not the nod */
let shotThisBoard = false;

/**
 * Whether shots or the dawn follow this event on the same board: the survivor beside the board keeps watching.
 */
const featureAhead = (bookEvents: BookEvent[], index: number) =>
	boardEvents(bookEvents, index).some(
		(event) => event.index > index && (event.type === 'survivorShot' || event.type === 'dawn'),
	);

/** The sticky W of the free game, as the book has told them so far (reel:row -> multiplier). */
let sticky: BookStickyWild[] = [];
const WILD = { name: 'W', wild: true } as RawSymbol;
const paveWild = (position: Position) => setBoardCell(position, WILD);
/** the math draws the free-game board under the sticky W; those cells read W on screen */
const paveSticky = () => sticky.forEach(paveWild);
/** two matches and then a zombie: that one shrugs at the player, at most one a board */
const blockLine = () => {
	const cell = blockedZombie(stateGameDerived.boardRaw());
	if (cell) eventEmitter.broadcast({ type: 'zombieBlock', cell });
	return Boolean(cell);
};
/** a board that pays nothing and has no zombie in a line's way: about every other one, one of them mocks the player */
const tauntPlayer = () => {
	if (stateBet.isTurbo || stateGame.spinRandom() > 0.5) return;
	const zombies = stateGameDerived.boardRaw().flatMap((column, reel) =>
		column.flatMap((symbol, row) => (symbol.name === 'Z' && isVisible({ reel, row }) ? [{ reel, row }] : [])),
	);
	const cell = zombies[Math.floor(stateGame.spinRandom() * zombies.length)];
	if (cell) eventEmitter.broadcast({ type: 'zombieBlock', cell });
};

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
	stateGame.dawnBroke = false;
	cue('enter');
	eventEmitter.broadcast({ type: 'zombieClear' });
	showSpinCount(current, trigger.totalFs);
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		// a free spin (not the round's first board): the last board's landing acts finish first
		const firstReveal = bookEvents.find((event) => event.type === 'reveal')?.index === bookEvent.index && !bookEvents.some((event) => event.type === 'createBonusSnapshot');
		if (isBonusGame && !firstReveal) await landActsDone();
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		stateGame.spinRandom = seededRandom(boardSeed(bookEvents, bookEvent.index));
		stateGame.boardWin = boardWinOf(bookEvents, bookEvent.index);
		castWinCuedThisBoard = false;
		shotThisBoard = false;
		// a new board: the last board's lines are no longer what is on screen
		clearLastWinLines();
		// a shot's W lasts one spin in the base game; sticky W stay over the new board
		eventEmitter.broadcast({ type: 'zombieSpinEnd' });
		sticky = bookEvent.stickyWilds ?? [];
		eventEmitter.broadcast({ type: 'winLinesHide' });
		stateGame.winningCells = [];

		stateGame.anticipation = [...bookEvent.anticipation];
		// every board gets its zombies' looks dealt before the reels carry them (seeded: a replay shows the same)
		const board = dealZombieLooks(bookEvent.board, stateGame.spinRandom);
		prepareZombieLandVoices(board);
		cue('watch');
		// a live bet's push started at the press (actor.ts); later reveals and replays start theirs here
		if (!firstReveal || stateUrlDerived.replay()) triggerSpinBreath();
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, board },
			paddingBoard: dealZombieLooks(config.paddingReels[bookEvent.gameType], Math.random),
		});
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		// the cells under a sticky W are W on the new board too
		paveSticky();
		eventEmitter.broadcast({ type: 'zombieSticky', sticky });
		const events = boardEvents(bookEvents, bookEvent.index);
		const pays = events.some((event) => event.type === 'winInfo');
		let quiet = false;
		if (!featureAhead(bookEvents, bookEvent.index) && !pays) {
			// a tease that came to nothing: the shoulders drop; otherwise the figure just stands down
			const triggered = events.some((event) => event.type === 'freeSpinTrigger');
			const fellShort = !triggered && bookEvent.anticipation.some((value) => value > 0);
			cue(fellShort ? 'sigh' : 'watchEnd');
			if (fellShort) speak('sigh');
			quiet = !triggered;
		}
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		await landActsDone();
		// nothing came of this board: once everything is down, one zombie has its say
		if (quiet && !blockLine()) tauntPlayer();

		// Score preview (SPEC §0 ④): a big board burns the frame after the reels
		// stop and before any reel feature. >= 100x one grade, >= 500x a bigger
		// one with a short shake. The book has no field for it: the board's win.
		const boardMultiple = multiple(stateGame.boardWin);
		const grade = SCORE_PREVIEW_MULTIPLES.filter((threshold) => boardMultiple >= threshold).length;
		if (grade > 0) {
			// the preview sting plays in turbo too (house-rules A7: an anticipation beat keeps its show)
			// its bang is 1.1 s in, and comes on a beat
			const beat = musicClock.beat();
			const opens = musicClock.next(PREVIEW_HIT * 1000 + musicClock.leadMs(), 1) - PREVIEW_HIT * 1000;
			eventEmitter.broadcast({ type: 'soundCue', name: grade >= 2 ? 'preview_big' : 'preview', delay: delayTo(opens) });
			await until(opens);
			await eventEmitter.broadcastAsync({
				type: 'scorePreview',
				grade: grade as 1 | 2,
				hit: PREVIEW_HIT,
				seconds: PREVIEW_HIT + beat * (stateBet.isTurbo ? 0.5 : 1),
			});
		}
	},

	survivorShot: async (bookEvent: BookEventOfType<'survivorShot'>, { bookEvents }: BookEventContext) => {
		// The survivors on reel 1 fire along their rows (SPEC §3), top row first: every zombie the shot reaches turns W,
		// a sticky W in the row takes +1. The figure beside the board fires once for every row.
		shotThisBoard = true;
		// a shot for every row, each on the music's beat (Turbo: on its sixteenths)
		// two or more down (or plates up): the figure ends on its stunt (crewStunts.ts)
		const got = bookEvent.shots.reduce((n, shot) => n + shot.targets.length + shot.lifted.length, 0);
		stateGame.castVolley = { shots: bookEvent.shots.length, gap: musicClock.beat() / (stateBet.isTurbo ? 4 : 1), stunt: got >= 2 };
		stateGame.castMuzzle = null;
		stateGame.castCatch = null;
		cue(bookEvent.shots.some((shot) => shot.lifted.length > 0) ? 'reshoot' : 'shoot');
		speak('act');
		await eventEmitter.broadcastAsync({
			type: 'zombieShoot',
			shots: bookEvent.shots,
			sticky: bookEvent.stickyWilds,
			free: stateGame.gameType === 'freegame',
			onCell: paveWild,
		});
		sticky = bookEvent.stickyWilds;
		paveSticky();
		const events = boardEvents(bookEvents, bookEvent.index);
		if (!events.some((event) => event.type === 'winInfo' || event.type === 'freeSpinTrigger' || event.type === 'dawn')) blockLine();
	},

	dawn: async (bookEvent: BookEventOfType<'dawn'>) => {
		// the last free spin: the sun comes up and every sticky W doubles, before the lines pay
		shotThisBoard = true;
		cue('dawn');
		speak('dawn');
		stateGame.dawnBroke = true;
		await eventEmitter.broadcastAsync({ type: 'zombieDawn', sticky: bookEvent.stickyWilds });
		sticky = bookEvent.stickyWilds;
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
		// the line's multiplier: the sum of the x2+ W its run touches, 1 when none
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
		// when the survivors fired on this board. A board of 10x and more gets it from setWin's number instead
		if (multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE && bookEvent.totalWin > 0 && !castWinCuedThisBoard) {
			castWinCuedThisBoard = true;
			cue(shotThisBoard ? 'winBig' : 'winSmall');
			if (shotThisBoard) speak('cheer');
		}
		// from 10x on the count takes over from the lines on the same beat, and has to know of it in time (setWin)
		const counts = !capped && multiple(bookEvent.totalWin) >= BOARD_NUMBER_MULTIPLE;
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, total, counts });
		lastWinLines = winLineData;
		lastWinTotal = total;
	},

	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		stateGame.boardWin = bookEvent.amount;
		const x = multiple(bookEvent.amount);
		// < 10x: lines only (SPEC §2.7)
		if (x < BOARD_NUMBER_MULTIPLE) return;
		void until(musicClock.next(0, 1)).then(() => eventEmitter.broadcast({ type: 'winLinesHide' }));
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
		// the music stops, its beat goes on: everything up to the shutter falls on it
		const beat = musicClock.beatMs();
		musicClock.solo(60000 / beat, musicClock.next(0, 1));
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		// the flares go off (their last landing act first), the scene turns to night under the cover
		await landActsDone();
		const call = musicClock.next(0, 1);
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2', delay: delayTo(call) });
		await until(call);
		cue('winBig');
		speak('cheer');
		await Promise.all([animateSymbols({ positions: bookEvent.positions }), pause((2 * beat) / 1000)]);
		// the night comes in with a long breath and a bang; the shutter is down on the bang
		const bang = musicClock.next(TRIGGER_BANG * 1000 + musicClock.leadMs(), 1);
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin', delay: delayTo(bang - TRIGGER_BANG * 1000) });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// returns at full cover: the scene becomes the feature where the player cannot see it
		await until(bang - featureScaled(TRANSITION_MS.in) - 30);
		await eventEmitter.broadcastAsync({ type: 'transition' });
		musicClock.tutti();
		enterFreeGames(bookEvent);
		sticky = [];
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		speak('feature');
		await eventEmitter.broadcastAsync({ type: 'freeSpinIntroShow', bonusType: bookEvent.bonusType, totalFs: bookEvent.totalFs });
		// BACKUP ARRIVES / ALL-OUT ASSAULT: the helicopter or the tank delivers the sticky W the feature starts with
		if (bookEvent.stickyWilds?.length) {
			sticky = bookEvent.stickyWilds;
			await eventEmitter.broadcastAsync({ type: 'zombieArrive', by: bookEvent.bonusType === 'MFG' ? 'tank' : 'heli', sticky, onCell: paveWild });
			paveSticky();
		}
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
		stateGame.dawnBroke = false;
		stateGame.featureSplashShow = false;
		cue('enter');
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'zombieClear' });
		sticky = [];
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
			stateGame.dawnBroke = bookEvents.some((event) => event.type === 'dawn');
			// the board as it was: the last one dealt, then the sticky W the last event that carries them tells
			const board = findLastBookEvent('reveal' as const);
			if (board) stateGameDerived.enhancedBoard.settle(dealZombieLooks(board.board, () => 0.5));
			const last = _.findLast(bookEvents, (event) => 'stickyWilds' in event) as { stickyWilds: BookStickyWild[] } | undefined;
			sticky = last?.stickyWilds ?? [];
			paveSticky();
			eventEmitter.broadcast({ type: 'zombieSticky', sticky });
		}
		if (total) playBookEvent(total, { bookEvents });
	},
};
