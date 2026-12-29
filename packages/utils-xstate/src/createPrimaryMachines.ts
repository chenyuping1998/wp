import { fromPromise } from 'xstate';

import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
import { stateBet, stateBetDerived, stateUrlDerived, stateModal } from 'state-shared';
import { requestBalance, requestBet, requestEndRound } from 'rgs-requests';
import { answered, answeredInTwo } from 'utils-shared/wait';

import type { BaseBet } from './types';

/**
 * How long the server has for a bet and for the end of a round. Nobody ever stopped waiting: a line that went dead turned the
 * reels for good, with nothing on the screen that said so (Here Be Snails, 2026-12-25). After it the player gets the
 * connection notice; reloading hands back a round that is still open.
 */
const ANSWER_MS = 30_000;

const requireAffordablePlay = () => {
	if (stateBetDerived.isBetCostAvailable()) return;
	stateBet.isSpaceHold = false;
	stateBet.autoSpinsCounter = 0;
	stateModal.modal = { name: 'message', message: 'insufficientFunds' };
	throw new Error('Insufficient balance for selected play mode');
};

const handleRequestBet = async ({ onError }: { onError: () => void }) => {
	// Recheck after the pre-spin animation too: this is the last synchronous
	// decision before the wallet request is sent.
	requireAffordablePlay();
	try {
		// Never sent a second time: the first one may have been taken, and a second would be another stake.
		const data = await answered(
			requestBet({
				rgsUrl: stateUrlDerived.rgsUrl(),
				sessionID: stateUrlDerived.sessionID(),
				currency: stateBet.currency,
				mode: stateBet.activeBetModeKey,
				amount: stateBet.betAmount,
			}),
			ANSWER_MS,
		);

		if (data?.error) {
			throw data;
		}

		if (data?.round?.state && data?.round?.state?.length > 0) {
			stateBet.wageredBetAmount = stateBet.betAmount;

			return data;
		} else {
			throw {
				error: 'Empty state in data.round',
				message: JSON.stringify({ data }),
			};
		}
	} catch (error) {
		onError();
		stateBet.autoSpinsCounter = 0;
		stateBet.isSpaceHold = false;
		// A refusal the player can act on gets the player-facing notice, not the
		// raw error box. The client checks the balance before every round, so
		// ERR_IPB only arrives when the balance changed outside this game — refresh
		// it so the bar shows what the server holds. (Ported 12-16 from main wp,
		// Hard Time 11-11.)
		const code = rgsErrorCode(error);
		if (code === 'ERR_IPB') {
			// 12-18 (Tan Lines self-check): a balance request that never answers kept the reels spinning with no
			// notice; wait for it at most 3 s (a late answer still updates the bar)
			await Promise.race([refreshBalance(), new Promise((resolve) => setTimeout(resolve, 3000))]);
			stateModal.modal = { name: 'message', message: 'insufficientFunds' };
		} else if (code === 'ERR_GLE') {
			stateModal.modal = { name: 'message', message: 'lossLimitReached' };
		} else {
			stateModal.modal = { name: 'error', error };
		}
		console.error(error);
		throw error;
	}
};

// Stake answers `{ error: 'ERR_IPB', message }`; tolerate `{ error: { code } }`
// and `{ status: { statusCode } }` too.
const rgsErrorCode = (error: unknown): string | undefined => {
	const e = error as {
		error?: string | { code?: string; statusCode?: string };
		code?: string;
		status?: { statusCode?: string };
	} | null;
	if (!e || typeof e !== 'object') return undefined;
	if (typeof e.error === 'string') return e.error;
	if (e.error && typeof e.error === 'object') return e.error.code ?? e.error.statusCode;
	return e.code ?? e.status?.statusCode;
};

const refreshBalance = async () => {
	try {
		const data = await requestBalance({
			rgsUrl: stateUrlDerived.rgsUrl(),
			sessionID: stateUrlDerived.sessionID(),
		});
		if (data?.balance?.amount !== undefined) {
			stateBet.balanceAmount = data.balance.amount / API_AMOUNT_MULTIPLIER;
		}
	} catch (error) {
		console.error('balance refresh failed', error);
	}
};

