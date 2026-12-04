import _ from 'lodash';

import { recordBookEvent, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi, stateUrlDerived } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { stateGame, stateGameDerived, clearBaseOverlays, resetBonus, resetFg, resetScatterCount, cellKey } from './stateGame.svelte';
import { fx, fxId, clearFx, pruneFx, panelWait, balloonWait, setBigWinSkip, type CastActName, type Point, type Space } from './stateFx.svelte';
import { TIMING, paced, ms } from './refTiming';
import type { BookEvent, BookEventOfType, BookEventContext, BookEventReveal, WinEntry } from './typesBookEvent';
import type { BonusCell, Feature, RawSymbol, Position } from './types';
import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE, SYMBOL_SCALE, SPIN_CELLS, SYMBOL_KEY, guestKey, guestTier, bonusColX, bonusRowY, toReelRow, BONUS } from './constants';
import { bigWinDuration, bigWinCountEnd, bigWinTime } from './winLevelMap';
import { kick, KICK } from './impact';
import config from './config';

const wait = (seconds: number) => waitForTimeout(ms(seconds));
const T = TIMING;
const Y = TIMING.yacht;

// ── where things are ────────────────────────────────────────────────────────
/** reel board cell centre, BoardContainer units (book rows 0..2) */
const baseCell = (p: Position): Point => ({ x: SYMBOL_SIZE * (p.reel + 0.5), y: SYMBOL_SIZE * (p.row + 0.5) });
/** BONUS cell centre (rows 0..2 seats, 3 the booth row), BonusBoard design units */
const bonusCell = (p: Position): Point => ({ x: bonusColX(p.reel), y: bonusRowY(p.row) });
const TILE = SYMBOL_SIZE * SYMBOL_SCALE;

