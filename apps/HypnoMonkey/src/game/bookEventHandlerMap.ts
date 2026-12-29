import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { winLevelMap, type WinLevelData } from './winLevelMap';
import { plaqueLevelForAmount } from './winTiers';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol, SymbolName } from './types';
import { BOARD_DIMENSIONS } from './constants';
import config from './config';
import { featureTotal } from './featureTotal';
import {medusaAnimations} from './animationTimeline';
import { actsRemainingMs, clearAllActs } from './symbolFrameAct';
import { liveActCells } from './frameActLive.svelte';

/**
 * A drawn landing or WIN act (symbolFrameAct.ts) must show its last drawing before the next thing covers or moves its
 * cell: the tumble (winners turn to light and burst), a big-win plaque, the free-game end plaque, the next free spin.
 * Never more than one act; 0 when none is running. Normal play: the 1.30 s mark already holds the win act, so this
 * waits only for a late landing. Turbo: the shared 500 ms mark contains every drawn win act, so the frame and
 * amount stay on until the whole act is done. NOT before the scatter pay or the feature trigger: there the win carries a
 * Scatter's running landing act on (startAct does not restart it); waiting first would play it twice.
 */
const letLandingActsFinish = async () => {
	const landing = actsRemainingMs();
	if (landing > 0) await waitForTimeout(landing + 17);
};

// The math numbers the reels after the one where the third Aegis landed 1, 2,
// 3… (anticipation_triggers = 3, one short of the four that open free spins).
// Only value 1 is worth teasing: the very next reel, the single point in the
// round where one more Aegis decides the outcome.
//
// EXACTLY that value, not >=. A higher value means the feature is already won,
// nothing is left in suspense, and an anticipated reel costs real time — its
// padding is reelPaddingMultiplierAnticipated (8) against 1.2 for a normal reel,
// so it waits several times longer before it even starts falling. With >=, every
// bought round would open on a run of teased reels after the outcome was paid for.
const gateAnticipation = (anticipation: number[]) =>
	anticipation.map((value) => (value === 1 ? value : 0));

// Only these levels get the full plaque. setWin fires once per SPIN, not once per
// round, so celebrating every one would put a banner over most free spins. Small
// wins just move the ticker, which setTotalWin is already doing.
const isCelebratedWinLevel = (winLevelData: WinLevelData | undefined) =>
	winLevelData?.type === 'big';

/** One symbol reaching a paying count. */
export type ScatterWinDatum = {
	symbol: SymbolName;
	positions: Position[];
	win: number;
	overlay: Position;
};

const winLevelSoundsPlay = ({ winLevelData, blastTier }: { winLevelData: WinLevelData; blastTier?: 1 | 2 | 3 | 4 | 5 }) => {
	if (winLevelData?.alias === 'max') eventEmitter.broadcastAsync({ type: 'uiHide' });
	if (winLevelData?.sound?.sfx) {
		eventEmitter.broadcast({ type: 'soundOnce', name: winLevelData.sound.sfx });
	}
	// Deliberately NOT switching to winLevelData.sound.bgm: switching pauses the
	// running bed and restarts it from the top afterwards. Keep it playing.
	if (winLevelData?.type === 'big') {
		eventEmitter.broadcast({
			type: 'soundBigWinBlast',
			tier: blastTier ?? (Math.min(5, Math.max(1, winLevelData.level - 5)) as 1 | 2 | 3 | 4 | 5),
		});
		eventEmitter.broadcast({ type: 'soundMedusa', cue: 'laugh' });
		eventEmitter.broadcast({
			type: 'medusaAction',
			animation: winLevelData.alias === 'max' ? 'win_max' : 'win_big',
		});
		eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
	}
};

const winLevelSoundsStop = () => {
	eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
	eventEmitter.broadcast({ type: 'medusaPose', pose: 'idle' });
	if (stateGame.gameType === 'freegame') {
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
	} else {
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
	}
	eventEmitter.broadcastAsync({ type: 'uiShow' });
};

