import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';

import config from './config';
import { settledAmount } from './bookOrder';
import { BOARD_DIMENSIONS, INITIAL_BOARD } from './constants';
import { eventEmitter } from './eventEmitter';
import { cellsNow, type RoundView } from './roundView';
import { say } from './say';
import { paddlesDown, placeSeats, raisePaddles, roomPose, strikeGavel, swanBeat } from './seatShow.svelte';
import { boardSeed, seededRandom } from './seeded';
import { seconds, showTier, wait } from './showClock';
import { FEATURE, LINES, PUSH, REEL, ROUND } from './showTiming';
import type { BgmName, SfxName } from './sounds';
import { cast, stateGame, stateGameDerived } from './stateGame.svelte';
import { noteShown } from './tableCheck';
import type { BookEvent, BookEventContext, BookEventOfType, RaisedPaddle } from './typesBookEvent';
import type { Position, RawSymbol, StripName } from './types';
import { winLevelMap, withMaxWin, type WinLevel, type WinLevelData } from './winLevelMap';

/**
 * The show, one handler per book event (SPEC section 7).
 *
 * A handler reads the table, never the list: `stateGame.before` is the table it starts from and `stateGame.view` the one
 * it has to leave on the screen (game/roundView.ts, moved on by the wrapper in game/utils.ts). That is why a resumed or
 * a replayed round needs nothing special here: it starts with a snapshot of the table and goes on.
 *
 * Which feature is running is read from the events (`view.feature`), never from the bet mode.
 */
const sound = (name: SfxName, how: { rate?: number; delay?: number } = {}) => eventEmitter.broadcast({ type: 'soundOnce', name, ...how });
const music = (name: BgmName, delay?: number) => eventEmitter.broadcast({ type: 'soundMusic', name, delay });
const duck = (db: number, hold: number, back = 0.5) => eventEmitter.broadcast({ type: 'soundDuck', db, hold, back });
const sceneOf = (view: RoundView) => (view.feature === 'glove' ? 'sale' : view.feature === 'reserve' ? 'fg' : 'mg');
const musicOf = (view: RoundView): BgmName =>
	view.feature === 'glove' ? 'bgm_sale' : view.feature === 'reserve' ? 'bgm_feature' : 'bgm_base';
const notice = (text: string, kind: 'good' | 'going' | 'closed', beat: readonly [number, number, number], sub?: string) =>
	eventEmitter.broadcastAsync({ type: 'noticeShow', text, sub, kind, ms: seconds(beat) * 1000 });

const cellAt = ({ reel, row }: Position) => stateGame.board[reel]?.reelState.symbols[row];
const strip = (name: StripName) => config.paddingReels[name].map((reel) => reel.map((symbol) => ({ ...symbol }) as RawSymbol));

/** the paddle's number is on the seat: its cell turns into the WILD in the same frame */
const turnWild = (paddle: RaisedPaddle) => {
	const symbol = cellAt(paddle);
	if (!symbol) return;
	symbol.rawSymbol = { name: 'W', wild: true };
	symbol.symbolState = 'land';
};

/** light these cells and let them act, for as long as one win act takes */
const lightCells = (positions: Position[]) =>
	positions.length ? eventEmitter.broadcastAsync({ type: 'boardWithAnimateSymbols', symbolPositions: positions }) : Promise.resolve();

/** the lines of one volley: how much they paid together, and what the best of them is made of */
const PREMIUM = { H1: 'prem_egg', H2: 'prem_clock', H3: 'prem_gramophone', H4: 'prem_vase', H5: 'prem_portrait', W: 'wild_win' } as const satisfies Record<string, SfxName>;
const RANK = ['W', 'H1', 'H2', 'H3', 'H4', 'H5'] as const;
const lineSounds = (event: BookEventOfType<'winInfo'>) => {
	const best = RANK.find((name) => event.wins.some((win) => win.symbol === name));
	const units = event.totalWin / 100;
	sound(units >= 5 ? 'line_win_large' : units >= 1 ? 'line_win_medium' : best ? 'line_win_small' : 'letter_win');
	if (best) sound(PREMIUM[best]);
	if (units >= 20 && stateGame.scene !== 'mg') sound('swan_honk', { delay: 0.35 });
};
/** three thuds of the same frame, never the same one twice running */
let thud = 0;
const landThud = () => {
	thud = (thud + 1 + Math.floor(stateGame.spinRandom() * 2)) % 3;
	sound(`row_thud_${(thud + 1) as 1 | 2 | 3}`);
};

