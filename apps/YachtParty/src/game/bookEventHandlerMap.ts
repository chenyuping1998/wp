import _ from 'lodash';
import { featureArtWithin } from './featureArt.svelte';

import { recordBookEvent, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi, stateUrlDerived } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

import { eventEmitter } from './eventEmitter';
import { stateGame, stateGameDerived, clearBaseOverlays, resetBonus, resetFg, resetScatterCount, cellKey, launchDot, foldDots, dotsLit } from './stateGame.svelte';
import { STRIP, stripNow, DOTS } from './levelStrip';
import { fx, fxId, clearFx, pruneFx, panelWait, balloonWait, setBigWinSkip, castHooks, type CastAct, type CastActName, type Point, type Space } from './stateFx.svelte';
import { TIMING, paced, ms } from './refTiming';
import type { BookEvent, BookEventOfType, BookEventContext, BookEventReveal, WinEntry } from './typesBookEvent';
import type { BonusCell, Feature, RawSymbol, Position } from './types';
import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE, SYMBOL_SCALE, REEL0_TRAVEL_S, SYMBOL_KEY, guestTier, replyKey, bonusColX, bonusRowY, toReelRow, BONUS, drawStripGuestMult, SCATTER_REST_SCALE } from './constants';
import { bigWinDuration, bigWinCountEnd, bigWinTime } from './winLevelMap';
import { LEVEL_SHAKE_PX } from './bigWinFx';
import { kick, KICK } from './impact';
import config from './config';
import { FRAME_INK } from './stageLayout';
import { symbolActsRemainingMs, FRAME_ACT_MS } from './symbolFrameAct';

const wait = (seconds: number) => waitForTimeout(ms(seconds));
const T = TIMING;
const Y = TIMING.yacht;

// ── where things are ────────────────────────────────────────────────────────
/** reel board cell centre, BoardContainer units (book rows 0..2) */
const baseCell = (p: Position): Point => ({ x: SYMBOL_SIZE * (p.reel + 0.5), y: SYMBOL_SIZE * (p.row + 0.5) });
/** BONUS cell centre (rows 0..2 seats, 3 the booth row), BonusBoard design units */
const bonusCell = (p: Position): Point => ({ x: bonusColX(p.reel), y: bonusRowY(p.row) });
const TILE = SYMBOL_SIZE * SYMBOL_SCALE;

const fly = (space: Space, key: string, from: Point, to: Point, delay: number, duration: number, size: number, label?: string, arc = 0, knocked?: { spin: number; endScale: number } | { startScale: number }) => {
	const start = performance.now() + ms(delay);
	fx.flies = [...fx.flies, { id: fxId(), space, key, label, from, to, start, end: start + ms(duration), size, arc, ...knocked }];
};
const burst = (space: Space, at: Point, size: number, duration = 0.5, delay = 0) => {
	const start = performance.now() + ms(delay);
	fx.bursts = [...fx.bursts, { id: fxId(), space, at, start, end: start + ms(duration), size }];
};
/** hand the cast a beat (Cast.svelte picks the clip); `throwAt`: when the prop should leave the hand, `onRelease`:
 *  called as it does, with the release point (stateFx CastAct) */
const castAct = (who: 'basegame' | 'freegame', act: CastActName, seconds: number, throwAt?: number, onRelease?: CastAct['onRelease']) => {
	const start = performance.now();
	fx.cast[who] = { act, start, end: start + ms(seconds), throwAt, onRelease };
	return fx.cast[who]!;
};
/** the crouch while the reels run (stateFx `charge`): on as they start, off as the last one lands. `fresh`: a new
 *  spin (the press, a free spin, a BONUS round, a respin board) stamps its own start; the reveal after the press keeps it */
const chargeOn = (who: 'basegame' | 'freegame', fresh = true) => {
	if (fresh || !fx.charge[who]) fx.charge[who] = performance.now();
};
const chargeOff = (who: 'basegame' | 'freegame') => {
	fx.charge[who] = 0;
};
/** the bet never came (actor.ts onNewGameError): stand him up */
export const releaseCharge = () => chargeOff('basegame');
/** where the card comes from when the host could not throw it (a big win under way): above the board's middle */
const CARD_FROM = { x: BOARD_SIZES.width / 2, y: -SYMBOL_SIZE * 1.2 };
/** the cork: its flight to the level table's plate (YachtFx: the strip above the board, levelStrip.ts) */
const CORK_FLIGHT = 0.3;
const popCork = (from: Point | null, multiplier: number) => {
	if (!from) return;
	const step = Math.max(0, Object.values(config.levels).indexOf(multiplier));
	const to = { x: stripNow.layout.plateX[step] ?? BOARD_SIZES.width / 2, y: STRIP.y };
	cue('cork_pop');
	// The pop (ypBurst), the fizz (ypBubbles) and the cork (ypCork), art batch B. Only the cork crosses to the level table: the pop and the spray stay off the housing (house rule: what the cast
	// performs never overlaps the board) and off the logo. The burst grows to 1.4x its size as it fades (FxLayer), so
	// its size is held to her room beside or above the housing; the spray is a short fan just above the bottle's mouth
	// (in portrait the logo plate sits ~100 units above it, measured 2026-12-05 at 390x844).
	const roomX = from.x - (BOARD_SIZES.width / 2 + FRAME_INK.right);
	const room = Math.max(roomX, BOARD_SIZES.height / 2 + FRAME_INK.top - from.y);
	burst('base', from, Math.max(SYMBOL_SIZE * 0.3, Math.min(SYMBOL_SIZE * 0.8, (room - 8) / 0.7)), 0.55);
	// beside the housing it leans a little toward the board, never past her room; above it (portrait) straight up
	const side = Math.max(0, Math.min(1, (roomX - 16) / 30));
	for (let k = 0; k < 5; k++) fly('base', 'ypBubbles', from, { x: from.x - 6 * k * side, y: from.y - 34 - 7 * k }, 0.02 * k, 0.45, 30 - 3 * k);
	// 12-29: it leaves no larger than the bottle's mouth and comes up to its size on the way (v23: three times the neck at once)
	fly('base', 'ypCork', from, to, 0, CORK_FLIGHT, 44, undefined, -110, { startScale: 0.42 });
	burst('base', to, SYMBOL_SIZE * 0.9, 0.4, CORK_FLIGHT);
};
const cue = (name: string) => eventEmitter.broadcast({ type: 'soundOnce', name });
const later = (seconds: number, run: () => void) => setTimeout(run, ms(seconds));
const waitUntil = async (at: number) => {
	const left = at - performance.now();
	if (left > 1) await waitForTimeout(left);
};

// ── the press, so the reels can keep the reference's 0.6 s before the first stop ──
let spinPressedAt = 0;
export const markSpinPressed = () => {
	spinPressedAt = performance.now();
	// every hand gets a move from the host as the reels go (12-13, v12 "Poor animations"): he crouches, gathering,
	// until the last reel lands, as Sumo's gorilla does (12-14; it replaced the 12-13 tip of the hat, Cast.svelte)
	chargeOn('basegame');
	if (import.meta.env.DEV) {
		const trace = (window as unknown as { __TT_TRACE__?: { i: number; type: string; t0: number; t1: number }[] }).__TT_TRACE__;
		trace?.push({ i: -1, type: 'press', t0: spinPressedAt, t1: spinPressedAt });
	}
};

// ── one hand's clock: restAt the reels came to rest; beatsEnd the last beat before the win ──
const hand = { restAt: 0, beatsEnd: 0 };
/** the next base hand may start stopToNext after the reels came to rest (actor.ts) */
export const handRestAt = () => hand.restAt;

// The round's base-game wins, kept so the board can show them again while it sits idle (utils.ts runWinLineReplay).
let lastWinLines: WinEntry[] = [];
export const getLastWinLines = () => lastWinLines;
export const clearLastWinLines = () => {
	lastWinLines = [];
};

// ── the reel board ──────────────────────────────────────────────────────────
const reelSymbol = (p: Position) => stateGame.board[p.reel]?.reelState.symbols[toReelRow(p.row)];
const setSymbol = (p: Position, raw: RawSymbol) => {
	const s = reelSymbol(p);
	if (s) s.rawSymbol = { ...raw };
};
const isScatter = (name: string) => name === 'S1' || name === 'S2';
const scattersOnBoard = (): (Position & { name: string })[] => {
	const out: (Position & { name: string })[] = [];
	stateGame.board.forEach((reel, r) =>
		reel.reelState.symbols.forEach((s, i) => {
			if (i >= 1 && i <= BOARD_DIMENSIONS.y && isScatter(s.rawSymbol.name)) out.push({ reel: r, row: i - 1, name: s.rawSymbol.name });
		}),
	);
	return out;
};
/** the pairs on the board: a kind with exactly two scatters (EVENTS.md: they glow and move) */
const pairsOnBoard = () => {
	const all = scattersOnBoard();
	return all.filter((s) => all.filter((o) => o.name === s.name).length === 2);
};