/**
 * Where an event stands in the list being played. Number AND type: a replay or a resumed round plays
 * `[createBonusSnapshot, ...events]` and the snapshot also carries index 0, so by number alone the first reveal of
 * every replay found the snapshot, read itself as the next reveal, and lost its watches (self-check [171], 12-23).
 */
const positionOf = (bookEvents: BookEvent[], bookEvent: BookEvent) =>
	bookEvents.findIndex((event) => event.index === bookEvent.index && event.type === bookEvent.type);

/**
 * The multipliers of the applied throw that this tumble is the last refill
 * before. hypnoThrow only arrives once the chain is over, but the watches are
 * shown riding this refill (research/goo1000_rhythm), so read ahead in the book.
 */
const watchesForLastRefill = (
	bookEvent: BookEventOfType<'tumbleBoard'>,
	bookEvents: BookEvent[],
): number[] => {
	const start = positionOf(bookEvents, bookEvent);
	if (start < 0) return [];
	for (const next of bookEvents.slice(start + 1)) {
		if (next.type === 'tumbleBoard' || next.type === 'reveal') return [];
		if (next.type === 'hypnoThrow') return next.applied ? next.multipliers : [];
	}
	return [];
};

const animateSymbols = async ({ positions }: { positions: Position[] }) => {
	// Only animate symbols in visible rows (1..numRows) — padding rows (0 and
	// numRows+1) have no oncomplete callback and would freeze the game forever.
	const visiblePositions = positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y);
	if (visiblePositions.length === 0) return;
	eventEmitter.broadcast({ type: 'boardShow' });
	await eventEmitter.broadcastAsync({
		type: 'boardWithAnimateSymbols',
		symbolPositions: visiblePositions,
	});
};

/** Share of base-game spins without watches on which the hypnotist still throws. */
const EMPTY_THROW_CHANCE = 0.4;
/**
 * 12-09 (approved games act on every spin and every win; Tunnel 12-07, Sumo 11-26): a spin with no
 * watches reacts on its first win (react_small); before 12-09 a plain win had no cast act at all
 * (22 % of base spins, math v5). Set by reveal, read by winInfo. Never fired over a throw: cutting
 * a gaze would put the hip drawing on a pointing arm (A17).
 */
let castReactsOnWin = false;

