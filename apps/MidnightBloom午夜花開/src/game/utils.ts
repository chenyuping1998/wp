import { stateBet } from 'state-shared';
import { createPlayBookUtils } from 'utils-book';
import { createGetEmptyPaddedBoard } from 'utils-slots';

import { waitForTimeout } from 'utils-shared/wait';

import { SYMBOL_SIZE, REEL_PADDING, SYMBOL_INFO_MAP, BOARD_DIMENSIONS } from './constants';
import { eventEmitter } from './eventEmitter';
import type { Bet, BookEvent, BookEventOfType } from './typesBookEvent';
import { bookEventHandlerMap, getLastWinLines, clearLastWinLines } from './bookEventHandlerMap';
import type { RawSymbol, SymbolState } from './types';
import { stateGame } from './stateGame.svelte';

// general utils
export const { getEmptyBoard } = createGetEmptyPaddedBoard({ reelsDimensions: BOARD_DIMENSIONS });
export const { playBookEvent, playBookEvents } = createPlayBookUtils({ bookEventHandlerMap });

// ── idle win-line replay ────────────────────────────────────────────────────
// Once the round is over the board sits still until the player spins again, and
// the win lines have long since been cleared. Anyone who glanced away during the
// volley has no way to see what paid. While idle the round's lines are drawn
// again on a loop, with a real gap between passes so it reads as a repeat rather
// than a stutter.
//
// This drives the existing winLinesShow/Hide events rather than a private replay
// path, so everything that already reacts to them — the symbol win animations
// and the line drawing — comes along for free. The round's
// sounds are fired by the winInfo handler, not by winLinesShow, so replaying does
// not re-trigger them.
const REPLAY_GAP_MS = 1600;

// Incremented to cancel: a loop only continues while it still holds the current
// token, so starting a spin invalidates any pass already in flight.
let replayToken = 0;

// Exported because the round does not start at playBet. The actor plays a
// pre-spin FIRST, and in non-turbo that runs long enough for a replay pass to
// fire on top of reels that are already moving — the previous round's win
// presentation drawn over the next round's spin. boardWinAnimCancel hides what
// is on screen but cannot stop the loop, which simply waits its gap and shows
// the lines again. The loop has to be cancelled where the round begins.
export const stopWinLineReplay = () => {
	replayToken += 1;
	eventEmitter.broadcast({ type: 'winLinesHide' });
};

// How many single lines take a turn before the cycle starts over.
const REPLAY_SOLO_LINES = 8;
const REPLAY_SOLO_GAP_MS = 320;

const runWinLineReplay = async () => {
	const wins = getLastWinLines();
	if (wins.length === 0) return;
	const token = replayToken;
	// First every line together, then each line on its own with its own amount,
	// then round again. One line at a time is how a player actually reads what
	// paid; all of them at once only says that something did.
	const passes = wins.length > 1 ? [wins, ...wins.slice(0, REPLAY_SOLO_LINES).map((win) => [win])] : [wins];
	for (let pass = 0; ; pass = (pass + 1) % passes.length) {
		await waitForTimeout(pass === 0 ? REPLAY_GAP_MS : REPLAY_SOLO_GAP_MS);
		if (token !== replayToken) return;
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: passes[pass], fast: true });
		if (token !== replayToken) return;
		eventEmitter.broadcast({ type: 'winLinesHide' });
	}
};

// How often a triggering round lights his visor before the scatters land. See
// the tease's own note in Mascot.svelte for why this is not 1.
const GOGGLE_TEASE_CHANCE = 0.5;

export const playBet = async (bet: Bet) => {
	stopWinLineReplay();
	// Read the book BEFORE playing it. This is the one moment the client knows
	// the outcome and the reels have not moved yet, which is what makes a tease
	// possible at all; a frame later the reveal is already running.
	//
	// Base bets only. A bought round already told the player where it is going,
	// so a tell there is telling them something they paid to know.
	const isBaseBet = stateBet.activeBetModeKey.toUpperCase() === 'BASE';
	const willTrigger = bet.state.some((bookEvent) => bookEvent?.type === 'freeSpinTrigger');
	if (isBaseBet && willTrigger && Math.random() < GOGGLE_TEASE_CHANCE) {
		eventEmitter.broadcast({ type: 'mascotGoggleTease' });
	}
	clearLastWinLines();
	stateBet.winBookEventAmount = 0;
	await playBookEvents(bet.state);
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
	// detached: the spin button must become live now, not after the first pass
	void runWinLineReplay();
};

// resume bet
// NOTE: no 'updateGlobalMult' — GoBananas' math never emits it and the handler
// was removed, so replaying one on resume would hit an undefined handler
const BOOK_EVENT_TYPES_TO_RESERVE_FOR_SNAPSHOT = [
	'freeSpinTrigger',
	'updateFreeSpin',
	'setTotalWin',
	'vineGrowth',
	'stickyWilds',
	'potionDrop',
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
		bookEvents: bookEventsBeforeResume.flatMap((bookEvent): BookEvent[] => {
			const snapshot = BOOK_EVENT_TYPES_TO_RESERVE_FOR_SNAPSHOT.includes(bookEvent.type) ? [bookEvent] : [];
			// The RGS cursor refers to the packed book's indices. Restore the counter in the snapshot
			// while leaving the remaining events and their indices untouched.
			if ((bookEvent.type === 'reveal' || bookEvent.type === 'vineGrowth') && bookEvent.freeSpin) {
				snapshot.unshift({ index: bookEvent.index, type: 'updateFreeSpin', ...bookEvent.freeSpin });
			}
			return snapshot;
		}),
	};

	const stateToResume = [bookEventToCreateSnapshot, ...bookEventsAfterResume];

	return { ...betToResume, state: stateToResume };
};

// other utils
export const getSymbolX = (reelIndex: number) => SYMBOL_SIZE * (reelIndex + REEL_PADDING);
export const getSymbolY = (symbolIndexOfBoard: number) => (symbolIndexOfBoard + 0.5) * SYMBOL_SIZE;

export const getSymbolInfo = ({
	rawSymbol,
	state,
}: {
	rawSymbol: RawSymbol;
	state: SymbolState;
}) => {
	const info = SYMBOL_INFO_MAP[rawSymbol.name][state];
	// 12-20: the Wild is the chosen hostess's medallion (Vesper's is the default art)
	if (rawSymbol.name === 'W' && stateGame.hostess === 'isolde') return { ...info, assetKey: 'gbWIsolde' };
	return info;
};
