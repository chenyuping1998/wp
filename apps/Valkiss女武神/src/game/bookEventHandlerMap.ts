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
import type { ShieldWall } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS } from './constants';
import config from './config';
import { createEnhanceBoard } from 'utils-slots';
import {
	bloomBoard,
	getCastOrigin,
	CAST_RELEASE_MS,
	SEED_FLIGHT_MS,
	SPEAR_CELL_MS,
	SPEAR_STAGGER_MS,
	SPEAR_SLIT_MS,
	cellKey,
	clearBloomBoard,
	setCellWild,
	type Cell,
	POTION_STAGGER_MS,
	POTION_FALL_MS,
	WALL_MS,
	setWalls,
} from './bloomBoard.svelte';
import { EIGHTH, musicClock } from './musicClock';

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

// Midnight Bloom Moon Respin (2026-12-20): only the reels without a Scatter spin again. utils-slots spins a whole
// board, so the respin is a board of just those reels (enhanceBoard takes any list of reels); the shared package
// is untouched.
const { enhanceBoard } = createEnhanceBoard();
const respinReels = async (event: BookEventOfType<'moonRespin'>) => {
	const free = _.range(BOARD_DIMENSIONS.x).filter((r) => !event.lockedReels.includes(r));
	if (free.length === 0) return;
	const pad = config.paddingReels.basegame as BookEventOfType<'reveal'>['board'];
	const part = enhanceBoard({ board: free.map((r) => stateGame.board[r]) });
	await part.preSpin({ paddingBoard: free.map((r) => pad[r]) });
	// The subset has no preceding reel to start its first tease. Subsequent reels
	// are cued by the normal stopping callback, independent of their original index.
	stateGame.board[free[0]].reelState.anticipating = true;
	await part.spin({
		revealEvent: {
			index: event.index,
			type: 'reveal',
			board: free.map((r) => event.board[r]),
			anticipation: free.map(() => 1),
			paddingPositions: free.map((r) => event.paddingPositions?.[r] ?? 0),
		},
		paddingBoard: free.map((r) => pad[r]),
	});
};

const wait = (ms: number) => waitForTimeout(stateBet.isTurbo ? ms * 0.55 : ms);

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
	multiplier?: number;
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
	const visiblePositions = positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y);
	if (visiblePositions.length === 0) return;
	eventEmitter.broadcast({ type: 'boardShow' });
	await eventEmitter.broadcastAsync({
		type: 'boardWithAnimateSymbols',
		symbolPositions: visiblePositions,
	});
};

// Show only the Scatter positions recorded by a base-game or Moon Respin trigger.
async function showFeatureScatters(event: BookEventOfType<'freeSpinTrigger'>): Promise<Position[]> {
	const supplied = event.positions.filter(({ reel, row }) =>
		reel >= 0 && reel < BOARD_DIMENSIONS.x && row >= 1 && row <= BOARD_DIMENSIONS.y);
	const positions = [...new Map(supplied.map((p) => [cellKey(p), p])).values()];
	if (positions.length < 3) return [];
	const current = stateGameDerived.boardRaw();
	const allVisible = positions.every(({ reel, row }) => current[reel]?.[row]?.name === 'S');
	const reelsStopped = () => stateGame.board.every((reel) => reel.reelState.motion === 'stopped');
	if (!allVisible) {
		const keys = new Set(positions.map(cellKey));
		const board = Array.from({ length: BOARD_DIMENSIONS.x }, (_, reel) =>
			Array.from({ length: BOARD_DIMENSIONS.y + 2 }, (_, row): RawSymbol => {
				if (keys.has(cellKey({ reel, row }))) return { name: 'S', scatter: true };
				const symbol = current[reel]?.[row];
				return symbol && symbol.name !== 'S' ? symbol : { name: 'L1' };
			}));
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { index: event.index, type: 'reveal', board, paddingPositions: board.map(() => 0), anticipation: board.map(() => 0) },
			paddingBoard: config.paddingReels.basegame as RawSymbol[][],
			isTurboOverride: false,
		});
	}
	const landed = () => reelsStopped() && positions.every(({ reel, row }) => {
		const symbol = stateGame.board[reel]?.reelState.symbols[row];
		return symbol?.rawSymbol.name === 'S' && symbol.symbolState !== 'land';
	});
	const deadline = performance.now() + 1000;
	while (!landed() && performance.now() < deadline) await waitForTimeout(24);
	await waitForTimeout(320);
	return positions;
}

