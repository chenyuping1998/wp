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
import { createEnhanceBoard } from 'utils-slots';
import {
	bloomBoard,
	getCastOrigin,
	CAST_RELEASE_MS,
	SEED_FLIGHT_MS,
	cellKey,
	clearBloomBoard,
	setCellWild,
	type Cell,
	VINE_CELL_MS,
	VINE_STAGGER_MS,
	SPREAD_MS,
	FULL_BURN_MS, SPILL_MS, lightFullBurn,
} from './bloomBoard.svelte';
import { bottleBeats, POTION_FALL_MS, POTION_STAGGER_MS } from './skillTiming';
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

const impact = (cell: Cell, nitro: boolean, heavy = false) => {
	if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
		bloomBoard.impacts[cellKey(cell)] = { at: performance.now(), nitro, heavy };
};

const throwBottles = async (
	drops: (Cell & { value: number; total?: number })[], start: number, k: number,
) => {
	bloomBoard.falls = [];
	let stacked = 0;
	for (const { i, ms, launch } of bottleBeats(drops.length, k)) {
		const due = start + ms - performance.now();
		if (due > 0) await waitForTimeout(due);
		const drop = drops[i], key = cellKey(drop);
		if (launch) {
			const at = start + ms, tip = getCastOrigin();
			const from = tip ? { ...tip, at } : undefined;
			bloomBoard.falls.push({ key, value: drop.value, at, from });
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionFall', n: i, pace: k });
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionSplash', value: drop.value, reel: drop.reel,
				pace: k, delay: Math.max(0, at + POTION_FALL_MS*k - performance.now()) / 1000 });
		} else {
			bloomBoard.potions[key] = drop.total ?? drop.value;
			impact(drop, true, i===drops.length-1 || (drop.total ?? 0)>drop.value);
			if (drop.total && drop.total > drop.value)
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionStack', n: stacked++, delay: .13 * k });
		}
	}
	return stacked;
};

