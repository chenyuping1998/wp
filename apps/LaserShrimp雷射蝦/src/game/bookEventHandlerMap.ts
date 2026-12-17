import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { eventEmitter } from './eventEmitter';
import { stateGame, stateGameDerived, cellKey, setLandingBoard } from './stateGame.svelte';
import { winLevelMap, type WinLevel } from './winLevelMap';
import { featureTotal } from './featureTotal';
import { firstShotStyle } from './shotActing';
import type { BookEvent, BookEventContext, BookEventOfType, LaserShot } from './typesBookEvent';
import type { RawSymbol } from './types';
import config from './config';

const updateCounter = (current: number, total: number) => {
	stateUi.freeSpinCounterShow = true;
	stateUi.freeSpinCounterCurrent = current;
	stateUi.freeSpinCounterTotal = total;
	eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
	eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current, total });
};

// Locked Wilds arrive on the reveal board; collect them so the multiplier
// badges and the lock frames are up the moment the reels land.
const locksOf = (board: RawSymbol[][]) => {
	const locks: Record<string, number> = {};
	board.forEach((column, reel) =>
		column.forEach((symbol, row) => {
			if (symbol.locked) locks[cellKey({ reel, row })] = symbol.multiplier ?? 4;
		}),
	);
	return locks;
};

// A laser hit, applied to the board the moment its beam lands: the cell's
// multiplier steps up, and from the second hit on the symbol is a Wild.
export const applyShot = (shot: LaserShot) => {
	const key = cellKey(shot);
	stateGame.cellFactors = { ...stateGame.cellFactors, [key]: shot.multiplier };
	const reelSymbol = stateGame.board[shot.reel]?.reelState.symbols[shot.row];
	if (reelSymbol && shot.symbol === 'W') {
		reelSymbol.rawSymbol = { name: 'W', wild: true, multiplier: shot.multiplier, locked: shot.locked || undefined };
	}
	if (shot.locked || shot.released) {
		const locks = { ...stateGame.locks };
		if (shot.released) {
			delete locks[cellKey(shot.released)];
			const previous = stateGame.board[shot.released.reel]?.reelState.symbols[shot.released.row];
			if (previous) previous.rawSymbol = { ...previous.rawSymbol, locked: undefined };
		}
		if (shot.locked) locks[key] = shot.multiplier;
		stateGame.locks = locks;
	}
};

