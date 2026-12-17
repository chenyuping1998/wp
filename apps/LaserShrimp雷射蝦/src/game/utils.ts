import { stateBet } from 'state-shared';
import { createPlayBookUtils } from 'utils-book';
import { createGetEmptyPaddedBoard } from 'utils-slots';

import { waitForTimeout } from 'utils-shared/wait';

import { SYMBOL_SIZE, CELL_W, REEL_PADDING, BOARD_DIMENSIONS, ROUND_END_HOLD_MS, ROUND_END_HOLD_MS_FAST, ROUND_END_HOLD_MS_TURBO2 } from './constants';
import { animationTier } from './animationTier';
import { eventEmitter } from './eventEmitter';
import type { Bet, BookEvent, BookEventOfType } from './typesBookEvent';
import { bookEventHandlerMap } from './bookEventHandlerMap';
import { installErrorLogging } from './errorLog';
import type { Position } from './types';

export const { getEmptyBoard } = createGetEmptyPaddedBoard({ reelsDimensions: BOARD_DIMENSIONS });

installErrorLogging();

// Feature panels wait for the player; the stall warning covers the rest.
const interactiveEvents = new Set(['freeSpinTrigger', 'freeSpinRetrigger', 'freeSpinEnd']);
const STALL_WARN_MS = 15000;

// Same handlers, but a throw names its event before it propagates: the round is
// one await chain, and an anonymous rejection deep inside it reads as a freeze.
const tracedBookEventHandlerMap = Object.fromEntries(
	Object.entries(bookEventHandlerMap).map(([type, handler]) => [
		type,
		async (bookEvent: BookEvent, context: unknown) => {
			const stall = interactiveEvents.has(type)
				? undefined
				: setTimeout(
						() => console.error(`[LaserShrimp] book event "${type}" still running after ${STALL_WARN_MS}ms`, bookEvent),
						STALL_WARN_MS,
					);
			try {
				return await (handler as (a: unknown, b: unknown) => Promise<unknown>)(bookEvent, context);
			} catch (error) {
				console.error(`[LaserShrimp] book event "${type}" failed`, { bookEvent, error });
				throw error;
			} finally {
				clearTimeout(stall);
			}
		},
	]),
) as typeof bookEventHandlerMap;

export const { playBookEvent, playBookEvents } = createPlayBookUtils({ bookEventHandlerMap: tracedBookEventHandlerMap });

export const playBet = async (bet: Bet) => {
	stateBet.winBookEventAmount = 0;
	try {
		await playBookEvents(bet.state);
	} catch (error) {
		// Hand the spin button back whatever happened.
		console.error('[LaserShrimp] round aborted', error);
	}
	const tier = animationTier();
	await waitForTimeout(tier === 2 ? ROUND_END_HOLD_MS_TURBO2 : tier === 1 ? ROUND_END_HOLD_MS_FAST : ROUND_END_HOLD_MS);
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
};

// Resume mid-feature: everything before the resume point is folded into one
// snapshot event that restores state without animation or payment.
export const convertTorResumableBet = (betToResume: Bet) => {
	const resumingIndex = Number(betToResume.event);
	const before = betToResume.state.filter((_, eventIndex) => eventIndex < resumingIndex);
	const after = betToResume.state.filter((_, eventIndex) => eventIndex >= resumingIndex);
	const snapshot: BookEventOfType<'createBonusSnapshot'> = { index: 0, type: 'createBonusSnapshot', bookEvents: before };
	return { ...betToResume, state: [snapshot, ...after] };
};

// Board coordinates. Rows are padded-board rows (visible rows are 1..4).
export const getSymbolX = (reelIndex: number) => CELL_W * (reelIndex + REEL_PADDING);
export const getSymbolY = (row: number) => (row - 1 + 0.5) * SYMBOL_SIZE;
export const cellCenter = ({ reel, row }: Position) => ({ x: getSymbolX(reel), y: getSymbolY(row) });