// ── the respin track: where the pairs will drop and how many drops are left ──────
// SPEC 1.2 / EVENTS.md: a kind respins while both of its pair are off the bottom row, so of a pair the LOWER
// scatter decides how many drops are left (2 - its row); with two kinds paired, the one with more left. The lamps
// light from that scatter's row; the frames sit one row under every scatter that can still drop.
const BOTTOM = BOARD_DIMENSIONS.y - 1;
type Move = { reel: number; row: number; toRow: number; symbol: string };
/** before a move: the scatters about to drop, at `row` */
const trackBefore = (moves: Move[]) => {
	const low = Object.values(_.groupBy(moves, (m) => m.symbol)).map((ms) => Math.max(...ms.map((m) => m.row)));
	return { row: Math.min(...low), frames: moves.map((m) => ({ reel: m.reel, row: m.row + 1 })) };
};
/** after it: only the kinds whose lower scatter is still off the bottom row can drop again */
const trackAfter = (moves: Move[]) => {
	const live = Object.values(_.groupBy(moves, (m) => m.symbol)).filter((ms) => Math.max(...ms.map((m) => m.toRow)) < BOTTOM);
	if (!live.length) return null;
	return { row: Math.min(...live.map((ms) => Math.max(...ms.map((m) => m.toRow)))), frames: live.flat().map((m) => ({ reel: m.reel, row: m.toRow + 1 })) };
};
const showTrack = (t: { row: number; frames: Position[] }) => {
	const now = performance.now();
	const keep = fx.respinTrack && !fx.respinTrack.fadeAt ? fx.respinTrack.start : now;
	fx.respinTrack = { row: t.row, frames: t.frames, start: keep, at: now };
};

// ── the host ladder's dots against the maths (DEV): lit + in flight must equal the book's host count so far ──
/** the hosts the book has counted up to `index`: a balloon's LEVEL 2 starts it at its levelUp.wilds, then every
 *  host on a FREE GAME board, the reel-in's included (EVENTS.md). A resumed round starts with createBonusSnapshot
 *  (index 0) carrying the events before the resume point: they are counted the same way. */
const bookHostsBefore = (bookEvents: BookEvent[], index: number): number => {
	let n = 0;
	let spun = false;
	for (const e of bookEvents) {
		if (e.type === 'createBonusSnapshot') {
			n = bookHostsBefore(e.bookEvents, Infinity);
			spun = e.bookEvents.some((x) => x.type === 'updateFreeSpin');
			continue;
		}
		if (e.index >= index) break;
		if (e.type === 'freeSpinTrigger') n = 0;
		if (e.type === 'updateFreeSpin') spun = true;
		if (e.type === 'levelUp' && !spun) n = e.wilds;
		if (e.type === 'reveal' && e.gameType === 'freegame') n += hostsIn(e.board);
		if (e.type === 'reelIn') n += hostsIn([e.toSymbols]) - hostsIn([e.fromSymbols]);
	}
	return n;
};
const dotCheck = (at: string, book: number, shown: number) => {
	if (!import.meta.env.DEV) return;
	const w = window as unknown as { __YP_DOTS__?: { at: string; book: number; shown: number; ok: boolean }[] };
	const ok = Math.min(DOTS, shown) === Math.min(DOTS, book);
	(w.__YP_DOTS__ ??= []).push({ at, book, shown, ok });
	if (!ok) console.error(`YP_DOT_ASSERT ${at}: dots ${shown} vs book hosts ${book}`);
};

export const animateWinCells = (positions: Position[]) => {
	for (const p of _.uniqBy(positions, (q) => cellKey(q.reel, q.row))) {
		const s = reelSymbol(p);
		if (s) s.symbolState = 'win';
	}
};
export const restWinCells = () => {
	for (const reel of stateGame.board) for (const s of reel.reelState.symbols) if (s.symbolState === 'win') s.symbolState = 'postWinStatic';
};

/** the reel engine wants a padding symbol above and below: a plain one from the scene's strips */
const PLAIN = new Set(['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5']);
const padSymbol = (strips: RawSymbol[][], reel: number, from: number): RawSymbol => {
	const strip = strips[reel];
	for (let i = 0; i < strip.length; i++) {
		const s = strip[(from + i) % strip.length];
		if (PLAIN.has(s.name)) return { name: s.name };
	}
	return { name: 'L5' };
};

/** spin the reel board onto a reveal (base or FREE GAME) */
const spinReels = async (bookEvent: BookEventReveal, strips: RawSymbol[][]) => {
	const board = (bookEvent.board as RawSymbol[][]).map((reel, reelIndex) => {
		const from = Math.floor(Math.random() * 1000);
		return [padSymbol(strips, reelIndex, from), ...reel.map((s) => ({ ...s })), padSymbol(strips, reelIndex, from + 7)];
	});
	const paddingPositions = board.map((_r, reelIndex) => Math.floor(Math.random() * strips[reelIndex].length));
	const who = stateGame.scene;
	chargeOn(who, false);
	// hold the stop so the first reel lands no sooner than spinToStop after the press (turbo: straight to the stop);
	// at Sumo's reel speeds (12-14) the first reel's own travel is longer, and this never waits
	const lead = paced(T.reel.spinToStop) - REEL0_TRAVEL_S;
	const since = (performance.now() - spinPressedAt) / 1000;
	if (spinPressedAt && lead - since > 0.02) await wait(lead - since);
	stateGame.teaseReels = bookEvent.anticipation.map((a, i) => (a > 0 ? i : -1)).filter((i) => i >= 0);
	// a pair already down glows while the reels after it run on
	if (stateGame.teaseReels.length) {
		const first = stateGame.teaseReels[0];
		stateGame.glow = board
			.slice(0, first)
			.flatMap((reel, r) => reel.slice(1, -1).map((s, row) => (isScatter(s.name) ? { reel: r, row } : null)))
			.filter((p): p is Position => p !== null);
	}
	await stateGameDerived.enhancedBoard.spin({
		revealEvent: { ...bookEvent, board, paddingPositions, anticipation: bookEvent.anticipation },
		paddingBoard: strips,
	});
	stateGame.teaseReels = [];
	chargeOff(who);
	hand.restAt = hand.beatsEnd = performance.now();
};

// ── reading the book around an event ────────────────────────────────────────
const after = (bookEvents: BookEvent[], index: number) => bookEvents.filter((e) => e.index > index);
/** the events up to the next one of `stop` */
const until = (bookEvents: BookEvent[], index: number, stop: string[]) => {
	const out: BookEvent[] = [];
	for (const e of after(bookEvents, index)) {
		if (stop.includes(e.type)) break;
		out.push(e);
	}
	return out;
};
/** hosts (W) on a board or a reel; the reel-in's symbols come as plain names */
const hostsIn = (board: (string | { name: string })[][]) =>
	board.flat().filter((s) => (typeof s === 'string' ? s : s.name) === 'W').length;
/** which feature an event belongs to (null: the base game). A resumed round has no trigger in its list. */
const featureAt = (bookEvents: BookEvent[], index: number): Feature | null => {
	const trigger = _.findLast(bookEvents, (e) => e.type === 'freeSpinTrigger' && e.index < index) as
		| BookEventOfType<'freeSpinTrigger'>
		| undefined;
	if (trigger) return trigger.bonusType;
	return stateGame.scene === 'freegame' ? stateGame.feature : null;
};
/** autoplay, a replay and a held Space never wait on the player */
const unattended = () => stateBet.autoSpinsCounter > 0 || stateBet.isSpaceHold || stateUrlDerived.replay();
/** a repeatable seed from the book's own events (the round payload carries no book id here) */
const seedOf = (bookEvents: BookEvent[], salt: number) => {
	let h = 2166136261 ^ salt;
	for (const ch of JSON.stringify(bookEvents.slice(0, 4))) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
	return h >>> 0;
};
const seeded = (seed: number) => () => {
	seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
	return seed / 4294967296;
};

