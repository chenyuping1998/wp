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
import type { Position } from './types';
import { BOARD_DIMENSIONS, HOLD_AND_SPIN_MODE_KEY } from './constants';
import config from './config';
import { wheelState } from './wheels.svelte';
import { musicClock } from './musicClock';

// On the BGM's grid (game/musicClock.ts, 2026-11-28): wins wait for the next point of the music's pulse so the hit
// lands with the beat. Turbo never waits; without music the wait is 0.
const toGrid = async (pulses: number) => {
	if (stateBet.isTurbo) return;
	const wait = musicClock.untilNext(pulses);
	if (wait > 0) await waitForTimeout(wait * 1000);
};

// The math emits anticipation[reel] = (scatters landed before that reel) - 1, so
// a value of 1 means the tease starts on the *second* scatter. Free spins need
// four, so teasing that early fires on most spins and stops meaning anything.
// Require three scatters already on the board (value >= 2) before any reel
// teases. Filtering the array here — rather than in utils-slots — keeps the
// slow reel stop and the on-screen tease gated by the same condition, and
// leaves the shared package (and WildParty) untouched.
const ANTICIPATION_MIN_SCATTERS = 3;

const gateAnticipation = (anticipation: number[]) =>
	anticipation.map((value) => (value >= ANTICIPATION_MIN_SCATTERS - 1 ? value : 0));

// A plain base-game board, sampled from the base padding strips. Used to put the
// reels back after a hold and spin: that mode's board is full of P (coin) and X
// (empty crate) symbols which exist nowhere else, so leaving it up made the
// round look like it had not finished.
const baseIdleBoard = () =>
	(config.paddingReels.basegame as { name: string }[][]).map((strip) => {
		const start = Math.floor(Math.random() * strip.length);
		// same shape as a math reveal board: BOARD_DIMENSIONS.y visible rows plus
		// one padding row top and bottom
		return Array.from(
			{ length: BOARD_DIMENSIONS.y + 2 },
			(_, i) => strip[(start + i) % strip.length],
		);
	});

// The winLevel of the setWin the math emitted this round, or null if it emitted
// none. finalWin reuses it so the hold and spin total-win plaque is graded by the
// math's own classification instead of a locally invented one.
let lastWinLevel: WinLevel | null = null;

// The win lines of the round's last winInfo, kept so the board can keep showing
// them while it sits idle waiting for the next spin — otherwise the lines vanish
// a moment after they are drawn and a player who looked away has no way to see
// what actually paid. playBet owns the replay loop and its cancellation.
export type WinLineDatum = {
	lineIndex: number;
	symbol: string;
	kind: number;
	win: number;
	positions: { reel: number; row: number }[];
	symbolCount: number;
};
let lastWinLines: WinLineDatum[] = [];
export const getLastWinLines = () => lastWinLines;
export const clearLastWinLines = () => {
	lastWinLines = [];
};

const winLevelSoundsPlay = ({ winLevelData, climb = false }: { winLevelData: WinLevelData; climb?: boolean }) => {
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
		// a climbing plaque (Win.svelte) opens on BIG and plays each higher tier's fanfare as it steps up
		eventEmitter.broadcast({ type: 'soundWinTier', tier: climb ? 'big' : winLevelData.alias });
		eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
	}
};

