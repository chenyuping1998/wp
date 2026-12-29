import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
import { stateBetDerived } from 'state-shared';

import { INITIAL_BOARD } from '../constants';
import { debugging } from '../debug';
import { eventEmitter } from '../eventEmitter';
import { setSpins } from '../featureShow.svelte';
import { writeLine } from '../lakeShow.svelte';
import { held } from '../restClock';
import { emptyView, type RoundView } from '../roundView';
import { sceneThings, shade } from '../sceneSignals';
import { millis, seconds, wait } from '../showClock';
import { holdTime } from '../showTime.svelte';
import { FEATURE, TEASE } from '../showTiming';
import { board, cast, stateGame } from '../stateGame.svelte';
import { noteShown } from '../tableCheck.svelte';
import type { HandlersOf } from '../typesBookEvent';
import { winLevelMap, type WinLevel } from '../winLevelMap';
import { banner, clearMarks, music, musicOf, setPage, sound } from './common';

/** The way into a feature, through its spins, and out again. */
type FeatureEvent = 'freeSpinTrigger' | 'updateFreeSpin' | 'freeSpinEnd';

/** seconds from the card's first note to the feature's own music (in the file fs_intro) */
const MUSIC_AFTER = 2.4;

/** its last fold is the loudest, and that one covers the page */
const shut = () => sound('cover_shut', { hitIn: seconds(FEATURE.cover) });

export const featureHandlers: HandlersOf<FeatureEvent> = {
	freeSpinTrigger: async (bookEvent) => {
		banner.best = 0;
		eventEmitter.broadcast({ type: 'warmUp', scene: bookEvent.feature });
		// the spin may have paid as well, and that is read first
		await held();
		clearMarks();
		if (stateGame.before.board && bookEvent.positions.length) {
			stateGame.lightMs = seconds(TEASE.win) * 1000;
			sound('scatter_win');
			eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: bookEvent.positions });
			// the lead has seen it as soon as everybody else
			cast('trigger');
			await wait(TEASE.win);
		} else cast('trigger');
		eventEmitter.broadcast({ type: 'soundMusicOff', seconds: 0.3 });
		eventEmitter.broadcast({ type: 'soundMusicNext', name: musicOf(stateGame.view) });
		eventEmitter.broadcast({ type: 'uiHide' });
		shut();
		await eventEmitter.broadcastAsync({ type: 'coverShut' });
		clearMarks();
		// a board that is on its way out is not carried into the feature
		board.settle((stateGame.view.board as Parameters<typeof board.settle>[0] | null) ?? INITIAL_BOARD);
		setPage(stateGame.view, { quiet: true });
		stateGame.featureSplashShow = true;
		eventEmitter.broadcast({ type: 'featureCardShow', feature: bookEvent.feature, spins: bookEvent.totalFs, open: bookEvent.lake.filter(Boolean).length });
		await wait(FEATURE.hold);
		sound('fs_intro');
		music(musicOf(stateGame.view), MUSIC_AFTER);
		sound('cover_open');
		await eventEmitter.broadcastAsync({ type: 'coverOpen' });
		await eventEmitter.broadcastAsync({ type: 'featureCardWait', ms: millis(FEATURE.card) });
		eventEmitter.broadcast({ type: 'featureCardHide' });
		music(musicOf(stateGame.view));
		stateGame.featureSplashShow = false;
		eventEmitter.broadcast({ type: 'uiShow' });
		await wait(FEATURE.firstSpin);
	},

	/** the count goes up as the old board leaves. LEAVE IT UP: what is up stays as it is until its reel has landed again (seatNow) */
	updateFreeSpin: async (bookEvent) => {
		clearMarks();
		setSpins(bookEvent.amount, bookEvent.total);
		board.leave();
		writeLine(null);
		sound('fs_count');
	},

	/** the card says what the bar says: all that the round has won, the spin that opened the feature with it. How it is
	 *  celebrated goes by the event's `amount`, which is the feature alone */
	freeSpinEnd: async (bookEvent) => {
		const { before } = stateGame;
		clearMarks();
		eventEmitter.broadcast({ type: 'uiHide' });
		eventEmitter.broadcast({ type: 'soundMusicOff', seconds: 0.4 });
		eventEmitter.broadcast({ type: 'soundMusicNext', name: 'bgm_base' });
		shut();
		await eventEmitter.broadcastAsync({ type: 'coverShut' });
		stateGame.featureSplashShow = true;
		eventEmitter.broadcast({ type: 'featureTotalShow', feature: before.feature === 'big' ? 'big' : 'hold' });
		sound('fs_outro');
		await wait(FEATURE.hold);
		await eventEmitter.broadcastAsync({ type: 'coverOpen' });
		eventEmitter.broadcast({ type: 'soundLoop', name: 'count_loop' });
		await eventEmitter.broadcastAsync({
			type: 'featureTotalCount',
			amount: before.total,
			won: bookEvent.amount,
			// TALLER THAN THE DOOR has just counted it out: only what the round had won before is put on top
			from: before.feature === 'big' ? bookEvent.amount : 0,
			// MAX WIN has had its banner, once: here the amount is only written down
			winLevelData: before.capped ? null : winLevelMap[bookEvent.winLevel as WinLevel],
			// what the BET field of the bar says: a bought feature costs its price
			covers: bookEvent.amount >= (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) * BOOK_AMOUNT_MULTIPLIER,
			// the spin it ended on: the maximum win can end it before the last one
			spins: before.spin || before.spins,
			of: before.spins,
		});
		noteShown('outro', before.total);
		shut();
		await eventEmitter.broadcastAsync({ type: 'coverShut' });
		eventEmitter.broadcast({ type: 'featureTotalHide' });
		stateGame.featureSplashShow = false;
		// `view` is the main game again: a still lake, its own opening board
		setPage(stateGame.view);
		// it has been there since the count ended (soundMusicUnder): up to its own level, slowly
		eventEmitter.broadcast({ type: 'soundRelease', seconds: 2.4 });
		board.settle(INITIAL_BOARD);
		await wait(FEATURE.hold);
		eventEmitter.broadcast({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'coverOpen' });
		cast('settle');
	},
};

// ?lakedebug=1: any page of a feature at once, for what no dev book reaches (five digits on every plate)
if (debugging) {
	(window as unknown as Record<string, unknown>).__LAKE_FEATURE__ = {
		page: (part: Partial<RoundView>) => setPage((stateGame.view = { ...emptyView(), gameType: 'freegame', ...part })),
		/** the show's clock stands still; `null`: it goes on */
		hold: holdTime,
		/** what moves behind the board, and where it is */
		things: sceneThings,
		shade: (on: boolean) => (shade.off = !on),
	};
}