// ── BONUS helpers ───────────────────────────────────────────────────────────
const cellAt = (col: number, row: number) => stateGame.bonus.grid[col]?.[row];
const setCell = (col: number, row: number, cell: BonusCell) => {
	const grid = stateGame.bonus.grid.map((c) => [...c]);
	grid[col][row] = cell;
	stateGame.bonus.grid = grid;
};
/** the board as the reveal states it at the start of a round (authoritative) */
const applyBonusReveal = (board: BookEventReveal['board']) => {
	stateGame.bonus.grid = board.map((col) => col.map((c) => ({ ...(c as BonusCell) })));
	stateGame.bonus.total = boothSum();
};
const boothSum = () => _.sum(stateGame.bonus.grid.map((col) => (col[BONUS.seats]?.name === 'BOOTH' ? (col[BONUS.seats].multiplier ?? 0) : 0)));
/** the seats' spin of the round being played: each column stops at stops[col] */
let roundStops: number[] | null = null;

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		if (bookEvent.gameType === 'freegame') {
			if (featureAt(bookEvents, bookEvent.index) === 'BONUS') await bonusRound(bookEvent, bookEvents);
			else await freeGameReveal(bookEvent, bookEvents);
			return;
		}
		if (fx.respin) {
			await respinReveal(bookEvent);
		} else {
			stateGame.gameType = 'basegame';
			clearBaseOverlays();
			clearFx();
			resetScatterCount();
			await spinReels(bookEvent, config.paddingReels.basegame as RawSymbol[][]);
		}
		// the pair keeps glowing into its respin / the card hook / the trigger; a near miss lets it go
		const next = until(bookEvents, bookEvent.index, ['reveal']);
		if (next.some((e) => e.type === 'scatterRespin' || e.type === 'cardHook' || e.type === 'freeSpinTrigger')) stateGame.glow = pairsOnBoard();
		else {
			stateGame.glow = [];
			// a hand that pays a big win (setWin winLevel 2+, the big-win screen) is no miss to the player: no shrug and
			// no miss sting before the fanfare; the host's hand comes down from the glasses as the tease ends (Cast.svelte)
			// and the big win plays from rest (12-08 QA: a turbo gaze_dud cut at f7 by win_big skipped its last drawing)
			const bigWinNext = next.some((e) => e.type === 'setWin' && (e as BookEventOfType<'setWin'>).winLevel >= 2);
			if (pairsOnBoard().length && !bigWinNext) {
				castAct('basegame', 'shrug', 1.2);
				// a slow stop that missed its third: the shrug's sound (a pair with no tease shrugs in silence)
				if (bookEvent.anticipation?.some((a) => a > 0)) cue('tease_miss');
			}
		}
		// the respin track: shown from this board's rest (before the move, under its lines) when a respin follows;
		// the hand's last board lets it go
		const respin = next.find((e) => e.type === 'scatterRespin') as BookEventOfType<'scatterRespin'> | undefined;
		if (respin) showTrack(trackBefore(respin.moves));
		else if (fx.respinTrack && !fx.respinTrack.fadeAt) fx.respinTrack = { ...fx.respinTrack, fadeAt: performance.now() };
	},

	// A kind with exactly two scatters (none on the bottom row) slides one row down; every other
	// scatter stays; the rest of the board spins again (EVENTS.md). The next reveal stops it.
	scatterRespin: async (bookEvent: BookEventOfType<'scatterRespin'>) => {
		// a landing / win act still playing on a cell that is about to spin again plays out first
		// (frame-animation.md check 1: the last reel's landing act was cut at drawing 5, actlog 12-06)
		const tail = symbolActsRemainingMs();
		if (tail > 0) await waitForTimeout(Math.min(tail, FRAME_ACT_MS));
		fx.lines = null;
		fx.winAmount = null;
		stateGame.winLit = null;
		restWinCells();
		lastWinLines = [];
		const moving = bookEvent.moves.map((m) => cellKey(m.reel, m.row));
		stateGame.glow = bookEvent.moves.map((m) => ({ reel: m.reel, row: m.row }));
		const held = [
			...scattersOnBoard().filter((s) => !moving.includes(cellKey(s.reel, s.row))),
			...bookEvent.moves.map((m) => ({ reel: m.reel, row: m.toRow, name: m.symbol })),
		];
		const heldKeys = held.map((p) => cellKey(p.reel, p.row));
		const cells = _.range(BOARD_DIMENSIONS.x).flatMap((reel) =>
			_.range(BOARD_DIMENSIONS.y).map((row) => cellKey(reel, row)).filter((k) => !heldKeys.includes(k)),
		);
		const move = paced(Y.scatterMove);
		const start = performance.now();
		// the rest of the board starts spinning as the pairs move; it stops on the next reveal
		fx.respin = { cells, start, stops: {}, moves: bookEvent.moves, moveStart: start, moveEnd: start + ms(move) };
		for (const m of bookEvent.moves) fly('base', SYMBOL_KEY[m.symbol], baseCell(m), baseCell({ reel: m.reel, row: m.toRow }), 0, move, TILE * SCATTER_REST_SCALE); // at the size it rests at (Symbol.svelte presence)
		cue('scatter_move');
		await wait(move);
		for (const m of bookEvent.moves) setSymbol({ reel: m.reel, row: m.toRow }, { name: m.symbol, scatter: true });
		stateGame.glow = held.map((p) => ({ reel: p.reel, row: p.row }));
		// the track follows the drop: the next cells framed and the lamps one row on, or, on the bottom row (this is
		// the last respin), the frames go, every lamp goes out and a closing sound
		const track = trackAfter(bookEvent.moves);
		if (track) showTrack(track);
		else if (fx.respinTrack) {
			fx.respinTrack = { ...fx.respinTrack, row: BOTTOM, frames: [], at: performance.now(), closedAt: performance.now() };
			cue('respin_close');
		}
		pruneFx();
	},

	// The card: the kind with two or more glows, a card drops onto a cell and turns it into a third
	// (EVENTS.md: after the last board's line wins; the lines were paid on the board before it).
	// First the board stands still a moment with the music down (hookHush), then he moves; the symbol the card hits
	// is knocked off its cell, spinning and shrinking away (hookKnock), and the scatter pops in where it stood.
	cardHook: async (bookEvent: BookEventOfType<'cardHook'>, { bookEvents }: BookEventContext) => {
		lastWinLines = [];
		stateGame.glow = scattersOnBoard().filter((s) => s.name === bookEvent.toSymbol);
		const hold = paced(Y.hookHold);
		const drop = paced(Y.hookDrop);
		const hush = paced(Y.hookHush);
		eventEmitter.broadcast({ type: 'soundDuck', seconds: hush + hold, depth: 0.4 });
		await waitUntil(Math.max(performance.now(), hand.beatsEnd) + ms(hush));
		castAct('basegame', 'card', hold + drop, performance.now() + ms(hold));
		cue('card_hook');
		await wait(hold);
		const target = { reel: bookEvent.reel, row: bookEvent.row };
		const start = performance.now();
		// the card leaves the host's fingers (the drawing's release point) and lands on its cell
		fx.spark = { from: castHooks.releaseOnBoard?.() ?? CARD_FROM, to: baseCell(target), start, end: start + ms(drop) };
		cue('card_fly');
		await wait(drop);
		fx.spark = null;
		// the hit: the old symbol flies off its cell turning and shrinking to nothing (a short way, inside the board:
		// in portrait the cast and the logo stand on the housing), then the scatter pops in
		const knock = paced(Y.hookKnock);
		const rand = seeded(seedOf(bookEvents, bookEvent.index));
		const from = baseCell(target);
		const side = from.x < BOARD_SIZES.width / 2 ? 1 : -1;
		const away = { x: from.x + side * SYMBOL_SIZE * (0.45 + 0.25 * rand()), y: from.y - SYMBOL_SIZE * (0.15 + 0.3 * rand()) };
		const knockKey = bookEvent.fromSymbol === 'F' ? 'ypF0' : (SYMBOL_KEY[bookEvent.fromSymbol as keyof typeof SYMBOL_KEY] ?? SYMBOL_KEY.L5);
		fly('base', knockKey, from, away, 0, knock, TILE, undefined, 0, { spin: side * Math.PI * (2 + rand()), endScale: 0.05 });
		setSymbol(target, { name: bookEvent.toSymbol, scatter: true });
		fx.pop = { ...target, start: performance.now() + ms(knock) };
		kick(KICK.cardHit, true);
		burst('base', from, SYMBOL_SIZE * 1.4, 0.5);
		cue('card_hit');
		// the new scatter joins the glow as it pops in (its cell is empty while the old symbol flies off)
		const glowing = () => scattersOnBoard().filter((s) => s.name === bookEvent.toSymbol);
		stateGame.glow = glowing().filter((s) => s.reel !== target.reel || s.row !== target.row);
		later(knock, () => {
			if (fx.pop?.reel === target.reel && fx.pop.row === target.row) stateGame.glow = glowing();
		});
		await wait(paced(Y.hookAfter));
		fx.pop = null;
		hand.beatsEnd = performance.now();
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		const feature = featureAt(bookEvents, bookEvent.index);
		if (feature === 'BONUS') {
			// BONUS settlement: the last round stands, the board fades to white, the panel follows. 12-10 (self-check A2):
			// from here the guests still on the seats dim with their plaques while the booths stay lit (BonusBoard.svelte),
			// so the screen says what the rules say: only the booths are awarded. No wait of its own; it fades in inside
			// the featureEndHold below (and replay, turbo and resume run it the same way)
			if (!stateGame.bonus.endedAt) stateGame.bonus.endedAt = performance.now();
			await wait(Y.featureEndHold);
			stateGame.bonus.total = bookEvent.totalWin / 100;
			const start = performance.now();
			fx.flash = { start, end: start + ms(T.bonus.endFlash) };
			cue('bonus_end_flash');
			await wait(T.bonus.endFlash);
			fx.flash = { ...fx.flash, fadeOut: true };
			await wait(T.bonus.endFlashOut);
			fx.flash = null;
			return;
		}
		// The collect entry was said by wildCollect (and added to WIN there): only the lines here.
		const lines = bookEvent.wins.filter((w) => w.meta.lineIndex !== undefined);
		if (!lines.length) return;
		await waitUntil(hand.beatsEnd + ms(paced(T.base.preLineWait)));
		const total = lines.reduce((sum, w) => sum + w.win, 0);
		const positions = lines.flatMap((w) => w.positions);
		stateGame.winLit = _.uniq([...(stateGame.winLit ?? []), ...positions.map((p) => cellKey(p.reel, p.row))]);
		animateWinCells(positions);
		fx.lines = {
			start: performance.now(),
			wins: lines.map((w) => ({ lineIndex: w.meta.lineIndex!, symbol: w.symbol, kind: w.kind, win: w.win, multiplier: w.meta.multiplier ?? 1, positions: w.positions })),
		};
		fx.winAmount = { amount: total, start: performance.now() };
		cue('line_win');
		// WIN climbs from the round's running total (respin boards and FREE GAME spins each add theirs)
		stateBet.winBookEventAmount = (stateBet.winBookEventAmount ?? 0) + total;
		await wait(T.base.closeScoreAndLine);
		if (feature === 'FREE') await wait(paced(Y.fgLineHold));
		fx.lines = null;
		fx.winAmount = null;
		await wait(T.base.postPlayAnimationForScoreLine);
		stateGame.winLit = null;
		restWinCells();
		if (!feature) lastWinLines = lines;
		hand.beatsEnd = performance.now();
	},

	setWin: async (bookEvent: BookEventOfType<'setWin'>, { bookEvents }: BookEventContext) => {
		// FREE GAME / BONUS ends play no big win (EVENTS.md, SPEC 1.3): winLevel only picks the settlement panel
		if (featureAt(bookEvents, bookEvent.index)) return;
		if (bookEvent.winLevel >= 2) {
			fx.lines = null;
			fx.cellPrize = null;
			stateGame.winLit = null;
			restWinCells();
			await bigWin(bookEvent.amount, bookEvent.winLevel);
			await wait(T.base.postPlayAnimationForScoreLine);
			return;
		}
		castAct('basegame', 'nod', T.base.postPlayAnimationForScoreLine);
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
		// a FREE GAME spin that ends with a big reply card on the board and no host to take it
		// (set by this spin's freeGameReveal, every reveal there has its own setTotalWin; never off the FREE board)
		if (plaqueMiss && stateGame.scene === 'freegame' && stateGame.feature === 'FREE') await playPlaqueMiss();
		else plaqueMiss = null;
	},

	// Three or more of a kind: they glow (SPEC ~2.2 s). The BONUS goes straight to its panel; the
	// FREE GAME's balloon pick comes first (balloonPick owns its panel and transition).
	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>, { bookEvents }: BookEventContext) => {
		lastWinLines = [];
		fx.lines = null;
		fx.cellPrize = null;
		fx.winAmount = null;
		stateGame.winLit = null;
		restWinCells();
		stateGame.feature = bookEvent.bonusType;
		stateGame.glow = bookEvent.positions.map((p) => ({ ...p }));
		kick(KICK.trigger, true);
		// he throws a card at the scatter nearest the board's middle (the approved table: the trigger plays the throw)
		const centre = { reel: (BOARD_DIMENSIONS.x - 1) / 2, row: (BOARD_DIMENSIONS.y - 1) / 2 };
		const aim = _.minBy(bookEvent.positions, (p) => Math.hypot(p.reel - centre.reel, p.row - centre.row));
		castAct('basegame', 'trigger', paced(Y.triggerGlow), undefined, (from) => {
			if (!aim) return;
			const to = baseCell(aim);
			const start = performance.now();
			const flight = paced(Y.hookDrop);
			fx.spark = { from: from ?? CARD_FROM, to, start, end: start + ms(flight) };
			cue('card_fly');
			later(flight, () => {
				if (fx.spark?.start === start) fx.spark = null;
				burst('base', to, SYMBOL_SIZE * 1.4, 0.5);
			});
		});
		cue('bonus_trigger');
		// ...and as his card lands the scatters change (SPEC §2.2): the middle one first, the rest after it in order
		// of distance; each turns edge-on, a love letter comes back as a balloon (FREE), an invitation turns once round
		// as itself, growing, and comes square in a gold burst (BONUS), then the invitations fly into the middle of
		// the board (YachtFx; Symbol.svelte hides the scatter once it has turned)
		const at = performance.now() + ms(paced(Y.triggerMorphAt));
		const flip = paced(Y.triggerMorphFlip);
		const turn = paced(Y.triggerCardTurn);
		const order = _.sortBy(bookEvent.positions, (p) => (aim ? Math.hypot(p.reel - aim.reel, p.row - aim.row) : p.reel));
		const cells = order.map((p, i) => ({ reel: p.reel, row: p.row, at: at + ms(flip / 2 + i * paced(Y.triggerMorphStagger)) }));
		const lastAt = Math.max(...cells.map((c) => c.at));
		fx.morph = {
			kind: bookEvent.bonusType,
			cells,
			flip,
			turn,
			flyAt: lastAt + ms(bookEvent.bonusType === 'BONUS' ? turn + 0.1 : flip / 2 + 0.12),
			fly: paced(Y.triggerTicketFly),
		};
		later((cells[0].at - performance.now()) / 1000 - flip / 2, () => cue('cell_turn'));
		await wait(paced(Y.triggerGlow));
		stateGame.glow = [];
		if (bookEvent.bonusType === 'FREE') {
			resetFg();
			stateGame.fg.total = bookEvent.totalFs;
			return;
		}
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// the film cuts in under the panel's out (refTiming panel.entryUnderPanelOut)
		await showPanel('entry', { feature: 'BONUS', spins: bookEvent.totalFs }, T.panel.entryUnderPanelOut);
		const first = bookEvents.find((e) => e.type === 'reveal' && e.gameType === 'freegame' && e.index > bookEvent.index) as BookEventReveal | undefined;
		await transition('toBonus', () => {
			stateGame.scene = 'freegame';
			stateGame.feature = 'BONUS';
			stateUi.freeSpinCounterShow = true;
			resetBonus();
			clearBaseOverlays();
			fx.morph = null;
			if (first) applyBonusReveal(first.board);
		});
		stateGame.gameType = 'freegame';
		void eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	// ── FREE GAME ─────────────────────────────────────────────────────────────
	// The balloons: pop them one by one until END. Every balloon hides the same prizes in the same
	// order (EVENTS.md): a tap only chooses where; with no tap (autoplay, a replay) they pop by
	// themselves. After the last one the rest drift off and the prizes won line up in the middle
	// (~6.6 s, SPEC §2.2); then the START panel shows the spins and the level the balloons gave,
	// and the transition opens the FREE GAME.
	balloonPick: async (bookEvent: BookEventOfType<'balloonPick'>, { bookEvents }: BookEventContext) => {
		const pre = until(bookEvents, bookEvent.index, ['updateFreeSpin']);
		const retrigger = _.findLast(pre, (e) => e.type === 'freeSpinRetrigger') as BookEventOfType<'freeSpinRetrigger'> | undefined;
		const level = _.findLast(pre, (e) => e.type === 'levelUp') as BookEventOfType<'levelUp'> | undefined;
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// six balloons (SPEC §1.6); a book never hides more prizes than that, but never draw too few
		const count = Math.max(6, bookEvent.prizes.length);
		const order = _.range(count);
		const rand = seeded(seedOf(bookEvents, bookEvent.index));
		for (let i = order.length - 1; i > 0; i--) {
			const j = Math.floor(rand() * (i + 1));
			[order[i], order[j]] = [order[j], order[i]];
		}
		fx.balloons = { count, start: performance.now(), picks: [] };
		// the trigger's balloons float off as the pick opens
		if (fx.morph) fx.morph = { ...fx.morph, riseAt: performance.now() };
		cue('balloons_in');
		for (const [i, prize] of bookEvent.prizes.entries()) {
			// the first waits for the player, the seconds left counting down on screen (YachtFx; not for autoplay / a
			// replay, which pop by themselves after a short wait); the rest follow by themselves
			const firstWait = unattended() ? Y.balloonAutoCountdown : Y.balloonCountdown;
			if (i === 0 && !unattended()) fx.balloons = { ...fx.balloons!, countdownEnd: performance.now() + ms(firstWait) };
			const tapped = await balloonWait(i === 0 ? firstWait : paced(Y.balloonPickGap));
			const taken: Set<number> = new Set(fx.balloons!.picks.map((p) => p.slot));
			const slot: number = tapped !== null && !taken.has(tapped) ? tapped : order.find((s) => !taken.has(s))!;
			fx.balloons = { ...fx.balloons!, picks: [...fx.balloons!.picks, { slot, prize, at: performance.now() }] };
			cue(prize === 'end' ? 'balloon_end' : 'balloon_pop');
			await wait(Y.balloonReveal);
		}
		// the prizes won gather in the middle while the unpicked balloons drift off (YachtFx)
		const won = bookEvent.prizes.filter((p) => p !== 'end').length;
		fx.balloons = { ...fx.balloons!, doneAt: performance.now() };
		if (won) cue('balloon_pop');
		await wait(paced(won ? Y.balloonAfterPicks : Y.balloonAfterEndOnly));
		// the film cuts in under the panel's out (refTiming panel.entryUnderPanelOut)
		await showPanel(
			'entry',
			{
				feature: 'FREE',
				spins: retrigger?.totalFs ?? stateGame.fg.total,
				level: level?.multiplier ?? 1,
			},
			T.panel.entryUnderPanelOut,
		);
		// the balloon pick stays under the panel and the film until the scene swaps (clearFx below)
		await transition('toBonus', () => {
			stateGame.scene = 'freegame';
			stateGame.feature = 'FREE';
			stateUi.freeSpinCounterShow = true;
			clearBaseOverlays();
			clearFx();
		});
		stateGame.gameType = 'freegame';
		void eventEmitter.broadcastAsync({ type: 'uiShow' });
		// 12-15: the transition hands over at toBonusFirstRound while its film is still dissolving off the board; the
		// first spin started at once, the whole scene washed under the film. It waits for the film to clear (as the
		// BONUS's first round does); the transition itself is unchanged.
		await wait(FILM_CLEARS_AFTER_HANDOVER);
	},

	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>) => {
		const before = stateGame.fg.total;
		stateGame.fg.total = bookEvent.totalFs;
		// before the first spin the START panel already said it
		if (stateGame.fg.spin === 0) return;
		const start = performance.now();
		fx.banner = { text: `+${bookEvent.totalFs - before}`, start, end: start + ms(1) };
		cue('retrigger');
		await wait(1);
		fx.banner = null;
	},

	// The host ladder: 4 / 8 / 12 hosts -> x2 / x3 / x10 (SPEC §0): the ladder's next step charges
	// (levelCharge: it pulses and glows on the strip, YachtFx), the captain's cork pops as the charge
	// ends and flies onto that step, and as it lands the step lights and the new multiplier is
	// stamped. x2 is a small beat, x3 a bigger one, x10 shakes the whole screen and holds the game.
	// Before the first spin (a balloon's LEVEL 2) the START panel said it.
	levelUp: async (bookEvent: BookEventOfType<'levelUp'>, { bookEvents }: BookEventContext) => {
		const m = bookEvent.multiplier;
		if (stateGame.fg.spin === 0) {
			// a balloon's LEVEL 2: the ladder opens with its first plate's dots lit
			stateGame.fg.wilds = bookEvent.wilds;
			stateGame.fg.dotBase = bookEvent.wilds;
			stateGame.fg.level = m;
			return;
		}
		// the maths' count against ours (the book's own recount and the dots lit or flying), before it is taken
		dotCheck(`levelUp@${bookEvent.index}`, bookEvent.wilds, bookHostsBefore(bookEvents, bookEvent.index));
		dotCheck(`levelUp-dots@${bookEvent.index}`, bookEvent.wilds, stateGame.fg.dotBase + stateGame.fg.sparks.length);
		stateGame.fg.wilds = bookEvent.wilds;
		const charge = paced(Y.levelCharge);
		const beat = paced(Y.levelUp[m] ?? Y.levelUp[2]);
		const start = performance.now();
		const stampAt = start + ms(charge + CORK_FLIGHT);
		stateGame.fg.levelBeat = { multiplier: m, start, stampAt };
		cue('level_charge');
		// she opens the champagne: her throw is timed so the cork leaves the bottle as the charge ends
		castAct('freegame', 'level_up', charge + beat, start + ms(charge), (from) => popCork(from, m));
		await waitUntil(stampAt);
		// the stamp: the step lights, the new multiplier slams in (x10: the screen shakes)
		stateGame.fg.level = m;
		cue('level_stamp');
		cue(`level_up_${m}`);
		kick(m >= 10 ? KICK.trigger : m >= 3 ? KICK.cardHit : KICK.scatter, true);
		if (m >= 10) fx.shake = { start: performance.now(), seconds: Y.levelShake, px: LEVEL_SHAKE_PX };
		await waitUntil(start + ms(charge + beat));
		stateGame.fg.levelBeat = null;
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>, { bookEvents }: BookEventContext) => {
		// each spin is a resumable step of the bet
		eventEmitter.broadcast({ type: 'stopButtonEnable' });
		recordBookEvent({ bookEvent });
		// the spin before is over: its dots are lit (or still flying in) and must say the book's count
		const dots = foldDots();
		if (bookEvent.amount > 1) dotCheck(`spin${bookEvent.amount - 1}`, bookHostsBefore(bookEvents, bookEvent.index), dots.lit + dots.inFlight);
		stateGame.fg.spin = bookEvent.amount;
		stateGame.fg.total = bookEvent.total;
		// the captain crouches through each FREE GAME spin (12-14, as the host each base hand; through a dead streak
		// the next spin starts as the last one lands, and she stays down, as Sumo's gorilla does)
		chargeOn('freegame');
	},

	// A reel with no guest is pulled in and comes back with one host and no guest (EVENTS.md). First the
	// omen: the reel's rope frame lights and a line with the host's card on it drops in over the reel
	// (YachtFx); then the line jerks up, the reel spins and lands with its host.
	reelIn: async (bookEvent: BookEventOfType<'reelIn'>) => {
		const dur = paced(Y.reelIn);
		const omen = paced(Y.reelInOmen);
		const start = performance.now();
		const spinAt = start + ms(omen);
		const stop = spinAt + ms((dur - omen) * 0.7);
		const cells = _.range(BOARD_DIMENSIONS.y).map((row) => ({ reel: bookEvent.reel, row, at: stop }));
		fx.special = { kind: 'reelIn', reel: bookEvent.reel, cells, start, end: start + ms(dur), spinAt };
		cue('reel_in');
		await waitUntil(spinAt);
		// the cells spin from here (Symbol.svelte hides a cell of fx.respin until its stop, so not during the omen)
		const keys = cells.map((c) => cellKey(c.reel, c.row));
		fx.respin = { cells: keys, start: spinAt, stops: Object.fromEntries(keys.map((k) => [k, stop])), moves: [], moveStart: spinAt, moveEnd: spinAt };
		bookEvent.toSymbols.forEach((s, row) => setSymbol({ reel: bookEvent.reel, row }, typeof s === 'string' ? ({ name: s } as RawSymbol) : s));
		later((stop - performance.now()) / 1000, () => {
			cue(`reel_stop_${bookEvent.reel + 1}`);
			kick(KICK.scatter, true);
		});
		await waitUntil(start + ms(dur));
		fx.special = null;
		fx.respin = null;
		stateGame.fg.wilds += hostsIn([bookEvent.toSymbols]) - hostsIn([bookEvent.fromSymbols]);
		// the strip is back (it hides during a special): the host who came up lights his dot now
		bookEvent.toSymbols.forEach((s, row) => (typeof s === 'string' ? s : s.name) === 'W' && launchDot(bookEvent.reel, row));
		hand.beatsEnd = performance.now();
	},

	spotlight: async (bookEvent: BookEventOfType<'spotlight'>) => {
		await changeCells('spotlight', bookEvent.cells, paced(Y.spotlight));
	},

	fireworks: async (bookEvent: BookEventOfType<'fireworks'>) => {
		await changeCells('fireworks', bookEvent.cells, paced(Y.fireworks));
	},

	// The hosts collect every guest on the board: each guest is taken, smallest first and the
	// biggest last (~1.2 s a guest, SPEC); a tier-4 guest gets the spotlight first (0.6 s hold).
	// The sum then multiplies by the level and by the number of hosts, and lands on the maths'
	// own win (not the running figure).
	wildCollect: async (bookEvent: BookEventOfType<'wildCollect'>, { bookEvents }: BookEventContext) => {
		const hosts = bookEvent.wilds;
		const guests = _.sortBy(bookEvent.guests, (g) => g.multiplier);
		const nearest = (g: Position) => _.minBy(hosts, (h) => Math.hypot(h.reel - g.reel, h.row - g.row))!;
		const per = paced(Y.collectPerGuest);
		const flyFor = paced(Y.collectFly);
		const start = performance.now();
		fx.collect = { sum: 0, guests: 0, level: bookEvent.levelMultiplier, hosts: hosts.length, win: bookEvent.win, start, doneAt: 0, hold: null };
		stateGame.winLit = [...hosts, ...guests].map((p) => cellKey(p.reel, p.row));
		animateWinCells(hosts);
		let sum = 0;
		for (const g of guests) {
			if (guestTier(g.multiplier) === 4) {
				// the spotlight: everything else goes dark around her before she is taken
				stateGame.winLit = [cellKey(g.reel, g.row), ...hosts.map((h) => cellKey(h.reel, h.row))];
				fx.collect = { ...fx.collect, hold: { at: performance.now(), reel: g.reel, row: g.row } };
				cue('spotlight_hold');
				await wait(paced(Y.collectTier4Hold));
				fx.collect = { ...fx.collect, hold: null };
				stateGame.winLit = [...hosts, ...guests].map((p) => cellKey(p.reel, p.row));
			}
			const host = nearest(g);
			// her reply card (heart / card / coupe / ring by tier) is what the line hooks; she stays (SPEC)
			fly('base', replyKey(g.multiplier), baseCell(g), baseCell(host), 0, flyFor, TILE * 0.62, bookEventAmountToCurrencyString(g.multiplier * 100), -40);
			cue(`guest_collect_${guestTier(g.multiplier)}`);
			await wait(flyFor);
			sum += g.multiplier;
			fx.collect = { ...fx.collect, sum, guests: fx.collect.guests + 1 };
			burst('base', baseCell(host), SYMBOL_SIZE * 1.1, 0.4);
			kick(KICK.bonusCoin);
			await wait(Math.max(0, per - flyFor));
		}
		// x level x hosts, then the maths' figure
		fx.collect = { ...fx.collect, doneAt: performance.now() };
		// the collect is done: she tips her cap (the approved table)
		castAct('freegame', 'nod', paced(Y.collectMultiply));
		cue('collect_multiply');
		await wait(paced(Y.collectMultiply));
		// the figure paid is the winInfo entry's (the cap clamps it; otherwise it equals bookEvent.win)
		const info = bookEvents.find((e) => e.type === 'winInfo' && e.index > bookEvent.index) as BookEventOfType<'winInfo'> | undefined;
		const paid = info?.wins.find((w) => w.meta.wildCollect)?.win ?? bookEvent.win;
		fx.cellPrize = { amount: paid, positions: [...hosts, ...guests], start: performance.now() };
		stateBet.winBookEventAmount = (stateBet.winBookEventAmount ?? 0) + paid;
		cue('collect_land');
		await wait(paced(Y.collectLand));
		fx.cellPrize = null;
		fx.collect = null;
		stateGame.winLit = null;
		restWinCells();
		pruneFx();
		hand.beatsEnd = performance.now();
	},

	// ── BONUS ─────────────────────────────────────────────────────────────────
	bonusRespins: async (bookEvent: BookEventOfType<'bonusRespins'>, { bookEvents }: BookEventContext) => {
		const b = stateGame.bonus;
		const was = b.respins;
		b.respins = bookEvent.respins;
		// RESPINS drops to its last (the coral plate, BonusBoard): once, on the way down
		if (roundStops && was > 1 && bookEvent.respins === 1) cue('respins_last');
		if (!roundStops) {
			// RESPINS back to full after a guest sat down
			cue('respins_reset');
			return;
		}
		// the round's opening count: the guests sitting down this round land as their column stops
		const stops = roundStops;
		roundStops = null;
		const drop = until(bookEvents, bookEvent.index, ['reveal', 'winInfo']).find((e) => e.type === 'seatDrop') as
			| BookEventOfType<'seatDrop'>
			| undefined;
		for (const g of drop?.guests ?? []) setCell(g.reel, g.row, { name: 'F', multiplier: g.multiplier, at: stops[g.reel], pop: true });
		for (const col of _.uniq((drop?.guests ?? []).map((g) => g.reel))) later((stops[col] - performance.now()) / 1000, () => kick(KICK.bonusCoin));
		await waitUntil(Math.max(...stops) + ms(paced(Y.bonusSettle)));
		fx.bonusSpin = null;
	},

	seatDrop: async (bookEvent: BookEventOfType<'seatDrop'>) => {
		for (const g of bookEvent.guests) if (cellAt(g.reel, g.row)?.name !== 'F') setCell(g.reel, g.row, { name: 'F', multiplier: g.multiplier, at: performance.now(), pop: true });
		cue('seat_drop');
		await wait(paced(Y.seatDrop));
	},

	// The champagne tower on one column: it builds, then pours (every guest there x2, and the booth
	// if it has one) or topples; either way it holds 0.5 s more (SPEC: success / fail stay). The
	// toppling's sound starts with the first glass tipping off (BonusBoard.svelte draws it from the same
	// refTiming numbers).
	champagneTower: async (bookEvent: BookEventOfType<'champagneTower'>) => {
		const start = performance.now();
		fx.tower = { reel: bookEvent.reel, success: bookEvent.success, start };
		cue('tower_build');
		if (!bookEvent.success)
			later(paced(Y.towerStackUp) + Y.towerSpillLead / paced(Y.towerActSpeed), () => {
				if (fx.tower?.start === start) cue('tower_fall');
			});
		await wait(paced(Y.towerBuild));
		if (bookEvent.success) {
			const now = performance.now();
			for (const g of bookEvent.guests) {
				setCell(g.reel, g.row, { name: 'F', multiplier: g.multiplier, at: now, pop: true });
				burst('bonus', bonusCell(g), 150, 0.5);
			}
			if (bookEvent.booth !== undefined) setCell(bookEvent.reel, BONUS.seats, { name: 'BOOTH', multiplier: bookEvent.booth, at: now, pop: true });
			stateGame.bonus.total = boothSum();
			kick(KICK.bonusOpen, true);
			cue('tower_pour');
			await wait(paced(Y.towerSuccessHold));
		} else {
			// the tower has toppled (its sound went with the first glass): she shrugs, bottle still in hand (the
			// approved table), and the board stands on the fail for the SPEC's 0.5 s
			castAct('freegame', 'shrug', 1.2);
			await wait(paced(Y.towerFailHold));
		}
		fx.tower = null;
	},

	// A full column: first the whole table lights up (its three seats and its booth, the rest of the
	// board dimmed: BonusBoard), then its three reply cards fly into the booth under it one after
	// another, each landing with its own sound; the booth counts up and lands on the maths' total;
	// the seats are free again (SPEC §0, a round that fills a column 9.4 s).
	boothCollect: async (bookEvent: BookEventOfType<'boothCollect'>) => {
		const booth = { reel: bookEvent.reel, row: BONUS.seats };
		const before = cellAt(booth.reel, booth.row)?.name === 'BOOTH' ? (cellAt(booth.reel, booth.row)!.multiplier ?? 0) : 0;
		const lit = paced(Y.boothLit);
		const gap = paced(Y.boothGap);
		const flyFor = paced(Y.boothFly);
		const hold = paced(Y.boothHold);
		const litAt = performance.now();
		const flies = (bookEvent.guests.length - 1) * gap + flyFor;
		fx.boothLit = { reel: bookEvent.reel, start: litAt, end: litAt + ms(lit + flies + hold) };
		// the table lights up with the light-on sound the tier-4 spotlight uses
		cue('spotlight_hold');
		// one sound a card, a step up each (booth_card_N lands boothCardLead in); and the table's takings once, under
		// the last card: booth_collect swells to its loudest boothCuePeak in, so it starts that long before that card lands
		bookEvent.guests.forEach((_g, i) =>
			later(Math.max(0, lit + i * gap + flyFor - Y.boothCardLead), () => cue(`booth_card_${Math.min(3, i + 1)}`)),
		);
		later(Math.max(0, lit + flies - Y.boothCuePeak), () => cue('booth_collect'));
		await wait(lit);
		const start = performance.now();
		const steps: { at: number; value: number }[] = [];
		let value = before;
		bookEvent.guests.forEach((g, i) => {
			// her reply card goes into the booth, she leaves her seat (SPEC)
			fly('bonus', replyKey(g.multiplier, true), bonusCell(g), bonusCell(booth), i * gap, flyFor, BONUS.cell * 0.85, bookEventAmountToCurrencyString(g.multiplier * 100));
			value += g.multiplier;
			steps.push({ at: start + ms(i * gap + flyFor), value });
			later(i * gap, () => setCell(g.reel, g.row, { name: 'EMPTY' }));
		});
		setCell(booth.reel, booth.row, { name: 'BOOTH', multiplier: before, steps, at: before ? undefined : start, pop: !before });
		await wait(flies);
		setCell(booth.reel, booth.row, { name: 'BOOTH', multiplier: bookEvent.booth, at: performance.now(), pop: true });
		stateGame.bonus.total = boothSum();
		kick(KICK.bonusOpen, true);
		castAct('freegame', 'nod', hold);
		await wait(hold);
		fx.boothLit = null;
		pruneFx();
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		stateGame.bonus.capped = true;
		const start = performance.now();
		fx.banner = { text: 'MAX WIN', start, end: start + ms(2) };
		cue('max_win');
		await wait(2);
		fx.banner = null;
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	// Settlement: the panel at the feature's win level (no big win), then back to the base game.
	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>, { bookEvents }: BookEventContext) => {
		const feature = featureAt(bookEvents, bookEvent.index) ?? 'FREE';
		// the BONUS's unpaid seats dim at its winInfo; set here too in case a BONUS ever ends without one (or a round is
		// resumed past it), so the seats are dimmed under the settlement panel whatever came before
		if (feature === 'BONUS' && !stateGame.bonus.endedAt) stateGame.bonus.endedAt = performance.now();
		if (feature === 'FREE') {
			await wait(Y.featureEndHold);
			// every light has landed by now: the dots lit must say the book's count
			dotCheck('fgEnd', bookHostsBefore(bookEvents, bookEvent.index), dotsLit());
		}
		await Promise.all([eventEmitter.broadcastAsync({ type: 'uiHide' }), wait(feature === 'FREE' ? 0.3 : T.panel.settlementDelay)]);
		await showPanel('settlement', { feature, amount: bookEvent.amount, level: bookEvent.winLevel }, T.panel.returnUnderPanelOut);
		await transition('toBase', () => {
			stateGame.scene = 'basegame';
			stateGame.feature = null;
			stateUi.freeSpinCounterShow = false;
			stateGame.gameType = 'basegame';
			resetBonus();
			resetFg();
			clearBaseOverlays();
			clearFx();
		});
		void eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	finalWin: async () => {
		stateUi.freeSpinCounterShow = false;
		if (stateGame.scene !== 'basegame') {
			stateGame.scene = 'basegame';
			resetBonus();
			resetFg();
		}
		stateGame.feature = null;
		stateGame.gameType = 'basegame';
	},

	createBonusSnapshot: async (bookEvent: BookEventOfType<'createBonusSnapshot'>) => {
		// A round resumed inside a feature: rebuild it from the events before the resume point;
		// the rest of the book then plays from where it stopped.
		const events = bookEvent.bookEvents;
		const trigger = events.find((e) => e.type === 'freeSpinTrigger') as BookEventOfType<'freeSpinTrigger'> | undefined;
		const total = _.findLast(events, (e) => e.type === 'setTotalWin') as BookEventOfType<'setTotalWin'> | undefined;
		if (total) stateBet.winBookEventAmount = total.amount;
		if (!trigger) return;
		stateGame.feature = trigger.bonusType;
		stateGame.scene = 'freegame';
		stateGame.gameType = 'freegame';
		stateUi.freeSpinCounterShow = true;
		if (trigger.bonusType === 'FREE') {
			resetFg();
			stateGame.fg.total = trigger.totalFs;
			for (const e of events) {
				if (e.type === 'freeSpinRetrigger') stateGame.fg.total = e.totalFs;
				// hosts landed so far (the strip's count); a levelUp restates it
				if (e.type === 'reveal' && e.gameType === 'freegame') stateGame.fg.wilds += hostsIn(e.board);
				if (e.type === 'reelIn') stateGame.fg.wilds += hostsIn([e.toSymbols]) - hostsIn([e.fromSymbols]);
				if (e.type === 'updateFreeSpin') {
					stateGame.fg.spin = e.amount;
					stateGame.fg.total = e.total;
				}
				if (e.type === 'levelUp') {
					stateGame.fg.wilds = e.wilds;
					stateGame.fg.level = e.multiplier;
				}
			}
			// the ladder's dots: every host so far lit, nothing in flight
			stateGame.fg.dotBase = stateGame.fg.wilds;
			return;
		}
		resetBonus();
		const reveal = _.findLast(events, (e) => e.type === 'reveal' && e.gameType === 'freegame') as BookEventReveal | undefined;
		if (reveal) applyBonusReveal(reveal.board);
		stateGame.bonus.round = events.filter((e) => e.type === 'reveal' && e.gameType === 'freegame').length;
		for (const e of events) {
			if (reveal && e.index <= reveal.index) {
				if (e.type === 'bonusRespins') stateGame.bonus.respins = e.respins;
				continue;
			}
			if (e.type === 'bonusRespins') stateGame.bonus.respins = e.respins;
			if (e.type === 'seatDrop' || e.type === 'champagneTower') for (const g of e.guests) setCell(g.reel, g.row, { name: 'F', multiplier: g.multiplier });
			if (e.type === 'champagneTower' && e.booth !== undefined) setCell(e.reel, BONUS.seats, { name: 'BOOTH', multiplier: e.booth });
			if (e.type === 'boothCollect') {
				for (const g of e.guests) setCell(g.reel, g.row, { name: 'EMPTY' });
				setCell(e.reel, BONUS.seats, { name: 'BOOTH', multiplier: e.booth });
			}
		}
		stateGame.bonus.total = boothSum();
	},
};