const beginCast = (hostess: 'sigrun' | 'freya', k: number) => {
	bloomBoard.cast = { hostess, at: performance.now(), speed: 1 / k, releaseAt: null };
	eventEmitter.broadcast({ type: 'soundBloom', cue: 'act', hostess });
};
const aimCast = async (hostess: 'sigrun' | 'freya', k: number, windup = 1) => {
	beginCast(hostess, k * windup);
	await waitForTimeout(CAST_RELEASE_MS * k * windup);
	const at = performance.now();
	if (bloomBoard.cast) bloomBoard.cast.releaseAt = at;
	const prop = getCastOrigin();
	return { at, from: prop ? { ...prop, at } : undefined };
};

function updateFreeSpinCounter({ amount, total }: { amount: number; total: number }) {
	if (stateGame.gameType !== 'basegame') {
		eventEmitter.broadcast({ type: 'freeSpinCounterShow' });
		stateUi.freeSpinCounterShow = true;
	}
	eventEmitter.broadcast({ type: 'freeSpinCounterUpdate', current: amount + 1, total });
	stateUi.freeSpinCounterCurrent = amount + 1;
	stateUi.freeSpinCounterTotal = total;
}

/** Spears through their rows: each slit opens at the left edge, the point runs right and its cells turn WILD behind it. */
async function throwSpears(spears: { row: number; cells: Cell[] }[], start: number, from: ReturnType<typeof getCastOrigin> & { at: number } | undefined, k: number, onCell: (cell: Cell) => void) {
	const enterAt = start + ((from ? SEED_FLIGHT_MS : 0) + SPEAR_SLIT_MS) * k;
	bloomBoard.spears = spears.map((s, i) => ({
		row: s.row, cells: s.cells, reach: Math.max(...s.cells.map((c) => c.reel)), at: enterAt + i * SPEAR_STAGGER_MS * k, from,
	}));
	bloomBoard.spearFadeAt = 0;
	spears.forEach((_, i) => eventEmitter.broadcast({ type: 'soundBloom', cue: 'spearFly', delay: Math.max(0, enterAt + i * SPEAR_STAGGER_MS * k - performance.now()) / 1000 }));
	const hits = bloomBoard.spears
		.flatMap((s) => s.cells.map((cell, n) => ({ cell, n, at: s.at + (cell.reel + .7) * SPEAR_CELL_MS * k })))
		.sort((a, b) => a.at - b.at);
	for (const { cell, n, at } of hits) {
		const due = at - performance.now();
		if (due > 0) await waitForTimeout(due);
		onCell(cell);
		eventEmitter.broadcast({ type: 'soundBloom', cue: 'vineWild', n });
	}
}