const beginCast = (hostess: 'roxy' | 'jade', k: number, volleyMs: number) => {
	bloomBoard.cast = { hostess, at: performance.now(), speed: 1 / k, volleyMs, releaseAt: null };
	eventEmitter.broadcast({ type: 'soundBloom', cue: 'act', hostess, pace: k });
};
const aimCast = async (hostess: 'roxy' | 'jade', k: number, windup = 1, count = 1) => {
	bloomBoard.skillScale = k;
	beginCast(hostess, k * windup, Math.max(0, count-1)*POTION_STAGGER_MS*k);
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

async function playFullBurn(reels: { reel: number; value: number }[]) {
	const fresh = lightFullBurn(reels);
	if (!fresh) return;
	eventEmitter.broadcast({ type: 'soundBloom', cue: 'fullBurn', value: Math.max(...reels.map((r) => r.value)) });
	await wait(FULL_BURN_MS + (fresh - 1) * 160);
}

import { ignition } from './garageMotion.svelte';
export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		if (bookEvent.freeSpin) updateFreeSpinCounter(bookEvent.freeSpin);
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		bloomBoard.impacts = {};
		stateGame.gameType = bookEvent.gameType;
		if (bookEvent.gameType === 'freegame') ignition();
		// Scope this to one reveal. A later free spin can pay even when this one doesn't.
		const next = bookEvents.find(e => e.index > bookEvent.index && e.type === 'reveal');
		stateGame.performOnStop = !bookEvents.some(e =>
			e.index > bookEvent.index && (!next || e.index < next.index) && e.type === 'winInfo');
		// Roxy's free spins: while the reels turn, the layer draws the sticky Wilds over them
		bloomBoard.spinning = bookEvent.gameType === 'freegame';

		// the reels' stops find the beat themselves (stateGame planRow)
		eventEmitter.broadcast({ type: 'soundBloom', cue: bookEvent.gameType === 'freegame' ? 'featureChatter' : 'spinChatter' });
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
	// Exactly two Scatters: their reels hold under the red lights, the rest spin once more for the third.
	moonRespin: async (bookEvent: BookEventOfType<'moonRespin'>) => {
		bloomBoard.locked = bookEvent.lockedReels;
		bloomBoard.lockedAt = performance.now();
		bloomBoard.lockFadeAt = 0;
		eventEmitter.broadcast({ type: 'soundBloom', cue: 'moonLock' });
		eventEmitter.broadcast({ type: 'mascotChestBeat' });
		await wait(900);
		eventEmitter.broadcast({ type: 'soundBloom', cue: 'moonRespin' });
		await respinReels(bookEvent);
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		bloomBoard.lockFadeAt = performance.now();
	},
	// The hostess acts: Roxy's burn trails run up the reels and turn cells WILD; Jade's bottles land on cells.
	hostessAct: async (bookEvent: BookEventOfType<'hostessAct'>) => {
		// the book says whose move it is (a replay may open on either hostess)
		if (stateGame.hostess !== bookEvent.hostess) stateGame.hostess = bookEvent.hostess;
		const k = stateBet.isTurbo ? 0.55 : 1;
		const { at: start, from } = await aimCast(bookEvent.hostess, k, 1,
			bookEvent.hostess === 'jade' ? bookEvent.potions.length : 1);
		if (bookEvent.hostess === 'roxy') {
			const climbAt = start + (from ? SEED_FLIGHT_MS * k : 0);
			bloomBoard.vines = bookEvent.vines.map((v, i) => ({
				reel: v.reel, cells: v.cells, at: climbAt + i * VINE_STAGGER_MS * k, from,
			}));
			bloomBoard.vineFadeAt = 0;
			if (from) eventEmitter.broadcast({ type: 'soundBloom', cue: 'ignition', pace: k });
			for (const v of bloomBoard.vines) {
				if (!v.cells.length) continue;
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'vineGrow', reel: v.reel, pace: k,
					delay: Math.max(0, v.at - performance.now()) / 1000 });
			}
			// each cell turns WILD as the vine's tip reaches it
			const reach = bookEvent.vines
				.flatMap((v, i) => v.cells.map((cell, n) => ({ cell, n, t: (i * VINE_STAGGER_MS + (n + 1) * VINE_CELL_MS) * k })))
				.sort((a, b) => a.t - b.t);
			for (const { cell, n, t } of reach) {
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'vineWild', n, reel: cell.reel, pace: k,
					delay: Math.max(0, climbAt + t - performance.now()) / 1000 });
			}
			for (const { cell, t } of reach) {
				const due = climbAt + t - performance.now();
				if (due > 0) await waitForTimeout(due);
				setCellWild(cell);
				impact(cell, false, t===reach[reach.length-1].t);
			}
			await wait(300);
			// Full Burn: five WILDS on a reel put its 2x or 3x on every line through it
			if (bookEvent.fullBurn?.length) await playFullBurn(bookEvent.fullBurn);
			else await wait(150);
			bloomBoard.vineFadeAt = performance.now();
		} else {
			await throwBottles(bookEvent.potions, start, k);
			await wait(350);
		}
		bloomBoard.cast = null;
	},
	// Roxy's free spins: before the reels turn, every sticky Wild sends a vine into one neighbour.
	vineGrowth: async (bookEvent: BookEventOfType<'vineGrowth'>) => {
		if (bookEvent.freeSpin) updateFreeSpinCounter(bookEvent.freeSpin);
		if (bookEvent.seeded?.length) {
			const now = performance.now();
			for (const cell of bookEvent.seeded) bloomBoard.stickyAt[cellKey(cell)] = now;
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'stickyLock' });
		}
		if (bookEvent.grown.length > 0) {
			// In free spins the existing Wild is the source of each new vine.
			await aimCast('roxy', stateBet.isTurbo ? .55 : 1, .58);
			const now = performance.now();
			bloomBoard.spreads = bookEvent.grown.map((g) => ({ from: g.from, to: g.to, at: now }));
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'vineSpread' });
			await wait(SPREAD_MS);
			for (const g of bookEvent.grown) bloomBoard.stickyAt[cellKey(g.to)] = performance.now();
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'vineWild', n: 2 });
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'stickyLock', delay: 0.12 });
		}
		bloomBoard.sticky = bookEvent.sticky.map(cellKey);
		if (bookEvent.grown.length > 0) {
			await wait(350);
			bloomBoard.cast = null;
		}
	},
	// Roxy's free spins: Wilds that just landed take the wreath and stay.
	stickyWilds: async (bookEvent: BookEventOfType<'stickyWilds'>) => {
		const now = performance.now();
		for (const c of bookEvent.added) bloomBoard.stickyAt[cellKey(c)] = now;
		bloomBoard.sticky = bookEvent.sticky.map(cellKey);
		if (bookEvent.added.length > 0) {
			eventEmitter.broadcast({ type: 'soundBloom', cue: 'stickyLock' });
			await wait(520);
		}
	},
	// Roxy's free spins: a reel full of sticky WILDS takes its multiplier and keeps it to the end.
	fullBurn: async (bookEvent: BookEventOfType<'fullBurn'>) => {
		await playFullBurn(bookEvent.reels);
	},
	// Jade's free spins: bottles land and add onto what the cell already holds; a cell reaching 10x overheats.
	potionDrop: async (bookEvent: BookEventOfType<'potionDrop'>) => {
		if (bookEvent.drops.length === 0) return;
		bloomBoard.spills = [];
		const k = stateBet.isTurbo ? 0.55 : 1;
		const { at: start, from } = await aimCast('jade', k, .58, bookEvent.drops.length);
		let stacked = await throwBottles(bookEvent.drops, start, k);
		if (bookEvent.spills?.length) {
			// the hot cells vent one after another, so each 2x is seen leaving its own cell
			await waitForTimeout(220 * k);
			for (const spill of bookEvent.spills) {
				bloomBoard.spills = [...bloomBoard.spills, { from: spill.from, to: spill.to, at: performance.now() }];
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'overheat' });
				await waitForTimeout(SPILL_MS * k);
				bloomBoard.potions[cellKey(spill.to)] = spill.total;
				impact(spill.to, true);
				eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionStack', n: stacked++ });
				await waitForTimeout(140 * k);
			}
		}
		await waitForTimeout(300);
		bloomBoard.cast = null;
	},
	winInfo: async (bookEvent: BookEventOfType<'winInfo'>) => {
		// the line win starts on the next eighth note of the 4/4 BGM (half a pulse: <= .36 s in the base game)
		await toGrid(1 / 2);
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

		// Roxy's sticky Wilds and Jade's potions are not on the board: the last events carry them
		const lastSticky = _.findLast(bookEvents, (e) => e.type === 'vineGrowth' || e.type === 'stickyWilds') as
			| BookEventOfType<'vineGrowth'>
			| BookEventOfType<'stickyWilds'>
			| undefined;
		if (lastSticky) bloomBoard.sticky = lastSticky.sticky.map(cellKey);
		const lastPotions = findLastBookEvent('potionDrop' as const);
		if (lastPotions) {
			const potions: Record<string, number> = {};
			lastPotions.grid.forEach((col, reel) =>
				col.forEach((value, i) => {
					if (value > 1) potions[cellKey({ reel, row: i + 1 } as Cell)] = value;
				}),
			);
			bloomBoard.potions = potions;
		}
	},
};
