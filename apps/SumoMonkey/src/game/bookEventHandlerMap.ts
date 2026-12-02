import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { SECOND } from 'constants-shared/time';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { playBookEvent } from './utils';
import { winLevelMap, type WinLevel, type WinLevelData } from './winLevelMap';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS } from './constants';
import config from './config';
import { actsRemainingMs } from './symbolFrameAct';

// Scatters needed for the feature (game_config freespin_triggers: 3/4/5).
const SCATTERS_TO_TRIGGER = 3;

// The math marks every reel after the one that landed the SECOND Scatter
// (1, 2, 3...). It used to be gated to values >= 2 — a rule inherited from Go
// Boomana, whose feature needed four — which skipped the one reel that could
// actually land the third Scatter and teased the reels after it instead, at
// 2.8s each: the tease ran on reels whose outcome no longer mattered.
//
// Now: tease from the reel after the second Scatter up to and including the
// reel that lands the third. Once the feature is decided, the remaining reels
// stop normally — the trigger celebration is the payoff, not more waiting.
const gateAnticipation = (anticipation: number[], board: { name: string }[][]) => {
	let scatters = 0;
	return anticipation.map((value, reel) => {
		const teased = scatters < SCATTERS_TO_TRIGGER && value > 0;
		// visible rows only: the reveal board carries a padding row at each end
		scatters += board[reel].slice(1, -1).filter((s) => s.name === 'S').length;
		return teased ? value : 0;
	});
};

// The meter as the maths would report it at `count` Rikishi.
const meterAt = (count: number) => {
	const { thresholds, mults } = config.banditMeter;
	const level = thresholds.filter((t: number) => count >= t).length;
	return { count, level, mult: mults[level], nextAt: thresholds[level] ?? null };
};

// A bought feature can open part-way up the meter (superbonus); a triggered one
// starts at zero.
const startMeterForActiveMode = () => {
	const mode = stateBet.activeBetModeKey.toLowerCase() as keyof typeof config.betModes;
	const info = config.betModes[mode] as { start_meter?: number } | undefined;
	return info?.start_meter ?? 0;
};

// The win lines of the round's last winInfo, kept so the board can keep showing
// them while it sits idle waiting for the next spin — otherwise the lines vanish
// a moment after they are drawn and a player who looked away has no way to see
// what actually paid. playBet owns the replay loop and its cancellation.
// One winning SYMBOL, not one line. A ways game has no line index — `ways` is
// the product of the per-reel counts and is the number shown to the player.
export type WinLineDatum = {
	symbol: string;
	kind: number;
	ways: number;
	win: number;
	positions: { reel: number; row: number }[];
	symbolCount: number;
};
let lastWinLines: WinLineDatum[] = [];
export const getLastWinLines = () => lastWinLines;
export const clearLastWinLines = () => {
	lastWinLines = [];
};

const winLevelSoundsPlay = ({ winLevelData }: { winLevelData: WinLevelData }) => {
	if (winLevelData?.alias === 'max') eventEmitter.broadcastAsync({ type: 'uiHide' });
	if (winLevelData?.sound?.sfx) {
		eventEmitter.broadcast({ type: 'soundOnce', name: winLevelData.sound.sfx });
	}
	// Deliberately NOT switching to winLevelData.sound.bgm. Those names
	// (bgm_winlevel_big..max) have no jungle audio file, so soundMusic routes them
	// to the template player and plays nothing — but on the way it pauses the
	// running bgm and clears currentBgm. The result was a big-win / free-game
	// total-win screen with the music bed gone silent, leaving only the 2.4s
	// coin-shimmer loop cycling on its own (the "music keeps repeating" report),
	// and — because currentBgm was cleared — the dedupe guard failed so the bgm
	// restarted from the top when it came back. Keeping the running bgm playing
	// under the blast + coin loop fixes both.
	//
	// The escalation per tier now comes from soundWinTier instead: a FANFARE laid
	// OVER the running bed, one per tier and each bigger than the last. It never
	// touches the bed, which is the whole reason it can exist where per-tier
	// music could not.
	if (winLevelData?.type === 'big') {
		// Blast accent as the big/super/mega/epic win presentation slams in
		eventEmitter.broadcast({ type: 'soundBigWinBlast' });
		eventEmitter.broadcast({ type: 'soundWinTier', tier: winLevelData.alias });
		eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
	}
};

const winLevelSoundsStop = () => {
	eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
	// Decided by the SCENE, never by the bet mode: the mode you bought is not
	// where you are; gameType is.
	const onFeatureScene = stateGame.gameType === 'freegame';
	eventEmitter.broadcast({
		type: 'soundMusic',
		name: onFeatureScene ? 'bgm_freespin' : 'bgm_main',
	});
	eventEmitter.broadcastAsync({ type: 'uiShow' });
};

