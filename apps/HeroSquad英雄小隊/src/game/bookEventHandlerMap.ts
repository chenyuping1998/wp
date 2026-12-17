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
import { HERO_OF_SHAPE } from './featureRules';
import { heroBadgeState, heroPick, startHeroFlip } from './heroPick.svelte';
import type { BookHero } from './typesBookEvent';
import { frameActMs, landActsRemainingMs } from './symbolFrameAct';

/**
 * Hero Squad's book events, in the math's order (math-sdk/games/HeroSquad英雄小隊/gamestate.py):
 *
 *   board:  reveal -> heroReel* / heroLevelUp* (landing order, at most 2) -> [winInfo] -> [setWin]
 *           -> setTotalWin
 *   round:  base board -> [freeSpinTrigger {bonusType FG|SFG}]
 *           -> (updateFreeSpin -> [heroMove] -> board -> [freeSpinRetrigger +2/+4])*
 *           -> freeSpinEnd -> finalWin
 *   wincap  may follow a winInfo: the math stops adding, the cap banner shows.
 *
 * Every handler awaits its presentation; an event with no entry here would
 * hang the round silently, so the map and typesBookEvent.ts change together.
 * Timing: REF_TIMING (refTiming.ts), CAR_TIME (carTimeline.ts), the hero stage's own beats (HeroStage.svelte).
 *
 * Who plays a hero is the front end's choice and never in the book (SPEC §3): the player's pick in the base
 * game, the shape's owner in the free games (HERO_OF_SHAPE), after the skill banner.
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
		(event) => event.index > index && (event.type === 'heroReel' || event.type === 'heroLevelUp'),
	);

/** The heroes on the board, as the book has told them so far (sticky ones carry over free spins). */
const activeHeroes = new Map<number, BookHero>();
const heroOf = (event: BookHero & { index?: number; type?: string; landed?: Position }): BookHero => {
	const { index: _index, type: _type, landed: _landed, ...hero } = event as BookHero & { index: number; type: string; landed?: Position };
	return { ...hero, cells: [...hero.cells] };
};
const WILD = { name: 'W', wild: true } as RawSymbol;
const paveWild = (position: Position) => setBoardCell(position, WILD);

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		// free games land the HERO as the team crest; heroReel turns it to its owner (heroPick.svelte.ts)
		heroBadgeState.crest = bookEvent.gameType === 'freegame';
		heroBadgeState.flips = {};
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		// a free spin (not the round's first board): the last board's landing acts finish first
		const firstReveal = bookEvents.findIndex((event) => event.type === 'reveal') === bookEvent.index;
		if (isBonusGame && !firstReveal) await landActsDone();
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
		// base-game heroes last one spin; sticky free-game heroes stay over the new board
		eventEmitter.broadcast({ type: 'heroLayerSpinEnd' });
		for (const [id, hero] of activeHeroes) if (!hero.sticky) activeHeroes.delete(id);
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
		// 11-30 review named the characters): the figure leans in to watch every spin while the reels run
		if (!slash) cue('watch');
		// A live bet starts the first pulse during pre-spin. Subsequent reveals and replays start here.
		if (!firstReveal || stateUrlDerived.replay()) startSpraySpinPush(stateBet.isTurbo);
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation },
			paddingBoard: padding.map((reel) => reel.map((symbol) => ({ ...symbol }) as RawSymbol)),
		});
		stateGame.teaseFrames = bookEvent.board.map(() => false);
		stateGame.board.forEach((reel) => (reel.reelState.anticipating = false));
		// the cells under a sticky hero are W on the new board too (the math never puts S there)
		for (const hero of activeHeroes.values()) hero.cells.forEach(paveWild);
		// the scatter tease (cued as it starts, Anticipations.svelte) is over with
		// the reels; a reel presentation right after keeps the character watching
		// (Hero Squad §3-1: a scatter tease that comes to nothing and pays nothing gets the shoulders-drop sigh)
		if (!slash && bookEvent.anticipation.some((value) => value > 0) && !featureAhead(bookEvents, bookEvent.index))
		{
			const sigh = !boardEvents(bookEvents, bookEvent.index).some((event) => event.type === 'winInfo');
			cue(sigh ? 'sigh' : 'watchEnd');
			// 12-12: the figure says it on the drawing where the shoulders drop (heroSoundCues.ts); here only without one
			if (sigh && !stateGame.castHand.show) eventEmitter.broadcast({ type: 'soundCue', name: 'cast_sigh', volume: 0.7, delay: 0.15 });
		}
		// ...and stands down when the board brings nothing (a win's cue or a reel presentation takes over otherwise)
		else if (!slash && !featureAhead(bookEvents, bookEvent.index) && !boardEvents(bookEvents, bookEvent.index).some((event) => event.type === 'winInfo')) cue('watchEnd');
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		await landActsDone();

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
	},

	heroReel: async (bookEvent: BookEventOfType<'heroReel'>, { bookEvents }: BookEventContext) => {
		// A HERO landed: its cells turn WILD and its plate slams (SPEC §3-2). Base game: the player's pick plays it
		// (the knight's straight-down dash is Loot Knight's hand-drawn CarRun); free games: the skill banner, then
		// the shape's owner. The side figure plays its skill with it (animation brief §3-1 `skill`).
		castRaceThisBoard = true;
		const free = stateGame.gameType === 'freegame';
		const hero = heroOf(bookEvent);
		activeHeroes.set(hero.id, hero);
		const performer = free ? HERO_OF_SHAPE[hero.shape] : heroPick.hero;
		if (free) {
			// the crest turns to the shape's owner first (animation brief §3-4: the flip comes before the landing beat)
			startHeroFlip({ reel: hero.reel, row: hero.row }, performer);
			eventEmitter.broadcast({ type: 'soundCue', name: 'crest_flip', volume: 0.85 });
			await waitForTimeout(frameActMs('HERO_flip') / (stateBet.isTurbo ? 2 : 1));
			await eventEmitter.broadcastAsync({ type: 'heroBanner', performer });
		}
		// 12-12 (音效對拍): the skill starts as the hero's own play does (after the free games' flip and banner), so
		// its release drawing is the projectile's launch (HeroStage reads stateGame.castSkillRelease)
		cue('skill');
		// 12-12: the knight's base-game column used to run Loot Knight's red-plumed dash (CarRun, the old art); every
		// hero now plays its own skill (HeroStage), the knight's DASH STRIKE included
		await eventEmitter.broadcastAsync({
			type: 'heroPlay',
			hero,
			performer,
			landed: { reel: hero.reel, row: hero.row },
			levelUp: false,
			onCell: paveWild,
		});

		// (no watchEnd: the skill plays out and the figure falls back to its idle by itself; a cue here cut it in Turbo)
	},

	heroLevelUp: async (bookEvent: BookEventOfType<'heroLevelUp'>, { bookEvents }: BookEventContext) => {
		// Free games: a HERO landed inside a sticky hero's area. Banner, then that hero grows and its plate climbs.
		castRaceThisBoard = true;
		const hero = heroOf(bookEvent);
		activeHeroes.set(hero.id, hero);
		const performer = HERO_OF_SHAPE[hero.shape];
		await eventEmitter.broadcastAsync({ type: 'heroBanner', performer });
		cue('skill');
		await eventEmitter.broadcastAsync({
			type: 'heroPlay',
			hero,
			performer,
			landed: bookEvent.landed,
			levelUp: true,
			onCell: paveWild,
		});
		// (no watchEnd: the skill plays out and the figure falls back to its idle by itself; a cue here cut it in Turbo)
	},

	heroMove: async (bookEvent: BookEventOfType<'heroMove'>) => {
		// Free games, before the reels spin: every sticky hero walks one reel left; one off the board is gone.
		for (const moved of bookEvent.heroes) {
			if (moved.left) activeHeroes.delete(moved.id);
			else activeHeroes.set(moved.id, heroOf(moved));
		}
		await eventEmitter.broadcastAsync({ type: 'heroMove', heroes: bookEvent.heroes });
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		// (12-12: the line chime plays as the lead strike arrives, on the music: WinLines)
		stateGame.currentWinTotal = bookEvent.totalWin;
		// A board the cap cuts short (a wincap follows this winInfo) pays the
		// capped total, not the sum of its lines (19 lines of 3,000 would read
		// 57,000 against a 20,000 win, self-check H16). Such a board shows its
		// lines without per-line amounts and one total: the capped amount.
		const capped = boardEvents(bookEvents, bookEvent.index).some(
			(event) => event.type === 'wincap' && event.index > bookEvent.index,
		);
		// the line's multiplier: the sum of the x2+ heroes its run touches (heroMultipliers), 1 when none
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
		// when a car drove or a duel was raced on this board. A board of 10x and more gets win_big from
		// setWin's number instead (cueing it here too played it twice, 0.15 s apart: bigWin book, 1125G)
		if (multiple(bookEvent.totalWin) < BOARD_NUMBER_MULTIPLE && bookEvent.totalWin > 0 && !castWinCuedThisBoard) {
			castWinCuedThisBoard = true;
			cue(castRaceThisBoard ? 'winBig' : 'winSmall');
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
		eventEmitter.broadcast({ type: 'heroLayerClear' });
		activeHeroes.clear();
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
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		// the squad assembles: the three heroes shout together once (SPEC §3-3)
		await eventEmitter.broadcastAsync({ type: 'heroBanner', performer: 'all' });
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

	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>) => {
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

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>, { bookEvents }: BookEventContext) => {
		// The outro's total is the whole round: math-sdk's freeSpinEnd.amount is the free spins only and leaves out the
		// trigger spin's win (Stake flagged this on Go Bananas Boat 2026-10-04; here about 1 bonus book in 4, e.g. 64.00x
		// shown against 64.60x). The last setTotalWin is the round total; the level is re-derived from it with the maths'
		// own thresholds (game_config.get_win_level: <25x, <50x, <100x, else 4).
		const lastTotal = [...bookEvents].reverse().find((event) => event.type === 'setTotalWin' && event.index < bookEvent.index) as
			| { amount: number }
			| undefined;
		const outroAmount = Math.max(bookEvent.amount, lastTotal?.amount ?? 0);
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
		eventEmitter.broadcast({ type: 'boardFrameGlowHide' });
		eventEmitter.broadcast({ type: 'slashMeterHide' });
		if (multiple(outroAmount) >= BOARD_NUMBER_MULTIPLE) cue('winBig');
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel' });
		// a capped feature already played MAX on its wincap card (Win.svelte wincapShow) 3.4 s earlier
		// (1126K): the outro keeps the coin loop but not a second MAX sting
		winLevelSoundsPlay(winLevelData, { sting: !capped });
		// the outro card shows the rival herself (CardCast): the side-strip rival
		// steps out until the scene swap under the transition cover (1126J)
		stateGame.featureSplashShow = true;
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroShow',
			amount: outroAmount,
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
		eventEmitter.broadcast({ type: 'heroLayerClear' });
		activeHeroes.clear();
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
		// the sticky heroes as they stood: replay the hero events of the free game so far
		const sticky = new Map<number, BookHero>();
		for (const event of bookEvents) {
			if (event.type === 'freeSpinTrigger') sticky.clear();
			else if ((event.type === 'heroReel' || event.type === 'heroLevelUp') && event.sticky) sticky.set(event.id, heroOf(event));
			else if (event.type === 'heroMove')
				for (const moved of event.heroes) moved.left ? sticky.delete(moved.id) : sticky.set(moved.id, heroOf(moved));
		}
		activeHeroes.clear();
		for (const [id, hero] of sticky) activeHeroes.set(id, hero);
		eventEmitter.broadcast({ type: 'heroLayerRestore', heroes: [...sticky.values()] });
	},
};
