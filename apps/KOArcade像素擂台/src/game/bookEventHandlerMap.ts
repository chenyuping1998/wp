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
import { heroBadgeState, heroPick } from './heroPick.svelte';
import type { BookHero, SuperHit } from './typesBookEvent';
import { fight, fightCommitMult, fightEnd, fightStart, fightWord } from './fight.svelte';
import { setTimeScale } from './slowmo';
import { BOSS_INDEX, FIGHTER_COLOUR, FIGHTER_OF_PICK, UFG_START_MULT, hpOf } from './fightRules';
import { landActsRemainingMs } from './symbolFrameAct';

/**
 * KO Arcade's book events, in the math's order (math-sdk/games/KOArcade像素擂台/gamestate.py):
 *
 *   board:  reveal -> [superMove] -> [winInfo] -> [setWin] -> setTotalWin
 *   round:  base board -> [freeSpinTrigger {bonusType FG|SFG, opponent, hp, multiplier}]
 *           -> (updateFreeSpin -> board -> [damage -> ko*])*
 *           -> freeSpinEnd -> finalWin
 *   wincap  may follow a winInfo: the math stops adding, the cap banner shows.
 *
 * Every handler awaits its presentation; an event with no entry here would
 * hang the round silently, so the map and typesBookEvent.ts change together.
 * Timing: REF_TIMING (refTiming.ts), CAR_TIME (carTimeline.ts), the hero stage's own beats (HeroStage.svelte).
 *
 * Who plays a hero is the front end's choice and never in the book (SPEC §3): the player's pick in the base
 * game and the free games alike (the fighter stands left of the board in both).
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
		(event) => event.index > index && event.type === 'superMove',
	);

/** The heroes on the board, as the book has told them so far (sticky ones carry over free spins). */
const activeHeroes = new Map<number, BookHero>();
const heroOf = (event: BookHero & { index?: number; type?: string; landed?: Position }): BookHero => {
	const { index: _index, type: _type, landed: _landed, ...hero } = event as BookHero & { index: number; type: string; landed?: Position };
	return { ...hero, cells: [...hero.cells] };
};
const WILD = { name: 'W', wild: true } as RawSymbol;
/** a super move's hit as HeroStage's level-2 column / row hero: cells top-down or left-to-right, no plate */
const hitAsHero = (hit: SuperHit, n: number): BookHero => {
	const cells = [...hit.cells].sort((a, b) => (hit.kind === 'column' ? a.row - b.row : a.reel - b.reel));
	return { id: 1000 + n, reel: cells[0].reel, row: cells[0].row, shape: hit.kind, level: 2, multiplier: 1, sticky: false, cells };
};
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
		// a multiplier a KO earned last spin pays from this one (SPEC §4-2)
		if (bookEvent.gameType === 'freegame') fightCommitMult();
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
		fight.power = null;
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

	superMove: async (bookEvent: BookEventOfType<'superMove'>) => {
		// The fighter's super move (SPEC §4-1, animation brief §2): one punch per hit, in the book's order. Each
		// punch leaves the fighter's fist, flies to the hit's first cell and turns the whole column (top down) or
		// row (left to right) WILD. Drawn by HeroStage as a level-2 column / row hero (a whole reel / row).
		castRaceThisBoard = true;
		const performer = heroPick.hero;
		// 12-19 動畫需求單 §2-1: the cut-in once per super move (board dims, the slanted band with the fighter's bust
		// calling the move and its name mark), however many punches follow
		if (bookEvent.hits.length) await eventEmitter.broadcastAsync({ type: 'heroBanner', performer });
		for (const [n, hit] of bookEvent.hits.entries()) {
			const hero = hitAsHero(hit, n);
			activeHeroes.set(hero.id, hero);
			// 12-18: the drawn super move has a column and a row version (動畫需求單 §2-3)
			cue(hit.kind === 'row' ? 'skillRow' : 'skillCol');
			await eventEmitter.broadcastAsync({
				type: 'heroPlay',
				hero,
				performer,
				landed: hero.cells[0],
				levelUp: false,
				onCell: paveWild,
			});
		}
		// 12-21: the one-spin super modes: after the last punch the move's multiplier slams over the board, then
		// steps down onto the frame and stays while the lines count (winInfo's multiplier is the same number)
		const mult = bookEvent.multiplier ?? 1;
		if (mult > 1) {
			const s = stateBet.isTurbo ? 2 : 1;
			fight.power = { mult, docked: false };
			eventEmitter.broadcast({ type: 'soundCue', name: `multiplier_stamp${mult >= 25 ? '_3' : mult >= 5 ? '_2' : ''}` as const, volume: 0.8 });
			eventEmitter.broadcast({ type: 'boardFrameImpact', strength: mult >= 25 ? 2 : 1.2 });
			await pause((mult >= 25 ? 1.1 : 0.75) / s);
			fight.power = { mult, docked: true };
			await pause(0.15 / s);
		}
	},

	damage: async (bookEvent: BookEventOfType<'damage'>) => {
		// Free games (animation brief §3): one jab per winning line, the fist shadow running along the line's cells
		// and out at the opponent; each hit takes `amount` hp off the bar (2 for a line holding a W). Lines 4+ go
		// faster; past 10 they fly three at a time.
		const colour = FIGHTER_COLOUR[FIGHTER_OF_PICK[heroPick.hero]];
		const byLine = new Map(lastWinLines.map((line) => [line.lineIndex, line.positions]));
		let hp = bookEvent.hpBefore;
		const hits = bookEvent.lines;
		const one = async (i: number) => {
			const line = hits[i];
			const cells = (byLine.get(line.lineIndex) ?? []) as Position[];
			const strong = line.amount >= 2;
			cue('jab');
			// the fist shadow leaves on the jab's release drawing (FightFigure publishes when that is)
			if (!stateBet.isTurbo && i < 3) {
				await pause(0.001);
				const lead = (stateGame.castSkillRelease - performance.now()) / 1000;
				if (lead > 0 && lead < 0.5) await pause(lead);
			}
			// 12-19: the jab in the picked fighter's own voice (gourd / rope / servo), a step up every third
			eventEmitter.broadcast({ type: 'soundCue', name: `line_hit_${heroPick.hero}`, volume: 0.6, rate: 1 + (i % 3) * 0.06 });
			await eventEmitter.broadcastAsync({ type: 'koJab', cells, colour, strong, fast: i >= 3 });
			// the hit lands on whoever is standing (a KO later in this list is the ko events' business; the bar
			// stops at 0 here and the ko event brings the next opponent in)
			hp = Math.max(0, hp - line.amount);
			fight.hp = hp;
			fight.hitStrong = strong;
			fight.lastDamage = line.amount;
			fight.hitSeq += 1;
			eventEmitter.broadcast({ type: 'soundCue', name: strong ? 'hit_big' : 'hit_small', volume: i >= 10 ? 0.5 : 0.75 });
		};
		for (let i = 0; i < hits.length; ) {
			if (i >= 10) {
				await Promise.all([i, i + 1, i + 2].filter((k) => k < hits.length).map(one));
				i += 3;
			} else {
				await one(i);
				i += 1;
			}
		}
		// the white ghost bar catches up a beat later
		await pause(stateBet.isTurbo ? 0.15 : 0.3);
		eventEmitter.broadcast({ type: 'soundCue', name: 'hp_drain', volume: 0.5 });
		fight.ghostHp = fight.hp;
	},

	ko: async (bookEvent: BookEventOfType<'ko'>, { bookEvents }: BookEventContext) => {
		// animation brief §4: the finisher through the board, KO!, the counter and the multiplier climb, +2 spins,
		// the next opponent. A second KO in the same spin skips the finisher.
		const colour = FIGHTER_COLOUR[FIGHTER_OF_PICK[heroPick.hero]];
		const s = stateBet.isTurbo ? 2 : 1;
		const firstThisSpin = !boardEvents(bookEvents, bookEvent.index).some(
			(event) => event.type === 'ko' && event.index < bookEvent.index,
		);
		if (firstThisSpin) {
			// 12-18: the drawn KO finisher; its blast leaves on the release drawing
			cue('finisher');
			eventEmitter.broadcast({ type: 'soundCue', name: 'ko_slowmo', volume: 0.6 });
			await pause(0.001);
			const lead = (stateGame.castSkillRelease - performance.now()) / 1000;
			if (lead > 0 && lead < 1) await pause(lead);
			await eventEmitter.broadcastAsync({ type: 'koFinisher', colour });
		}
		fight.hp = 0;
		fight.ghostHp = 0;
		fight.koSeq += 1;
		// 動畫需求單 §4 ②: the opponent's fall plays in slow motion (0.3×) for 30 frames of screen time; a second KO in
		// the same spin 20, Turbo 10. The fighters and the board effects slow (game/slowmo.ts); the HUD does not.
		setTimeScale(0.3);
		try {
			await pause((stateBet.isTurbo ? 10 : firstThisSpin ? 30 : 20) / 60);
		} finally {
			setTimeScale(1);
		}
		const boss = bookEvent.opponent === BOSS_INDEX;
		eventEmitter.broadcast({ type: 'soundCue', name: boss ? 'perfect' : 'ko_word', volume: 0.85 });
		fightWord(boss ? 'PERFECT!' : 'KO!');
		// 動畫需求單 §4 ③: the word slams, the whole board shakes
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: boss ? 2 : 1.5 });
		await pause(0.9 / s);
		// the boss is down: a second of the champion's big reaction before the reward (§4 打倒魔王)
		if (boss) {
			cue('winBig');
			await pause(1 / s);
		}
		// the counter, the multiplier (pending until the next spin) and the spins
		fight.kos = bookEvent.kos;
		fight.next = bookEvent.multiplier;
		// the multiplier climbs: a bigger arpeggio the higher it gets (x2-x3 / x5-x10 / x20 and up)
		const grade = bookEvent.multiplier >= 20 ? '_3' : bookEvent.multiplier >= 5 ? '_2' : '';
		eventEmitter.broadcast({ type: 'soundCue', name: `multiplier_stamp${grade}` as const, volume: 0.75 });
		const added = bookEvent.spinsAdded;
		if (added) eventEmitter.broadcast({ type: 'soundCue', name: 'plus_spins', volume: 0.7, delay: 0.25 / s });
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: stateUi.freeSpinCounterCurrent,
			total: bookEvent.totalFs,
			added,
		});
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		await pause(0.5 / s);
		// the next opponent: a ROUND card, or CHALLENGER! once the boss is down
		fight.opponent = bookEvent.newOpponent;
		fight.maxHp = hpOf(bookEvent.newOpponent);
		fight.hp = bookEvent.newHp;
		fight.ghostHp = bookEvent.newHp;
		fight.enterSeq += 1;
		// 12-19: the card, then the VS mark as the opponent squares up (same 0.8 s in all)
		fightWord(bookEvent.challenger ? 'CHALLENGER!' : `ROUND ${bookEvent.newOpponent + 1}`);
		eventEmitter.broadcast({ type: 'soundCue', name: bookEvent.challenger ? 'challenger' : 'round_fight', volume: 0.75 });
		// the challenger brings his own time layer over the FG loop (音效需求單: bgm_challenger)
		if (bookEvent.challenger) eventEmitter.broadcast({ type: 'soundBgmLayer', on: true });
		await pause(0.48 / s);
		fightWord('VS');
		await pause(0.32 / s);
		fightWord(null);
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
		// 12-18: the 500x buy's fight starts from x8 (the book says SFG): ULTRA gets its own transition and title
		stateGame.ultra = bookEvent.bonusType === 'SFG' && bookEvent.multiplier >= UFG_START_MULT;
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
		// the first opponent steps in: ROUND 1 -> FIGHT! (animation brief §7)
		fightStart(bookEvent.opponent, bookEvent.hp, bookEvent.multiplier);
		const s = stateBet.isTurbo ? 2 : 1;
		// 動畫需求單 §7 進 FG: the fighter and the first opponent square up under VS, then ROUND 1 → FIGHT!
		fightWord('VS');
		eventEmitter.broadcast({ type: 'soundCue', name: 'hit_big', volume: 0.7 });
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1 });
		await pause(0.55 / s);
		fightWord('ROUND 1');
		eventEmitter.broadcast({ type: 'soundCue', name: 'round_fight', volume: 0.8 });
		await pause(0.7 / s);
		fightWord('FIGHT!');
		await pause(0.6 / s);
		fightWord(null);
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
		setTimeScale(1);
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
		// 動畫需求單 §7 回主遊戲: one ring-bell strike as the screen closes
		eventEmitter.broadcast({ type: 'soundCue', name: 'scatter_1', volume: 0.7 });
		await eventEmitter.broadcastAsync({ type: 'transition' });
		// in the cover: back to the base game with a fresh board
		stateGame.gameType = 'basegame';
		stateGame.bonusType = null;
		stateGame.ultra = false;
		stateGame.slashSpin = false;
		stateGame.featureSplashShow = false;
		fightEnd();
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
		// the fight as it stood: the trigger, then every hit and KO so far
		let started = false;
		for (const event of bookEvents) {
			if (event.type === 'freeSpinTrigger') {
				fightStart(event.opponent, event.hp, event.multiplier);
				started = true;
			} else if (started && event.type === 'reveal') fightCommitMult();
			else if (started && event.type === 'damage') {
				fight.hp = event.hpAfter;
				fight.ghostHp = event.hpAfter;
			} else if (started && event.type === 'ko') {
				fight.kos = event.kos;
				fight.next = event.multiplier;
				fight.opponent = event.newOpponent;
				fight.maxHp = hpOf(event.newOpponent);
				fight.hp = event.newHp;
				fight.ghostHp = event.newHp;
			}
		}
		activeHeroes.clear();
	},
};