const animateSymbols = async ({ positions }: { positions: Position[] }) => {
	// Only animate symbols in visible rows (1..numRows) — padding rows (0 and
	// numRows+1) have no oncomplete callback and would freeze the game forever.
	const visiblePositions = positions.filter((p) => p.row >= 1 && p.row <= stateGame.rows);
	if (visiblePositions.length === 0) return;
	eventEmitter.broadcast({ type: 'boardShow' });
	await eventEmitter.broadcastAsync({
		type: 'boardWithAnimateSymbols',
		symbolPositions: visiblePositions,
	});
};

// A Rikishi, torii or Prize Medallion that landed on the last reel is still in its drawn landing act (or a winning
// symbol in its win act; symbolFrameAct.ts) a few tenths of a second after the reels stop. Each presentation below that
// clears the board, lifts copies off it or covers it waits for that first: never more than one act (about 0.6 s),
// nothing when none is running. Idle acts do not count.
const letLandingActsFinish = async () => {
	const ms = actsRemainingMs();
	if (ms > 0) await waitForTimeout(ms + 17);
};

const expandBoard = async (bookEvent: BookEventOfType<'boardExpand'>) => {
	if (bookEvent.rows <= stateGame.rows) return;
	// the dohyo rising slides every row: a landing act still running is let finish first (both callers: the
	// boardExpand event and banditMeter)
	await letLandingActsFinish();
		stateGame.boardExpansion = { active: true, fromRows: bookEvent.fromRows, rows: bookEvent.rows, progress: 0 };
		// the dohyo rises after a DOSUKOI: the rikishi purifies the new ring with salt (frame-by-frame)
		eventEmitter.broadcast({ type: 'mascotSaltThrow' });
		await waitForTimeout(450);
		stateGame.rows = bookEvent.rows;
		await new Promise<void>((resolve) => {
			const start = performance.now();
			const tick = (now: number) => {
				const p = Math.min(1, (now - start) / 700);
				stateGame.boardExpansion.progress = 1 - (1 - p) ** 3;
				if (p < 1) requestAnimationFrame(tick); else resolve();
			};
			requestAnimationFrame(tick);
		});
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1.8 });
		eventEmitter.broadcast({ type: 'soundLadderUp', level: bookEvent.level });
		await waitForTimeout(950);
		stateGame.boardExpansion.active = false;
};

