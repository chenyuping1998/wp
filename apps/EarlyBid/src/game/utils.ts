import { stateBet } from 'state-shared';
import { createPlayBookUtils } from 'utils-book';
import { createGetEmptyPaddedBoard } from 'utils-slots';

import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS, symbolInfoOf } from './constants';
import { eventEmitter } from './eventEmitter';
import type { Bet, BookEvent, BookEventOfType } from './typesBookEvent';
import { bookEventHandlerMap } from './bookEventHandlerMap';
import { stateXstateDerived } from './stateXstate';
import { stateGame } from './stateGame.svelte';
import { applyEvent, emptyView, foldEvents } from './roundView';
import { ROUND } from './showTiming';
import { wait } from './showClock';
import { checkTable, noteEvent } from './tableCheck';
import type { RawSymbol, SymbolState } from './types';

export const { getEmptyBoard } = createGetEmptyPaddedBoard({ reelsDimensions: BOARD_DIMENSIONS });

// ── every handler goes through here ──────────────────────────────────────────────────────────────────────────────
//
//   1. the table moves on by one event BEFORE the handler runs: `stateGame.before` is the table it starts from,
//      `stateGame.view` the one it has to leave on the screen (game/roundView.ts);
//   2. with ?hmdebug=1 the screen is compared with the book when it is done (game/tableCheck.ts);
//   3. `window.__HM_TRACE__ = []` records when each handler was entered and left. A row on entry AND on exit: a handler
//      that never returns names itself by the missing exit.
type TraceRow = { i: number; type: string; phase: 'enter' | 'exit'; t: number; ms?: number };
let traceSeq = 0;
const onTable = Object.fromEntries(
	Object.entries(bookEventHandlerMap).map(([type, handler]) => [
		type,
		async (bookEvent: BookEvent, context: unknown) => {
			const trace = (globalThis as { __HM_TRACE__?: TraceRow[] }).__HM_TRACE__;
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
) as unknown as typeof bookEventHandlerMap;

export const { playBookEvent, playBookEvents } = createPlayBookUtils({ bookEventHandlerMap: onTable });

export const playBet = async (bet: Bet) => {
	stateBet.winBookEventAmount = 0;
	stateGame.view = emptyView();
	await playBookEvents(bet.state);
	// Only autoplay waits before the next spin; a player at the button sets their own pace.
	if (stateXstateDerived.isAutoBetting()) await wait(stateBet.winBookEventAmount > 0 ? ROUND.gapWin : ROUND.gapNoWin);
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

// other utils
export const getSymbolX = (reelIndex: number) => SYMBOL_SIZE * (reelIndex + REEL_PADDING);
export const getSymbolY = (symbolIndexOfBoard: number) => (symbolIndexOfBoard + 0.5) * SYMBOL_SIZE;

export const getSymbolInfo = ({ rawSymbol, state }: { rawSymbol: RawSymbol; state: SymbolState }) =>
	symbolInfoOf(rawSymbol)[state === 'explosion' ? 'win' : state];
