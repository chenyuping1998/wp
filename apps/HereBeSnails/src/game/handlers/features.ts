import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
import { stateBetDerived } from 'state-shared';

import { beastShow } from '../beastShow.svelte';
import config from '../config';
import { INITIAL_BOARD } from '../constants';
import { eventEmitter } from '../eventEmitter';
import { featureShow, moveMult, nodMult, setSpins } from '../featureShow.svelte';
import { CAP_AMOUNT, emptyView, type RoundView } from '../roundView';
import { millis, seconds, wait, waitSeconds } from '../showClock';
import { FEATURE, GILT, MULT, ROUND, STAMP_AT } from '../showTiming';
import { giltDrive } from '../sounds';
import { board, cast, stateGame } from '../stateGame.svelte';
import { debugging } from '../debug';
import { noteShown } from '../tableCheck';
import type { HandlersOf } from '../typesBookEvent';
import { winLevelMap, type WinLevel } from '../winLevelMap';
import { banner, clearMarks, duck, music, musicOf, setPage, shake, sound, turnsOf } from './common';

/** The two features: the page that turns, the plates in the margin, the sum of a gilded page. */
type FeatureEvent = 'freeSpinTrigger' | 'updateFreeSpin' | 'freeSpinRetrigger' | 'updateGlobalMult' | 'freeSpinEnd';

/** how many beasts a HEAD COUNT has seen fall: every one has raised its multiplier by the same step */
const headsIn = ({ mult, start }: RoundView) => (mult - start) / (Object.values(config.feature.features).find((feature) => feature.feature === 'season' && feature.mult === start)?.per_kill || 1);

/** seconds from the card's first note to the feature's own music (in the file fs_intro) */
const MUSIC_AFTER = 2.4;

export const featureHandlers: HandlersOf<FeatureEvent> = {
	freeSpinTrigger: async (bookEvent) => {
		banner.best = 0;
		cast('trigger');
		eventEmitter.broadcast({ type: 'soundMusicOff', seconds: 0.3 });
		eventEmitter.broadcast({ type: 'soundMusicNext', name: musicOf(stateGame.view) });
		eventEmitter.broadcast({ type: 'uiHide' });
		sound('page_turn');
		await eventEmitter.broadcastAsync({ type: 'pageShut', gilt: bookEvent.feature === 'gold', print: bookEvent.feature });
		clearMarks();
		// a bought feature comes without a spin before it: its first page has something on it too
		if (!stateGame.before.board) board.settle(INITIAL_BOARD);
		setPage(stateGame.view, { quiet: true });
		stateGame.featureSplashShow = true;
		eventEmitter.broadcast({ type: 'featureCardShow', feature: bookEvent.feature, spins: bookEvent.totalFs, mult: bookEvent.startMult, perKill: bookEvent.perKill });
		await wait(FEATURE.hold);
		sound('fs_intro');
		music(musicOf(stateGame.view), MUSIC_AFTER);
		await eventEmitter.broadcastAsync({ type: 'pageOpen' });
		await eventEmitter.broadcastAsync({ type: 'featureCardWait', ms: millis(FEATURE.card) });
		eventEmitter.broadcast({ type: 'featureCardHide' });
		music(musicOf(stateGame.view));
		stateGame.featureSplashShow = false;
		eventEmitter.broadcast({ type: 'uiShow' });
		await wait(FEATURE.firstSpin);
	},

	/** the count goes up as the old board leaves */
	updateFreeSpin: async (bookEvent) => {
		clearMarks();
		setSpins(bookEvent.amount, bookEvent.total);
		featureShow.added = 0;
		board.leave();
		sound('fs_count');
	},

	/** the beast has shown and thrown the number already (beastReward addSpins): here the plate takes it */
	freeSpinRetrigger: async (bookEvent) => {
		setSpins(featureShow.spin, bookEvent.totalFs);
		featureShow.added = bookEvent.added;
	},

	/** HEAD COUNT: a beast has fallen, stamped before it pays. GILT TRIP: the next page, doubled while the boards change */
	updateGlobalMult: async ({ globalMult }) => {
		const before = stateGame.before.mult;
		// the first one of a feature only repeats what the card has said
		if (globalMult === before) return noteShown('mult', globalMult);
		if (stateGame.view.feature === 'gold') {
			moveMult('double', before);
			featureShow.mult = globalMult;
			noteShown('mult', globalMult);
			const turns = turnsOf(stateGame.view);
			sound('gold_double', { rate: 1 + 0.03 * turns });
			eventEmitter.broadcast({ type: 'soundGiltDrive', level: giltDrive(turns) });
			return;
		}
		const beat = seconds(MULT.stamp);
		cast('stamp');
		moveMult('stamp', before, globalMult - before);
		await waitSeconds(beat * STAMP_AT);
		featureShow.mult = globalMult;
		noteShown('mult', globalMult);
		sound('mult_stamp');
		shake(0.35);
		await waitSeconds(beat * (1 - STAMP_AT));
	},

	/** the card says what the bar says: all that the round has won, the spin that opened the feature with it. How it is
	 *  celebrated goes by the event's `amount`, which is the feature alone */
	freeSpinEnd: async (bookEvent) => {
		const { before } = stateGame;
		clearMarks();
		eventEmitter.broadcast({ type: 'uiHide' });
		eventEmitter.broadcast({ type: 'soundMusicOff', seconds: 0.4 });
		eventEmitter.broadcast({ type: 'soundMusicNext', name: 'bgm_base' });
		sound('page_turn');
		await eventEmitter.broadcastAsync({ type: 'pageShut', print: before.feature === 'none' ? 'shell' : before.feature });
		stateGame.featureSplashShow = true;
		eventEmitter.broadcast({ type: 'featureTotalShow' });
		sound('fs_outro');
		await wait(FEATURE.hold);
		await eventEmitter.broadcastAsync({ type: 'pageOpen' });
		eventEmitter.broadcast({ type: 'soundLoop', name: 'count_loop' });
		await eventEmitter.broadcastAsync({
			type: 'featureTotalCount',
			amount: before.total,
			won: bookEvent.amount,
			// MAX WIN has had its banner, once: here the amount is only written down
			winLevelData: before.capped ? null : winLevelMap[bookEvent.winLevel as WinLevel],
			// what the BET field of the bar says: a bought feature costs its price
			covers: bookEvent.amount >= (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) * BOOK_AMOUNT_MULTIPLIER,
			// the spin it ended on: the maximum win can end it before the last one
			spins: before.spin || before.spins,
			of: before.spins,
			heads: before.feature === 'season' ? headsIn(before) : 0,
			mult: before.mult,
		});
		noteShown('outro', before.total);
		sound('page_turn');
		await eventEmitter.broadcastAsync({ type: 'pageShut' });
		eventEmitter.broadcast({ type: 'featureTotalHide' });
		stateGame.featureSplashShow = false;
		// `view` is the main game again: six healthy beasts, its own opening board
		setPage(stateGame.view);
		board.settle(INITIAL_BOARD);
		await wait(FEATURE.hold);
		eventEmitter.broadcast({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'pageOpen' });
		cast('settle');
	},
};