const resetSpin = (gameType: BookEventOfType<'reveal'>['gameType'], board: RawSymbol[][]) => {
	stateGame.gameType = gameType;
	stateGame.spinWin = 0;
	stateGame.spinWinOnCard = false;
	stateGame.landedBeacons = [];
	stateGame.ammoLog = [];
	for (const reel of stateGame.board) reel.reelState.anticipating = false;
	stateGame.shotPose = null;
	stateGame.flightKey = null;
	stateGame.locks = gameType === 'freegame' ? locksOf(board) : {};
	stateGame.cellFactors = { ...stateGame.locks };
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (e: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		if (checkIsMultipleRevealEvents({ bookEvents })) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent: e });
		}
		resetSpin(e.gameType, e.board);
		const upcoming = bookEvents.slice(bookEvents.indexOf(e) + 1);
		const nextReveal = upcoming.findIndex((event) => event.type === 'reveal');
		const thisSpin = nextReveal < 0 ? upcoming : upcoming.slice(0, nextReveal);
		setLandingBoard(e.board, !thisSpin.some((event) => event.type === 'laserShots' || event.type === 'winInfo'));
		eventEmitter.broadcast({ type: 'castPlay', name: 'crouch' });
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		eventEmitter.broadcast({ type: 'soundCue', cue: 'spin' });
		// Old books may flag every remaining reel even after the fourth beacon.
		// Keep the suspense for the reels that can still complete the signal.
		let seen = 0;
		const anticipation = e.anticipation.map((flag, reel) => {
			const waiting = seen < 4 ? flag : 0;
			seen += (e.board[reel]?.slice(1, -1) ?? []).filter(({ name }) => name === 'S').length;
			return waiting;
		});
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...e, anticipation },
			paddingBoard: config.paddingReels[e.gameType] as unknown as RawSymbol[][],
		});
		// Reel motion and the local Spine rebound are independent.
		const pending = () => stateGame.board.some(({ reelState }) =>
			reelState.symbols.slice(1, -1).some((symbol) => symbol.symbolState === 'land'),
		);
		const deadline = performance.now() + 1200;
		while (pending() && performance.now() < deadline) await waitForTimeout(16);
	},

	laserShots: async (e: BookEventOfType<'laserShots'>, { bookEvents }: BookEventContext) => {
		const reveal = bookEvents.findLast((event): event is BookEventOfType<'reveal'> =>
			event.type === 'reveal' && event.index < e.index);
		await eventEmitter.broadcastAsync({
			type: 'laserFire',
			shots: e.shots,
			energy: e.energy,
			turbo: stateBet.isTurbo,
			firstStyle: firstShotStyle(e, reveal),
			onReveal: applyShot,
		});
	},

	winInfo: async (e: BookEventOfType<'winInfo'>) => {
		stateGame.spinWin = e.totalWin;
		eventEmitter.broadcast({ type: 'castPlay', name: e.totalWin >= 1000 ? 'cheer' : 'nod' });
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: e.wins, turbo: stateBet.isTurbo });
	},

	setWin: async (e: BookEventOfType<'setWin'>) => {
		const winLevelData = winLevelMap[e.winLevel as WinLevel];
		if (winLevelData?.type !== 'big') return;
		stateGame.spinWinOnCard = true;
		eventEmitter.broadcast({ type: 'castPlay', name: 'cheer', hold: true });
		eventEmitter.broadcast({ type: 'soundBigWinBlast', tier: Math.min(5, winLevelData.level - 5) as 1 | 2 | 3 | 4 | 5 });
		eventEmitter.broadcast({ type: 'winShow' });
		await eventEmitter.broadcastAsync({ type: 'winUpdate', amount: e.amount, winLevelData });
		eventEmitter.broadcast({ type: 'winHide' });
		eventEmitter.broadcast({ type: 'castPlay', name: 'idle' });
	},

	setTotalWin: async (e: BookEventOfType<'setTotalWin'>) => {
		const earned = e.amount - stateBet.winBookEventAmount;
		if (earned > 0 && stateGame.spinWin > 0) {
			await eventEmitter.broadcastAsync({ type: 'scoreBank', amount: earned, fromCard: stateGame.spinWinOnCard });
		} else if (stateGame.weightedLanding) {
			eventEmitter.broadcast({ type: 'soundCue', cue: 'quiet' });
			// Sigh only on a near miss (2+ beacons, no feature); ordinary dead spins keep the small nod.
			eventEmitter.broadcast({ type: 'castPlay', name: stateGame.landedBeacons.length >= 2 ? 'sigh' : 'nod' });
		}
		stateBet.winBookEventAmount = e.amount;
		eventEmitter.broadcast({ type: 'winLinesHide' });
	},

	wincap: async (e: BookEventOfType<'wincap'>) => {
		stateBet.winBookEventAmount = e.amount;
		eventEmitter.broadcast({ type: 'soundCue', cue: 'maxSalvage', priority: 1 });
	},

	freeSpinTrigger: async (e: BookEventOfType<'freeSpinTrigger'>) => {
		eventEmitter.broadcast({ type: 'castPlay', name: 'cheer', hold: true });
		eventEmitter.broadcast({ type: 'winLinesHide' });
		await Promise.all([
			eventEmitter.broadcastAsync({ type: 'boardWithAnimateSymbols', symbolPositions: e.positions }),
			eventEmitter.broadcastAsync({ type: 'beaconGate', positions: e.positions, turbo: stateBet.isTurbo }),
		]);
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		await eventEmitter.broadcastAsync({ type: 'transition', to: 'freegame' });
		stateGame.gameType = 'freegame';
		stateGame.locks = {};
		stateGame.cellFactors = {};
		stateGame.beaconBank = 0;
		eventEmitter.broadcast({ type: 'soundCue', cue: 'bonus', priority: 1 });
		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		await eventEmitter.broadcastAsync({ type: 'freeSpinIntroUpdate', totalFreeSpins: e.totalFs });
		eventEmitter.broadcast({ type: 'freeSpinIntroHide' });
		eventEmitter.broadcast({ type: 'castPlay', name: 'idle' });
		updateCounter(0, e.totalFs);
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	updateFreeSpin: async (e: BookEventOfType<'updateFreeSpin'>) => {
		updateCounter(e.amount, e.total);
	},

	beaconCollect: async (e: BookEventOfType<'beaconCollect'>, { bookEvents }: BookEventContext) => {
		const award = bookEvents[bookEvents.indexOf(e) + 1]?.type === 'freeSpinRetrigger';
		await eventEmitter.broadcastAsync({ type: 'beaconCollect', positions: e.positions, bank: e.bank, award });
		stateGame.beaconBank = e.bank;
	},

	freeSpinRetrigger: async (e: BookEventOfType<'freeSpinRetrigger'>) => {
		const extra = e.totalFs - stateUi.freeSpinCounterTotal;
		if (extra > 0) {
			eventEmitter.broadcast({ type: 'soundCue', cue: 'bonusRefill' });
			await eventEmitter.broadcastAsync({ type: 'freeSpinCounterAward', extra });
		}
		updateCounter(stateUi.freeSpinCounterCurrent, e.totalFs);
	},

	freeSpinEnd: async (e: BookEventOfType<'freeSpinEnd'>) => {
		eventEmitter.broadcast({ type: 'winLinesHide' });
		const total = featureTotal(e.amount, e.winLevel);
		eventEmitter.broadcast({ type: 'freeSpinOutroShow' });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroCountUp',
			amount: total.amount,
			winLevelData: winLevelMap[total.winLevel as WinLevel],
		});
		eventEmitter.broadcast({ type: 'freeSpinOutroHide' });
		if (total.amount > 0) await eventEmitter.broadcastAsync({ type: 'scoreBank', amount: total.amount, summary: true });
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
		await eventEmitter.broadcastAsync({ type: 'transition', to: 'basegame' });
		stateGame.locks = {};
		stateGame.cellFactors = {};
		stateGame.beaconBank = 0;
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	finalWin: async () => {
		stateGame.gameType = 'basegame';
		stateUi.freeSpinCounterShow = false;
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
	},

	// Restores the state of a resumed round from every earlier event, with no
	// animation and no payment.
	createBonusSnapshot: async (e: BookEventOfType<'createBonusSnapshot'>) => {
		for (const prior of e.bookEvents) {
			switch (prior.type) {
				case 'reveal':
					resetSpin(prior.gameType, prior.board);
					stateGameDerived.enhancedBoard.settle(prior.board);
					break;
				case 'laserShots':
					for (const shot of prior.shots) {
						applyShot(shot);
						shot.extra?.forEach(applyShot);
					}
					break;
				case 'winInfo':
					stateGame.spinWin = prior.totalWin;
					break;
				case 'setWin':
					stateGame.spinWinOnCard = winLevelMap[prior.winLevel as WinLevel]?.type === 'big';
					break;
				case 'setTotalWin':
				case 'wincap':
					stateBet.winBookEventAmount = prior.amount;
					break;
				case 'freeSpinTrigger':
					stateGame.gameType = 'freegame';
					stateGame.beaconBank = 0;
					updateCounter(0, prior.totalFs);
					break;
				case 'updateFreeSpin':
					updateCounter(prior.amount, prior.total);
					break;
				case 'beaconCollect':
					stateGame.beaconBank = prior.bank;
					break;
				case 'freeSpinRetrigger':
					updateCounter(stateUi.freeSpinCounterCurrent, prior.totalFs);
					break;
				case 'freeSpinEnd':
				case 'finalWin':
					stateGame.gameType = 'basegame';
					stateGame.locks = {};
					stateGame.cellFactors = {};
					stateUi.freeSpinCounterShow = false;
					eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
					break;
			}
		}
	},
};