/** BIG WIN and up */
const showBanner = async (amount: number, winLevel: number) => {
	const winLevelData = withMaxWin(winLevelMap[winLevel as WinLevel], amount);
	if (winLevelData.type !== 'big') return false;
	stateGame.winningCells = [];
	cast('winBig');
	roomPose('gasp');
	eventEmitter.broadcast({ type: 'winShow' });
	eventEmitter.broadcast({ type: 'soundLoop', name: 'count_loop' });
	if (winLevelData.alias === 'max') eventEmitter.broadcast({ type: 'uiHide' });
	await eventEmitter.broadcastAsync({ type: 'winUpdate', amount, winLevelData });
	noteShown('banner', amount);
	eventEmitter.broadcast({ type: 'uiShow' });
	eventEmitter.broadcast({ type: 'winHide' });
	roomPose('rest');
	return true;
};

/**
 * The hall, the board's light, the counters: everything that belongs to a feature, set at once and without a show.
 * `quiet`: its music is brought in by whoever opens the doors.
 */
const setHall = (view: RoundView, { quiet = false }: { quiet?: boolean } = {}) => {
	stateGame.gameType = view.gameType;
	stateGame.scene = sceneOf(view);
	stateGame.reserve = {
		lowest: view.reserve,
		start: view.reserveStart,
		count: Math.min(view.reserveCount, view.reserveTarget),
		target: view.reserveTarget,
		show: view.feature === 'reserve',
		crossing: 0,
	};
	stateGame.sale = { count: view.saleCount, target: view.saleTarget, show: view.feature === 'glove', going: 0 };
	// the bar's own switch between spinning and watching: both features
	stateUi.freeSpinCounterShow = view.feature !== 'none';
	stateUi.freeSpinCounterCurrent = view.spin;
	stateUi.freeSpinCounterTotal = view.spins;
	eventEmitter.broadcast({ type: view.feature === 'none' ? 'boardFrameGlowHide' : 'boardFrameGlowShow' });
	eventEmitter.broadcast({ type: 'soundSaleDrive', count: view.saleCount });
	if (!quiet) music(musicOf(view));
};

const resetBoardMarks = () => {
	stateGame.winningCells = [];
	stateGame.anticipation = [];
	eventEmitter.broadcast({ type: 'winLinesHide' });
};

/** seconds of the horns (fs_intro) before the feature's track comes in under them */
const FEATURE_MUSIC_AFTER = 2.4;