// ── a respin board: the held scatters stay, the other cells stop reel by reel ──
const respinReveal = async (bookEvent: BookEventReveal) => {
	const r = fx.respin!;
	const now = performance.now();
	const board = bookEvent.board as RawSymbol[][];
	// the cells take their new symbols now; each shows as its reel stops (RespinCells.svelte)
	for (const key of r.cells) {
		const [reel, row] = key.split(',').map(Number);
		setSymbol({ reel, row }, board[reel][row]);
	}
	stateGame.teaseReels = bookEvent.anticipation.map((a, i) => (a > 0 ? i : -1)).filter((i) => i >= 0);
	let t = now + ms(paced(Y.respinFirstStop));
	const stops: Record<string, number> = {};
	for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
		const mine = r.cells.filter((k) => Number(k.split(',')[0]) === reel);
		if (!mine.length) continue;
		// a teased reel lands as far after the one before it as the reel engine's teased reels do (refTiming)
		if (bookEvent.anticipation[reel] > 0) t += ms(paced(T.reel.respinTeaseExtra));
		for (const k of mine) stops[k] = t;
		const at = t;
		const landsScatter = mine.map((k) => board[reel][Number(k.split(',')[1])].name).find(isScatter);
		later((at - now) / 1000, () => {
			cue(`reel_stop_${reel + 1}`);
			kick(KICK.reelStop);
			if (landsScatter) {
				// the how-many-th of its kind on the board so far: the held ones (on any reel) and the ones
				// landed on this reel or a reel left of it
				const n = Math.min(
					3,
					scattersOnBoard().filter((s) => s.name === landsScatter && (s.reel <= reel || !r.cells.includes(cellKey(s.reel, s.row)))).length,
				);
				if (landsScatter === 'S1') cue(`letter_land_${n}`);
				else cue(`invite_land_${n}`);
			}
		});
		t += ms(T.reel.stopGap);
	}
	fx.respin = { ...r, stops };
	// the host crouches while the respin board's reels run, and stands as the last one lands
	chargeOn('basegame');
	later((Math.max(now, ...Object.values(stops)) - now) / 1000, () => chargeOff('basegame'));
	await waitUntil(Math.max(now, ...Object.values(stops)) + ms(T.reel.bounceBack));
	fx.respin = null;
	stateGame.teaseReels = [];
	hand.restAt = hand.beatsEnd = performance.now();
};