// Does this spin (up to the next reveal) go on to a move of the rikishi's that is timed to the presentation?
const cuedMoveFollows = (bookEvent: BookEvent, bookEvents: BookEvent[]) => {
	for (const e of bookEvents) {
		if (e.index <= bookEvent.index) continue;
		if (e.type === 'reveal') return false;
		if (e.type === 'freeSpinTrigger' || e.type === 'boardExpand') return true;
		if (e.type === 'setWin' && winLevelMap[e.winLevel as WinLevel]?.type === 'big') return true;
		if (e.type === 'banditMeter' && (e.level > stateGame.banditMeter.level || (e.rows ?? 0) > stateGame.rows)) return true;
	}
	return false;
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		// the previous free spin paid nothing: its landing acts would be cleared by the next reveal a moment after
		// the stop. Free spins only: a base-game round is started by the player and is never held back. First thing
		// in the handler, so the stop button is not live on a board at rest.
		if (bookEvent.gameType === 'freegame') await letLandingActsFinish();
		// the rikishi drops into his crouch as the reels go and holds it until they have all stopped (review 2026-11-26:
		// on the 71% of spins that pay nothing he had only the idle); the lowest beat, anything else takes over from it
		eventEmitter.broadcast({ type: 'mascotReady' });
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		stateGame.rows = bookEvent.board[0].length - 2;
		stateGame.sourceRows = stateGame.rows;

		// Clear the previous spin's collection HERE, one line before the reels are
		// released, so its flying sacks never sit over a board that is moving.
		eventEmitter.broadcast({ type: 'banditCollectClear' });

		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation: gateAnticipation(bookEvent.anticipation, bookEvent.board) },
			paddingBoard: config.paddingReels[bookEvent.gameType] as RawSymbol[][],
			// Turbo does not apply to the free game's reels. It still applies to
			// everything around them — no pre-spin wind-up on autoplay, the short
			// win-line volley, doubled spine timeScale — so turbo is still faster
			// here, just not instant. SPIN_OPTIONS_TURBO_FREEGAME carries the pace.
			isTurboOverride: bookEvent.gameType === 'freegame' ? false : undefined,
		});
		// every reel has stopped: he stands up out of the crouch
		eventEmitter.broadcast({ type: 'mascotReadyEnd' });
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
	},
	boardExpand: async (bookEvent: BookEventOfType<'boardExpand'>) => expandBoard(bookEvent),
	freeSpinRetrigger: async (bookEvent: BookEventOfType<'freeSpinRetrigger'>) => {
		eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current: undefined, total: bookEvent.totalFs });
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
	},
	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_small' });
		// every win gets a move from the rikishi (Mascot.svelte, review 2026-11-26): a punch under 1x, the pump from 1x.
		// Not when this spin goes on to a cued move of his (big-win stomp, trigger salt, rung punch, dohyo salt): a drawn
		// move is never cut, so a pump now would push the cue off its beat. The cue is his answer then.
		if (!cuedMoveFollows(bookEvent, bookEvents)) eventEmitter.broadcast({ type: 'mascotWinReact', x: bookEvent.totalWin / 100 });

		// One entry per winning SYMBOL, not per line — a ways game has no lines to
		// enumerate. `positions` already lists every cell that took part, which is
		// what gets lit; `ways` is the headline number.
		const winLineData = bookEvent.wins.map((win) => ({
			symbol: win.symbol,
			kind: win.kind,
			ways: win.meta.ways,
			win: win.win,
			positions: win.positions,
			symbolCount: win.positions.length,
		}));

		// Free game and turbo use the short timing. WinWays owns the symbol win
		// animations too — it fires them reel by reel (and dedupes positions shared
		// between symbols, which would otherwise hang waiting for a second
		// completion).
		const isFreeGame = stateGame.gameType === 'freegame';
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, fast: isFreeGame });

		eventEmitter.broadcast({ type: 'winLinesHide' });

		// Remembered for the idle replay, but only for base-game wins. A free
		// game or super spin tears the board down to base idle when it ends
		// (finalWin), so replaying a feature spin's lines afterwards would draw
		// them over symbols that are no longer there — the board the player is
		// looking at is not the board those lines were won on.
		if (stateGame.gameType === 'basegame') lastWinLines = winLineData;
		else lastWinLines = [];
	},
	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},
	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>) => {
		// The base spin that triggered this may itself have paid, recording its win
		// lines for the idle replay. But the board is about to become a free game
		// and then be torn down to base idle, so those lines must not survive to be
		// replayed afterwards — clear them now, before any free spin that loses
		// throughout would leave them as the last thing recorded.
		lastWinLines = [];

		// Scatters landed on reels 3/4/5 — silence everything and ring the classic
		// free-game trigger bell, holding the moment for ~2s before the payoff.
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		// gold rings + sparks burst out of the scatters while the bell rings
		eventEmitter.broadcast({ type: 'scatterBurst', positions: bookEvent.positions });

		// EVERY trigger, not just four-plus Scatters.
		//
		// This was inherited from gen-3, where it made sense: there the bought
		// tiers land different Scatter counts because the count IS the spin count,
		// so bonus200 opens on four and the mascot celebrates. Here all three
		// bought tiers pay the same eight spins and therefore all show three
		// Scatters, which made the condition dead on every buy — the chest beat
		// simply stopped existing for anyone who bought the feature, which is how
		// most players reach it.
		//
		// It runs during the 3s bell hold, which is the only stretch of the trigger
		// long enough to watch him do it. Since 2026-11-19 it is the hand-drawn
		// salt throw (frame-by-frame, ~1.3 s) rather than a skeleton beat.
		eventEmitter.broadcast({ type: 'mascotSaltThrow' });
		// Review 2026-11-26 (v43, "Board/symbol animations could be improved"): filmed, this held 3 s with only the
		// burst, then played the Scatters' move three times; after the salt the board stood still for about 2 s, and
		// again after the moves. Now the Scatters pop and play their drawn act at once, the frame takes the hit, and a
		// second pass follows with the burst and the bell's answer while he finishes the salt. The
		// trigger is about 3 s instead of about 7, with no still stretch.
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1.2 });
		await animateSymbols({ positions: bookEvent.positions });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		eventEmitter.broadcast({ type: 'scatterBurst', positions: bookEvent.positions });
		await animateSymbols({ positions: bookEvent.positions });
		// (sfx_superfreespin is the shutter's own — it played here too, twice on
		// the same frame)
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// Enter the feature inside the blast's white-out. The swap used to happen
		// after the intro plaque had already counted up, which meant the blast
		// cleared onto the BASE scene and the background only changed later, hidden
		// behind the plaque. Now the grenade falls on the base board and the flash
		// reveals the free game — which is what the transition is for.
		await eventEmitter.broadcastAsync({
			type: 'transition',
			cover: () => {
				stateGame.gameType = 'freegame';
				// The meter opens where the mode says: superbonus starts at the first
				// rung. The maths never emits a banditMeter for that head start (it is
				// state, not an event), so the client derives it from the same number.
				stateGame.banditMeter = meterAt(startMeterForActiveMode());
				stateGame.rows = config.boardExpansion.rowsByLevel[stateGame.banditMeter.level];
				eventEmitter.broadcast({ type: 'banditCollectClear' });
			},
		});
		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'jng_intro_fs' });
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin' });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinIntroUpdate',
			totalFreeSpins: bookEvent.totalFs,
		});
		eventEmitter.broadcast({ type: 'freeSpinIntroHide' });
		eventEmitter.broadcast({ type: 'boardFrameGlowShow' });
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: undefined,
			total: bookEvent.totalFs,
		});
		stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerButtonShow' });
		eventEmitter.broadcast({ type: 'drawerFold' });
		// Present the starting replacement before the first feature reveal.
		// This is the mode's head start, so it awards no extra spins.
		const openingLevel = stateGame.banditMeter.level;
		if (openingLevel > 0) {
			await eventEmitter.broadcastAsync({
				type: 'banditLevelUp',
				level: openingLevel,
				levelsGained: openingLevel,
				mult: 1,
				spinsAdded: 0,
				opening: true,
			});
		}
	},
	// The Rikishi take every Medallion. The ways win (winInfo/setWin) has already been
	// shown; this is the second beat of the same spin, and the setWin after it
	// carries the spin's total.
	collect: async (bookEvent: BookEventOfType<'collect'>) => {
		// Base game: the collection draws a copy of every Medallion over its cell and tags over the Rikishi, so a
		// plate or Rikishi that landed on the last reel finishes its landing act first. Not in the free game: plates
		// play no landing act there (Symbol.svelte landsWithAct; the collection is the beat), and a Rikishi's act is
		// over before its tag appears (about 0.9 s into the collection).
		if (stateGame.gameType !== 'freegame') await letLandingActsFinish();
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing' });
		eventEmitter.broadcast({ type: 'mascotAcknowledge' });
		await eventEmitter.broadcastAsync({
			type: 'banditCollect',
			// reveal positions carry a padding row on top; the math's do not
			collectors: bookEvent.collectors.map((p) => ({ reel: p.reel, row: p.row + 1 })),
			sacks: bookEvent.sacks.map((p) => ({ reel: p.reel, row: p.row + 1, value: p.value * 100 })),
			perCollector: bookEvent.perCollector,
			mult: bookEvent.mult,
			amount: bookEvent.amount,
		});
		// The WIN box. The maths writes setTotalWin BEFORE the collection, and in
		// the base game never again for that spin, so the box stopped at the
		// ways win and never counted what the Rikishi took (book 671: box $0.40,
		// balance +$2.40). In free spins the next spin's setTotalWin restates the
		// same running total, so adding here only removes a one-spin lag there.
		stateBet.winBookEventAmount += bookEvent.amount;
	},
	// Free spins: a rung adds spins and replaces one low type in later reel draws.
	// Current-spin Ways and collection were already evaluated from its reveal.
	banditMeter: async (bookEvent: BookEventOfType<'banditMeter'>, { bookEvents }: BookEventContext) => {
		// a rung (full-screen ink cut-in) or the dohyo rising (rows slide) can follow a no-win Rikishi landing directly
		if (bookEvent.levelUp > 0 || (bookEvent.rows && bookEvent.rows > stateGame.rows)) await letLandingActsFinish();
		stateGame.banditMeter = {
			count: bookEvent.count,
			level: bookEvent.level,
			mult: bookEvent.mult,
			nextAt: bookEvent.nextAt,
		};
		if (bookEvent.rows && bookEvent.rows > stateGame.rows && !bookEvents.some((event) => event.type === 'boardExpand' && event.index > bookEvent.index && event.rows === bookEvent.rows)) {
			await expandBoard({ index: bookEvent.index, type: 'boardExpand', fromRows: stateGame.rows, rows: bookEvent.rows, level: bookEvent.level });
		}
		if (bookEvent.levelUp > 0) {
			eventEmitter.broadcast({ type: 'soundLadderUp', level: bookEvent.level });
			await eventEmitter.broadcastAsync({
				type: 'banditLevelUp',
				levelsGained: bookEvent.levelUp,
				level: bookEvent.level,
				mult: bookEvent.mult,
				spinsAdded: bookEvent.spinsAdded,
			});
			eventEmitter.broadcast({
				type: 'freeSpinCounterUpdate',
				current: undefined,
				total: bookEvent.totalFs,
			});
			stateUi.freeSpinCounterTotal = bookEvent.totalFs;
		}
	},
	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: bookEvent.amount + 1,
			total: bookEvent.total,
		});
		stateUi.freeSpinCounterCurrent = bookEvent.amount + 1;
		stateUi.freeSpinCounterTotal = bookEvent.total;
	},
	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>) => {
		// the outro plaque may follow the last free spin's stop directly
		await letLandingActsFinish();
		const winLevelData = winLevelMap[bookEvent.winLevel as WinLevel];

		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// gameType is NOT reset here — it moves to the transition's cover below.
		// Resetting it at this point dropped the player back onto the base
		// background while the outro plaque was still counting up their feature
		// win, so by the time the grenade fell the scene had already changed and
		// the blast revealed nothing. The feature should still look like the
		// feature until the blast ends it.
		eventEmitter.broadcast({ type: 'boardFrameGlowHide' });
		eventEmitter.broadcast({ type: 'freeSpinOutroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel' });
		winLevelSoundsPlay({ winLevelData });
		await eventEmitter.broadcastAsync({
			type: 'freeSpinOutroCountUp',
			amount: bookEvent.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'freeSpinOutroHide' });
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
		await eventEmitter.broadcastAsync({
			type: 'transition',
			cover: () => {
				stateGame.gameType = 'basegame';
				stateGame.rows = BOARD_DIMENSIONS.y;
				stateGame.sourceRows = stateGame.rows;
			},
		});
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerUnfold' });
		eventEmitter.broadcast({ type: 'drawerButtonHide' });
	},
	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		const winLevelData = winLevelMap[bookEvent.winLevel as WinLevel];
		// a big win's scrim dims the whole board (Win.svelte)
		if (winLevelData?.type === 'big') await letLandingActsFinish();

		eventEmitter.broadcast({ type: 'winShow' });
		winLevelSoundsPlay({ winLevelData });
		// the arena answers every win from 2x up (review 2026-11-19); the rikishi
		// answers the same levels in Mascot.svelte
		if (winLevelData.level >= 4) eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_crowd_cheer' });
		await eventEmitter.broadcastAsync({
			type: 'winUpdate',
			amount: bookEvent.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'winHide' });
	},
	finalWin: async (bookEvent: BookEventOfType<'finalWin'>) => {
		// Safety net: finalWin is the last event of every book, so close anything a
		// feature left open.
		if (stateUi.freeSpinCounterShow) {
			eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
			stateUi.freeSpinCounterShow = false;
		}

		if (stateGame.gameType !== 'basegame') {
			stateGame.gameType = 'basegame';
				stateGame.rows = BOARD_DIMENSIONS.y;
				stateGame.sourceRows = stateGame.rows;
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

		if (lastFreeSpinTriggerEvent) await playBookEvent(lastFreeSpinTriggerEvent, { bookEvents });
		if (lastUpdateFreeSpinEvent) playBookEvent(lastUpdateFreeSpinEvent, { bookEvents });
		if (lastSetTotalWinEvent) playBookEvent(lastSetTotalWinEvent, { bookEvents });

		const lastReveal = findLastBookEvent('reveal' as const);
		if (lastReveal) stateGameDerived.enhancedBoard.settle(lastReveal.board);
		const lastExpansion = findLastBookEvent('boardExpand' as const);
		stateGame.sourceRows = (lastReveal?.board[0].length ?? (BOARD_DIMENSIONS.y + 2)) - 2;
		stateGame.rows = lastExpansion && (!lastReveal || lastExpansion.index > lastReveal.index) ? lastExpansion.rows : (lastReveal?.board[0].length ?? (BOARD_DIMENSIONS.y + 2)) - 2;

		// Rebuild the meter: it is not recoverable from the board, and a resumed
		// round that showed it back at zero would tell the player they had lost a
		// climb they had actually made.
		const lastMeterEvent = findLastBookEvent('banditMeter' as const);
		if (lastMeterEvent) {
			if (lastMeterEvent.rows) stateGame.rows = lastMeterEvent.rows;
			stateGame.banditMeter = {
				count: lastMeterEvent.count,
				level: lastMeterEvent.level,
				mult: lastMeterEvent.mult,
				nextAt: lastMeterEvent.nextAt,
			};
		}
	},
};
