import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents, recordBookEvent } from 'utils-book';

import config from '../config';
import { INITIAL_BOARD } from '../constants';
import { eventEmitter } from '../eventEmitter';
import { dimGap, lakeShow, LEAN, leanTo, lightGap, rockBack, setSeat, writeLine } from '../lakeShow.svelte';
import { boardDealt, boardLanded, holdFor, rested } from '../restClock';
import { CAP_AMOUNT, isQuiet, REELS, underCap } from '../roundView';
import { chainBeat, hurry, seconds, waitSeconds } from '../showClock';
import { BANNER_COVERS, CLEAR, GAP, LAST_REEL, lastReelWaits, RISE, ROUND, TEASE } from '../showTiming';
import { nowTime } from '../showTime.svelte';
import { chainCue, riseCue, scatterCue } from '../sounds';
import { board, cast, stateGame } from '../stateGame.svelte';
import { noteShown } from '../tableCheck.svelte';
import { letWinnersGo } from '../winLeaving.svelte';
import type { HandlersOf } from '../typesBookEvent';
import type { Position, RawSymbol } from '../types';
import { banner, clearMarks, endLoop, loop, music, musicOf, setPage, showBanner, showWin, sound } from './common';

/**
 * The board and the money. A handler reads the table, never the list: `stateGame.before` is the table it starts from and
 * `stateGame.view` the one it has to leave on the screen (game/roundView.ts, moved on by the wrapper in game/utils.ts).
 */
type BoardEvent = 'reveal' | 'winInfo' | 'updateTumbleWin' | 'tumbleBoard' | 'setWin' | 'setTotalWin' | 'wincap' | 'finalWin' | 'createBonusSnapshot';

let groupId = 0;

/** the seat over a reel shows what the book has for it now, once the reel has landed: something goes up, or its number changes. LEAVE IT
 *  UP: what has no part in this spin steps back now, and not before */
const seatNow = (reel: number) => {
	const { view, before } = stateGame;
	const brought = view.lake[reel] > 0 && view.lake[reel] !== before.lake[reel];
	const late = setSeat(reel, view.lake[reel], { quiet: isQuiet(view, reel), brought });
	if (brought) sound(view.feature === 'big' ? 'big_grow' : riseCue(reel), { delay: late });
};

/**
 * Seconds every reel is held back because two scatters are down and it could bring the third (or the fourth: that is the
 * other feature). `anticipation` counts the reels after the second scatter and goes by nothing else, so a reel is waited for
 * as long whether it brings one or not.
 */
export const teaseHolds = (anticipation: readonly number[]) => {
	let sum = 0;
	return anticipation.map((step) => (sum += step === 0 ? 0 : seconds(step <= 2 ? TEASE.hold : TEASE.holdMore)));
};

const LAST = REELS - 1;
/** the last reel is held back for the five open ones before it as well: for the longer of the two, not for one after the other */
export const lastHeld = (held: readonly number[], waits: boolean) => (waits ? [...held.slice(0, LAST), Math.max(held[LAST], held[LAST - 1] + seconds(LAST_REEL.hold))] : held);
/** the wait for the last reel, from the moment the fifth one stands: its outline on the wall is lit and the cabinet leans over, as
 *  it is with a gap. Nobody here is told what comes. `teased`: the scatters' wait is heard already */
const holdBreath = (teased: boolean) => {
	lightGap(LAST);
	leanTo(LAST, { by: LEAN.hold, over: seconds(GAP.lean) });
	cast('lean');
	if (!teased) loop('lake_hold_loop', 0.05);
};
/** the last reel has landed, and everybody can see it: something has come up over it, or nothing. Nothing waits for this */
const letGo = (came: boolean) => {
	dimGap(LAST, !came);
	if (came) leanTo(null, { over: seconds(RISE.up) });
	else rockBack();
	endLoop('lake_hold_loop', 0.05);
	cast(came ? 'join' : 'miss');
	if (!came) sound('lake_miss');
};