// ── a FREE GAME spin ────────────────────────────────────────────────────────
const freeGameReveal = async (bookEvent: BookEventReveal, bookEvents: BookEvent[]) => {
	if (stateGame.scene !== 'freegame') {
		// resumed straight into a spin, or a book with no trigger: no transition to ride on
		stateGame.scene = 'freegame';
		stateGame.feature = 'FREE';
		stateUi.freeSpinCounterShow = true;
	}
	stateGame.gameType = 'freegame';
	clearBaseOverlays();
	clearFx();
	resetScatterCount();
	// the guests rolling past wear a value drawn from the strips' own table (redrawn every spin)
	const fgStrips = (config.paddingReels.freegame as RawSymbol[][]).map((reel) =>
		reel.map((s) => (s.name === 'F' ? { name: 'F', multiplier: drawStripGuestMult() } : s)),
	);
	await spinReels(bookEvent, fgStrips as RawSymbol[][]);
	stateGame.glow = [];
	// the maths' host count (the dots light as each host lands: stateGame launchDot; the ladder steps on levelUp)
	stateGame.fg.wilds += hostsIn(bookEvent.board);
	const spin = until(bookEvents, bookEvent.index, ['updateFreeSpin', 'setWin', 'freeSpinEnd']);
	// a tier-3 / tier-4 reply card on the board and no collect anywhere in this spin (no host came, by the reel-in,
	// the spotlight or the fireworks either): it gets away, at the spin's end (setTotalWin, after any lines).
	// Tiers 1 and 2 keep the quick rhythm.
	plaqueMiss = null;
	if (!spin.some((e) => e.type === 'wildCollect')) {
		const cells = (bookEvent.board as RawSymbol[][]).flatMap((reel, r) =>
			reel.flatMap((s, row) => (s.name === 'F' && guestTier(s.multiplier) >= 3 ? [{ reel: r, row, multiplier: s.multiplier!, tier: guestTier(s.multiplier) }] : [])),
		);
		if (cells.length) plaqueMiss = cells;
	}
	if (!plaqueMiss && !spin.some((e) => e.type === 'winInfo' || e.type === 'wildCollect' || e.type === 'reelIn' || e.type === 'spotlight' || e.type === 'fireworks'))
		await wait(paced(Y.fgSpinTail));
};