/** Pace tier shared by the win marks and anything else that has four speeds. */
const currentPace = () =>
	stateGame.gameType === 'freegame'
		? stateBet.isTurbo
			? ('turboFreegame' as const)
			: ('freegame' as const)
		: stateBet.isTurbo
			? ('turbo' as const)
			: ('normal' as const);

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		// the next free spin: a Scatter that landed on the last one (a spin that paid nothing ends ~0.2 s after the
		// reels stop) finishes its act before this board falls out. Base-game rounds wait in actor.ts (autoplay /
		// Space-hold only). First thing in the handler, so the stop button is not live on a board at rest.
		if (bookEvent.gameType === 'freegame') await letLandingActsFinish();
		clearAllActs();
		liveActCells.clear();
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		// A reveal starts a fresh tumble sequence; the previous chain's readout must
		// not carry over. Medusa's running total is NOT touched — it survives every
		// reveal inside a feature.
		stateGame.tumbleWin = 0;
		stateGame.tumbleChain = 0;
		eventEmitter.broadcast({ type: 'medusaPose', pose: 'idle' });
		eventEmitter.broadcast({ type: 'hypnoWatchClear' });

		// No-win multipliers also enter with the initial board, never over a landed totem.
		const start = positionOf(bookEvents, bookEvent);
		let throwEvent: BookEventOfType<'hypnoThrow'> | undefined;
		for (const next of bookEvents.slice(start + 1)) {
			if (next.type === 'reveal' || next.type === 'tumbleBoard') break;
			if (next.type === 'hypnoThrow') { if (!next.applied) throwEvent = next; break; }
		}
		const revealBoard = bookEvent.board.map((column) => column.map((raw) => ({ ...raw })));
		if (throwEvent) {
			const slots = revealBoard.flatMap((column, reel) => column.flatMap((raw, row) =>
				row >= 1 && row <= BOARD_DIMENSIONS.y && raw.name !== 'S' ? [{ reel, row }] : []));
			throwEvent.multipliers.forEach((value, i) => {
				const slot = slots[Math.floor((i + 0.5) * slots.length / throwEvent!.multipliers.length)];
				if (slot) revealBoard[slot.reel][slot.row].watchValue = value;
			});
			eventEmitter.broadcast({ type: 'hypnoWatchReveal', pace: currentPace(), count: throwEvent.multipliers.length });
		}
		{
			// this reveal up to the next one: does a watch come in, does anything pay
			const reveals = bookEvents.slice(start + 1);
			const end = reveals.findIndex((event) => event.type === 'reveal');
			const own = end < 0 ? reveals : reveals.slice(0, end);
			const throws = own.some((event) => event.type === 'hypnoThrow');
			const pays = own.some((event) => event.type === 'winInfo');
			// a Scatter trigger has its own act (react_small, then win_big): do not play it twice
			castReactsOnWin = !throws && pays && !own.some((event) => event.type === 'freeSpinTrigger' || event.type === 'freeSpinRetrigger');
			if (import.meta.env.DEV) ((window as any).__castLog ??= []).push({ spin: bookEvent.gameType, throws, pays, react: castReactsOnWin, t: Math.round(performance.now()) }); // DEVLOG-1209
			if (!throws && !pays && bookEvent.gameType === 'basegame') {
				if (Math.random() < EMPTY_THROW_CHANCE) {
					// Stone 11-03: MG throws more often, an empty throw is fine. Pure
					// cast acting, never on a spin that throws for real.
					const fast = stateBet.isTurbo;
					eventEmitter.broadcast({ type: 'medusaAction', animation: fast ? 'gaze_turbo' : 'gaze' });
					eventEmitter.broadcast({ type: 'soundMedusa', cue: 'gaze', speed: fast ? 1.5 : 1 });
				} else {
					// 12-09: the rest of the dead spins get the fidget (MG's has no drawing swap, so the
					// next spin's gaze may cut it anywhere)
					eventEmitter.broadcast({ type: 'medusaAction', animation: 'idle_fidget' });
				}
			}
		}
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		// reference: a free spin empties its board like a base spin, reel by reel left to right (the
		// shared spin would drop the whole board at once); a base spin already did this before its
		// book arrived
		if (bookEvent.gameType === 'freegame' && stateGame.board.some((reel) => reel.reelState.motion === 'stopped')) {
			await stateGameDerived.enhancedBoard.preSpin({ paddingBoard: config.paddingReels[bookEvent.gameType] as RawSymbol[][] });
		}
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: {
				...bookEvent,
				board: revealBoard,
				anticipation: gateAnticipation(bookEvent.anticipation),
			},
			paddingBoard: config.paddingReels[bookEvent.gameType] as RawSymbol[][],
		});
		// Stone 11-11 (Dragon Tide): an x100+ watch knocks the picture; the round waits for the board
		// to be still, and a wasted throw holds so the value can be read before the watches crack.
		if (throwEvent) await eventEmitter.broadcastAsync({ type: 'hypnoWatchSettle', pace: currentPace(), wasted: true });
	},

	/**
	 * One evaluation pass. Every symbol that reached a paying count is marked and
	 * its amount shown at the centre of the group. With no wild on the strips a
	 * cell belongs to exactly one symbol's group, so there is nothing to dedupe.
	 */
	winInfo: async (bookEvent: BookEventOfType<'winInfo'>) => {
		stateGame.tumbleChain += 1;
		if (castReactsOnWin) {
			castReactsOnWin = false;
			eventEmitter.broadcast({ type: 'medusaAction', animation: 'react_small' });
		}

		const wins: ScatterWinDatum[] = bookEvent.wins.map((win) => ({
			symbol: win.symbol,
			positions: win.positions,
			win: win.win,
			overlay: win.meta.overlay,
		}));

		// The pluck marks the win. Stone cracks are scheduled by ScatterWins at
		// the actual petrification boundary, after the symbol's acting beat.
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_standard' });

		await eventEmitter.broadcastAsync({
			type: 'scatterWinsShow',
			wins,
			pace: currentPace(),
		});
	},

	updateTumbleWin: async (bookEvent: BookEventOfType<'updateTumbleWin'>) => {
		stateGame.tumbleWin = bookEvent.amount;
	},

	/**
	 * The winning cells turn to stone and crumble, and the board refills from
	 * above. The marks are dropped first: they belong to symbols that are about to
	 * stop existing.
	 */
	tumbleBoard: async (bookEvent: BookEventOfType<'tumbleBoard'>, { bookEvents }: BookEventContext) => {
		// a Scatter still in its landing act may sit above a winner and fall with the survivors
		await letLandingActsFinish();
		// the frames stay up until the winners swell white (TumbleLayer hides them)
		const watches = watchesForLastRefill(bookEvent, bookEvents);
		await eventEmitter.broadcastAsync({
			type: 'tumbleRun',
			explodingSymbols: bookEvent.explodingSymbols,
			newSymbols: bookEvent.newSymbols,
			watches,
			pace: currentPace(),
		});
		// a watch that rode the refill in may be an x100+: let the board come to rest first
		if (watches.length) await eventEmitter.broadcastAsync({ type: 'hypnoWatchSettle', pace: currentPace(), wasted: false });
	},

	/**
	 * Medusa's throw, after the tumbling has finished (SPEC 3). On a winning spin
	 * the watches already rode the last refill onto the board (tumbleBoard), so
	 * this settles them: the readout builds "win × N" and then pays.
	 *
	 * Applied only when the spin had a tumble win; otherwise every orb shatters.
	 * In the free game `mult` is the running total after this throw, so it is
	 * stored as-is. The updateTumbleWin that follows carries the multiplied amount,
	 * so the orb has to land before it does or the payout jumps with nothing on
	 * screen to explain it.
	 */
	hypnoThrow: async (bookEvent: BookEventOfType<'hypnoThrow'>) => {
		const isFree = stateGame.gameType === 'freegame';
		await eventEmitter.broadcastAsync({
			type: 'hypnoThrow',
			multipliers: bookEvent.multipliers,
			applied: bookEvent.applied,
			mult: bookEvent.mult,
			baseWin: bookEvent.baseWin,
			totalWin: bookEvent.totalWin,
			toTotal: isFree,
			// a big-win plaque follows (25x+, winTiers): the sum holds longer and opens straight into it
			bigWin: plaqueLevelForAmount(bookEvent.totalWin) >= 6,
			pace: currentPace(),
		});
		if (isFree && bookEvent.applied) stateGame.medusaTotal = bookEvent.mult;
	},

	/** 4+ Aegis paying on their own when the chain ended. */
	scatterWin: async (bookEvent: BookEventOfType<'scatterWin'>) => {
		// no letLandingActsFinish(): a Scatter still landing carries its act on as its win (see above)
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		eventEmitter.broadcast({
			type: 'scatterBurst',
			positions: bookEvent.positions,
		});
		await animateSymbols({ positions: bookEvent.positions });
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>) => {
		// no letLandingActsFinish(): the triggering Scatter, often still landing, carries its act on as its win
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		eventEmitter.broadcast({ type: 'soundMedusa', cue: 'gasp' });
		// the hypnotist only tips his hat here; he winds up when the plaque comes in
		eventEmitter.broadcast({ type: 'medusaAction', animation: 'react_small' });
		eventEmitter.broadcast({
			type: 'scatterBurst',
			positions: bookEvent.positions,
		});
		const triggerStart = performance.now();
		await Promise.all(
			bookEvent.positions.map(async (position, index) => {
				await waitForTimeout(index * 120);
				await animateSymbols({ positions: [position] });
			}),
		);
		// reference §5.1 (Dragon Tide): the scatters' light 0.5-1.5 s, the plaque and the caster's
		// wind-up at ~2.2 s after the 4th scatter lands (the bar takes ~0.4 s to clear first)
		await waitForTimeout(Math.max(0, 1100 - (performance.now() - triggerStart)));
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// 天使奧丁 (research/xinstar-angelodin §5.1): the feature plaque comes in on
		// the BASE scene while the caster winds up and holds (Ready → ReadyLoop),
		// then he casts, a portal opens in the plaque and the free game appears
		// under a white flash.
		eventEmitter.broadcast({ type: 'medusaAction', animation: 'win_big' });
		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'jng_intro_fs' });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinIntroUpdate',
			totalFreeSpins: bookEvent.totalFs,
		});
		eventEmitter.broadcast({ type: 'medusaAction', animation: 'gaze' });
		eventEmitter.broadcast({ type: 'soundMedusa', cue: 'gaze' });
		let swappedAt = performance.now();
		await eventEmitter.broadcastAsync({
			type: 'transition',
			kind: 'portal',
			tone: 'violet',
			oncover: () => {
				// the plaque stays up until the spiral has swallowed it
				swappedAt = performance.now();
				eventEmitter.broadcast({ type: 'freeSpinIntroHide' });
				eventEmitter.broadcast({ type: 'medusaPose', pose: 'idle' });
				stateGame.gameType = 'freegame';
			},
			onreveal: () => {
				eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
				eventEmitter.broadcast({ type: 'medusaAction', animation: 'fg_trigger' });
			},
		});
		stateGame.gameType = 'freegame';
		// The running-total plate opens at 0 and has to be on screen before the
		// first free spin, or a second feature in one session would open showing
		// the previous feature's final total.
		stateGame.medusaTotal = 0;
		eventEmitter.broadcast({ type: 'medusaTotalShow' });
		eventEmitter.broadcast({ type: 'boardFrameGlowShow' });
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		// `current: 1`, not undefined: the first updateFreeSpin is a moment away,
		// and undefined would leave the counter showing the last feature's value.
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: 1,
			total: bookEvent.totalFs,
		});
		stateUi.freeSpinCounterCurrent = 1;
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerButtonShow' });
		eventEmitter.broadcast({ type: 'drawerFold' });
		// reference §5.1: the first free spin comes 1.5 s after the scene swapped under the flash
		await waitForTimeout(Math.max(0, 1500 - (performance.now() - swappedAt)));
	},

	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		// `amount` is already the 1-based index of the spin about to be played: the
		// math sends updateFreeSpin(amount=N) right before the Nth reveal.
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: bookEvent.amount,
			total: bookEvent.total,
		});
		stateUi.freeSpinCounterCurrent = bookEvent.amount;
		stateUi.freeSpinCounterTotal = bookEvent.total;
	},

	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>) => {
		// no letLandingActsFinish(): as freeSpinTrigger
		// Same bell moment as the initial trigger: three Aegis add five spins.
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_freespin' });
		eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		eventEmitter.broadcast({ type: 'medusaAction', animation: 'react_small' });
		await Promise.all(
			bookEvent.positions.map(async (position, index) => {
				await waitForTimeout(index * 120);
				await animateSymbols({ positions: [position] });
			}),
		);
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		const extraSpins = Math.max(0, bookEvent.totalFs - stateUi.freeSpinCounterTotal);
		if (extraSpins > 0) {
			eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
			eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
			await eventEmitter.broadcastAsync({
				type: 'freeSpinIntroUpdate',
				totalFreeSpins: bookEvent.totalFs,
				extraSpins,
			});
			eventEmitter.broadcast({ type: 'freeSpinIntroHide' });
		}
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: stateUi.freeSpinCounterCurrent,
			total: bookEvent.totalFs,
		});
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
	},

	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>) => {
		await letLandingActsFinish();
		// the plaque shows the WHOLE round, trigger spin included (featureTotal)
		const total = featureTotal(bookEvent.amount);
		const winLevelData = winLevelMap[total.winLevel];

		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// reference §5.3: the end plaque comes in ~0.5 s after the last spin stops (the bar takes
		// ~0.4 s to clear first)
		await waitForTimeout(100);
		const fgEndStarted=performance.now();
		eventEmitter.broadcast({ type: 'medusaAction', animation: 'fg_end' });
		eventEmitter.broadcast({ type: 'soundMedusa', cue: 'glassesOn' });
		// The running-total plate stays up under the outro plaque — it is the
		// player's last look at what the feature built — and is hidden below.
		eventEmitter.broadcast({ type: 'boardFrameGlowHide' });
		eventEmitter.broadcast({ type: 'freeSpinOutroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel' });
		winLevelSoundsPlay({ winLevelData });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroCountUp',
			amount: total.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		eventEmitter.broadcast({ type: 'medusaTotalHide' });
		stateGame.medusaTotal = 0;
		stateUi.freeSpinCounterShow = false;
		await waitForTimeout(Math.max(0,medusaAnimations.fg_end.durationMs-(performance.now()-fgEndStarted)));
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
		// back through a gold portal (天使奧丁 FG_Board_End Out: a golden gate)
		await eventEmitter.broadcastAsync({type:'transition',kind:'portal',tone:'gold',oncover:()=>{eventEmitter.broadcast({type:'freeSpinOutroHide'});eventEmitter.broadcast({type:'medusaPose',pose:'idle'});stateGame.gameType='basegame';}});
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerUnfold' });
		eventEmitter.broadcast({ type: 'drawerButtonHide' });
	},

	/**
	 * Closes one spin's tumble sequence. Fires per spin, not per round, so only
	 * big-and-up gets the plaque; anything smaller has already been read out by the
	 * tumble counter and the win ticker.
	 */
	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		// plaques on Dragon Tide's tiers, from the amount (winTiers): BIG 25x ... EPIC 200x, MAX at the cap
		const winLevelData = winLevelMap[plaqueLevelForAmount(bookEvent.amount)];
		if (!isCelebratedWinLevel(winLevelData)) return;
		await letLandingActsFinish();

		eventEmitter.broadcast({ type: 'winShow' });
		// the plaque opens on BIG and climbs (Win.svelte sounds each tier it reaches)
		winLevelSoundsPlay({ winLevelData, blastTier: 1 });
		await eventEmitter.broadcastAsync({
			type: 'winUpdate',
			amount: bookEvent.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		await eventEmitter.broadcastAsync({ type: 'winHide' });
	},

	finalWin: async () => {
		// Safety net: finalWin is the last event of every book, so it is the one
		// place that can guarantee no feature panel is left up.
		if (stateUi.freeSpinCounterShow) {
			eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
			stateUi.freeSpinCounterShow = false;
		}
		if (stateGame.gameType !== 'basegame') {
			stateGame.gameType = 'basegame';
		}
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_end' });
	},

	createBonusSnapshot: async (bookEvent: BookEventOfType<'createBonusSnapshot'>) => {
		const { bookEvents } = bookEvent;

		function findLastBookEvent<T>(type: T) {
			return _.findLast(bookEvents, (bookEvent) => bookEvent.type === type) as
				| BookEventOfType<T>
				| undefined;
		}

		const lastFreeSpinTriggerEvent = findLastBookEvent('freeSpinTrigger' as const);
		const lastUpdateFreeSpinEvent = findLastBookEvent('updateFreeSpin' as const);
		const lastSetTotalWinEvent = findLastBookEvent('setTotalWin' as const);
		const lastMedusaThrowEvent = findLastBookEvent('hypnoThrow' as const);

		if (lastFreeSpinTriggerEvent) await playBookEvent(lastFreeSpinTriggerEvent, { bookEvents });
		if (lastUpdateFreeSpinEvent) playBookEvent(lastUpdateFreeSpinEvent, { bookEvents });
		if (lastSetTotalWinEvent) playBookEvent(lastSetTotalWinEvent, { bookEvents });

		// Restore the running total without replaying every throw that built it. A
		// free-game hypnoThrow carries the total either way (applied: the new one;
		// wasted: the unchanged one), so the last one after the trigger is enough.
		if (lastFreeSpinTriggerEvent) {
			stateGame.medusaTotal =
				lastMedusaThrowEvent && lastMedusaThrowEvent.index > lastFreeSpinTriggerEvent.index
					? lastMedusaThrowEvent.mult
					: 0;
			eventEmitter.broadcast({ type: 'medusaTotalShow' });
		}
	},
};
