import _ from 'lodash';
import { stateBet } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { SYMBOL_SIZE, REEL_PADDING } from './constants';
import { eventEmitter } from './eventEmitter';
import type { Bet, BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import { bookEventHandlerMap, getLastWinLines, clearLastWinLines, animateWinCells, restWinCells } from './bookEventHandlerMap';
import { stateGame, cellKey } from './stateGame.svelte';
import { winReplay } from './symbolWin.svelte';
import { fx } from './stateFx.svelte';
import type { RawSymbol } from './types';

/** The base board the last base reveal landed on (resume of a finished round). */
export const lastRevealBoard = (bookEvents: Bet['state']) => {
	const reveal = _.findLast(bookEvents, (e) => e?.type === 'reveal' && e.gameType === 'basegame') as
		| BookEventOfType<'reveal'>
		| undefined;
	return reveal?.board.map((reel) => [{ name: 'L1' }, ...(reel as RawSymbol[]), { name: 'L2' }] as RawSymbol[]);
};

// ── playing a book ──────────────────────────────────────────────────────────
// Each event's handler is awaited in order. An event with no handler is an
// error in the console and is skipped (it never hangs the round);
// design/check_book_events.mjs keeps every event the maths writes mapped.
type Handler = (e: BookEvent, c: BookEventContext) => Promise<void>;
type TraceRow = { i: number; type: string; action?: string; t0: number; t1: number; n?: number; up?: boolean; level?: number };
const devTrace = (): TraceRow[] | null => {
	if (!import.meta.env.DEV) return null;
	const w = window as unknown as { __TT_TRACE__?: TraceRow[] };
	return w.__TT_TRACE__ ?? null;
};

export const playBookEvent = async (bookEvent: BookEvent, context: BookEventContext) => {
	const handler = (bookEventHandlerMap as Record<string, Handler | undefined>)[bookEvent.type];
	if (!handler) {
		console.error('Missing bookEventHandler for:', bookEvent);
		return;
	}
	const trace = devTrace();
	const t0 = performance.now();
	await handler(bookEvent, context);
	if (trace) {
		const e = bookEvent as { action?: string; coins?: unknown; collected?: unknown[]; positions?: unknown[]; winLevel?: number };
		const coins = Array.isArray(e.coins) ? (e.coins as { coin?: string }[]) : undefined;
		trace.push({
			i: bookEvent.index,
			type: bookEvent.type,
			action: e.action,
			t0,
			t1: performance.now(),
			n: e.collected?.length ?? coins?.length ?? e.positions?.length,
			up: coins?.some((c) => c.coin === 'silver' || c.coin === 'gold'),
			level: e.winLevel,
		});
	}
};

export const playBookEvents = async (bookEvents: BookEvent[]) => {
	for (const bookEvent of bookEvents) await playBookEvent(bookEvent, { bookEvents });
};

// ── idle win replay ─────────────────────────────────────────────────────────
// Once the round is over the base board sits still until the next spin; its
// lines are drawn again on a loop so a player who looked away can see what paid.
const REPLAY_GAP_MS = 1600;
/** one replay show: the cells light, hit and act again in line order while the spark runs the lines */
const REPLAY_SHOW_MS = 1100;
let replayToken = 0;

const endReplayShow = () => {
	fx.lines = null;
	if (winReplay.active) {
		stateGame.winLit = null;
		restWinCells();
		winReplay.active = false;
		winReplay.lastShowEnd = performance.now();
	}
};

export const stopWinLineReplay = () => {
	replayToken += 1;
	endReplayShow();
	winReplay.nextShowAt = Infinity;
};

const runWinLineReplay = async () => {
	const wins = getLastWinLines();
	if (wins.length === 0) return;
	const positions = wins.flatMap((w) => w.positions);
	const token = replayToken;
	while (token === replayToken) {
		winReplay.nextShowAt = performance.now() + REPLAY_GAP_MS;
		await waitForTimeout(REPLAY_GAP_MS);
		if (token !== replayToken) return;
		winReplay.active = true;
		stateGame.winLit = _.uniq(positions.map((p) => cellKey(p.reel, p.row)));
		animateWinCells(positions);
		if (wins.length)
			fx.lines = {
				start: performance.now(),
				wins: wins.map((w) => ({
					lineIndex: w.meta.lineIndex!,
					symbol: w.symbol,
					kind: w.kind,
					win: w.win,
					multiplier: w.meta.multiplier ?? 1,
					positions: w.positions,
				})),
			};
		await waitForTimeout(REPLAY_SHOW_MS);
		if (token !== replayToken) return;
		endReplayShow();
	}
};

export const playBet = async (bet: Bet) => {
	stopWinLineReplay();
	clearLastWinLines();
	stateBet.winBookEventAmount = 0;
	await playBookEvents(bet.state);
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
	void runWinLineReplay();
};

// ── resuming a round ────────────────────────────────────────────────────────
const SNAPSHOT_TYPES = [
	'freeSpinTrigger',
	'reveal',
	'setTotalWin',
	'freeSpinRetrigger',
	'reelIn',
	'updateFreeSpin',
	'levelUp',
	'bonusRespins',
	'seatDrop',
	'champagneTower',
	'boothCollect',
];

export const convertTorResumableBet = (betToResume: Bet) => {
	// 12-18 Tan Lines self-check: a round handed back without `event` (none recorded yet) gave NaN here, every event
	// failed both filters and the resumed round paid out without being shown. No usable index = play it from the start.
	const recorded = Number(betToResume.event ?? 0);
	const resumingIndex = Number.isFinite(recorded) && recorded > 0 ? recorded : 0;
	const before = betToResume.state.filter((_e, i) => i < resumingIndex);
	const after = betToResume.state.filter((_e, i) => i >= resumingIndex);
	const snapshot: BookEventOfType<'createBonusSnapshot'> = {
		index: 0,
		type: 'createBonusSnapshot',
		bookEvents: before.filter((e) => SNAPSHOT_TYPES.includes(e.type)),
	};
	return { ...betToResume, state: [snapshot, ...after] };
};

export const getSymbolX = (reelIndex: number) => SYMBOL_SIZE * (reelIndex + REEL_PADDING);
