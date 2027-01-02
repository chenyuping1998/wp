import _ from 'lodash';

import { recordBookEvent, checkIsMultipleRevealEvents, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { SECOND } from 'constants-shared/time';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import { getSymbolX, playBookEvent } from './utils';
import { winLevelMap, type WinLevel, type WinLevelData } from './winLevelMap';
import { announceSpin, musicBeatMs, stateGame, stateGameDerived } from './stateGame.svelte';
import { split, strike, throwChips, throwDust } from './impact.svelte';
import { collectPlan, leadInPlan, LEVEL_WIND_MS, loadPlan, nailPlan, ROUND_FLIGHT_MS } from './beatPlan';
import { clearStage, plaqueCue, standoffRise } from './stage.svelte';
import { jolt } from './recoil.svelte';
import { SIGN_LAND_MS } from './meshWin/fsSign';
import { FEATURE_ENTRY, entryCue } from './bloomFeatureEntry';
import type { BookEvent, BookEventOfType, BookEventContext } from './typesBookEvent';
import type { Position, RawSymbol } from './types';
import { BOARD_DIMENSIONS, SYMBOL_SIZE } from './constants';
import config from './config';
import { createEnhanceBoard } from 'utils-slots';
import {
	bloomBoard,
	getCastOrigin,
	cellKey,
	clearBloomBoard,
	setCell,
	setCylinder,
	spendPoster,
	type PosterShot,
	type TallyStep,
	ARRIVE_MS,
	CAST_RELEASE_MS,
	NAIL_DROP_MS,
	NAIL_STAGGER_MS,
	LANE_DROP_MS,
	POSTER_FLY_MS,
	SHOT_STAGGER_MS,
	TALLY_FADE_MS,
	TALLY_HOLD_MS,
	TALLY_PAY_MS,
	TALLY_STEP_MS,
	TEAR_MS,
	VOLLEY_MAX_MS,
} from './bloomBoard.svelte';
import { PULSE, musicClock } from './musicClock';
import type { BloomCue } from '../components/Sound.svelte';

// On the music's grid (game/beatPlan.ts, game/musicClock.ts): what the player waits for falls on a beat, the moves that
// lead there are counted back from it, and a sound that belongs to such a moment is sent ahead with that moment (`at`).
// Turbo never waits for the music; without music a moment is simply as soon as it can be.
const grid = (beats: number, from: number) => (musicBeatMs() === null ? from : musicClock.nextAt(beats, from));
/** `beats` of the music, or `ms` without it */
const span = (beats: number, ms: number) => { const beat = musicBeatMs(); return beat === null ? ms * (stateBet.isTurbo ? 0.55 : 1) : beats * beat; };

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

// Scarlet Draw High Noon Respin (event moonRespin): only the reels without a Scatter spin again. utils-slots spins a whole
// board, so the respin is a board of just those reels (enhanceBoard takes any list of reels); the shared package
// is untouched.
const { enhanceBoard } = createEnhanceBoard();
const respinReels = async (event: BookEventOfType<'moonRespin'>, planned?: (lastStopAt: number) => void) => {
	const free = _.range(BOARD_DIMENSIONS.x).filter((r) => !event.lockedReels.includes(r));
	if (free.length === 0) return;
	const pad = config.paddingReels.basegame as BookEventOfType<'reveal'>['board'];
	const part = enhanceBoard({ board: free.map((r) => stateGame.board[r]) });
	await part.preSpin({ paddingBoard: free.map((r) => pad[r]) });
	// The subset has no preceding reel to start its first tease. Subsequent reels
	// are cued by the normal stopping callback, independent of their original index.
	stateGame.board[free[0]].reelState.anticipating = true;
	announceSpin(free, free.map(() => 1), planned);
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

// The running bed is never swapped for a tier's own music (there is none: the bed would just stop). A tier is a FANFARE
// laid over it, each bigger than the last; the sound player makes room for it (Sound.svelte pump, duck).
const winLevelSoundsPlay = ({ winLevelData }: { winLevelData: WinLevelData }) => {
	if (winLevelData?.alias === 'max') eventEmitter.broadcastAsync({ type: 'uiHide' });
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

const beginCast = (hostess: 'scarlett' | 'delilah', k: number) => {
	bloomBoard.cast = { hostess, at: performance.now(), speed: 1 / k, releaseAt: null };
	eventEmitter.broadcast({ type: 'soundBloom', cue: 'act', hostess });
};
const until = async (at: number) => {
	const ms = at - performance.now();
	if (ms > 0) await waitForTimeout(ms);
};
/** she draws so that the muzzle is level at `releaseAt`: the move is stretched a little, never rushed or dragged */
const castAt = async (hostess: 'scarlett' | 'delilah', releaseAt: number, windMs: number) => {
	const draw = Math.min(windMs * 1.25, Math.max(windMs * 0.8, releaseAt - performance.now()));
	await until(releaseAt - draw);
	beginCast(hostess, Math.max(120, releaseAt - performance.now()) / CAST_RELEASE_MS);
	await until(releaseAt);
	if (bloomBoard.cast) bloomBoard.cast.releaseAt = releaseAt;
	return getCastOrigin();
};
/** the event after this one, or undefined when this one is not in the list (a resumed or replayed round's snapshot) */
const nextOf = (event: BookEvent, events: BookEvent[]) => { const i = events.indexOf(event); return i < 0 ? undefined : events[i + 1]; };

// The reels are down and her move comes next: she does not wait for the last bounce to end. The gun comes up while the
// last reel settles and the first shot breaks on the first half beat the board can take one; before a collect the posters
// stir one after the other meanwhile, so the eye is on them when it does. `drawn` is that first shot, for the handler.
const SETTLE_MS = 575;
type Drawn = { hostess: 'scarlett' | 'delilah'; shotAt: number; started: boolean; timer: ReturnType<typeof setTimeout> };
// in a holder of its own: a plain `let` set from a timer is narrowed to never by the checker
const gun: { drawn: Drawn | null } = { drawn: null };
/** the middle of a cell on the board, in board pixels */
const cellAt = (c: { reel: number; row: number }) => ({ x: getSymbolX(c.reel), y: (c.row - 0.5) * SYMBOL_SIZE });
/** the tally plate stands on the middle of the board; what it throws goes out at its ends, clear of the amount */
const plateAt: [number, number] = [SYMBOL_SIZE * 2.5, SYMBOL_SIZE * 2.5];
const sides = (at: number, n: number, power: number) => {
	for (const s of [-1, 1]) throwChips({ at, x: plateAt[0] + s * SYMBOL_SIZE * 1.65, y: plateAt[1] + SYMBOL_SIZE * 0.3, n, power, of: ['wood', 'wood', 'brass', 'paper'], aim: -Math.PI / 2 + s * 0.75, fan: 0.6, across: SYMBOL_SIZE * 0.4 });
};
/** the harness of a respin that is falling while the last reel settles: when it hits */
const harness = { lockAt: 0 };
const dropHarness = (reels: number[], lockAt: number) => {
	harness.lockAt = lockAt;
	bloomBoard.lockFadeAt = 0;
	bloomBoard.lockedAt = lockAt - LANE_DROP_MS;
	bloomBoard.locked = reels;
	heardAt(lockAt, 'moonLock');
	jolt(5, 0, 1, lockAt);
	for (const reel of reels) {
		strike(reel, 3, 0.8, lockAt, true);
		for (const dir of [-1, 1]) throwDust({ at: lockAt, x: getSymbolX(reel) + dir * SYMBOL_SIZE * 0.3, y: SYMBOL_SIZE * (BOARD_DIMENSIONS.y + 0.02), width: SYMBOL_SIZE * 1.3, dir, ms: 620 });
		const x = getSymbolX(reel), y = SYMBOL_SIZE * (BOARD_DIMENSIONS.y - 0.1);
		throwChips({ at: lockAt, x: x - SYMBOL_SIZE * 0.45, y, n: 6, power: 0.75, of: ['wood', 'leather'], aim: -2.2, fan: 0.7, across: SYMBOL_SIZE * 0.2 });
		throwChips({ at: lockAt, x: x + SYMBOL_SIZE * 0.45, y, n: 6, power: 0.75, of: ['wood', 'brass'], aim: -0.95, fan: 0.7, across: SYMBOL_SIZE * 0.2 });
	}
};
const leadIn = (next: BookEvent | undefined) => (lastStopAt: number) => {
	if (gun.drawn) clearTimeout(gun.drawn.timer);
	gun.drawn = null;
	const beat = musicBeatMs();
	if (next?.type === 'moonRespin' && beat !== null) {
		// the two reels are caught on the beat after the last one stands
		const lockAt = grid(1, lastStopAt + LANE_DROP_MS);
		harness.lockAt = lockAt;
		setTimeout(() => { if (harness.lockAt === lockAt) dropHarness(next.lockedReels, lockAt); }, Math.max(0, lockAt - LANE_DROP_MS - performance.now()));
		return;
	}
	if (next?.type !== 'bountyCollect' && next?.type !== 'hostessAct') return;
	if (next.type === 'bountyCollect') {
		const gap = Math.min(beat === null ? 60 : beat / 8, 420 / next.posters.length), at = lastStopAt + (beat ?? 480) / 4;
		bloomBoard.spot = {
			at, collectors: next.collectors,
			posters: next.posters.map((p, i) => ({ cell: { reel: p.reel, row: p.row }, value: p.value, at: at + i * gap })),
		};
	}
	if (beat === null) return;
	const { shotAt, drawAt } = leadInPlan({ lastStopAt, settleMs: SETTLE_MS, drawMs: CAST_RELEASE_MS, grid });
	const mine: Drawn = {
		hostess: next.hostess, shotAt, started: false,
		timer: setTimeout(() => {
			if (stateGame.hostess !== next.hostess) stateGame.hostess = next.hostess;
			mine.started = true;
			beginCast(next.hostess, Math.max(120, shotAt - performance.now()) / CAST_RELEASE_MS);
		}, Math.max(0, drawAt - performance.now())),
	};
	gun.drawn = mine;
};
/** her first shot if she is drawing for it already; otherwise (cut short, turbo) the handler times it itself */
const takeDrawn = (hostess: 'scarlett' | 'delilah') => {
	const d = gun.drawn;
	gun.drawn = null;
	if (!d) return undefined;
	clearTimeout(d.timer);
	return d.started && d.hostess === hostess && bloomBoard.cast && d.shotAt > performance.now() + 24 ? d.shotAt : undefined;
};
const release = async (releaseAt: number) => {
	await until(releaseAt);
	if (bloomBoard.cast) bloomBoard.cast.releaseAt = releaseAt;
	return getCastOrigin();
};
/** a sound that is to be heard at `at` (performance.now()), sent now */
const heardAt = (at: number, cue: BloomCue, more: { n?: number; value?: number; hostess?: 'scarlett' | 'delilah' } = {}) =>
	eventEmitter.broadcast({ type: 'soundBloom', cue, at, ...more });
/** which way a shot at this cell pushes the picture: away from the gun that stands beside the board */
const shotPush = (hostess: 'scarlett' | 'delilah', at: number) => jolt(hostess === 'delilah' ? 3.6 : 2.4, 1, -0.25, at);

const MAX_WIN_UNITS = 10_000 * 100;
/** what stood in the WIN when this spin began */
let winBefore = 0;

// One bullet per collected poster; a full cylinder raises the multiplier the NEXT collect uses. The event carries the
// state after it, so the animation always ends on the book's own numbers.
const loadCylinder = async (
	count: number, after: { bullets: number; multiplier: number; levelsUp: number }, k: number,
) => {
	const levels = config.collectLevels;
	const top = levels[levels.length - 1];
	// what each bullet will do is known before the first goes in, so the whole run is one timetable
	let bullets = bloomBoard.cylinder.bullets, level = bloomBoard.cylinder.multiplier;
	const fills: (number | null)[] = [];
	for (let i = 0; i < count && level < top; i++) {
		bullets += 1;
		if (bullets >= config.chambers) {
			bullets = 0;
			level = levels[levels.indexOf(level) + 1] ?? top;
			fills.push(level);
		} else fills.push(null);
	}
	const plan = loadPlan({ now: performance.now(), count: fills.length, fillsAfter: (i) => fills[i] !== null, beat: musicBeatMs(), grid, k });
	let chamber = bloomBoard.cylinder.bullets;
	Object.assign(bloomBoard.cylinder, { rounds: plan.loads, flightMs: ROUND_FLIGHT_MS * k, windMs: LEVEL_WIND_MS * (musicBeatMs() === null ? k : 1) });
	fills.forEach((to, i) => {
		heardAt(plan.loads[i], 'bulletLoad', { n: chamber });
		chamber = to === null ? chamber + 1 : 0;
		if (to !== null) heardAt(plan.levels[i]!, 'cylinderUp', { value: to });
	});
	for (const [i, to] of fills.entries()) {
		const gun = bloomBoard.cylinder;
		await until(plan.loads[i]);
		gun.bullets += 1;
		gun.loadedAt = performance.now();
		if (to === null) continue;
		// shut and spun, and the new figure comes down on the beat
		const level = plan.levels[i]!;
		jolt(6, 0, 1, level);
		await until(level - gun.windMs);
		gun.levelAt = level;
		await until(level - 130);
		gun.multiplier = to;
		await until(level);
		gun.bullets = 0;
	}
	await until(plan.endAt);
	bloomBoard.cylinder.bullets = after.bullets;
	bloomBoard.cylinder.multiplier = after.multiplier;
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

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		const isBonusGame = checkIsMultipleRevealEvents({ bookEvents });
		if (isBonusGame) {
			eventEmitter.broadcast({ type: 'stopButtonEnable' });
			recordBookEvent({ bookEvent });
		}

		stateGame.gameType = bookEvent.gameType;
		winBefore = stateBet.winBookEventAmount;
		bloomBoard.nails = [];
		bloomBoard.collect = null;
		bloomBoard.spot = null;
		bloomBoard.held = [];
		clearStage();

		eventEmitter.broadcast({ type: 'soundBloom', cue: bookEvent.gameType === 'freegame' ? 'featureChatter' : 'spinChatter' });
		const anticipation = gateAnticipation(bookEvent.anticipation);
		announceSpin(_.range(BOARD_DIMENSIONS.x), anticipation, leadIn(nextOf(bookEvent, bookEvents)));
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, anticipation },
			paddingBoard: config.paddingReels[bookEvent.gameType],
			// Turbo does not apply to the free game's reels. It still applies to
			// everything around them — no pre-spin wind-up on autoplay, the short
			// win-line volley, doubled spine timeScale — so turbo is still faster
			// here, just not instant. SPIN_OPTIONS_TURBO_FREEGAME carries the pace.
			isTurboOverride: bookEvent.gameType === 'freegame' ? false : undefined,
		});
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
	},
	// Exactly two Scatters: their reels hold, the rest spin once more for the third.
	moonRespin: async (bookEvent: BookEventOfType<'moonRespin'>, { bookEvents }: BookEventContext) => {
		// the harness falls and hits the two reels on a beat; half a beat later the others go
		const beat = musicBeatMs(), now = performance.now();
		const falling = beat !== null && bloomBoard.locked.length > 0 && harness.lockAt > now - 400;
		const lockAt = falling ? harness.lockAt : beat === null ? now + LANE_DROP_MS * (stateBet.isTurbo ? 0.55 : 1) : grid(1, now + 240);
		const goAt = lockAt + span(1, 470);
		if (!falling) dropHarness(bookEvent.lockedReels, lockAt);
		harness.lockAt = 0;
		heardAt(goAt, 'moonRespin');
		await until(lockAt);
		eventEmitter.broadcast({ type: 'mascotChestBeat' });
		await until(goAt);
		// the held Scatters already count: the third one rings (and teases) as the third
		stateGame.scatterCounter = bookEvent.lockedReels.length;
		await respinReels(bookEvent, leadIn(nextOf(bookEvent, bookEvents)));
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
		bloomBoard.lockFadeAt = performance.now();
	},
	// Hired Gun: she nails bounty posters to the board and lands on one cell herself as a Wild.
	hostessAct: async (bookEvent: BookEventOfType<'hostessAct'>) => {
		// the book says whose move it is (a replay may open on either heroine)
		if (stateGame.hostess !== bookEvent.hostess) stateGame.hostess = bookEvent.hostess;
		const k = stateBet.isTurbo ? 0.55 : 1;
		const ready = takeDrawn(bookEvent.hostess);
		const plan = nailPlan({
			now: performance.now(), arriveMs: ARRIVE_MS, beat: musicBeatMs(), grid, first: bookEvent.posters.length ? ready : undefined,
			moves: { windMs: CAST_RELEASE_MS, staggerMs: NAIL_STAGGER_MS, flightMs: NAIL_DROP_MS, stepMs: 0, holdMs: 360, count: bookEvent.posters.length, k },
		});
		const first = plan.shots[0] ?? plan.arriveAt - ARRIVE_MS * k;
		// each poster is shot into place: the report on the shot, the nail when it lands
		bookEvent.posters.forEach((p, i) => {
			heardAt(plan.shots[i], 'shot', { hostess: bookEvent.hostess, n: 0 });
			heardAt(plan.lands[i], 'posterNail', { n: i });
			shotPush(bookEvent.hostess, plan.shots[i]);
			jolt(2.2, 0, 1, plan.lands[i]);
			const nail = cellAt(p);
			strike(p.reel, p.row, 0.45, plan.lands[i]);
			throwDust({ at: plan.lands[i], x: nail.x, y: nail.y + SYMBOL_SIZE * 0.5, width: SYMBOL_SIZE * 1.25, dir: i % 2 ? 1 : -1, ms: 520 });
			throwChips({ at: plan.lands[i], x: nail.x, y: nail.y - SYMBOL_SIZE * 0.36, n: 6, power: 0.62, of: ['wood', 'wood', 'wood', 'paper'], across: SYMBOL_SIZE * 0.3 });
		});
		heardAt(plan.arriveAt, 'heroineLand');
		jolt(9, 0, 1, plan.arriveAt);
		const ground = cellAt(bookEvent.arrival);
		strike(bookEvent.arrival.reel, bookEvent.arrival.row, 1, plan.arriveAt);
		split(ground.x, ground.y, SYMBOL_SIZE * 3.5, plan.arriveAt);
		for (const dir of [-1, 1]) throwDust({ at: plan.arriveAt, x: ground.x + dir * SYMBOL_SIZE * 0.35, y: ground.y + SYMBOL_SIZE * 0.55, width: SYMBOL_SIZE * 2.3, dir, ms: 820 });
		throwChips({ at: plan.arriveAt, ...ground, n: 18, power: 1, of: ['wood', 'wood', 'nail', 'wood', 'brass'], across: SYMBOL_SIZE * 0.9 });
		if (ready && bookEvent.posters.length) await release(first);
		else await castAt(bookEvent.hostess, first, CAST_RELEASE_MS * k);
		bloomBoard.nails = bookEvent.posters.map((p, i) => ({
			cell: { reel: p.reel, row: p.row }, value: p.value, at: plan.shots[i], k: plan.drop / NAIL_DROP_MS,
		}));
		bloomBoard.arrival = { cell: bookEvent.arrival, at: plan.arriveAt - ARRIVE_MS * k, k };
		for (const [i, poster] of bookEvent.posters.entries()) {
			await until(plan.lands[i]);
			setCell(poster, { name: 'B', prize: poster.value });
		}
		await until(plan.arriveAt);
		setCell(bookEvent.arrival, { name: 'W', wild: true });
		await until(plan.endAt);
		bloomBoard.nails = [];
		bloomBoard.arrival = null;
		bloomBoard.cast = null;
	},
	// The heroines on the board shoot every poster down: each tears off and flies to one of them, the tally adds the
	// faces up, then multiplies by heroines, Quick Draw and the cylinder, one step at a time.
	bountyCollect: async (bookEvent: BookEventOfType<'bountyCollect'>) => {
		if (stateGame.hostess !== bookEvent.hostess) stateGame.hostess = bookEvent.hostess;
		const inFeature = stateGame.gameType === 'freegame';
		const k = (stateBet.isTurbo ? 0.55 : 1) * (inFeature ? 0.85 : 1);
		const collectors = bookEvent.collectors;
		const factors = ([
			['guns', `${collectors.length} GUNSLINGERS`, collectors.length],
			['draw', 'QUICK DRAW', bookEvent.drawMultiplier],
			['cylinder', 'CYLINDER', bookEvent.levelMultiplier],
		] as const).filter(([, , factor]) => factor > 1);
		const count = bookEvent.posters.length;
		const ready = takeDrawn(bookEvent.hostess);
		const plan = collectPlan({
			now: performance.now(), factors: factors.length, beat: musicBeatMs(), grid, first: ready,
			moves: {
				windMs: CAST_RELEASE_MS * 0.58, staggerMs: Math.min(SHOT_STAGGER_MS, VOLLEY_MAX_MS / count),
				flightMs: TEAR_MS + POSTER_FLY_MS, stepMs: TALLY_STEP_MS, holdMs: TALLY_HOLD_MS, count, k,
			},
		});
		const posters: PosterShot[] = bookEvent.posters.map((p, i) => ({
			cell: { reel: p.reel, row: p.row }, value: p.value, hitAt: plan.hits[i], landAt: plan.lands[i], to: collectors[i % collectors.length],
		}));
		let total = bookEvent.face;
		const steps: TallyStep[] = factors.map(([kind, label, factor], i) => {
			total *= factor;
			return { kind, label: `${label} ×${factor}`, factor, total: Math.min(total, MAX_WIN_UNITS), at: plan.steps[i], final: i === factors.length - 1 };
		});
		// the posters are up to be shot, however this collect was reached
		const stirred = performance.now();
		bloomBoard.spot = {
			at: bloomBoard.spot ? Math.min(bloomBoard.spot.at, stirred) : stirred, collectors,
			posters: posters.map((p, i) => ({ cell: p.cell, value: p.value, at: Math.min(bloomBoard.spot?.posters[i]?.at ?? Infinity, stirred + Math.min(40 * i, 200)) })),
		};
		const startAt = plan.hits[0], endAt = plan.endAt, paidAt = endAt + span(0.75, TALLY_PAY_MS);
		// everything that will be heard goes out now, with its moment
		posters.forEach((p, i) => {
			heardAt(p.hitAt, 'shot', { hostess: bookEvent.hostess, n: i });
			heardAt(p.landAt, 'posterCatch', { n: i });
			shotPush(bookEvent.hostess, p.hitAt);
			strike(p.cell.reel, p.cell.row, 0.3, p.hitAt + 45);
			throwChips({ at: p.hitAt + 45, ...cellAt(p.cell), n: 5, power: 0.7, of: ['paper', 'wood', 'paper'], aim: -2.5, fan: 1.1 });
		});
		steps.forEach((s, i) => {
			heardAt(s.at, s.final ? 'tallyTotal' : 'tallyMultiply', { n: i });
			jolt(s.final ? 11 : 6, 0, 1, s.at);
			strike(2, 3, s.final ? 1.15 : 0.55, s.at);
			// the last stamp has a shot in it already (tally_total)
			if (!s.final) heardAt(s.at, 'plateShot', { hostess: bookEvent.hostess });
			// the six-shooter beside the board spins and its figure flies over to the plate
			if (s.kind === 'cylinder') {
				heardAt(s.at, 'cylinderThrow');
				Object.assign(bloomBoard.cylinder, { throwAt: s.at, throwMs: 300 * k });
			}
			sides(s.at, s.final ? 12 : 4, s.final ? 1.1 : 0.7);
			if (s.final) split(...plateAt, SYMBOL_SIZE * 6, s.at);
		});
		if (!steps.length) {
			heardAt(plan.sealAt, 'tallyMultiply', { n: 0 });
			heardAt(plan.sealAt, 'plateShot', { hostess: bookEvent.hostess });
			jolt(4.5, 0, 1, plan.sealAt);
			strike(2, 3, 0.55, plan.sealAt);
			sides(plan.sealAt, 4, 0.7);
		}
		heardAt(paidAt, 'countEnd');
		const from = ready ? await release(startAt) : await castAt(bookEvent.hostess, startAt, CAST_RELEASE_MS * 0.58 * k);
		bloomBoard.collect = { from, collectors, posters, steps, startAt, sealAt: plan.sealAt, endAt, paidAt, k };
		for (const p of posters) {
			await until(p.hitAt);
			spendPoster(p.cell);
		}
		await until(endAt);
		bloomBoard.cast = null;
		bloomBoard.spot = null;
		// the amount leaves the plate and drops into the WIN while the cylinder takes its bullets
		const before = stateBet.winBookEventAmount;
		const paid = until(paidAt).then(() => {
			stateBet.winBookEventAmount = Math.max(stateBet.winBookEventAmount, Math.min(before + total, MAX_WIN_UNITS));
		});
		if (bookEvent.cylinder) await loadCylinder(count, bookEvent.cylinder, k);
		await paid;
		bloomBoard.collect = null;
	},
	// Delilah only: she (and any Scatter) stays where she is and every other cell spins once more.
	secondShot: async (bookEvent: BookEventOfType<'secondShot'>, { bookEvents }: BookEventContext) => {
		// the lines recorded so far were won on the board that is about to go
		lastWinLines = [];
		const k = stateBet.isTurbo ? 0.55 : 1;
		bloomBoard.held = bookEvent.held.map(({ reel, row }) => ({
			cell: { reel, row }, name: bookEvent.board[reel][row].name,
		}));
		bloomBoard.heldAt = performance.now();
		stateGame.heldCells = bookEvent.held.map(cellKey);
		const shotAt = grid(1 / 2, performance.now() + CAST_RELEASE_MS * k * 0.88);
		heardAt(shotAt, 'secondShot');
		jolt(5, 1, -0.25, shotAt);
		for (const h of bloomBoard.held) {
			strike(h.cell.reel, h.cell.row, 0.6, shotAt + 60);
			throwChips({ at: shotAt + 60, ...cellAt(h.cell), n: 5, power: 0.7, of: ['wood', 'leather'], across: SYMBOL_SIZE });
		}
		await castAt('delilah', shotAt, CAST_RELEASE_MS * k);
		await until(shotAt + span(1 / 2, 240));
		bloomBoard.spinning = true;
		stateGame.scatterCounter = bloomBoard.held.filter(({ name }) => name === 'S').length;
		const paddingBoard = config.paddingReels[stateGame.gameType] as RawSymbol[][];
		await stateGameDerived.enhancedBoard.preSpin({ paddingBoard, isTurboBeforeAllOverride: false });
		announceSpin(_.range(BOARD_DIMENSIONS.x), [], leadIn(nextOf(bookEvent, bookEvents)));
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: {
				index: bookEvent.index, type: 'reveal', board: bookEvent.board,
				paddingPositions: bookEvent.paddingPositions, anticipation: bookEvent.board.map(() => 0),
			},
			paddingBoard,
			isTurboOverride: false,
		});
		bloomBoard.spinning = false;
		// unless she is drawing again for what the new board pays
		if (!gun.drawn?.started) bloomBoard.cast = null;
		bloomBoard.held = [];
		stateGame.heldCells = [];
		eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
	},
	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		// WinLines counts the bullet's run back from the beat its last cell lands on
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
		// the plaque this round goes on to: the next setWin, unless another spin comes first
		const index = bookEvents.indexOf(bookEvent);
		const next = index < 0 ? undefined : bookEvents.slice(index + 1).find((event) => event.type === 'setWin' || event.type === 'reveal');
		const big = next?.type === 'setWin' && winLevelMap[next.winLevel as WinLevel]?.type === 'big';
		// a small win is paid straight off its lines: each amount drops into the WIN (setWin then has nothing left to show)
		const pay = next?.type === 'setWin' && winLevelMap[next.winLevel as WinLevel]?.type === 'small';
		await eventEmitter.broadcastAsync({ type: 'winLinesShow', wins: winLineData, fast: isFreeGame, audible: true, big, pay });

		// before a plaque the lines stay up, stamped on every beat, until it falls on them
		const plaqueAt = plaqueCue.at;
		if (big && plaqueAt > performance.now()) void until(plaqueAt - 40).then(() => eventEmitter.broadcast({ type: 'winLinesHide' }));
		else eventEmitter.broadcast({ type: 'winLinesHide' });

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
		// the bell on the beat, and the music breaks off under it
		const bellAt = grid(1, performance.now() + 60), pulse = musicBeatMs();
		const beatAfter = (from: number, gap: number, earliest: number) => from + Math.ceil((earliest - from) / gap) * gap;
		eventEmitter.broadcast({ type: 'soundFreeGameBell', at: bellAt });
		eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
		jolt(5, 0, 1, bellAt);
		// HIGH NOON (2027-01-02): one bar from the bell to her first bullet. The music is off, its pulse is not: the
		// Scatters go off on the bell, on the second beat the bars close in and the town goes dark step by step, a watch
		// ticks the last two beats away, and the shot falls on the next downbeat of the pulse the bell left running.
		const { release: releaseMs, reveal: revealMs } = FEATURE_ENTRY[stateGame.hostess];
		const noonAt = pulse === null ? 0 : bellAt + 4 * pulse;
		if (pulse !== null) {
			heardAt(noonAt, 'standoff');
			standoffRise(bellAt + pulse, noonAt, pulse);
		}
		await until(bellAt);
		eventEmitter.broadcast({ type: 'soundStop', name: 'bgm_main' });
		let shown: Promise<unknown> = Promise.resolve();
		if (positions.length) {
			eventEmitter.broadcast({ type: 'scatterBurst', positions });
			shown = animateSymbols({ positions });
		}
		if (pulse === null) await shown;
		else await until(bellAt + pulse);
		await eventEmitter.broadcastAsync({ type: 'uiHide' });
		const soonest = performance.now() + releaseMs + 30;
		entryCue.releaseAt = pulse === null ? soonest : noonAt >= soonest ? noonAt : beatAfter(bellAt, pulse, soonest);
		await until(entryCue.releaseAt - releaseMs - 20);
		const entered = eventEmitter.broadcastAsync({
			type: 'transition',
			featureHostess: stateGame.hostess,
			direction: 'enter',
			cover: () => {
				stateGame.gameType = 'freegame';
				// nothing from the base spin follows into the feature; the cylinder starts where the book says
				clearBloomBoard();
				setCylinder(0, bookEvent.multiplier ?? 1);
			},
		});
		// the storm is still leaving by the far edge when the sign comes down behind it
		await Promise.race([entered, until(entryCue.releaseAt - releaseMs + revealMs + 330)]);
		// the sign hits the end of its chains on the first beat of the feature's music
		// ... and the sign keeps time with that shot, in the tempo of the feature it opens
		const landAt = performance.now() + SIGN_LAND_MS + 20;
		const signAt = pulse === null ? landAt : beatAfter(entryCue.releaseAt, PULSE[`fs_${stateGame.hostess}`] * 1000, landAt);
		await until(signAt - SIGN_LAND_MS);
		eventEmitter.broadcast({ type: 'freeSpinIntroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'jng_intro_fs', at: signAt });
		eventEmitter.broadcast({ type: 'soundMusic', name: 'bgm_freespin', at: signAt });
		jolt(9, 0, 1, signAt);
		await eventEmitter.broadcastAsync({
			type: 'freeSpinIntroUpdate',
			totalFreeSpins: bookEvent.totalFs,
		});
		await Promise.all([entered, shown]);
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
		// the sign again on a beat; the total counts up to its fanfare (FreeSpinOutro)
		const signAt = grid(1, performance.now() + SIGN_LAND_MS + 20);
		await until(signAt - SIGN_LAND_MS);
		eventEmitter.broadcast({ type: 'freeSpinOutroShow' });
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel', at: signAt });
		jolt(9, 0, 1, signAt);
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
	setWin: async (bookEvent: BookEventOfType<'setWin'>, { bookEvents }: BookEventContext) => {
		const winLevelData = winLevelMap[bookEvent.winLevel as WinLevel];
		lastWinLevel = bookEvent.winLevel as WinLevel;

		// A collect that was the whole win has just been counted up on the plate and has dropped into the WIN: rolling the
		// same figure over the board again only holds up the next spin. Anything that earns a plaque still gets it.
		const index = bookEvents.indexOf(bookEvent);
		const round = index < 0 ? [] : bookEvents.slice(_.findLastIndex(bookEvents, (event) => event.type === 'reveal', index) + 1, index);
		// So has a small win that fell off its lines into the WIN.
		const lines = round.some((event) => event.type === 'winInfo');
		if ((winLevelData.type === 'small' && lines) || (winLevelData.type !== 'big' && !lines && round.some((event) => event.type === 'bountyCollect'))) {
			await until(grid(0.5, performance.now() + 120));
			return;
		}

		// Win.svelte sets the plaque's beats and plays what goes with them
		eventEmitter.broadcast({ type: 'winShow' });
		winLevelSoundsPlay({ winLevelData });
		await eventEmitter.broadcastAsync({
			type: 'winUpdate',
			amount: bookEvent.amount,
			winLevelData,
		});
		winLevelSoundsStop();
		// the amount over the board has just dropped into the WIN
		if (winLevelData.type !== 'big') stateBet.winBookEventAmount = Math.max(stateBet.winBookEventAmount, Math.min(winBefore + bookEvent.amount, MAX_WIN_UNITS));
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

		// the cylinder is not on the board: the last collect carries it
		const lastCylinder = _.findLast(
			bookEvents.filter((e): e is BookEventOfType<'bountyCollect'> => e.type === 'bountyCollect'),
			(e) => !!e.cylinder,
		)?.cylinder;
		if (lastCylinder) setCylinder(lastCylinder.bullets, lastCylinder.multiplier);
	},
};