const fly = (space: Space, key: string, from: Point, to: Point, delay: number, duration: number, size: number, label?: string, arc = 0) => {
	const start = performance.now() + ms(delay);
	fx.flies = [...fx.flies, { id: fxId(), space, key, label, from, to, start, end: start + ms(duration), size, arc }];
};
const burst = (space: Space, at: Point, size: number, duration = 0.5, delay = 0) => {
	const start = performance.now() + ms(delay);
	fx.bursts = [...fx.bursts, { id: fxId(), space, at, start, end: start + ms(duration), size }];
};
/** hand the cast a beat (Cast.svelte picks the clip); `throwAt`: when the clip's `throw` should land */
const castAct = (who: 'basegame' | 'freegame', act: CastActName, seconds: number, throwAt?: number) => {
	const start = performance.now();
	fx.cast[who] = { act, start, end: start + ms(seconds), throwAt };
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
	// hold the stop so the first reel lands about spinToStop after the press (turbo: straight to the stop)
	const lead = paced(T.reel.spinToStop) - ((BOARD_DIMENSIONS.y + 2 + SPIN_CELLS.normal) * (SYMBOL_SIZE / T.reel.speed)) / 1000;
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
			if (featureAt(bookEvents, bookEvent.index) === 'BONUS') await bonusRound(bookEvent);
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
			if (pairsOnBoard().length) castAct('basegame', 'shrug', 1.2);
		}
	},

	// A kind with exactly two scatters (none on the bottom row) slides one row down; every other
	// scatter stays; the rest of the board spins again (EVENTS.md). The next reveal stops it.
	scatterRespin: async (bookEvent: BookEventOfType<'scatterRespin'>) => {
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
		for (const m of bookEvent.moves) fly('base', SYMBOL_KEY[m.symbol], baseCell(m), baseCell({ reel: m.reel, row: m.toRow }), 0, move, TILE);
		castAct('basegame', 'strike', move);
		cue('scatter_move');
		await wait(move);
		for (const m of bookEvent.moves) setSymbol({ reel: m.reel, row: m.toRow }, { name: m.symbol, scatter: true });
		stateGame.glow = held.map((p) => ({ reel: p.reel, row: p.row }));
		pruneFx();
	},

	// The card: the kind with two or more glows, a card drops onto a cell and turns it into a third
	// (EVENTS.md: after the last board's line wins; the lines were paid on the board before it).
	cardHook: async (bookEvent: BookEventOfType<'cardHook'>) => {
		lastWinLines = [];
		stateGame.glow = scattersOnBoard().filter((s) => s.name === bookEvent.toSymbol);
		const hold = paced(Y.hookHold);
		const drop = paced(Y.hookDrop);
		castAct('basegame', 'light_fuse', hold + drop, performance.now() + ms(hold));
		cue('card_hook');
		await wait(hold);
		const target = { reel: bookEvent.reel, row: bookEvent.row };
		const start = performance.now();
		fx.spark = { from: { x: BOARD_SIZES.width / 2, y: -SYMBOL_SIZE * 1.2 }, to: baseCell(target), start, end: start + ms(drop) };
		cue('card_fly');
		await wait(drop);
		fx.spark = null;
		setSymbol(target, { name: bookEvent.toSymbol, scatter: true });
		fx.pop = { ...target, start: performance.now() };
		kick(KICK.sparkHit, true);
		burst('base', baseCell(target), SYMBOL_SIZE * 1.4, 0.5);
		cue('card_hit');
		stateGame.glow = scattersOnBoard().filter((s) => s.name === bookEvent.toSymbol);
		await wait(paced(Y.hookAfter));
		fx.pop = null;
		hand.beatsEnd = performance.now();
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		const feature = featureAt(bookEvents, bookEvent.index);
		if (feature === 'BONUS') {
			// BONUS settlement: the last round stands, the board fades to white, the panel follows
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
		castAct('basegame', 'trigger', paced(Y.triggerGlow));
		cue('bonus_trigger');
		await wait(paced(Y.triggerGlow));
		stateGame.glow = [];
		if (bookEvent.bonusType === 'FREE') {
			resetFg();
			stateGame.fg.total = bookEvent.totalFs;
			return;
		}
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		await showPanel('entry', { feature: 'BONUS', spins: bookEvent.totalFs });
		const first = bookEvents.find((e) => e.type === 'reveal' && e.gameType === 'freegame' && e.index > bookEvent.index) as BookEventReveal | undefined;
		await transition('toBonus', () => {
			stateGame.scene = 'freegame';
			stateGame.feature = 'BONUS';
			stateUi.freeSpinCounterShow = true;
			resetBonus();
			clearBaseOverlays();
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
		cue('balloons_in');
		for (const [i, prize] of bookEvent.prizes.entries()) {
			// the first waits for the player (or counts down); the rest follow by themselves
			const tapped = await balloonWait(i === 0 ? (unattended() ? Y.balloonAutoCountdown : Y.balloonCountdown) : paced(Y.balloonPickGap));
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
		await showPanel('entry', {
			feature: 'FREE',
			spins: retrigger?.totalFs ?? stateGame.fg.total,
			level: level?.multiplier ?? 1,
		});
		fx.balloons = null;
		await transition('toBonus', () => {
			stateGame.scene = 'freegame';
			stateGame.feature = 'FREE';
			stateUi.freeSpinCounterShow = true;
			clearBaseOverlays();
			clearFx();
		});
		stateGame.gameType = 'freegame';
		void eventEmitter.broadcastAsync({ type: 'uiShow' });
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

	// The host ladder: 4 / 8 / 12 hosts -> x2 / x3 / x10. x2 is a small beat, x3 a bigger one, x10
	// shakes the screen and holds the game. Before the first spin (a balloon's LEVEL 2) the START
	// panel said it.
	levelUp: async (bookEvent: BookEventOfType<'levelUp'>) => {
		stateGame.fg.wilds = bookEvent.wilds;
		stateGame.fg.level = bookEvent.multiplier;
		if (stateGame.fg.spin === 0) return;
		const beat = paced(Y.levelUp[bookEvent.multiplier] ?? Y.levelUp[2]);
		stateGame.fg.levelBeat = { multiplier: bookEvent.multiplier, start: performance.now() };
		castAct('freegame', 'stamp', beat);
		cue(`level_up_${bookEvent.multiplier}`);
		kick(bookEvent.multiplier >= 10 ? KICK.trigger : bookEvent.multiplier >= 3 ? KICK.sparkHit : KICK.dynamite, true);
		await wait(beat);
		stateGame.fg.levelBeat = null;
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		// each spin is a resumable step of the bet
		eventEmitter.broadcast({ type: 'stopButtonEnable' });
		recordBookEvent({ bookEvent });
		stateGame.fg.spin = bookEvent.amount;
		stateGame.fg.total = bookEvent.total;
	},

	// A reel with no guest is pulled in and comes back with one host and no guest (EVENTS.md).
	reelIn: async (bookEvent: BookEventOfType<'reelIn'>) => {
		const dur = paced(Y.reelIn);
		const start = performance.now();
		const stop = start + ms(dur * 0.7);
		const cells = _.range(BOARD_DIMENSIONS.y).map((row) => ({ reel: bookEvent.reel, row, at: stop }));
		fx.special = { kind: 'reelIn', reel: bookEvent.reel, cells, start, end: start + ms(dur) };
		const keys = cells.map((c) => cellKey(c.reel, c.row));
		fx.respin = { cells: keys, start, stops: Object.fromEntries(keys.map((k) => [k, stop])), moves: [], moveStart: start, moveEnd: start };
		bookEvent.toSymbols.forEach((s, row) => setSymbol({ reel: bookEvent.reel, row }, typeof s === 'string' ? ({ name: s } as RawSymbol) : s));
		cue('reel_in');
		later(dur * 0.7, () => {
			cue(`reel_stop_${bookEvent.reel + 1}`);
			kick(KICK.dynamite, true);
		});
		await wait(dur);
		fx.special = null;
		fx.respin = null;
		stateGame.fg.wilds += hostsIn([bookEvent.toSymbols]) - hostsIn([bookEvent.fromSymbols]);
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
		castAct('freegame', 'collect', guests.length * per + paced(Y.collectMultiply), start + ms(0.2));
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
			fly('base', guestKey(g.multiplier), baseCell(g), baseCell(host), 0, flyFor, TILE * 0.55, `×${g.multiplier}`, -40);
			cue('guest_collect');
			await wait(flyFor);
			sum += g.multiplier;
			fx.collect = { ...fx.collect, sum, guests: fx.collect.guests + 1 };
			burst('base', baseCell(host), SYMBOL_SIZE * 1.1, 0.4);
			kick(KICK.bonusCoin);
			await wait(Math.max(0, per - flyFor));
		}
		// x level x hosts, then the maths' figure
		fx.collect = { ...fx.collect, doneAt: performance.now() };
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
		b.respins = bookEvent.respins;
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
		castAct('freegame', 'arrive', paced(Y.seatDrop));
		cue('seat_drop');
		await wait(paced(Y.seatDrop));
	},

	// The champagne tower on one column: it builds, then pours (every guest there x2, and the booth
	// if it has one) or topples. A success holds 0.5 s more (SPEC).
	champagneTower: async (bookEvent: BookEventOfType<'champagneTower'>) => {
		const start = performance.now();
		fx.tower = { reel: bookEvent.reel, success: bookEvent.success, start };
		cue('tower_build');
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
			castAct('freegame', 'stamp', paced(Y.towerSuccessHold));
			cue('tower_pour');
			await wait(paced(Y.towerSuccessHold));
		} else cue('tower_fall');
		fx.tower = null;
	},

	// A full column: its three guests walk into the booth under it one after another; the booth
	// counts up and lands on the maths' total; the seats are free again.
	boothCollect: async (bookEvent: BookEventOfType<'boothCollect'>) => {
		const booth = { reel: bookEvent.reel, row: BONUS.seats };
		const before = cellAt(booth.reel, booth.row)?.name === 'BOOTH' ? (cellAt(booth.reel, booth.row)!.multiplier ?? 0) : 0;
		const gap = paced(Y.boothGap);
		const flyFor = paced(Y.boothFly);
		const start = performance.now();
		const steps: { at: number; value: number }[] = [];
		let value = before;
		bookEvent.guests.forEach((g, i) => {
			fly('bonus', guestKey(g.multiplier, true), bonusCell(g), bonusCell(booth), i * gap, flyFor, BONUS.cell * 0.8, `×${g.multiplier}`);
			value += g.multiplier;
			steps.push({ at: start + ms(i * gap + flyFor), value });
			later(i * gap, () => setCell(g.reel, g.row, { name: 'EMPTY' }));
		});
		setCell(booth.reel, booth.row, { name: 'BOOTH', multiplier: before, steps, at: before ? undefined : start, pop: !before });
		cue('booth_collect');
		await wait((bookEvent.guests.length - 1) * gap + flyFor);
		setCell(booth.reel, booth.row, { name: 'BOOTH', multiplier: bookEvent.booth, at: performance.now(), pop: true });
		stateGame.bonus.total = boothSum();
		kick(KICK.bonusOpen, true);
		castAct('freegame', 'stamp', paced(Y.boothHold));
		await wait(paced(Y.boothHold));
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
		if (feature === 'FREE') await wait(Y.featureEndHold);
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
		if (bookEvent.anticipation[reel] > 0) t += ms(paced(T.reel.teaseExtra));
		for (const k of mine) stops[k] = t;
		const at = t;
		const landsScatter = mine.some((k) => isScatter(board[reel][Number(k.split(',')[1])].name));
		later((at - now) / 1000, () => {
			cue(`reel_stop_${reel + 1}`);
			kick(KICK.reelStop);
			if (landsScatter) cue('scatter_land_2');
		});
		t += ms(T.reel.stopGap);
	}
	fx.respin = { ...r, stops };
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
	await spinReels(bookEvent, config.paddingReels.freegame as RawSymbol[][]);
	stateGame.glow = [];
	// the hosts strip counts every host as it lands (the ladder lights on the maths' levelUp)
	stateGame.fg.wilds += hostsIn(bookEvent.board);
	const spin = until(bookEvents, bookEvent.index, ['updateFreeSpin', 'setWin', 'freeSpinEnd']);
	if (!spin.some((e) => e.type === 'winInfo' || e.type === 'wildCollect' || e.type === 'reelIn' || e.type === 'spotlight' || e.type === 'fireworks'))
		await wait(paced(Y.fgSpinTail));
};

/** the spotlight / the fireworks: a 0.3 s pre-glow on each cell, then it turns into a guest (0.2 s) */
const changeCells = async (kind: 'spotlight' | 'fireworks', cells: BookEventOfType<'spotlight'>['cells'], dur: number) => {
	const start = performance.now();
	const room = Math.max(0.2, dur - 1.2 - Y.cellPreGlow - Y.cellFlip);
	const spacing = cells.length > 1 ? room / (cells.length - 1) : 0;
	const lead = 0.6;
	const timed = cells.map((c, i) => ({ reel: c.reel, row: c.row, multiplier: c.multiplier, at: start + ms(lead + i * spacing + Y.cellPreGlow) }));
	fx.special = { kind, cells: timed, start, end: start + ms(dur) };
	cue(kind);
	castAct('freegame', 'stamp', dur);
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
const bonusRound = async (bookEvent: BookEventReveal) => {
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
	await wait(b.round === 1 ? 0.6 : paced(Y.bonusRoundGap));
	pruneFx();
	applyBonusReveal(bookEvent.board);
	const start = performance.now();
	const first = paced(Y.bonusSpinFirstStop);
	const stops = bookEvent.board.map((_c, col) => start + ms(first + col * paced(Y.bonusStopGap)));
	fx.bonusSpin = {
		start,
		stops,
		cells: bookEvent.board.flatMap((col, c) => col.slice(0, BONUS.seats).flatMap((cell, row) => (cell.name === 'EMPTY' ? [cellKey(c, row)] : []))),
	};
	stops.forEach((at, col) => later((at - start) / 1000, () => cue(`reel_stop_${col + 1}`)));
	cue('bonus_spin');
	roundStops = stops;
};

/** the START / settlement panel: in 1.67 -> loop (the button skips it) -> out 1.67. With
 *  `handOver`, returns that long before the out ends (the next beat starts under it). */
const showPanel = async (
	kind: 'entry' | 'settlement',
	info: { feature: Feature; amount?: number; spins?: number; level?: number },
	handOver = 0,
) => {
	const start = performance.now();
	fx.panel = { kind, ...info, start, outAt: null };
	cue(kind === 'entry' ? 'panel_bonus_in' : 'panel_settle_in');
	castAct(kind === 'entry' ? 'basegame' : 'freegame', 'panel', T.panel.in);
	if (kind === 'entry') await panelWait(unattended() ? T.panel.in + 1 : T.panel.autoStart);
	else {
		await wait(T.panel.in);
		await panelWait(T.panel.settlementLoop);
	}
	// the in-animation is never cut short: a press during it leaves right after it
	const shown = (performance.now() - start) / 1000;
	if (shown < T.panel.in) await wait(T.panel.in - shown);
	fx.panel = { kind, ...info, start, outAt: performance.now() };
	await wait(T.panel.out - handOver);
	if (handOver > 0) {
		setTimeout(() => {
			if (fx.panel?.start === start) fx.panel = null;
		}, ms(handOver));
		return;
	}
	fx.panel = null;
};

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