/** the big reply cards that got away this spin (freeGameReveal), played at its setTotalWin */
let plaqueMiss: { reel: number; row: number; multiplier: number; tier: number }[] | null = null;
/** The miss: every other cell dims, a pool of light holds on her (bigger for tier 4, and the housing gives a small
 *  jolt), her plaque drifts up and fades (she stays; it is back on the next spin), the captain shrugs, one sound. */
const playPlaqueMiss = async () => {
	const cells = plaqueMiss!;
	plaqueMiss = null;
	const hold = paced(Y.plaqueMissHold);
	const float = paced(Y.plaqueMissFloat);
	await waitUntil(hand.beatsEnd + 100);
	fx.plaqueMiss = { cells, start: performance.now(), hold, float };
	stateGame.winLit = cells.map((c) => cellKey(c.reel, c.row));
	castAct('freegame', 'shrug', 1.2);
	cue('plaque_miss');
	if (cells.some((c) => c.tier >= 4)) kick(KICK.scatter, true);
	await wait(Math.max(hold, float));
	stateGame.winLit = null;
	hand.beatsEnd = performance.now();
};

/** the spotlight / the fireworks: first the omen (SPEC §0: the hosts on the board glow 0.3 s), then the scan /
 *  the show, each cell a 0.3 s pre-glow and a 0.2 s turn into a guest */