/** the spin on the table paid something and nothing has held it yet */
let bannerSeen = false;

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		if (checkIsMultipleRevealEvents({ bookEvents })) recordBookEvent({ bookEvent });
		eventEmitter.broadcast({ type: 'stopButtonEnable' });
		bannerSeen = false;
		const { feature } = stateGame.view;
		stateGame.gameType = bookEvent.gameType;
		stateGame.scatterCounter = 0;
		stateGame.anticipation = [...bookEvent.anticipation];
		stateGame.spinRandom = seededRandom(boardSeed(bookEvent.board));
		cast('ready');
		// the track that belongs here; it is running already unless something has stopped it
		music(musicOf(stateGame.view));

		const paddingBoard = strip(feature === 'glove' ? 'sale' : bookEvent.gameType);
		const pick = seededRandom(boardSeed(bookEvent.board) + 1);
		await Promise.all([
			// WHITE GLOVE SALE opens with two paddles up: they stay
			feature === 'glove' ? null : paddlesDown(),
			stateGameDerived.enhancedBoard.spin({
				revealEvent: { ...bookEvent, paddingPositions: paddingBoard.map((reel) => Math.floor(pick() * reel.length)) },
				paddingBoard,
			}),
		]);
		stateGame.anticipation = [];
		cast('settle');
		await wait(REEL.settle);
	},

	paddleRaise: async (bookEvent: BookEventOfType<'paddleRaise'>) => {
		let longest = 0;
		await raisePaddles(bookEvent.paddles, stateGame.before.digits, turnWild, (length) => {
			longest = Math.max(longest, length);
			cast(length >= 2 ? 'gaze' : 'paddle');
		});
		// numbers that joined get a nod
		cast(longest >= 2 ? 'paddle' : 'settle');
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>) => {
		stateGame.currentWinTotal = bookEvent.totalWin;
		const before = stateGame.view.total + stateGame.view.tumble;
		await wait(LINES.delay);
		cast('winSmall');
		roomPose('cheer');
		lineSounds(bookEvent);
		await eventEmitter.broadcastAsync({
			type: 'winLinesShow',
			wins: bookEvent.wins.map((win) => ({ lineIndex: win.meta.lineIndex, positions: win.positions, win: win.win })),
			total: bookEvent.totalWin,
			// WIN goes up with every price that is hung, not after all of them are gone again
			onpaid: (sum, count) => {
				stateBet.winBookEventAmount = Math.min(before + sum, config.betModes.base.max_win * 100);
				if (count > 1) sound('reserve_tick', { rate: 1 + 0.05 * Math.min(12, count - 1) });
			},
		});
		eventEmitter.broadcast({ type: 'winLinesHide' });
		roomPose('rest');
	},

	/** the line wins of the spin so far, before the multiplier: WIN counts up with every group */
	updateTumbleWin: async (bookEvent: BookEventOfType<'updateTumbleWin'>) => {
		stateBet.winBookEventAmount = stateGame.view.total + bookEvent.amount;
		noteShown('win', stateBet.winBookEventAmount);
		await wait(LINES.after);
	},

	rowPush: async (bookEvent: BookEventOfType<'rowPush'>) => {
		const { feature, justWon } = stateGame.before;
		// A step of the sale is a place to come back to: the whole session is one reveal.
		if (feature === 'glove' && justWon) recordBookEvent({ bookEvent });
		stateGame.winningCells = [];
		sound('row_slide');
		const tier = showTier();
		await Promise.all(
			stateGame.board.map((reel, index) =>
				reel.pushDown({ ...bookEvent.newRow[index] }, justWon
					? { hop: PUSH.hop[tier], pause: PUSH.pause[tier], fall: PUSH.fall[tier], delay: PUSH.reelGap[tier] * index }
					: { hop: 0, pause: 0, fall: PUSH.quickFall[tier], delay: 0 }),
			),
		);
		landThud();
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: justWon ? 0.22 : 0.1 });
		await wait(justWon ? PUSH.after : PUSH.quickAfter);
	},

	swanCall: async (bookEvent: BookEventOfType<'swanCall'>) => {
		cast('gaze');
		await swanBeat({
			seated: stateGame.scene === 'mg',
			...bookEvent,
			onAnswer: (woke) => cast(woke ? 'winSmall' : 'dud'),
		});
	},

	bidRead: async (bookEvent: BookEventOfType<'bidRead'>, { bookEvents }: BookEventContext) => {
		if (stateGame.view.feature === 'glove') {
			eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'sale_tension', fade: 0.1 });
			sound('gavel_tap');
			await notice(say('ui.saleClosed'), 'closed', FEATURE.saleClosed);
		}
		// x1 multiplies nothing: no gavel, the lines have said it all
		if (bookEvent.value <= 1) return;
		const amount = settledAmount(bookEvents, bookEvent) ?? bookEvent.amount;
		if (amount >= 2000) eventEmitter.broadcast({ type: 'soundHeavy' });
		await strikeGavel({
			lineWin: bookEvent.lineWin,
			value: bookEvent.value,
			length: bookEvent.length,
			amount,
			onRaise: (hitIn) => cast('gavel', hitIn),
			onHit: () => {
				cast('struck');
				if (amount >= 5000) sound('crowd_cheer', { delay: 0.15 });
				else if (amount >= 2000 && stateGame.scene !== 'mg') sound('swan_honk', { delay: 0.25 });
			},
			onShown: (value) => {
				noteShown('sold', value);
				stateBet.winBookEventAmount = Math.min(stateGame.view.total + value, config.betModes.base.max_win * 100);
				noteShown('win', stateBet.winBookEventAmount);
			},
		});
	},

	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		stateBet.winBookEventAmount = stateGame.view.total + bookEvent.amount;
		bannerSeen = await showBanner(bookEvent.amount, bookEvent.winLevel);
	},

	/** the cap: there is no setWin on such a round, this is its banner */
	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
		bannerSeen = await showBanner(bookEvent.amount, 5);
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		const paid = bookEvent.amount > stateGame.before.total;
		stateBet.winBookEventAmount = bookEvent.amount;
		noteShown('win', bookEvent.amount);
		if (paid && !bannerSeen) await wait(ROUND.winHold);
		cast('settle');
		if (stateGame.view.feature === 'reserve') await wait(FEATURE.betweenSpins);
	},

	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>) => {
		cast('trigger');
		roomPose('gasp');
		eventEmitter.broadcast({ type: 'soundMusicOff', seconds: 0.3 });
		eventEmitter.broadcast({ type: 'soundMusicNext', name: musicOf(stateGame.view) });
		eventEmitter.broadcast({ type: 'soundHeavy' });
		sound('feature_trigger');
		// the scatters are where the pushes have taken them; one that has left the board has nothing to light
		const positions = cellsNow(bookEvent.positions, stateGame.view.pushes, BOARD_DIMENSIONS.y);
		eventEmitter.broadcast({ type: 'scatterBurst', positions });
		await Promise.all([lightCells(positions), wait(FEATURE.scatterLight)]);

		eventEmitter.broadcast({ type: 'uiHide' });
		sound('transition');
		await eventEmitter.broadcastAsync({ type: 'doorsShut' });
		resetBoardMarks();
		placeSeats([0, 0, 0, 0, 0]);
		setHall(stateGame.view, { quiet: true });
		await wait(FEATURE.doorsHold);
		stateGame.featureSplashShow = true;
		eventEmitter.broadcast({
			type: 'featureCardShow',
			feature: bookEvent.feature,
			spins: bookEvent.totalFs,
			lines: stateGame.view.saleTarget,
			reserveStart: bookEvent.reserveStart,
		});
		sound('fs_intro');
		// the horns first, then the feature's own track from its first bar; the sale's begins with the sale (saleStart)
		if (bookEvent.feature !== 'glove') music('bgm_feature', FEATURE_MUSIC_AFTER);
		await eventEmitter.broadcastAsync({ type: 'doorsOpen' });
		await eventEmitter.broadcastAsync({ type: 'featureCardWait', ms: seconds(FEATURE.card) * 1000 });
		eventEmitter.broadcast({ type: 'featureCardHide' });
		if (bookEvent.feature !== 'glove') music('bgm_feature');
		stateGame.featureSplashShow = false;
		eventEmitter.broadcast({ type: 'uiShow' });
		await wait(FEATURE.beforeFirstSpin);
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		resetBoardMarks();
		stateUi.freeSpinCounterShow = true;
		stateUi.freeSpinCounterCurrent = bookEvent.amount + 1;
		stateUi.freeSpinCounterTotal = bookEvent.total;
	},

	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>) => {
		cast('trigger');
		sound('retrigger');
		const positions = cellsNow(bookEvent.positions, stateGame.view.pushes, BOARD_DIMENSIONS.y);
		eventEmitter.broadcast({ type: 'scatterBurst', positions });
		void lightCells(positions);
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		await notice(say('ui.moreFreeSpins', { n: bookEvent.totalFs - stateGame.before.spins }), 'good', FEATURE.retrigger);
	},

	/** counted as the paddles go up; the number itself leaves when the spin is over */
	reserveCount: async (bookEvent: BookEventOfType<'reserveCount'>) => {
		stateGame.reserve.target = bookEvent.target;
		stateGame.reserve.count = Math.min(bookEvent.count, bookEvent.target);
		sound('reserve_tick', { rate: 1 + stateGame.reserve.count * 0.06 });
	},

	reserveUp: async (bookEvent: BookEventOfType<'reserveUp'>) => {
		const leaving = stateGame.before.reserve;
		const settle = () => {
			stateGame.reserve.crossing = 0;
			stateGame.reserve.lowest = bookEvent.reserve;
			stateGame.reserve.target = bookEvent.target;
			stateGame.reserve.count = Math.min(bookEvent.count, bookEvent.target);
		};
		// after the last spin there is no paddle left for it to matter to
		if (stateGame.view.spin >= stateGame.view.spins) return settle();
		cast('paddle');
		stateGame.reserve.crossing = leaving;
		sound('reserve_up');
		duck(-5, 1.2);
		await notice(say('ui.noMore', { n: leaving }), 'good', FEATURE.reserveUp);
		settle();
	},

	saleStart: async (bookEvent: BookEventOfType<'saleStart'>) => {
		stateGame.sale = { count: 0, target: bookEvent.target, show: true, going: 0 };
		eventEmitter.broadcast({ type: 'soundSaleDrive', count: 0 });
		music('bgm_sale');
		const paddles = bookEvent.digits.flatMap((digit, reel) => (digit ? [{ reel, row: 0, digit, kind: 'open' as const }] : []));
		await raisePaddles(paddles, [0, 0, 0, 0, 0], () => {}, () => cast('paddle'), { fromBoard: false });
	},

	saleCount: async (bookEvent: BookEventOfType<'saleCount'>) => {
		stateGame.sale.count = bookEvent.count;
		eventEmitter.broadcast({ type: 'soundSaleDrive', count: bookEvent.count });
		const left = bookEvent.target - bookEvent.count;
		// a tick for every line, up to the two that are called out
		const ticks = Math.min(3, bookEvent.count - stateGame.before.saleCount);
		if (left > 2 || left <= 0) for (let n = 0; n < ticks; n++) sound('sale_tick', { rate: 1 + 0.012 * (bookEvent.count - ticks + 1 + n), delay: n * 0.07 });
		if (left === 1 || left === 2) eventEmitter.broadcast({ type: 'soundLoop', name: 'sale_tension', fade: 0.2 });
		else eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'sale_tension', fade: 0.1 });
		// one line left is GOING... GOING..., two is GOING...; each is said once
		const step = left === 1 ? 2 : left === 2 ? 1 : 0;
		if (step <= stateGame.sale.going) return;
		stateGame.sale.going = step;
		cast('going');
		roomPose('look');
		sound(step === 2 ? 'sale_going_2' : 'sale_going_1');
		duck(step === 2 ? -6 : -4, seconds(FEATURE.going));
		await notice(say(step === 2 ? 'ui.goingTwice' : 'ui.goingOnce'), 'going', FEATURE.going);
		roomPose('rest');
	},

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>) => {
		resetBoardMarks();
		eventEmitter.broadcast({ type: 'uiHide' });
		stateGame.featureSplashShow = true;
		cast('winBig');
		eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'sale_tension', fade: 0.1 });
		eventEmitter.broadcast({ type: 'soundMusicOff', seconds: 0.4 });
		eventEmitter.broadcast({ type: 'soundMusicNext', name: 'bgm_base' });
		sound('fs_outro');
		eventEmitter.broadcast({ type: 'featureTotalShow' });
		eventEmitter.broadcast({ type: 'soundLoop', name: 'count_loop' });
		await eventEmitter.broadcastAsync({
			type: 'featureTotalCount',
			amount: bookEvent.amount,
			winLevelData: withMaxWin(winLevelMap[bookEvent.winLevel as WinLevel], bookEvent.amount),
			feature: stateGame.before.feature === 'glove' ? 'glove' : 'reserve',
			// the spin it ended on: the maximum win can end it before the last one
			spins: stateGame.before.spin || stateGame.before.spins,
			lines: stateGame.before.saleCount,
		});
		noteShown('outro', bookEvent.amount);
		sound('transition');
		await eventEmitter.broadcastAsync({ type: 'doorsShut' });
		eventEmitter.broadcast({ type: 'featureTotalHide' });
		stateGame.featureSplashShow = false;
		setHall(stateGame.view);
		placeSeats(stateGame.view.digits);
		stateGameDerived.enhancedBoard.settle(INITIAL_BOARD);
		await wait(FEATURE.doorsHold);
		eventEmitter.broadcast({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'doorsOpen' });
		cast('settle');
	},

	/** the round is over; whatever a broken feature may have left is put away here */
	finalWin: async () => {
		roomPose('rest');
		if (stateGame.view.feature === 'none' && stateGame.scene !== 'mg') setHall(stateGame.view);
	},

	/** a resumed round: the whole table at once, no show (game/utils.ts convertTorResumableBet) */
	createBonusSnapshot: async (bookEvent: BookEventOfType<'createBonusSnapshot'>) => {
		const { view } = bookEvent;
		resetBoardMarks();
		if (view.feature !== 'none' || stateGame.scene !== 'mg') setHall(view);
		stateGame.gameType = view.gameType;
		stateGameDerived.enhancedBoard.settle((view.board as RawSymbol[][] | null) ?? INITIAL_BOARD);
		placeSeats(view.digits);
		stateBet.winBookEventAmount = view.total + view.tumble;
	},
};