/** Shield Wall: the shields side by side close up and each counts 1x more. */
async function closeWalls(walls: ShieldWall[] | undefined, k: number) {
	const fresh = setWalls(walls ?? []);
	if (!fresh.length) return;
	eventEmitter.broadcast({ type: 'soundBloom', cue: 'shieldWall', n: Math.max(...fresh.map((w) => w.to - w.from + 1)) });
	await waitForTimeout(WALL_MS * k);
}

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		if (bookEvent.freeSpin) updateFreeSpinCounter(bookEvent.freeSpin);
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		// Sigrun's free spins: while the reels turn, the layer draws the sticky Wilds over them
		bloomBoard.spinning = bookEvent.gameType === 'freegame';

		// 12-12: the reels start their stop on an eighth note, so with the beat schedule (stateGame onTheBeat) every
		// reel lands on one
		eventEmitter.broadcast({ type: 'soundBloom', cue: bookEvent.gameType === 'freegame' ? 'featureChatter' : 'spinChatter' });
		await toGrid(EIGHTH);
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation: gateAnticipation(bookEvent.anticipation) },
			paddingBoard: config.paddingReels[bookEvent.gameType],
			// Turbo does not apply to the free game's reels. It still applies to
			// everything around them — no pre-spin wind-up on autoplay, the short
			// win-line volley, doubled spine timeScale — so turbo is still faster
			// here, just not instant. SPIN_OPTIONS_TURBO_FREEGAME carries the pace.
			isTurboOverride: bookEvent.gameType === 'freegame' ? false : undefined,
		});
		bloomBoard.spinning = false;
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
	},
	// Exactly two Scatters: their reels hold in the gate's light, the rest spin once more for the third.
	moonRespin: async (bookEvent: BookEventOfType<'moonRespin'>) => {
		bloomBoard.locked = bookEvent.lockedReels;
		bloomBoard.lockedAt = performance.now();
		bloomBoard.lockFadeAt = 0;
		eventEmitter.broadcast({ type: 'soundBloom', cue: 'moonLock' });
		eventEmitter.broadcast({ type: 'mascotChestBeat' });
		await wait(900);
		eventEmitter.broadcast({ type: 'soundBloom', cue: 'moonRespin' });
		// two gates are already open: the third one sounds as the third
		for (let i = 0; i < 2; i++) eventEmitter.broadcast({ type: 'soundScatterCounterIncrease' });
		await respinReels(bookEvent);
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		bloomBoard.lockFadeAt = performance.now();
	},
	// The hostess acts: Sigrun's spears run through rows and turn cells WILD; Freya's shields land on cells.
	hostessAct: async (bookEvent: BookEventOfType<'hostessAct'>) => {
		// the book says whose move it is (a replay may open on either hostess)
		if (stateGame.hostess !== bookEvent.hostess) stateGame.hostess = bookEvent.hostess;
		const k = stateBet.isTurbo ? 0.55 : 1;
		const { at: start, from } = await aimCast(bookEvent.hostess, k);
		if (bookEvent.hostess === 'sigrun') {
			await throwSpears(bookEvent.spears, start, from, k, setCellWild);
			await wait(420);
			bloomBoard.spearFadeAt = performance.now();
		} else {
			bloomBoard.falls = bookEvent.potions.map((p, i) => ({
				key: cellKey(p), value: p.value, at: start + i * POTION_STAGGER_MS * k, from,
			}));
			bookEvent.potions.forEach((_, i) =>
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionFall', delay: (i * POTION_STAGGER_MS * k) / 1000 }));
			for (const [i, potion] of bookEvent.potions.entries()) {
				const due = start + (i * POTION_STAGGER_MS + POTION_FALL_MS) * k - performance.now();
				if (due > 0) await waitForTimeout(due);
				bloomBoard.potions[cellKey(potion)] = potion.value;
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionSplash', value: potion.value });
			}
			await closeWalls(bookEvent.walls, k);
			await wait(350);
		}
		bloomBoard.cast = null;
	},
	// Sigrun's free spins: before the reels turn, a spear may run into one row and leave sticky Wilds.
	vineGrowth: async (bookEvent: BookEventOfType<'vineGrowth'>) => {
		if (bookEvent.freeSpin) updateFreeSpinCounter(bookEvent.freeSpin);
		if (bookEvent.seeded?.length) {
			const now = performance.now();
			for (const cell of bookEvent.seeded) bloomBoard.stickyAt[cellKey(cell)] = now;
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'stickyLock' });
		}
		if (bookEvent.grown.length > 0) {
			const k = stateBet.isTurbo ? 0.55 : 1;
			const { at: start, from } = await aimCast('sigrun', k, .58);
			const row = bookEvent.row ?? bookEvent.grown[0].row;
			await throwSpears([{ row, cells: bookEvent.grown }], start, from, k, (cell) => {
				bloomBoard.sticky = [...bloomBoard.sticky, cellKey(cell)];
				bloomBoard.stickyAt[cellKey(cell)] = performance.now();
			});
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'stickyLock', delay: 0.12 });
		}
		bloomBoard.sticky = bookEvent.sticky.map(cellKey);
		if (bookEvent.grown.length > 0) {
			await wait(350);
			bloomBoard.spearFadeAt = performance.now();
			bloomBoard.cast = null;
		}
	},
	// Sigrun's free spins: Wilds that just landed are set in gold and stay.
	stickyWilds: async (bookEvent: BookEventOfType<'stickyWilds'>) => {
		const now = performance.now();
		for (const c of bookEvent.added) bloomBoard.stickyAt[cellKey(c)] = now;
		bloomBoard.sticky = bookEvent.sticky.map(cellKey);
		if (bookEvent.added.length > 0) {
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'stickyLock' });
			await wait(520);
		}
	},
	// Freya's free spins: shields land and add onto what the cell already holds; three side by side close into a wall.
	potionDrop: async (bookEvent: BookEventOfType<'potionDrop'>) => {
		if (bookEvent.drops.length === 0) return;
		const k = stateBet.isTurbo ? 0.55 : 1;
		const { at: start, from } = await aimCast('freya', k, .58);
		bloomBoard.falls = bookEvent.drops.map((d, i) => ({
			key: cellKey(d), value: d.value, at: start + i * POTION_STAGGER_MS * k, from,
		}));
		bookEvent.drops.forEach((_, i) =>
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionFall', delay: (i * POTION_STAGGER_MS * k) / 1000 }));
		let stacked = 0;
		for (const [i, drop] of bookEvent.drops.entries()) {
			const due = start + (i * POTION_STAGGER_MS + POTION_FALL_MS) * k - performance.now();
			if (due > 0) await waitForTimeout(due);
			bloomBoard.potions[cellKey(drop)] = drop.total;
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionSplash', value: drop.value });
			// landing on a cell that already held a potion: the number climbs, and so does the bubble
			if (drop.total > drop.value) eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionStack', n: stacked++, delay: 0.14 });
		}
		await closeWalls(bookEvent.walls, k);
		await waitForTimeout(300);
		bloomBoard.cast = null;
	},
	winInfo: async (bookEvent: BookEventOfType<'winInfo'>) => {
		// the line win starts on the next eighth note of the 4/4 BGM (half a pulse: <= .36 s in the base game)
		await toGrid(EIGHTH);
		const winLineData = bookEvent.wins.map((win) => ({
			lineIndex: win.meta.lineIndex,
			symbol: win.symbol,
			kind: win.kind,
			win: win.win,
			positions: win.positions,
			symbolCount: win.positions.length,
			multiplier: win.meta.multiplier,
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
		// a replayed round says whose feature it is
		if (bookEvent.hostess) stateGame.hostess = bookEvent.hostess;

		const positions = await showFeatureScatters(bookEvent);
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
		eventEmitter.broadcast({ type: 'soundFreeGameBell' });
		if (positions.length) {
			eventEmitter.broadcast({ type: 'scatterBurst', positions });
			await animateSymbols({ positions });
		}
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		await eventEmitter.broadcastAsync({
			type: 'transition',
			featureHostess: stateGame.hostess,
			direction: 'enter',
			cover: () => {
				stateGame.gameType = 'freegame';
				// the base spin's vines, potions and moonlight do not follow into the feature
				clearBloomBoard();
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
	updateFreeSpin: async (bookEvent: BookEventOfType<'updateFreeSpin'>) => {
		updateFreeSpinCounter(bookEvent);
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
			featureHostess: stateGame.hostess,
			direction: 'exit',
			cover: () => {
				stateGame.gameType = 'basegame';
				eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_main' });
				clearBloomBoard();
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

		// Sigrun's sticky Wilds and Freya's potions are not on the board: the last events carry them
		const lastSticky = _.findLast(bookEvents, (e) => e.type === 'vineGrowth' || e.type === 'stickyWilds') as
			| BookEventOfType<'vineGrowth'>
			| BookEventOfType<'stickyWilds'>
			| undefined;
		if (lastSticky) bloomBoard.sticky = lastSticky.sticky.map(cellKey);
		const lastPotions = findLastBookEvent('potionDrop' as const);
		if (lastPotions) {
			// the grid carries the wall's bonus; the cells keep the shield's own value
			const walls = lastPotions.walls ?? [];
			const inWall = (c: Cell) => walls.some((w) => w.row === c.row && c.reel >= w.from && c.reel <= w.to);
			const potions: Record<string, number> = {};
			lastPotions.grid.forEach((col, reel) =>
				col.forEach((value, i) => {
					const cell = { reel, row: i + 1 } as Cell;
					if (value > 1) potions[cellKey(cell)] = value - (inWall(cell) ? config.wallBonus : 0);
				}),
			);
			setWalls(walls);
			bloomBoard.potions = potions;
		}
	},
};