/**
 * GILT TRIP, a page that has won: its raw sum, the multiplier flies in, what it makes. Nothing to do on an empty page.
 * `amount` null: the page reaches the cap. Sum and multiplier stay up side by side for MAX WIN to come over them, and nothing
 * is put behind them that they do not make.
 */
export const multiplyPage = async (amount: number | null) => {
	const { mult, raw } = stateGame.view;
	if (raw <= 0) return;
	const sum = Math.min(raw, CAP_AMOUNT);
	featureShow.sum = { raw: sum, mult, amount: amount ?? 0, phase: 'raw' };
	noteShown('raw', sum);
	sound('gold_raw');
	duck(-8, seconds(GILT.raw) + seconds(GILT.grow) + seconds(GILT.fly));
	await wait(GILT.raw);
	cast('gild');
	sound('gold_fly');
	featureShow.sum.phase = 'grow';
	await wait(GILT.grow);
	featureShow.sum.phase = 'fly';
	await wait(GILT.fly);
	const heavy = amount === null || amount >= 25 * BOOK_AMOUNT_MULTIPLIER;
	sound(heavy ? 'gold_slam_heavy' : 'gold_slam');
	shake(heavy ? 2 : 0.6);
	nodMult();
	featureShow.sum.phase = 'slam';
	await wait(GILT.slam);
	if (amount === null) return;
	featureShow.sum.phase = 'merge';
	noteShown('product', amount);
	await wait(GILT.merge);
	featureShow.sum.phase = 'read';
	await wait(GILT.read);
	sound('prize_in');
	featureShow.sum = null;
};

/** a free spin is finished: its board stays up as long as every other one, whether it has won or not */
export const afterSpin = async () => {
	if (stateGame.view.feature === 'none') return;
	stateGame.fresh = false;
	beastShow.prized = false;
	// GILT TRIP, a page without a win: the multiplier stays what it is, and says so
	if (stateGame.view.feature === 'gold' && !stateGame.before.raw && stateGame.view.spin < stateGame.view.spins) moveMult('kept', stateGame.view.mult);
	if (!banner.seen) await wait(ROUND.rest);
};

// ?hmdebug=1: any page of a feature at once, for what no dev book reaches (five digits on every plate)
if (debugging) {
	(window as unknown as Record<string, unknown>).__SNAILS_FEATURE__ = {
		page: (part: Partial<RoundView>) => setPage((stateGame.view = { ...emptyView(), gameType: 'freegame', ...part })),
		gild: (amount: number | null) => void multiplyPage(amount),
	};
}