export const boardHandlers: HandlersOf<BoardEvent> = {
	reveal: async (bookEvent, { bookEvents }) => {
		if (checkIsMultipleRevealEvents({ bookEvents })) recordBookEvent({ bookEvent });
		eventEmitter.broadcast({ type: 'stopButtonEnable' });
		hurry(false);
		Object.assign(banner, { seen: false, counted: false, stools: false });
		clearMarks();
		// a replay that is played again comes here with the last round's numbers still up
		lakeShow.over = false;
		if (stateGame.view.feature === 'none') lakeShow.sixSeen = false;
		writeLine(null);
		stateGame.clearing = 0;
		stateGame.fresh = false;
		stateGame.gameType = bookEvent.gameType;
		cast('ready');
		// the track that belongs here; it is running already unless something has stopped it
		music(musicOf(stateGame.view));
		const { anticipation } = bookEvent;
		// by the five before it, as they will lie there, by itself as it was before this deal, and by the mode that is played
		const waits = lastReelWaits(bookEvent.lake.slice(0, LAST), stateGame.before.lake[LAST] > 0, stateGame.mode);
		let scatters = 0;
		await board.deal(bookEvent.board, {
			held: lastHeld(teaseHolds(anticipation), waits),
			onReel: (reel) => {
				seatNow(reel);
				const here = bookEvent.board[reel].filter(({ name }) => name === 'S').length;
				if (here) {
					sound(scatterCue((scatters += here)));
					cast('spot');
				}
				// the next reel is one that is waited for: it is lit until it has landed
				stateGame.teased = anticipation[reel + 1] || (waits && reel === LAST - 1) ? reel + 1 : null;
				if (anticipation[reel + 1] === 1) {
					loop('tease_loop');
					cast('lean');
				}
				if (waits && reel === LAST - 1) holdBreath(anticipation[LAST] > 0);
				if (waits && reel === LAST) letGo(stateGame.view.lake[LAST] > 0);
			},
		});
		boardDealt();
		stateGame.teased = null;
		if (anticipation.some(Boolean)) {
			endLoop('tease_loop', 0.1);
			if (scatters < config.feature.scatters.hold) sound('tease_miss');
		}
		// it lies still for a moment now: whatever comes next asks for that, if it has to (game/restClock.ts)
		cast('settle');
	},

	/** the symbols that win light up together and each group says what it pays */
	winInfo: async (bookEvent) => {
		stateGame.clearing += 1;
		const light = chainBeat(stateGame.clearing, stateGame.fresh)(CLEAR.light);
		stateGame.fresh = false;
		stateGame.currentWinTotal = bookEvent.totalWin;
		const cells = uniqueCells(bookEvent.wins.flatMap((win) => win.positions));
		// no group says more than what is left under the cap
		const { before } = stateGame;
		const amounts = underCap(bookEvent.wins.map((win) => win.win), CAP_AMOUNT - before.total - before.tumble);
		const at = nowTime() + light * 0.2;
		stateGame.groups = bookEvent.wins.map((win, n) => ({ id: groupId++, symbol: win.symbol, amount: amounts[n], cells: win.positions, at }));
		amounts.forEach((amount) => amount && noteShown('group', amount));

		stateGame.lightMs = light * 1000;
		sound(chainCue(stateGame.clearing));
		if (bookEvent.totalWin >= 1000) sound('win_large');
		else if (bookEvent.totalWin >= 500) sound('win_mid');
		eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: cells });
		await waitSeconds(light);
	},

	/** WIN takes in what has just been shown: a clearing's groups, or what the wall has paid */
	updateTumbleWin: async (bookEvent) => {
		showWin(stateGame.view.total + bookEvent.amount);
	},

	tumbleBoard: async (bookEvent) => {
		const beatOf = chainBeat(stateGame.clearing);
		letWinnersGo(bookEvent.explodingSymbols);
		clearMarks();
		// a round that is resumed right here has them still standing
		board.clear(bookEvent.explodingSymbols);
		await board.tumble(bookEvent.newSymbols, beatOf, { onReel: seatNow });
		boardLanded();
		await waitSeconds(beatOf(CLEAR.reread));
	},

	/** sent only by a spin that has won. After the cap the banner has been and gone */
	setWin: async (bookEvent) => {
		showWin(stateGame.view.total + bookEvent.amount);
		if (stateGame.view.capped) return;
		banner.seen = await showBanner(bookEvent.amount, bookEvent.winLevel);
		// a win without a banner: from five bets on it is worth a cheer
		if (!banner.seen) cast(bookEvent.amount >= 500 ? 'cheerS' : 'nod');
	},

	/** the cap. It comes before setWin, and it is the only MAX WIN banner there is */
	wincap: async (bookEvent) => {
		showWin(bookEvent.amount);
		const seen = showBanner(bookEvent.amount, 5);
		await waitSeconds(BANNER_COVERS * 2);
		clearMarks();
		banner.seen = await seen;
	},

	setTotalWin: async (bookEvent) => {
		const paid = bookEvent.amount > stateGame.before.total;
		showWin(bookEvent.amount);
		// how long it stands is waited for with everything else a finished round has to wait for, not on top of it
		if (paid && !banner.seen) holdFor(seconds(banner.stools && stateGame.clearing === 0 ? ROUND.stoolHold : ROUND.winHold));
		cast('settle');
		// a free spin is finished: its board stays up as long as every other one, whether it has won or not
		stateGame.fresh = false;
		if (stateGame.view.feature !== 'none' && !banner.seen) await rested();
	},

	/** the round is over; whatever a broken feature may have left is put away here */
	finalWin: async () => {
		if (stateGame.view.feature === 'none' && stateGame.scene !== 'mg') {
			clearMarks();
			setPage(stateGame.view);
		}
	},

	/** a resumed round: the whole table at once, no show (game/utils.ts convertTorResumableBet) */
	createBonusSnapshot: async ({ view }) => {
		clearMarks();
		setPage(view);
		board.settle((view.board as RawSymbol[][] | null) ?? INITIAL_BOARD);
		stateBet.winBookEventAmount = view.total + view.tumble;
	},
};

const uniqueCells = (cells: Position[]) => [...new Map(cells.map((cell) => [`${cell.reel},${cell.row}`, cell])).values()];