const changeCells = async (kind: 'spotlight' | 'fireworks', cells: BookEventOfType<'spotlight'>['cells'], dur: number) => {
	const hosts = stateGame.board.flatMap((reel, r) =>
		reel.reelState.symbols.flatMap((s, i) => (i >= 1 && i <= BOARD_DIMENSIONS.y && s.rawSymbol.name === 'W' ? [{ reel: r, row: i - 1 }] : [])),
	);
	if (hosts.length) {
		const omen = paced(Y.specialOmen);
		stateGame.glow = hosts;
		for (const h of hosts) burst('base', baseCell(h), SYMBOL_SIZE * 1.3, omen);
		await wait(omen);
		stateGame.glow = [];
	}
	const start = performance.now();
	const room = Math.max(0.2, dur - 1.2 - Y.cellPreGlow - Y.cellFlip);
	const spacing = cells.length > 1 ? room / (cells.length - 1) : 0;
	const lead = 0.6;
	const timed = cells.map((c, i) => ({ reel: c.reel, row: c.row, multiplier: c.multiplier, at: start + ms(lead + i * spacing + Y.cellPreGlow) }));
	fx.special = { kind, cells: timed, start, end: start + ms(dur) };
	cue(kind === 'fireworks' ? 'fireworks' : 'spotlight');
	// the fireworks show: she tips her cap (the approved table lists no move for the spotlight)
	if (kind === 'fireworks') castAct('freegame', 'nod', dur);
	for (const c of timed)
		later((c.at - start) / 1000, () => {
			setSymbol(c, { name: 'F', multiplier: c.multiplier });
			burst('base', baseCell(c), SYMBOL_SIZE * 1.2, 0.4);
			cue('cell_turn');
			if (kind === 'fireworks') kick(KICK.bonusCoin);
		});
	await wait(dur);
	fx.special = null;
	pruneFx();
	hand.beatsEnd = performance.now();
};