const handleRequestEndRound = async () => {
	if(stateUrlDerived.replay()) return;

	const endRound = async () => {
		const data = await requestEndRound({
			sessionID: stateUrlDerived.sessionID(),
			rgsUrl: stateUrlDerived.rgsUrl(),
		});

		if (data?.error) {
			throw data;
		}

		if (data?.balance?.amount !== undefined) {
			return data;
		} else {
			throw {
				error: 'Empty amount in data.balance',
				message: JSON.stringify({ data }),
			};
		}
	};

	try {
		// The request names the session and nothing else: it closes the one round that is open, and no other can be opened before
		// this is over. So if the first did arrive, the second has nothing left to pay and is refused.
		return await answeredInTwo(endRound, ANSWER_MS);
	} catch (error) {
		// The win has not been paid out, and the server takes no bet while the round is open: nothing goes on by itself, and the
		// player is told. This must not throw: the round machine has no way out of 'ending' but its end.
		stateBet.autoSpinsCounter = 0;
		stateBet.isSpaceHold = false;
		stateModal.modal = { name: 'error', error };
		console.error(error);
	}
};

const handleUpdateBalance = ({ balanceAmountFromApi }: { balanceAmountFromApi: number }) => {
	stateBet.balanceAmount = balanceAmountFromApi / API_AMOUNT_MULTIPLIER;
};

type Options<TBet extends BaseBet> = {
	onResumeGameActive: (betToResume: TBet) => TBet;
	onResumeGameInactive: (betToResume: TBet) => void;
	onNewGameStart: () => Promise<void> | undefined;
	onNewGameError: () => any;
	onPlayGame: (bet: TBet) => Promise<void>;
	checkIsBonusGame: (bet: TBet) => boolean;
	/** The finished board's pause before the next round can start; end-round is sent during it, not after it. */
	onRoundEndHold?: () => Promise<void>;
};

