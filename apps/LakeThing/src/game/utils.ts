import { stateBet, stateBetDerived } from 'state-shared';
import { createPlayBookUtils, type BookEventHandlerMap } from 'utils-book';

import { SYMBOL_SIZE, symbolInfoOf } from './constants';
import { eventEmitter } from './eventEmitter';
import type { Bet, BookEvent, BookEventContext, BookEventOfType } from './typesBookEvent';
import { bookEventHandlerMap } from './bookEventHandlerMap';
import { stateGame } from './stateGame.svelte';
import { settled } from './restClock';
import { applyEvent, emptyView, foldEvents } from './roundView';
import { OFTEN_MODES } from './showTiming';
import { bannerOf } from './sounds';
import { checkTable, noteEvent } from './tableCheck.svelte';
import type { RawSymbol, SymbolState } from './types';

// ── every handler goes through here ──────────────────────────────────────────────────────────────────────────────
//
//   0. a board that has just been dealt lies still for a moment before anything reacts to it (game/restClock.ts). Only the gap that is
//      looked into again does not wait: it lies open for everybody from the landing of the last reel on;
//   1. the table moves on by one event BEFORE the handler runs: `stateGame.before` is the table it starts from,
//      `stateGame.view` the one it has to leave on the screen (game/roundView.ts);
//   2. with ?lakedebug=1 the screen is compared with the book when it is done (game/tableCheck.ts);
//   3. `window.__LAKE_TRACE__ = []` records when each handler was entered and left. A row on entry AND on exit: a handler
//      that never returns names itself by the missing exit.
type TraceRow = { i: number; type: string; phase: 'enter' | 'exit'; t: number; ms?: number };
let traceSeq = 0;
const onTable = Object.fromEntries(
	Object.entries(bookEventHandlerMap).map(([type, handler]) => [
		type,
		async (bookEvent: BookEvent, context: unknown) => {
			if (type !== 'lakeStir') await settled();
			const trace = (globalThis as { __LAKE_TRACE__?: TraceRow[] }).__LAKE_TRACE__;
			const i = traceSeq++;
			const t0 = performance.now();
			trace?.push({ i, type, phase: 'enter', t: Math.round(t0) });
			stateGame.before = stateGame.view;
			stateGame.view = applyEvent(stateGame.view, bookEvent);
			noteEvent(type);
			try {
				await (handler as (event: BookEvent, context: unknown) => Promise<void>)(bookEvent, context);
				checkTable(type);
			} finally {
				const t1 = performance.now();
				trace?.push({ i, type, phase: 'exit', t: Math.round(t1), ms: Math.round(t1 - t0) });
			}
		},
	]),
) as BookEventHandlerMap<BookEvent, BookEventContext>;

export const { playBookEvent, playBookEvents } = createPlayBookUtils({ bookEventHandlerMap: onTable });

export const playBet = async (bet: Bet) => {
	stateBet.winBookEventAmount = 0;
	stateGame.view = emptyView();
	// a round that is resumed or replayed has it set before it begins (ResumeBet.svelte), a bought one keeps it to its end
	const last = stateGame.mode;
	stateGame.mode = `${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase();
	stateGame.hand = OFTEN_MODES.includes(stateGame.mode) && stateBetDerived.hasAutoBetCounter() ? (stateGame.mode === last ? stateGame.hand : 0) + 1 : 0;
	// seconds before the first banner: long enough to have its fanfares decoded
	const level = bannerOf(bet.state);
	if (level) eventEmitter.broadcast({ type: 'soundFanfares', level });
	await playBookEvents(bet.state);
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
};

/**
 * A round to be finished: everything before the recorded event becomes one snapshot of the table, the rest is played.
 *
 * 12-18 self-check: a round handed back without `event` (none recorded yet) gave NaN here, every event failed both filters
 * and the resumed round paid out without being shown. No usable index = play it from the start.
 */
export const convertTorResumableBet = (betToResume: Bet): Bet => {
	const recorded = Number(betToResume.event ?? 0);
	const resumingIndex = Number.isFinite(recorded) && recorded > 0 ? recorded : 0;
	const before = betToResume.state.filter((_, place) => place < resumingIndex);
	const after = betToResume.state.filter((_, place) => place >= resumingIndex);
	const snapshot: BookEventOfType<'createBonusSnapshot'> = { index: 0, type: 'createBonusSnapshot', view: foldEvents(before) };
	return { ...betToResume, state: [snapshot, ...after] };
};

/** centre of a cell in the board's own units (constants.ts SYMBOL_SIZE) */
export const getSymbolX = (reel: number) => SYMBOL_SIZE * (reel + 0.5);
export const getSymbolY = (row: number) => SYMBOL_SIZE * (row + 0.5);

export const getSymbolInfo = ({ rawSymbol, state }: { rawSymbol: RawSymbol; state: SymbolState }) => symbolInfoOf(rawSymbol)[state === 'explosion' ? 'static' : state];
