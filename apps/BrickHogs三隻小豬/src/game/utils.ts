import _ from 'lodash';
import { stateBet } from 'state-shared';
import { createPlayBookUtils } from 'utils-book';
import { createGetEmptyPaddedBoard } from 'utils-slots';

import { waitForTimeout } from 'utils-shared/wait';

import { SYMBOL_WIDTH, SYMBOL_HEIGHT, REEL_PADDING, BOARD_DIMENSIONS, symbolInfoOf } from './constants';
import { eventEmitter } from './eventEmitter';
import { winReplay } from './winReplayClock';
import type { Bet, BookEventOfType } from './typesBookEvent';
import { bookEventHandlerMap, getLastWinLines, getLastWinTotal, clearLastWinLines } from './bookEventHandlerMap';
import { stateXstateDerived } from './stateXstate';
import { REF_TIMING } from './refTiming';
import type { RawSymbol, SymbolState } from './types';

// general utils
export const { getEmptyBoard } = createGetEmptyPaddedBoard({ reelsDimensions: BOARD_DIMENSIONS });

type TraceRow = { i: number; type: string; phase: 'enter' | 'exit'; t: number; ms?: number };
let traceSeq = 0;
const traced = Object.fromEntries(
	Object.entries(bookEventHandlerMap).map(([type, handler]) => [
		type,
		async (...args: unknown[]) => {
			const trace = (globalThis as { __HM_TRACE__?: TraceRow[] }).__HM_TRACE__;
			if (!trace) return (handler as (...a: unknown[]) => unknown)(...args);
			const i = traceSeq++;
			const t0 = performance.now();
			trace.push({ i, type, phase: 'enter', t: Math.round(t0) });
			try {
				return await (handler as (...a: unknown[]) => Promise<unknown>)(...args);
			} finally {
				const t1 = performance.now();
				trace.push({ i, type, phase: 'exit', t: Math.round(t1), ms: Math.round(t1 - t0) });
			}
		},
	]),
) as typeof bookEventHandlerMap;

export const { playBookEvent, playBookEvents } = createPlayBookUtils({
	bookEventHandlerMap: traced,
});

const REPLAY_GAP_MS = 1600;

let replayToken = 0;

export const stopWinLineReplay = () => {
	replayToken += 1;
	winReplay.nextShowAt = Infinity;
	eventEmitter.broadcast({ type: 'winLinesHide' });
};

const runWinLineReplay = async () => {
	const wins = getLastWinLines();
	if (wins.length === 0) return;
	const total = getLastWinTotal();
	const token = replayToken;
	// eslint-disable-next-line no-constant-condition
	while (true) {
		winReplay.nextShowAt = performance.now() + REPLAY_GAP_MS;
		await waitForTimeout(REPLAY_GAP_MS);
		if (token !== replayToken) return;
		// Only the board on screen: anything that changed the board since (a
		// reveal, a feature's end) cleared the list, and the loop stops (H14).
		if (getLastWinLines() !== wins) {
			winReplay.nextShowAt = Infinity;
			return;
		}
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins, total, replay: true });
		if (token !== replayToken) return;
		eventEmitter.broadcast({ type: 'winLinesHide' });
	}
};

export const playBet = async (bet: Bet) => {
	stopWinLineReplay();
	clearLastWinLines();
	stateBet.winBookEventAmount = 0;
	await playBookEvents(bet.state);
	// The reference's round delay before the next autoplay spin (HasWinRoundDelay
	// / NotWinRoundDelay): 0.4 s normal, 0.28 / 0.5 s in turbo (no-win raised from the reference's 0
	// so the board can be read, 2026-11-15). A manual player
	// sets their own pace, so only autoplay waits.
	if (stateXstateDerived.isAutoBetting()) {
		const delay = REF_TIMING.roundDelay[stateBet.winBookEventAmount > 0 ? 'hasWin' : 'noWin'];
		const seconds = stateBet.isTurbo ? delay.turbo : delay.normal;
		if (seconds > 0) await waitForTimeout(seconds * 1000);
	}
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
	// detached: the spin button must become live now, not after the first pass
	void runWinLineReplay();
};

// resume bet: what createBonusSnapshot needs to rebuild a free game in progress
const BOOK_EVENT_TYPES_TO_RESERVE_FOR_SNAPSHOT = [
	'freeSpinTrigger',
	'updateFreeSpin',
	'reveal',
	'houseBuild',
	'wolfBlow',
	'setTotalWin',
];

export const convertTorResumableBet = (betToResume: Bet) => {
	const resumingIndex = Number(betToResume.event);
	const bookEventsBeforeResume = betToResume.state.filter(
		(_, eventIndex) => eventIndex < resumingIndex,
	);
	const bookEventsAfterResume = betToResume.state.filter(
		(_, eventIndex) => eventIndex >= resumingIndex,
	);

	const bookEventToCreateSnapshot: BookEventOfType<'createBonusSnapshot'> = {
		index: 0,
		type: 'createBonusSnapshot',
		bookEvents: bookEventsBeforeResume.filter((bookEvent) =>
			BOOK_EVENT_TYPES_TO_RESERVE_FOR_SNAPSHOT.includes(bookEvent.type),
		),
	};

	const stateToResume = [bookEventToCreateSnapshot, ...bookEventsAfterResume];

	return { ...betToResume, state: stateToResume };
};

// other utils
export const getSymbolX = (reelIndex: number) => SYMBOL_WIDTH * (reelIndex + REEL_PADDING);
/** y of a cell centre from its padded row index (row 1 = first visible row) */
export const getSymbolY = (symbolIndexOfBoard: number) => (symbolIndexOfBoard - 0.5) * SYMBOL_HEIGHT;

export const getSymbolInfo = ({
	rawSymbol,
	state,
}: {
	rawSymbol: RawSymbol;
	state: SymbolState;
}) => {
	const info = symbolInfoOf(rawSymbol);
	return info[state === 'explosion' ? 'win' : state];
};