const winLevelSoundsStop = () => {
	eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
	// Decided by the SCENE, never by the bet mode.
	//
	// The test used to be `activeBetModeKey === 'SUPERSPIN'`, which stays true for
	// the whole round including its ending — so after a hold and spin finished and the
	// board was already back to base game, the fast free-game bed kept playing over
	// it. The mode you bought is not where you are; gameType is.
	const onFeatureScene = stateGame.gameType === 'freegame' || stateGame.gameType === 'holdandspin';
	eventEmitter.broadcast({
		type: 'soundMusic',
		name: onFeatureScene ? 'bgm_freespin' : 'bgm_main',
	});
	eventEmitter.broadcastAsync({ type: 'uiShow' });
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

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		// Entering hold and spin gets the same grenade the free game gets.
		//
		// It had none: this line flipped gameType and the hold-and-spin scene
		// simply replaced the base board mid-spin, while buying free spins got a
		// full scatter celebration and a blast. Same money, two completely
		// different ways of arriving — which is the part that read as broken.
		//
		// The condition is true only on a round's FIRST hold and spin reveal: respins
		// 2 and 3 already have gameType 'hold and spin', and the round resets it to
		// 'basegame' on the way out (freeSpinEnd's cover and the finalWin safety
		// net), so the next buy trips it again.
		if (bookEvent.gameType === 'holdandspin' && stateGame.gameType !== 'holdandspin') {
			await eventEmitter.broadcastAsync({
				type: 'transition',
				cover: () => {
					stateGame.gameType = bookEvent.gameType;
					// Raised here rather than by updateFreeSpin, so the scene and the
					// respin plaque arrive on the same frame the flash clears.
					eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
					stateUi.freeSpinCounterShow = true;
				},
			});
		} else {
			stateGame.gameType = bookEvent.gameType;
		}
		// An activated base spin starts its own wheel at 1x: nothing carries over
		// from the spin before (free spins keep theirs until the feature ends).
		if (bookEvent.gameType === 'basegame' && wheelState.held !== 1) {
			wheelState.held = 1;
			eventEmitter.broadcast({ type: 'fgWheelSet', value: 1 });
		}

		// 12-12: the reels start their stop on an eighth note, so with the beat schedule (stateGame onTheBeat) every
		// reel lands on one
		await toGrid(1 / 3);
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation: gateAnticipation(bookEvent.anticipation) },
			paddingBoard: config.paddingReels[bookEvent.gameType],
			// Turbo does not apply to the free game's reels. It still applies to
			// everything around them — no pre-spin wind-up on autoplay, the short
			// win-line volley, doubled spine timeScale — so turbo is still faster
			// here, just not instant. SPIN_OPTIONS_TURBO_FREEGAME carries the pace.
			isTurboOverride: bookEvent.gameType === 'freegame' ? false : undefined,
		});
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
	},
	winInfo: async (bookEvent: BookEventOfType<'winInfo'>) => {
		// the line win starts on the next eighth note of the 6/8 BGM (a third of a pulse: <= .2 s in the base game)
		await toGrid(1 / 3);
		const winLineData = bookEvent.wins.map((win) => ({
			lineIndex: win.meta.lineIndex,
			symbol: win.symbol,
			kind: win.kind,
			win: win.win,
			positions: win.positions,
			symbolCount: win.positions.length,
		}));

		// Free game and turbo use the short timing. WinLines owns the symbol win
		// animations too — it fires them reel by reel and dedupes shared cells.
		const isFreeGame = stateGame.gameType === 'freegame';
		// audible: this is the real result. The idle replay re-broadcasts the same lines without it,
		// and the mascot must not react to those.
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, fast: isFreeGame, audible: true });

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
		// long enough to watch him do it; the animation is 2.68s and fits.
		eventEmitter.broadcast({ type: 'mascotChestBeat' });
		await waitForTimeout(3000);
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_scatter_win_v2' });
		// Three passes of the scatter shake — extended trigger celebration
		eventEmitter.broadcast({ type: 'scatterBurst', positions: bookEvent.positions });
		await animateSymbols({ positions: bookEvent.positions });
		await animateSymbols({ positions: bookEvent.positions });
		await animateSymbols({ positions: bookEvent.positions });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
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
				// Every feature opens on 1x; only a paying spin moves the wheel.
				wheelState.held = 1;
				eventEmitter.broadcast({ type: 'fgWheelSet', value: 1 });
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
	},
	// A paying free spin turns the wheel BEFORE its lines are drawn, so the lines
	// arrive already multiplied (winInfo carries globalMult == value).
	multiplierWheel: async (bookEvent: BookEventOfType<'multiplierWheel'>) => {
		await eventEmitter.broadcastAsync({
			type: 'fgWheelSpin',
			previous: bookEvent.previous,
			value: bookEvent.value,
		});
		wheelState.held = bookEvent.value;
	},
	// The round ends on the LEVEL UP roulette; its award follows as setWin.
	rouletteInfo: async (bookEvent: BookEventOfType<'rouletteInfo'>) => {
		lastWinLines = [];
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		// The cat winds up and throws: the wheel opens on the release, not before.
		// 580ms is the inherited rig's release point (TransitionAnimation's
		// THROW_RELEASE_MS); the template rig's throw carries a `release` event to
		// key off instead once it lands.
		await eventEmitter.broadcastAsync({ type: 'mascotSunThrow' });
		await eventEmitter.broadcastAsync({
			type: 'rouletteShow',
			path: bookEvent.path,
			level: bookEvent.level,
			multiplier: bookEvent.multiplier,
			amount: bookEvent.amount,
		});
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	// GoBananas hold and spin: new prize coins stick to the board — every new coin
	// also resets the remaining spins (the following updateFreeSpin reflects it).
	newStickySymbols: async (bookEvent: BookEventOfType<'newStickySymbols'>) => {
		if (bookEvent.newPrizes.length === 0) return;
		eventEmitter.broadcast({ type: 'soundHold', cue: 'land' });
		stateGame.stickyPrizes = [
			...stateGame.stickyPrizes.filter(
				(sticky) =>
					!bookEvent.newPrizes.some((p) => p.reel === sticky.reel && p.row === sticky.row),
			),
			...bookEvent.newPrizes,
		];
		await eventEmitter.broadcastAsync({ type: 'stickyPrizesNew', prizes: bookEvent.newPrizes });
		eventEmitter.broadcast({ type: 'soundHold', cue: 'reset' });
	},
	// GoBananas hold and spin: no spins left — tally every coin stuck to the board.
	prizeWinInfo: async (bookEvent: BookEventOfType<'prizeWinInfo'>) => {
		if (bookEvent.wins.length > 0) {
			eventEmitter.broadcast({ type: 'soundHold', cue: 'tally' });
			await eventEmitter.broadcastAsync({ type: 'stickyPrizesCelebrate', wins: bookEvent.wins });
		}
		stateBet.winBookEventAmount = bookEvent.totalWin;
		eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
		stateUi.freeSpinCounterShow = false;
	},
	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		// A hold-and-spin round's FIRST updateFreeSpin arrives before its first reveal —
		// the maths calls update_freespin() and only then draws the board — so
		// showing the plaque here put "3 respins" on screen before the grenade had
		// even been thrown. Hold it back and let the transition's cover raise it
		// together with the board.
		//
		// The test is whether this round's scene is up yet. In the free game it
		// always is by now: freeSpinTrigger's cover sets gameType to 'freegame'
		// before any updateFreeSpin. Only a hold and spin entry is still sitting on the
		// base-game scene at this point.
		const sceneNotUpYet = stateGame.gameType === 'basegame';
		if (!sceneNotUpYet) {
			eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
			stateUi.freeSpinCounterShow = true;
		}
		eventEmitter.broadcast({
			type: 'freeSpinCounterUpdate',
			current: bookEvent.amount + 1,
			total: bookEvent.total,
		});
		stateUi.freeSpinCounterCurrent = bookEvent.amount + 1;
		stateUi.freeSpinCounterTotal = bookEvent.total;
	},
	// NO freeSpinRetrigger HANDLER, AND THAT IS DELIBERATE.
	//
	// This game has no retriggers. game_config.py keeps the free-game strip FR0
	// free of Scatters entirely — "so a scatter can never land in the feature and
	// appear to do nothing" — so the event cannot be emitted: measured, 0 in 4,000
	// bought features.
	//
	// What used to be here was a full presentation for it: stop the music, ring
	// the bell, hold 3s, three passes of the Scatter shake, then add spins. Dead
	// the day the strip was written, and misleading to anyone reading this file
	// for what the feature can do.
	//
	// If a retrigger is ever added to the maths, createPlayBookUtils logs
	// 'Missing bookEventHandler' for an unhandled event, so it fails loudly in the
	// console rather than silently skipping the round.
	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>) => {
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
				wheelState.held = 1;
				eventEmitter.broadcast({ type: 'fgWheelSet', value: 1 });
			},
		});
		await eventEmitter.broadcastAsync({ type: 'uiShow' });
		await eventEmitter.broadcastAsync({ type: 'drawerUnfold' });
		eventEmitter.broadcast({ type: 'drawerButtonHide' });
	},
	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		const winLevelData = winLevelMap[bookEvent.winLevel as WinLevel];
		lastWinLevel = bookEvent.winLevel as WinLevel;

		// the banner slams in on the next pulse (dotted quarter) of the BGM; the roll-up loop is two base bars long
		// and starts with it, so its sixteenths run with the music
		await toGrid(1);
		eventEmitter.broadcast({ type: 'winShow' });
		winLevelSoundsPlay({ winLevelData, climb: true });
		await eventEmitter.broadcastAsync({
			type: 'winUpdate',
			amount: bookEvent.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		eventEmitter.broadcast({ type: 'winHide' });
	},
	finalWin: async (bookEvent: BookEventOfType<'finalWin'>) => {
		// Every hold-and-spin round ends on the same TOTAL WIN plaque the free game
		// ends on, whatever it paid — including nothing. Superspin has no
		// round-end event of its own (base and bonus close on freeSpinEnd), so
		// this is the only place that can guarantee it.
		if (stateBet.activeBetModeKey === HOLD_AND_SPIN_MODE_KEY) {
			// A capped round never emits setWin at all, so the single best result
			// in the mode would otherwise reach the plaque with no celebration in
			// front of it. Verified against books_hold and spin.jsonl.zst: exactly the
			// 10 wincap books lack setWin, alongside the 1000 that pay zero.
			if (lastWinLevel === null && bookEvent.amount > 0) {
				const maxLevelData = winLevelMap[10 as WinLevel]; // 'max'
				eventEmitter.broadcast({ type: 'winShow' });
				winLevelSoundsPlay({ winLevelData: maxLevelData });
				await eventEmitter.broadcastAsync({
					type: 'winUpdate',
					amount: bookEvent.amount,
					winLevelData: maxLevelData,
				});
				winLevelSoundsStop();
				eventEmitter.broadcast({ type: 'winHide' });
				lastWinLevel = 10;
			}

			// Same sequence as freeSpinEnd, so the two features close identically.
			// No artificial hold: freeSpinOutroCountUp resolves on the player's
			// press, not on the count-up finishing, so even the zero-win plaque
			// (presentDuration 0) stays up until it is acknowledged.
			const winLevelData = winLevelMap[lastWinLevel ?? (1 as WinLevel)];
			// clear the respin plaque first so the result has the screen to itself
			eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
			stateUi.freeSpinCounterShow = false;
			await eventEmitter.broadcastAsync({ type: 'uiHide' });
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

			// Back to the base game — but inside the transition's cover, not before
			// it. The plaque is already hidden by this point, so swapping here used
			// to happen in the open: the coin board snapped to the base board, and
			// only then did the grenade start its 800ms fall. The blast covered a
			// change the player had already watched.
			//
			// Doing it in `cover` gives the sequence the round actually wants:
			// hold and spin board -> grenade falls on it -> blast -> base board.
			await eventEmitter.broadcastAsync({
				type: 'transition',
				cover: () => {
					stateGame.stickyPrizes = [];
					eventEmitter.broadcast({ type: 'stickyPrizesClear' });
					stateGame.gameType = 'basegame';
					stateGameDerived.enhancedBoard.settle(baseIdleBoard());
					// The bed changes on the same frame as the scene. winLevelSoundsStop
					// ran earlier, while gameType was still 'hold and spin', so it correctly
					// chose the feature bed then — this is the handover back.
					eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
				},
			});
			await eventEmitter.broadcastAsync({ type: 'uiShow' });
		}
		lastWinLevel = null;

		// Superspin teardown safety net.
		//
		// The whole hold and spin presentation used to be closed inside prizeWinInfo,
		// but the math only emits prizeWinInfo (and setWin) when something was
		// actually won. ~10% of hold and spin books land no coin at all across all
		// three respins, and those books end:
		//     updateFreeSpin -> reveal -> setTotalWin -> finalWin
		// with no prizeWinInfo anywhere. The respin plaque was therefore never
		// hidden: it froze on screen, the round showed no result, and the stale
		// panel stayed up over the following base spins.
		//
		// finalWin is the last event of every book in every mode, so close the
		// counter here if something left it open. In the free game freeSpinEnd
		// already hides it earlier in the sequence, and this is idempotent.
		if (stateUi.freeSpinCounterShow) {
			eventEmitter.broadcast({ type: 'freeSpinCounterHide' });
			stateUi.freeSpinCounterShow = false;
		}

		// Same root cause, separate leak: gameType is only reset to 'basegame' by
		// freeSpinEnd, which hold and spin books never contain. It therefore stayed
		// 'hold and spin' after the round, and the next base spin's preSpin looked up
		// config.paddingReels['hold and spin'] — a key that does not exist — so it
		// padded with undefined. Reset it here too.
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

		if (lastFreeSpinTriggerEvent) await playBookEvent(lastFreeSpinTriggerEvent, { bookEvents });
		if (lastUpdateFreeSpinEvent) playBookEvent(lastUpdateFreeSpinEvent, { bookEvents });
		if (lastSetTotalWinEvent) playBookEvent(lastSetTotalWinEvent, { bookEvents });

		// The free-spin wheel's held value is not on the board; the last
		// multiplierWheel carries it.
		const lastWheelEvent = findLastBookEvent('multiplierWheel' as const);
		if (lastWheelEvent && lastFreeSpinTriggerEvent) {
			wheelState.held = lastWheelEvent.value;
			eventEmitter.broadcast({ type: 'fgWheelSet', value: lastWheelEvent.value });
		}

		// Rebuild hold and spin sticky prize coins (every newStickySymbols accumulates).
		const stickyPrizeMap = new Map<string, { reel: number; row: number; prize: number }>();
		for (const event of bookEvents) {
			if (event.type === 'newStickySymbols') {
				for (const prize of event.newPrizes) {
					stickyPrizeMap.set(`${prize.reel},${prize.row}`, prize);
				}
			}
		}
		if (stickyPrizeMap.size > 0) {
			stateGame.stickyPrizes = [...stickyPrizeMap.values()];
			eventEmitter.broadcast({ type: 'stickyPrizesRestore', prizes: [...stickyPrizeMap.values()] });
		}
	},
};