function createPrimaryMachines<TBet extends BaseBet>(options: Options<TBet>) {
	const {
		onResumeGameActive,
		onResumeGameInactive,
		onNewGameStart,
		onNewGameError,
		onPlayGame,
		checkIsBonusGame,
		onRoundEndHold,
	} = options;

	const BET_TYPE_METHODS_MAP = {
		noWin: {
			newGame: async () => undefined,
			endGame: async () => undefined,
		},
		// A winning base round is closed when its presentation ends, the same as
		// a bonus round. It used to be closed the instant the play response
		// arrived, before a single reel moved — so a player who reloaded mid-win
		// came back to no active round, and the stake fell back to
		// defaultBetLevel. Stake review, 2026-10-04 (Deadwood Express): "Active
		// rounds restore the bet amount from the authenticate response ... not an
		// issue while the bonus is active ... but for a base spin it is." Keeping
		// the round open until the win has played out lets /authenticate hand it
		// back, stake and all. Zero-win rounds still send no end-round.
		singleRoundWin: {
			newGame: async () => undefined,
			endGame: async () => {
				const data = await handleRequestEndRound();
				if (data?.balance) {
					handleUpdateBalance({ balanceAmountFromApi: data.balance.amount });
				}
			},
		},
		bonusWin: {
			newGame: async () => undefined,
			endGame: async () => {
				const data = await handleRequestEndRound();
				if (data?.balance) {
					handleUpdateBalance({ balanceAmountFromApi: data.balance.amount });
				}
			},
		},
	} as const;

	const getBetType: (args: { bet: TBet }) => keyof typeof BET_TYPE_METHODS_MAP = ({ bet }) => {
		const isBonusGame = checkIsBonusGame(bet);

		if (bet.active === true) {
			if (isBonusGame) return 'bonusWin';
		}

		if (bet.payoutMultiplier && bet.payoutMultiplier > 0) {
			if (isBonusGame) return 'bonusWin';
			return 'singleRoundWin';
		}

		return 'noWin';
	};

	// newGame
	const newGame = fromPromise(async () => {
		// Every entry path (spin button, held Space, autoplay and feature confirm)
		// converges here. Check immediately before the request, using the selected
		// mode's full multiplier, so an unaffordable round never reaches /wallet/play.
		// betCost() counts a 'buy' mode's multiplier too now, which is what Aurum
		// Tower's own guard here added by hand (Engine [222], Wild Alchemy
		// self-check 2026-11-12: buy confirm open, Shift+Up, CONFIRM → ERR_IPB).
		requireAffordablePlay();
		// The request goes out as the old board starts to leave, not after it has left: on the live
		// RGS a round used to wait a whole network round trip on top of the board-out (Obsidian Sun,
		// Stone 2026-11-17: turbo feels slow). Both finish before the round plays; a failed request
		// restores the board only once the board-out is over.
		const leaving = Promise.resolve(onNewGameStart());
		const requested = handleRequestBet({ onError: () => undefined }).then(
			(data) => ({ data, failed: false as const }),
			(error: unknown) => ({ error, failed: true as const }),
		);
		await leaving;
		const result = await requested;
		if (result.failed) {
			// a refused purchase never reaches endGame: without this BET kept showing its price and Spin asked for it again
			stateBetDerived.leaveBuyMode();
			onNewGameError();
			throw result.error;
		}
		const data = result.data;

		if (data) {
			if (data.balance) {
				handleUpdateBalance({ balanceAmountFromApi: data.balance.amount });
			}

			const bet = data.round as TBet;
			const betType = getBetType({ bet });
			await BET_TYPE_METHODS_MAP[betType].newGame();

			return { bet };
		}

		return { bet: null };
	});

	// resumeGame
	const resumeGame = fromPromise(async () => {
		const betToResume = stateBet.betToResume as TBet;

		if (betToResume && betToResume.active) {
			// Optional chaining doesn't work here with build-node. 🤷‍♂️
			stateBet.betToResume = null;

			// The resumed round's stake is the one to show, whatever opened the
			// session — Authenticate sets it too, but a resumed round is already
			// committed money, so it is pinned again here as the round starts.
			const resumedAmount = Number(betToResume.amount) / API_AMOUNT_MULTIPLIER;
			if (resumedAmount > 0) {
				stateBet.betAmount = resumedAmount;
				stateBet.wageredBetAmount = resumedAmount;
			}

			//End Round resumed active bet
			const bet = betToResume as TBet;
			const betType = getBetType({ bet });
			await BET_TYPE_METHODS_MAP[betType].newGame();

			return { bet: onResumeGameActive(betToResume), rawBet: betToResume };
		}

		if (betToResume && betToResume.state && betToResume.state.length > 0) {
			onResumeGameInactive(betToResume);
		}

		throw new Error('inactive Bet');
	});

	// playGame
	const playGame = fromPromise<void, { bet: TBet | null }>(async ({ input }) => {
		if (input.bet) await onPlayGame(input.bet); // context.bet is hydrated from newGame
	});

	// endGame
	const endGame = fromPromise<void, { bet: TBet | null; rawBet: TBet | null }>(
		async ({ input }) => {
			const targetBet = input.rawBet || input.bet;
			// end-round runs while the finished board stands, so the player does not wait for the
			// network after the pause (it used to come after it)
			const ending = targetBet ? BET_TYPE_METHODS_MAP[getBetType({ bet: targetBet })].endGame() : Promise.resolve();
			await Promise.all([ending, onRoundEndHold?.()]);
			// A BOUGHT round is one round. Bought through the feature menu's confirm,
			// the mode was set and `bet` broadcast, and nothing set it back — the spin
			// button and autoplay reset a buy mode, the confirm path never did. So
			// after the round the bar's Bet readout (betAmount x the active mode's
			// cost) kept showing the purchase: 200 where the stake was 2 (Stake
			// review 2026-10-04, Go Bananas Boat). Reset here, at the END of the
			// round, not when the request is sent: games read the active mode during
			// the round they bought (Boat's hold-and-spin scenery). Activate modes
			// stay on — they are meant to. Replays keep theirs: the URL sets it and a
			// replay can be run again.
			if (!stateUrlDerived.replay()) stateBetDerived.leaveBuyMode();
		},
	);

	return {
		newGame,
		playGame,
		endGame,
		resumeGame,
	};
}

export { createPrimaryMachines };