// ── a BONUS round: the reveal is the board at the round's start; the empty seats spin ──
// A column with two seated (one seat to fill) keeps that seat spinning to the last: framed in gold, its booth lit,
// it stops seatLastExtra after the last ordinary column (a second one seatLastGap later, any more with it), with
// one short suspense sound as it is left spinning alone (none on the last spin, which has the heartbeat). No dimming,
// nothing else: most rounds have one.
const bonusRound = async (bookEvent: BookEventReveal, bookEvents: BookEvent[]) => {
	const b = stateGame.bonus;
	stateGame.gameType = 'freegame';
	// each round is a resumable step of the bet
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
	recordBookEvent({ bookEvent });
	if (stateGame.scene !== 'freegame') {
		stateGame.scene = 'freegame';
		stateGame.feature = 'BONUS';
		stateUi.freeSpinCounterShow = true;
		resetBonus();
	}
	b.round += 1;
	// the first round never starts under the transition's film (12-15: turbo's 0.15 started it 0.05 s early)
	await wait(b.round === 1 ? Math.max(paced(Y.bonusFirstRoundWait), FILM_CLEARS_AFTER_HANDOVER) : paced(Y.bonusRoundGap));
	pruneFx();
	applyBonusReveal(bookEvent.board);
	const start = performance.now();
	const first = paced(Y.bonusSpinFirstStop);
	const stops = bookEvent.board.map((_c, col) => start + ms(first + col * paced(Y.bonusStopGap)));
	const lastOrdinary = Math.max(...stops);
	const drop = until(bookEvents, bookEvent.index, ['reveal', 'winInfo']).find((e) => e.type === 'seatDrop') as BookEventOfType<'seatDrop'> | undefined;
	const late = bookEvent.board.flatMap((col, c) => {
		const seats = col.slice(0, BONUS.seats);
		const row = seats.findIndex((cell) => cell.name === 'EMPTY');
		return seats.filter((cell) => cell.name === 'F').length === BONUS.seats - 1 && row >= 0
			? [{ col: c, row, filled: !!drop?.guests.some((g) => g.reel === c && g.row === row) }]
			: [];
	});
	late.forEach((l, i) => (stops[l.col] = lastOrdinary + ms(paced(Y.seatLastExtra) + Math.min(i, 1) * paced(Y.seatLastGap))));
	fx.bonusSpin = {
		start,
		stops,
		cells: bookEvent.board.flatMap((col, c) => col.slice(0, BONUS.seats).flatMap((cell, row) => (cell.name === 'EMPTY' ? [cellKey(c, row)] : []))),
		late,
	};
	stops.forEach((at, col) => later((at - start) / 1000, () => cue(`reel_stop_${col + 1}`)));
	// the last spin already has its heartbeat (Sound.svelte, respins 0): one suspense sound a round, so no second
	if (late.length) later((lastOrdinary - start) / 1000 + 0.05, () => b.respins !== 0 && cue('seat_suspense'));
	cue('bonus_spin');
	// the captain crouches through every BONUS round (12-14, the 12-13 rule: most rounds no guest sits down) and stands
	// as the last column lands
	chargeOn('freegame');
	later((Math.max(...stops) - start) / 1000, () => chargeOff('freegame'));
	roundStops = stops;
};

/** the START / settlement panel: in 1.67 -> loop (the button skips it) -> out 1.67. With
 *  `handOver`, returns that long before the out ends (the next beat starts under it). */
const showPanel = async (
	kind: 'entry' | 'settlement',
	info: { feature: Feature; amount?: number; spins?: number; level?: number },
	handOver = 0,
) => {
	// the panel is the feature's own painted card (a feature part): never open it on the stand-in when it is a moment away
	await featureArtWithin(2.5);
	const start = performance.now();
	fx.panel = { kind, ...info, start, outAt: null };
	cue(kind === 'entry' ? 'panel_bonus_in' : 'panel_settle_in');
	// the settlement panel: the captain raises her cap until it leaves (its end moves to the out below); the entry
	// panel hands the host nothing (the trigger's throw played)
	const castBeat = kind === 'entry' ? castAct('basegame', 'panel', T.panel.in) : castAct('freegame', 'panel', T.panel.in + T.panel.settlementLoop + T.panel.out);
	if (kind === 'entry') await panelWait(unattended() ? T.panel.in + 1 : T.panel.autoStart);
	else {
		await wait(T.panel.in);
		await panelWait(T.panel.settlementLoop);
	}
	// the in-animation is never cut short: a press during it leaves right after it
	const shown = (performance.now() - start) / 1000;
	if (shown < T.panel.in) await wait(T.panel.in - shown);
	fx.panel = { kind, ...info, start, outAt: performance.now() };
	if (kind === 'settlement' && fx.cast.freegame === castBeat) castBeat.end = performance.now() + ms(T.panel.out);
	await wait(T.panel.out - handOver);
	if (handOver > 0) {
		setTimeout(() => {
			if (fx.panel?.start === start) fx.panel = null;
		}, ms(handOver));
		return;
	}
	fx.panel = null;
};

/** into a feature, the transition hands over at toBonusFirstRound; its film (Transition.svelte, entry.film) is gone
 *  this long after (0.2 s): a feature's first spin waits for it */
const FILM_CLEARS_AFTER_HANDOVER = Math.max(0, T.transition.entry.film[T.transition.entry.film.length - 1][0] - T.transition.toBonusFirstRound);

/** a full-screen transition; `cover` swaps the scene at its switch point */
const transition = async (dir: 'toBonus' | 'toBase', cover: () => void) => {
	const total = dir === 'toBonus' ? T.transition.toBonus : T.transition.toBase;
	const switchAt = dir === 'toBonus' ? T.transition.toBonusSwitch : T.transition.toBaseSwitch;
	const start = performance.now();
	fx.transition = { dir, start, total, switchAt };
	cue(dir === 'toBonus' ? 'transition_in' : 'transition_out');
	await wait(switchAt);
	cover();
	if (dir === 'toBonus') {
		await wait(T.transition.toBonusFirstRound - switchAt);
		const left = total - T.transition.toBonusFirstRound;
		setTimeout(() => {
			if (fx.transition?.start === start) fx.transition = null;
		}, ms(left));
		return;
	}
	await wait(total - switchAt);
	fx.transition = null;
};

/** seconds the big-win count takes ending at `level` */
export const bigWinSeconds = (_amount: number, level: number) => bigWinDuration(level);

/**
 * The big-win screen (base game only). Its length is the schedule (bigWinSeconds) unless the player
 * taps / presses Space during the count (BigWin.svelte -> pressBigWinSkip): the count jumps to the
 * final figure on the last tier's plate, and the wait becomes the rest of the last tier's hold and
 * the end, from the skip. One skip a screen.
 */
const bigWin = async (amount: number, level: number) => {
	const start = performance.now();
	const total = bigWinSeconds(amount, level);
	const countEnd = bigWinCountEnd(level);
	fx.bigWin = { amount, level, start, fromFlash: !!fx.flash };
	fx.flash = null;
	castAct(stateGame.scene, 'big_win', total);
	const act = fx.cast[stateGame.scene];
	cue(`big_win_${level}`);
	await new Promise<void>((resolve) => {
		let timer = setTimeout(done, ms(total));
		function done() {
			clearTimeout(timer);
			setBigWinSkip(null);
			resolve();
		}
		setBigWinSkip(() => {
			const win = fx.bigWin;
			const now = performance.now();
			if (!win || win.start !== start || win.skippedAt !== undefined || bigWinTime(win, now) >= countEnd - 0.1) return;
			setBigWinSkip(null);
			fx.bigWin = { ...win, skippedAt: now };
			const left = total - countEnd;
			if (act && fx.cast[stateGame.scene] === act) act.end = now + ms(left);
			clearTimeout(timer);
			timer = setTimeout(done, ms(left));
		});
	});
	fx.bigWin = null;
};
