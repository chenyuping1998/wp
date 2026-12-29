import _ from 'lodash';

import { recordBookEvent, type BookEventHandlerMap } from 'utils-book';
import { stateBet, stateUi } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { eventEmitter } from './eventEmitter';
import {
	stateGame,
	stateGameDerived,
	clearBaseOverlays,
	resetBonus,
	resetDynamiteCount,
	cellKey,
} from './stateGame.svelte';
import { fx, fxId, clearFx, pruneFx, panelWait, setBigWinSkip, castHooks, type Burst, type CastActName, type Point, type Space } from './stateFx.svelte';
import { TIMING, paced, ms } from './refTiming';
import { ANTICIPATION as A, TURBO_HIGHLIGHT_PACE } from './anticipation';
import type {
	BookEvent,
	BookEventOfType,
	BookEventContext,
	BookEventReveal,
	WinEntry,
} from './typesBookEvent';
import type { BonusCell, RawSymbol, Position } from './types';
import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE, SPIN_CELLS, BONUS, bonusColX, bonusRowY, toReelRow } from './constants';
import { bigWinDuration, bigWinCountEnd, bigWinTime } from './winLevelMap';
import { kick, KICK } from './impact';
import config from './config';

const wait = (seconds: number) => waitForTimeout(ms(seconds));
const T = TIMING;

// ── where things are ────────────────────────────────────────────────────────
/** base board cell centre, BoardContainer units (book rows 0..2) */
const baseCell = (p: Position): Point => ({ x: SYMBOL_SIZE * (p.reel + 0.5), y: SYMBOL_SIZE * (p.row + 0.5) });
/** BONUS upper cell / lower cell (reveal rows 1..4) / vault, BonusBoard design units */
const upperCell = (col: number): Point => ({ x: bonusColX(col), y: BONUS.upperY });
const gridCell = (p: Position): Point => ({ x: bonusColX(p.reel), y: bonusRowY(p.row) });
const vaultCell = (col: number): Point => ({ x: bonusColX(col), y: BONUS.vaultY });

const fly = (space: Space, key: string, from: Point, to: Point, delay: number, duration: number, size: number, label?: string, arc = 0) => {
	const start = performance.now() + ms(delay);
	fx.flies = [...fx.flies, { id: fxId(), space, key, label, from, to, start, end: start + ms(duration), size, arc }];
};
type BurstLook = Partial<Pick<Burst, 'key' | 'grow' | 'spin' | 'rise' | 'tint' | 'alpha'>>;
const burst = (space: Space, at: Point, size: number, duration = 0.5, delay = 0, look: BurstLook = {}) => {
	const start = performance.now() + ms(delay);
	fx.bursts = [...fx.bursts, { id: fxId(), space, at, start, end: start + ms(duration), size, ...look }];
};
/** a highlight's length in turbo (house rule A7: the expectation beats keep 0.6-0.8 of their length) */
const highlight = (seconds: number) => seconds * (stateBet.isTurbo ? TURBO_HIGHLIGHT_PACE : 1);
/** the bought ore spin (Assay Spin, bet mode buy_coin): it always pays */
const assaySpin = () => `${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase() === 'BUY_COIN';
/** an ore turning ×10 or more (B3 12-08): its own pause, stamp and reveal (coinReveal), the payout after its stamp
 *  (winInfo, v21) and no shrug over it (reveal, v21) */
const isBigOre = (c: BookEventOfType<'coinReveal'>['coins'][number]) => c.type === 'multiplier' && (c.multiplier ?? 0) >= A.bigOreFrom;
/** hand the cast a beat (Cast.svelte picks the clip); `throwAt`: when the clip's `throw` should land */
const castAct = (who: 'basegame' | 'freegame', act: CastActName, seconds: number, throwAt?: number) => {
	const start = performance.now();
	fx.cast[who] = { act, start, end: start + ms(seconds), throwAt };
};
/** a main-layout point (the cast's container) in base-board units */
const toBoard = (p: Point): Point => {
	const b = stateGameDerived.boardLayout();
	return { x: (p.x - b.x) / b.scale + b.pivot.x, y: (p.y - b.y) / b.scale + b.pivot.y };
};
const cue = (name: string) => eventEmitter.broadcast({ type: 'soundOnce', name });

// ── the press, so the reels can keep the reference's 0.6 s before the first stop ──
let spinPressedAt = 0;
export const markSpinPressed = () => {
	spinPressedAt = performance.now();
	// every hand gets a move from the miner as the reels go (12-07 "Poor animations"; Sumo crouches every spin)
	castAct('basegame', 'spin', 1.6);
	if (import.meta.env.DEV) {
		const trace = (window as unknown as { __TT_TRACE__?: { i: number; type: string; t0: number; t1: number }[] }).__TT_TRACE__;
		trace?.push({ i: -1, type: 'press', t0: spinPressedAt, t1: spinPressedAt });
	}
};

// ── one base hand's clock (refTiming.ts base: the beats overlap by start offsets) ──
// restAt: the reels came to rest; flipStart/flipEnd: the ores' turn; beatsEnd: the
// last beat before the win presentation (rest, the turn, the sack's forecast, the spark); bigOre: this hand turned an
// ore to ×10 or more (its payout waits for the plate's stamp, winInfo).
const hand = { restAt: 0, flipStart: 0, flipEnd: 0, beatsEnd: 0, bigOre: false };
/** the next base hand may start stopToNext after the reels came to rest (actor.ts) */
export const handRestAt = () => hand.restAt;
const waitUntil = async (at: number) => {
	const left = at - performance.now();
	if (left > 1) await waitForTimeout(left);
};

// The round's base-game wins, kept so the board can show them again while it
// sits idle (utils.ts runWinLineReplay).
let lastWinLines: WinEntry[] = [];
/** the round's prize ores, lit again with the lines by the idle replay */
let lastOreCells: Position[] = [];
export const getLastWinLines = () => lastWinLines;
export const getLastOreCells = () => lastOreCells;
export const clearLastWinLines = () => {
	lastWinLines = [];
	lastOreCells = [];
};

// ── base reveal: the reel engine wants a padding symbol above and below ─────
const PLAIN = new Set(['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3']);
const padSymbol = (reel: number, from: number): RawSymbol => {
	const strip = config.paddingReels.basegame[reel] as RawSymbol[];
	for (let i = 0; i < strip.length; i++) {
		const s = strip[(from + i) % strip.length];
		if (PLAIN.has(s.name)) return { name: s.name };
	}
	return { name: 'L3' };
};

/** the events of one BONUS round: from this reveal up to the next reveal / the settlement */
const roundOf = (bookEvents: BookEvent[], index: number) => {
	const out: BookEvent[] = [];
	for (const e of bookEvents) {
		if (e.index <= index) continue;
		if (e.type === 'reveal' || e.type === 'winInfo' || e.type === 'wincap') break;
		out.push(e);
	}
	return out;
};

/** does a base win (winInfo) follow this event before the BONUS or the end? */
const baseWinFollows = (bookEvents: BookEvent[], index: number) => {
	for (const e of bookEvents) {
		if (e.index <= index) continue;
		if (e.type === 'winInfo') return true;
		if (e.type === 'freeSpinTrigger' || e.type === 'finalWin') return false;
	}
	return false;
};

/** does a big win (setWin winLevel >= 2) come next, before the BONUS settles? */
const bigWinFollows = (bookEvents: BookEvent[], index: number) => {
	for (const e of bookEvents) {
		if (e.index <= index) continue;
		if (e.type === 'setWin') return e.winLevel >= 2;
		if (e.type === 'freeSpinEnd' || e.type === 'finalWin') return false;
	}
	return false;
};

/** dynamite on the stopped base board, book rows */
const dynamiteOnBoard = (): Position[] => {
	const out: Position[] = [];
	stateGame.board.forEach((reel, reelIndex) =>
		reel.reelState.symbols.forEach((s, i) => {
			if (i >= 1 && i <= BOARD_DIMENSIONS.y && s.rawSymbol.name === 'S') out.push({ reel: reelIndex, row: i - 1 });
		}),
	);
	return out;
};

export const animateWinCells = (positions: Position[]) => {
	for (const p of _.uniqBy(positions, (q) => cellKey(q.reel, q.row))) {
		const s = stateGame.board[p.reel]?.reelState.symbols[toReelRow(p.row)];
		if (s) s.symbolState = 'win';
	}
};
export const restWinCells = () => {
	for (const reel of stateGame.board) for (const s of reel.reelState.symbols) if (s.symbolState === 'win') s.symbolState = 'postWinStatic';
};

// ── BONUS helpers ───────────────────────────────────────────────────────────
const cellAt = (col: number, row: number) => stateGame.bonus.grid[col][row - 1];
const setCell = (col: number, row: number, cell: BonusCell) => {
	const grid = stateGame.bonus.grid.map((c) => [...c]);
	grid[col][row - 1] = cell;
	stateGame.bonus.grid = grid;
};
/** the board as the reveal states it at the start of a round (authoritative) */
const applyBonusReveal = (board: BookEventReveal['board'], withUpper: boolean) => {
	if (withUpper) stateGame.bonus.upper = board.map((col) => ({ ...(col[0] as BonusCell) }));
	stateGame.bonus.grid = board.map((col) => col.slice(1, 1 + config.bonus.rows).map((c) => ({ ...(c as BonusCell) })));
};
const coinName = (coin: string): BonusCell['name'] => (coin === 'gold' ? 'GOLD' : coin === 'silver' ? 'SILVER' : 'BRONZE');
const coinKey = (multiplier: number) => (multiplier >= config.bonus.bullionMult ? 'ttLoGOLD' : multiplier >= 10 ? 'ttLoSILVER' : 'ttLoBRONZE');
const CHIP = 62;

let roundStartPending = false;
/** this round's coins already standing blank on their cells / already given their number */
const landedBlank = new Set<string>();
const given = new Set<string>();
const later = (seconds: number, run: () => void) => setTimeout(run, ms(seconds));
/** the BONUS board's hits (impact.ts): a coin seating itself is small; a key or a vault opening is the
 *  round's one big hit (a second opening in the same round gets the small one) */
let bigKickRound = -1;
const bonusOpenKick = () => {
	if (stateGame.bonus.round === bigKickRound) return kick(KICK.bonusCoin);
	bigKickRound = stateGame.bonus.round;
	kick(KICK.bonusOpen, true);
};
/** a coin landing from `at` (ms) seats itself (BonusBoard landY crosses its seat) a quarter into its rebound */
const coinSeatedAfter = () => 0.25 * paced(T.bonus.coinRebound);

/** a big pile in the BONUS upper row (A1 12-08: silver GOLDS x10-30, gold BULLION x50) */
export const isBigPile = (name: string | undefined) => !!name && A.bigPiles.includes(name);

/** each coin's upper icon swells and gives its multiplier down; the number pops on the coin.
 *  Silver and gold coins then turn from copper (coinUpgrade).
 *  A1 (12-08): from a big pile the multiplier falls slowly on its paper tag and lands heavily (pileFall, inside the
 *  wait below: nothing here waits longer), throwing dust off the pile and the coin; the board takes one hit, a red
 *  stamp slams the multiplier onto the coin and pile_drop sounds as it lands. */
const giveMultipliers = async (coins: BookEventOfType<'bonusDrop'>['coins']) => {
	const spacing = paced(T.bonus.giveMultSpacing);
	const start = performance.now();
	const fall = paced(A.pileFall);
	/** a big pile's coin shows its figure as the stamp's ×n lifts off it */
	const numberAt = new Map<string, number>();
	coins.forEach((coin, i) => {
		const delay = i * spacing;
		const lands = start + ms(delay + T.bonus.giveBeam);
		given.add(cellKey(coin.reel, coin.row));
		fx.giving = [...fx.giving, { col: coin.fromReel, start: start + ms(delay) }];
		const heavy = isBigPile(stateGame.bonus.upper[coin.fromReel]?.name);
		if (heavy) {
			const from = upperCell(coin.fromReel);
			const to = gridCell(coin);
			const at = start + ms(delay);
			// (key ttFxSparkle like every multiplier given: Sound.svelte's coin_give lands a take at each such fly's end)
			fx.flies = [...fx.flies, { id: fxId(), space: 'bonus', key: 'ttFxSparkle', label: `×${coin.multiplier}`, from, to, start: at, end: at + ms(fall), size: 64, heavy: true }];
			// dust off both sides of the pile as its load tips over, and off the coin as it lands
			for (const side of [-1, 1]) {
				burst('bonus', { x: from.x + side * BONUS.cell * 0.36, y: from.y + BONUS.cell * 0.12 }, 58, 0.5, delay, { key: 'ttFxPuff', grow: [0.5, 1.2], rise: 16, alpha: 0.85 });
				burst('bonus', { x: to.x + side * BONUS.cell * 0.4, y: to.y + BONUS.cell * 0.3 }, 66, 0.55, delay + fall, { key: 'ttFxPuff', grow: [0.45, 1.25], rise: 22, alpha: 0.9 });
			}
			burst('bonus', to, 150, 0.5, delay + fall);
			const stampAt = at + ms(fall);
			const textEnd = stampAt + ms(highlight(A.pileStampText));
			fx.stamps = [...fx.stamps, { id: fxId(), space: 'bonus', at: to, start: stampAt, end: stampAt + ms(highlight(A.pileStamp)), textEnd, text: `×${coin.multiplier}`, size: BONUS.cell * 0.92 }];
			numberAt.set(cellKey(coin.reel, coin.row), textEnd);
			later(delay + fall, () => {
				cue('pile_drop');
				kick(A.pileKick, true);
			});
		} else {
			fly('bonus', 'ttFxSparkle', upperCell(coin.fromReel), gridCell(coin), delay, T.bonus.giveBeam, 64, `×${coin.multiplier}`);
			burst('bonus', gridCell(coin), 130, 0.45, delay + T.bonus.giveBeam);
		}
		const cell = cellAt(coin.reel, coin.row);
		setCell(coin.reel, coin.row, {
			name: coinName(coin.coin),
			multiplier: coin.multiplier,
			at: cell?.at ?? start,
			// a big pile's figure shows as the stamp lifts off it (inside the waits below: this one and coinUpgrade's)
			numberAt: numberAt.get(cellKey(coin.reel, coin.row)) ?? lands,
			upgradeAt: coin.coin === 'bronze' ? undefined : lands + ms(paced(T.bonus.coinRebound)),
		});
	});
	cue('coin_give');
	await wait((coins.length - 1) * spacing + T.bonus.giveBeam + paced(T.bonus.coinRebound));
	if (coins.some((c) => c.coin !== 'bronze')) {
		cue('coin_upgrade');
		castAct('freegame', 'stamp', T.bonus.coinUpgrade);
		await wait(T.bonus.coinUpgrade);
	}
};

export const bookEventHandlerMap: BookEventHandlerMap<BookEvent, BookEventContext> = {
	reveal: async (bookEvent: BookEventOfType<'reveal'>, { bookEvents }: BookEventContext) => {
		if (bookEvent.gameType === 'freegame') {
			await bonusRound(bookEvent);
			return;
		}
		stateGame.gameType = 'basegame';
		clearBaseOverlays();
		clearFx();
		resetDynamiteCount();
		const board = (bookEvent.board as RawSymbol[][]).map((reel, reelIndex) => {
			const from = Math.floor(Math.random() * 1000);
			return [padSymbol(reelIndex, from), ...reel.map((s) => ({ ...s })), padSymbol(reelIndex, from + 7)];
		});
		const paddingPositions = board.map((_r, reelIndex) =>
			Math.floor(Math.random() * config.paddingReels.basegame[reelIndex].length),
		);
		// Hold the stop so the first reel lands about spinToStop after the press,
		// as the reference does (turbo: straight to the stop).
		const lead = paced(T.reel.spinToStop) - ((BOARD_DIMENSIONS.y + 2 + SPIN_CELLS.normal) * (SYMBOL_SIZE / T.reel.speed)) / 1000;
		const since = (performance.now() - spinPressedAt) / 1000;
		if (spinPressedAt && lead - since > 0.02) await wait(lead - since);
		stateGame.teaseReels = bookEvent.anticipation.map((a, i) => (a > 0 ? i : -1)).filter((i) => i >= 0);
		// B2 (12-08): how the tease will end, for the miner's raised hand (Cast.svelte): a spark keeps it up into the
		// throw (light_fuse follows at once), a third dynamite brings it down quickly for the trigger, a miss lowers it
		const sparks = bookEvents.some((e) => e.type === 'cloverKey');
		const triggers = bookEvents.some((e) => e.type === 'freeSpinTrigger');
		fx.tease = stateGame.teaseReels.length ? { outcome: sparks ? 'spark' : triggers ? 'trigger' : 'miss' } : null;
		// Two dynamite already down: they glow while the reels after them run on
		// (a cell only draws its glow once its reel has stopped).
		if (stateGame.teaseReels.length) {
			const first = stateGame.teaseReels[0];
			stateGame.glow = board
				.slice(0, first)
				.flatMap((reel, r) => reel.slice(1, -1).map((s, row) => (s.name === 'S' ? { reel: r, row } : null)))
				.filter((p): p is Position => p !== null);
		}
		await stateGameDerived.enhancedBoard.spin({
			revealEvent: { ...bookEvent, board, paddingPositions, anticipation: bookEvent.anticipation },
			paddingBoard: config.paddingReels.basegame as RawSymbol[][],
		});
		stateGame.teaseReels = [];
		hand.restAt = hand.beatsEnd = performance.now();
		hand.flipStart = hand.flipEnd = 0;
		hand.bigOre = false;
		// the glow stays on into the spark / the trigger; a near miss lets it go, and the
		// miner shrugs (two dynamite down, no spark to top them up)
		if (!bookEvents.some((e) => e.type === 'cloverKey' || e.type === 'freeSpinTrigger')) {
			stateGame.glow = [];
			// B2 (12-08): the slow-stop tease came to nothing - the fuse goes out (the miner's raised stick puffs as his
			// hand comes down, Cast.svelte), in every mode: the hat tip or the big win below follow it
			if (fx.tease?.outcome === 'miss') cue('tease_fizzle');
			// a hand that pays a big win (setWin winLevel 2+, the big-win screen) is no miss to the player: no shrug
			// before the fanfare. Cast.svelte's celebrate() plays win_big over whatever is on, so a shrug still under
			// way was cut mid-drawing (Starboard Sweetheart 12-08 QA found it on the same cast code; ported 12-08)
			const bigWinNext = bookEvents.some((e) => e.type === 'setWin' && (e as BookEventOfType<'setWin'>).winLevel >= 2);
			// v21 (Stone 12-08): nor over an ore turning ×10 or more this hand (its gold reveal follows) - the hat tip
			const bigOreNext = bookEvents.some((e) => e.type === 'coinReveal' && (e as BookEventOfType<'coinReveal'>).coins.some(isBigOre));
			if (dynamiteOnBoard().length === config.bonusTrigger - 1) {
				// B4 (12-08, Stone: the bought Assay Spin always pays): its near miss never shrugs - the drawn hat tip instead
				if (assaySpin()) castAct('basegame', 'tip', 1.1);
				else if (bigWinNext) {
					// the big win's celebration follows: nothing before it
				} else if (bigOreNext) castAct('basegame', 'tip', 1.1);
				else castAct('basegame', 'shrug', 1.2);
			}
		}
	},

	// Every ore flips at once: a gold-nugget WILD or a prize ore (0.5 s).
	// B3 (12-08): an ore turning ×10 or more hangs nearly edge-on bigOrePause before its face shows; as it opens its
	// value plate stamps at 1.3× (Symbol.svelte), gold rays flash round it and ore_big_reveal hits - on top of
	// ore_flip (the turn, all ores at once) and ore_prize (the payout later), which both stay. ×2-9 are as before.
	// The turn's clock (flipEnd) is not moved: the hang plays inside it. v21 (Stone 12-08): the hand's payout waits
	// bigOrePayDelay more (winInfo, hand.bigOre) so the stamp is over before the pill shows.
	coinReveal: async (bookEvent: BookEventOfType<'coinReveal'>, { bookEvents }: BookEventContext) => {
		const now = performance.now();
		const hang = paced(A.bigOrePause);
		const pace = highlight(1);
		const coins = { ...stateGame.coins };
		for (const c of bookEvent.coins)
			coins[cellKey(c.reel, c.row)] = { type: c.type, multiplier: c.multiplier, flippedAt: now, big: isBigOre(c) ? { hang, pace } : undefined };
		stateGame.coins = coins;
		castAct('basegame', 'strike', T.base.coinFlip);
		cue('ore_flip');
		const big = bookEvent.coins.filter(isBigOre);
		hand.bigOre = big.length > 0;
		if (big.length) {
			// the plate slams down bigOreSlam after the face shows (Symbol.svelte bigOreStamp)
			const slam = T.base.coinFlip / 2 + hang + A.bigOreSlam * pace;
			later(slam, () => cue('ore_big_reveal'));
			for (const c of big) {
				const at = baseCell(c);
				// the painted gold ray ring flaring out round the ore (its hole keeps the ore itself clear)
				burst('base', at, SYMBOL_SIZE * 2.7, 0.6 * pace, slam, { key: 'ttBgHalo', grow: [0.62, 1.04], spin: 0.3, alpha: 1 });
				// three gold glints popping off its rim
				[
					[0.42, -0.4, 0],
					[-0.46, 0.06, 0.06],
					[0.3, 0.44, 0.11],
				].forEach(([dx, dy, d]) =>
					burst('base', { x: at.x + dx * SYMBOL_SIZE, y: at.y + dy * SYMBOL_SIZE }, SYMBOL_SIZE * 0.42, 0.42 * pace, slam + d * pace, {
						key: 'ttFxSparkle',
						grow: [0.3, 1.1],
						spin: 0.8,
					}),
				);
			}
		}
		hand.flipStart = now;
		hand.flipEnd = now + ms(T.base.coinFlip);
		await waitUntil(hand.flipEnd);
		hand.beatsEnd = Math.max(hand.beatsEnd, hand.flipEnd);
		if (!baseWinFollows(bookEvents, bookEvent.index)) await wait(T.base.coinNoWinTail);
	},

	// The sack WILD reads its multiplier: 1 + every ore on the board. Its forecast
	// (sackForecast, 1.0 s) runs from the moment the ores show their faces, half way
	// through their turn; with no ore it is already running as the reels come in and
	// ends sackForecast - sackForecastLeadNoOres after they rest (refTiming.ts base).
	potMultiplier: async (bookEvent: BookEventOfType<'potMultiplier'>) => {
		const now = performance.now();
		const pots = { ...stateGame.pots };
		for (const p of bookEvent.pots) pots[cellKey(p.reel, p.row)] = { multiplier: p.multiplier, at: now };
		stateGame.pots = pots;
		cue('sack_forecast');
		const start =
			bookEvent.coins > 0 && hand.flipStart
				? hand.flipStart + ms(T.base.coinFlip * T.base.sackForecastAtTurnFraction)
				: hand.restAt - ms(T.base.sackForecastLeadNoOres);
		const end = start + ms(T.base.sackForecast);
		await waitUntil(end);
		hand.beatsEnd = Math.max(hand.beatsEnd, end);
	},

	// Two dynamite topped up to three: the board holds with the two glowing
	// (1.2 s), a spark arcs to the target cell (0.4 s), the dynamite pops in
	// (0.5 s, 0.1 -> 1.3 -> 0.9 -> 1.15 -> 1.0).
	cloverKey: async (bookEvent: BookEventOfType<'cloverKey'>) => {
		stateGame.glow = dynamiteOnBoard();
		// he points at the board (gaze) so its `throw` lands as the spark leaves his fuse
		castAct('basegame', 'light_fuse', T.spark.hold + T.spark.fly, performance.now() + ms(T.spark.hold));
		cue('fuse_light');
		await wait(T.spark.hold);
		const target = { reel: bookEvent.reel, row: bookEvent.row };
		const start = performance.now();
		// from the lit fuse in his hand; with no figure on screen, from beside the housing's top corner
		const fuse = castHooks.fuseTip?.();
		fx.spark = {
			from: fuse ? toBoard(fuse) : { x: BOARD_SIZES.width + SYMBOL_SIZE * 0.25, y: -SYMBOL_SIZE * 0.55 },
			to: baseCell(target),
			start,
			end: start + ms(T.spark.fly),
		};
		cue('spark_fly');
		await wait(T.spark.fly);
		fx.spark = null;
		const reelSymbol = stateGame.board[target.reel].reelState.symbols[toReelRow(target.row)];
		if (reelSymbol) reelSymbol.rawSymbol = { name: 'S', scatter: true };
		fx.pop = { ...target, start: performance.now() };
		kick(KICK.sparkHit, true);
		burst('base', baseCell(target), SYMBOL_SIZE * 1.4, T.spark.pop);
		cue('spark_hit');
		stateGame.glow = dynamiteOnBoard();
		await wait(T.spark.pop);
		fx.pop = null;
		hand.beatsEnd = performance.now();
	},

	winInfo: async (bookEvent: BookEventOfType<'winInfo'>, { bookEvents }: BookEventContext) => {
		if (stateGame.gameType === 'freegame' || bookEvent.wins.some((w) => w.meta.bonusCell)) {
			// BONUS settlement: the last round's tail, the board stands, then the screen goes
			// white; a big win opens out of the white (setWin), otherwise it fades by itself.
			await wait(paced(T.bonus.stopToNext) + T.bonus.roundRemainder + T.bonus.endHold);
			const start = performance.now();
			fx.flash = { start, end: start + ms(T.bonus.endFlash) };
			cue('bonus_end_flash');
			await wait(T.bonus.endFlash);
			if (!bigWinFollows(bookEvents, bookEvent.index)) {
				fx.flash = { ...fx.flash, fadeOut: true };
				await wait(T.bonus.endFlashOut);
				fx.flash = null;
			}
			return;
		}
		const lines = bookEvent.wins.filter((w) => w.meta.lineIndex !== undefined);
		const ore = bookEvent.wins.find((w) => w.meta.coinPrize || w.symbol === 'C');
		// Line wins start preLineWait after the last beat; an ore prize on its own starts
		// orePrizeAfterFlip after the turn. Each presentation is symbolAnim: the score and the
		// lines for closeScoreAndLine, then the winning cells keep their frames for
		// postPlayAnimationForScoreLine. The bar's WIN counts up as each one is said.
		// v21 (B3, Stone 12-08): a hand that turned an ore to ×10+ waits bigOrePayDelay more, its plate's stamp over first.
		// v22 (Stone 12-09): only when the ore prize is said on its own; line wins already start preLineWait after the
		// turn (0.90 s; turbo 0.80 s), after the stamp has settled (0.80 s; turbo 0.66 s), so they keep their v20 time.
		const pause = hand.bigOre && !lines.length ? paced(A.bigOrePayDelay) : 0;
		await waitUntil(hand.beatsEnd + ms((lines.length ? paced(T.base.preLineWait) : T.base.orePrizeAfterFlip) + pause));
		let said = 0;
		const present = async (positions: Position[], show: () => void, hide: () => void, amount: number) => {
			stateGame.winLit = _.uniq([...(stateGame.winLit ?? []), ...positions.map((p) => cellKey(p.reel, p.row))]);
			animateWinCells(positions);
			show();
			said += amount;
			stateBet.winBookEventAmount = said;
			await wait(T.base.closeScoreAndLine);
			hide();
			await wait(T.base.postPlayAnimationForScoreLine);
		};
		if (lines.length) {
			const total = lines.reduce((sum, w) => sum + w.win, 0);
			await present(
				lines.flatMap((w) => w.positions),
				() => {
					fx.lines = {
						start: performance.now(),
						wins: lines.map((w) => ({
							lineIndex: w.meta.lineIndex!,
							symbol: w.symbol,
							kind: w.kind,
							win: w.win,
							multiplier: w.meta.multiplier ?? 1,
							positions: w.positions,
						})),
					};
					fx.winAmount = { amount: total, start: performance.now() };
					cue('line_win');
				},
				() => {
					fx.lines = null;
					fx.winAmount = null;
				},
				total,
			);
		}
		if (ore) {
			// the ore prize is its own win: the prize ores light and their sum is said
			await present(
				ore.positions,
				() => {
					fx.orePrize = { amount: ore.win, positions: ore.positions, start: performance.now() };
					cue('ore_prize');
				},
				() => (fx.orePrize = null),
				ore.win,
			);
		}
		stateGame.winLit = null;
		restWinCells();
		lastWinLines = lines;
		lastOreCells = ore ? ore.positions : [];
	},

	setWin: async (bookEvent: BookEventOfType<'setWin'>) => {
		const bonus = stateGame.gameType === 'freegame';
		if (bookEvent.winLevel >= 2) {
			fx.lines = null;
			fx.orePrize = null;
			stateGame.winLit = null;
			restWinCells();
			await bigWin(bookEvent.amount, bookEvent.winLevel);
			// a base-game big win is followed by postPlayAnimationForScoreLine before the next hand
			// (MEASURED, one reference sample: a 57x SUPER hand of 10.19 s)
			if (!bonus) await wait(T.base.postPlayAnimationForScoreLine);
			return;
		}
		// an ordinary win was said inside its own presentation (winInfo); the BONUS's
		// settlement panel says a smaller BONUS win
		if (!bonus) castAct('basegame', 'nod', T.base.postPlayAnimationForScoreLine);
	},

	setTotalWin: async (bookEvent: BookEventOfType<'setTotalWin'>) => {
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	// Third dynamite: glow 3.5 s -> 0.7 -> CONGRATULATIONS / BONUS GAME panel
	// (START, or by itself) -> the blank out tail / board gap -> the vault; the BONUS board
	// and its first round start 4.3 s into the transition.
	freeSpinTrigger: async (bookEvent: BookEventOfType<'freeSpinTrigger'>, { bookEvents }: BookEventContext) => {
		lastWinLines = [];
		lastOreCells = [];
		fx.lines = null;
		fx.orePrize = null;
		fx.winAmount = null;
		stateGame.winLit = null;
		restWinCells();
		stateGame.glow = bookEvent.positions.map((p) => ({ ...p }));
		stateGame.winLit = bookEvent.positions.map((p) => cellKey(p.reel, p.row)); // the rest of the board darkens
		fx.triggerAt = performance.now();
		kick(KICK.trigger, true);
		castAct('basegame', 'trigger', T.entry.glow);
		cue('bonus_trigger');
		await wait(T.entry.glow);
		stateGame.glow = [];
		stateGame.winLit = null;
		fx.triggerAt = null;
		// the bar fades out inside the 0.7 s before the panel, not after it
		const hidden = eventEmitter.broadcastAsync({ type: 'uiHide' });
		await wait(T.entry.toPanel);
		await hidden;
		await showPanel('entry');
		await wait(T.entry.panelToTransition);
		const first = bookEvents.find((e) => e.type === 'reveal' && e.gameType === 'freegame') as BookEventReveal | undefined;
		await transition('toBonus', () => {
			stateGame.scene = 'freegame';
			// the bar's buy tile stands down while the BONUS plays (uiTheme.buyBonusHideInFreeSpins)
			stateUi.freeSpinCounterShow = true;
			resetBonus();
			clearBaseOverlays();
			if (first) applyBonusReveal(first.board, true);
		});
		stateGame.gameType = 'freegame';
		// the bar fades back while round 1 runs (never holds the round up)
		void eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	bonusRespins: async (bookEvent: BookEventOfType<'bonusRespins'>, { bookEvents }: BookEventContext) => {
		const b = stateGame.bonus;
		const before = b.respins;
		if (!roundStartPending && before <= 1 && bookEvent.respins > before) {
			// B1 (12-08): rescued with 1 or 0 left - the three lamps light one by one (BonusBoard.svelte), a rising chime
			// each, sparks and a small hit on the third. The one beat of the anticipation round that adds time (3 steps).
			const step = paced(A.rescueStep);
			const start = performance.now();
			fx.rescue = { start, from: before, step: ms(step) };
			later(step, () => fx.rescue?.start === start && cue('respin_rescue_1'));
			later(step * 2, () => fx.rescue?.start === start && cue('respin_rescue_2'));
			later(step * 3, () => {
				if (fx.rescue?.start !== start) return;
				cue('respin_rescue_3');
				kick(A.rescueKick, true);
			});
			b.respins = bookEvent.respins;
			b.total = bookEvent.totalMultiplier;
			await wait(step * 3);
			return;
		}
		b.respins = bookEvent.respins;
		b.total = bookEvent.totalMultiplier;
		if (!roundStartPending) return; // the reset to 3 after a drop / a sack / the teller (from 2 left: quiet, as before)
		roundStartPending = false;
		// B1 (12-08): the last respin (0 left) starts - a heartbeat, the dark lamps blink once, the count stays red
		if (bookEvent.respins === 0) {
			fx.lastSpinAt = performance.now();
			cue('respin_heartbeat');
		}
		// The upper row has stopped. The lower grid's open cells spin on and stop column by column
		// (lowerSpinAfterUpper); a cell that takes a coin this round stops on a blank coin (with the
		// rebound). The columns that bring nothing this round dim meanwhile (dimAfterUpper).
		const round = roundOf(bookEvents, bookEvent.index);
		const drop = round.find((e) => e.type === 'bonusDrop') as BookEventOfType<'bonusDrop'> | undefined;
		const t0 = performance.now();
		const stopAt = T.bonus.lowerSpinAfterUpper;
		const stops = b.upper.map((_c, col) => t0 + ms(stopAt - T.bonus.lowerStopStagger * (b.upper.length - 1 - col)));
		if (fx.bonusSpin) fx.bonusSpin = { ...fx.bonusSpin, start: t0 + ms(T.bonus.lowerSpinFrom), stops };
		for (const coin of drop?.coins ?? []) {
			if (cellAt(coin.reel, coin.row)?.name !== 'EMPTY') continue; // a cell the key opens later this round
			landedBlank.add(cellKey(coin.reel, coin.row));
			setCell(coin.reel, coin.row, { name: coinName(coin.coin), multiplier: coin.multiplier, at: stops[coin.reel], numberAt: Infinity });
		}
		if (drop?.coins.some((c) => landedBlank.has(cellKey(c.reel, c.row)))) later(stopAt - 0.15, () => cue('coin_drop'));
		// each column that seats a coin knocks the board as it stops (one hit a column)
		for (const col of _.uniq((drop?.coins ?? []).filter((c) => landedBlank.has(cellKey(c.reel, c.row))).map((c) => c.reel)))
			later((stops[col] - performance.now()) / 1000 + coinSeatedAfter(), () => kick(KICK.bonusCoin));
		const busy = b.upper.map((_cell, col) =>
			round.some(
				(e) =>
					(e.type === 'bonusDrop' && e.coins.some((c) => c.fromReel === col)) ||
					(e.type === 'bonusCollect' && e.pot.fromReel === col) ||
					(e.type === 'bonusUnlock' && e.keys.some((k) => k.reel === col)) ||
					(e.type === 'bonusCollector' && e.action === 'land' && e.fromReel === col),
			),
		);
		await wait(T.bonus.dimAfterUpper);
		b.dim = busy.map((used) => !used);
		fx.dimAt = performance.now();
		await wait(stopAt - T.bonus.dimAfterUpper + T.bonus.lowerSettle);
		// The reference gives the coins on open cells their multipliers before a key flies;
		// with no key, bonusDrop gives them.
		if (drop && round.some((e) => e.type === 'bonusUnlock')) {
			const ready = drop.coins.filter((c) => landedBlank.has(cellKey(c.reel, c.row)));
			if (ready.length) await giveMultipliers(ready);
		}
	},

	// A key flies to its locked cells (0.85 s) and blasts them open.
	bonusUnlock: async (bookEvent: BookEventOfType<'bonusUnlock'>) => {
		const key = bookEvent.keys[0];
		bookEvent.positions.forEach((p, i) =>
			fly('bonus', 'ttUpKEY', upperCell(key.reel), gridCell(p), i * 0.05, T.bonus.keyFly, 78, undefined, -60),
		);
		cue('key_fly');
		await wait(T.bonus.keyFly);
		const now = performance.now();
		for (const p of bookEvent.positions) {
			setCell(p.reel, p.row, { name: 'EMPTY', at: now });
			burst('bonus', gridCell(p), 150, 0.6);
		}
		bonusOpenKick();
		cue('rock_blast');
		await wait(T.bonus.unlock);
	},

	// The coins: on an open cell each already sits there blank (its cell stopped on it); on a
	// cell the key has just opened it drops in now. The upper icon of its column gives the
	// multiplier down (giveBeam, giveMultSpacing apart) and the number shows with the rebound.
	bonusDrop: async (bookEvent: BookEventOfType<'bonusDrop'>) => {
		const fresh = bookEvent.coins.filter((c) => !landedBlank.has(cellKey(c.reel, c.row)));
		const pending = bookEvent.coins.filter((c) => !given.has(cellKey(c.reel, c.row)));
		const now = performance.now();
		for (const coin of fresh) {
			landedBlank.add(cellKey(coin.reel, coin.row));
			setCell(coin.reel, coin.row, { name: coinName(coin.coin), multiplier: coin.multiplier, at: now, numberAt: Infinity });
		}
		if (fresh.length) {
			cue('coin_drop');
			later(coinSeatedAfter(), () => kick(KICK.bonusCoin));
		}
		if (pending.length) await giveMultipliers(pending);
		await wait(T.bonus.dropSettle);
		pruneFx();
	},

	// A sack lands (1.6 s), the coins fly into it one by one (0.1 s apart, 0.4 s
	// each), it collects (0.5 + 0.5 s) and shows its value (0.33 s).
	bonusCollect: async (bookEvent: BookEventOfType<'bonusCollect'>) => {
        const pot=bookEvent.pot;
        const start=performance.now();
        fx.potBeat={reel:pot.fromReel,row:pot.row,start,phase:'show',steps:[],total:0};
        cue('sack_land');
        await wait(T.bonus.potShow);
        const collecting=performance.now();
        const steps:{at:number;value:number}[]=[];
        let sum=0;
        bookEvent.collected.forEach((c,i)=>{
          const delay=i*T.bonus.potFlySpacing;
          fly('bonus',coinKey(c.multiplier),gridCell(c),upperCell(pot.fromReel),delay,T.bonus.potFly,CHIP,`${c.multiplier}`);
          sum+=c.multiplier;
          steps.push({at:collecting+ms(delay+T.bonus.potFly),value:sum});
          setTimeout(()=>{if(fx.potBeat?.start===start)setCell(c.reel,c.row,{name:'EMPTY'});},ms(delay));
        });
        fx.potBeat={reel:pot.fromReel,row:pot.row,start,phase:'collect',steps,total:bookEvent.multiplier};
        cue('sack_collect');
        await wait(T.bonus.potFly+T.bonus.potFlySpacing*Math.max(0,bookEvent.collected.length-1));
        await wait(T.bonus.potCollect+T.bonus.potWait);
        fx.spentUpper=[...fx.spentUpper,pot.fromReel];
        fx.potBeat={reel:pot.fromReel,row:pot.row,start,phase:'drop',steps,total:bookEvent.multiplier};
        fly('bonus','ttUpPOT',upperCell(pot.fromReel),gridCell(pot),0,T.bonus.potShowMult,112,`${bookEvent.multiplier}`);
        setCell(pot.reel,pot.row,{name:'POT',multiplier:bookEvent.multiplier,at:performance.now()+ms(T.bonus.potShowMult),pop:true});
        await wait(T.bonus.potShowMult);
        castAct('freegame','stamp',T.bonus.potTail);
        await wait(T.bonus.potTail);
        fx.potBeat=null;
        pruneFx();
    },

	// The teller (the collector): she drops into her cell, then every round adds
	// every other lower cell to herself (1.5 s); nothing is cleared.
	bonusCollector: async (bookEvent: BookEventOfType<'bonusCollector'>) => {
		const p = bookEvent.position;
		if (bookEvent.action === 'land') {
			fly('bonus', 'ttUpTELLER', upperCell(bookEvent.fromReel), gridCell(p), 0, 0.5, 100);
			setCell(p.reel, p.row, { name: 'TELLER', multiplier: 0, at: performance.now() + ms(0.5), pop: true });
			castAct('freegame', 'arrive', T.bonus.collectorLand);
			cue('teller_land');
			await wait(T.bonus.collectorLand);
			return;
		}
		const n = bookEvent.collected.length;
		const spacing = n > 1 ? Math.min(T.bonus.potFlySpacing, 0.8 / (n - 1)) : 0;
		// the coins leave collectorReach into the beat (the last one is in by 0.2 + 0.8 + 0.4 = 1.4 s of the 1.5); her
		// hand reaches out from rest as the beat starts (Cast.svelte point: her quick reach, palm out ~0.08 s after)
		const start = performance.now() + ms(T.bonus.collectorReach);
		const before = cellAt(p.reel, p.row)?.multiplier ?? 0;
		const steps: { at: number; value: number }[] = [];
		let value = before;
		bookEvent.collected.forEach((c, i) => {
			const delay = i * spacing;
			fly('bonus', coinKey(c.multiplier), gridCell(c), gridCell(p), T.bonus.collectorReach + delay, T.bonus.potFly, CHIP * 0.8, `${c.multiplier}`);
			value += c.multiplier;
			steps.push({ at: start + ms(delay + T.bonus.potFly), value });
		});
		setCell(p.reel, p.row, { name: 'TELLER', multiplier: before, steps });
		// v22 (Stone 12-09): an empty collect (collected: []) keeps her at rest - no reach for coins that are not coming
		if (n > 0) castAct('freegame', 'collect', T.bonus.collectorCollect, start);
		cue('teller_collect');
		await wait(T.bonus.collectorCollect);
		// land on the maths' own figures, not the running sum shown for the count
		setCell(p.reel, p.row, { name: 'TELLER', multiplier: bookEvent.multiplier, at: performance.now(), pop: true });
		stateGame.bonus.total = bookEvent.totalMultiplier;
		pruneFx();
	},

	bonusVault: async (bookEvent: BookEventOfType<'bonusVault'>) => {
		const b = stateGame.bonus;
		if (bookEvent.action === 'open') {
			const vaults = b.vaults.map((v) => ({ ...v }));
			for (const v of bookEvent.vaults) {
				vaults[v.reel] = { ...vaults[v.reel], open: true, openedAt: performance.now() };
				burst('bonus', vaultCell(v.reel), 170, T.bonus.vaultOpen);
			}
			b.vaults = vaults;
			bonusOpenKick();
			castAct('freegame', 'stamp', T.bonus.vaultOpen);
			cue('vault_open');
			await wait(T.bonus.vaultOpen);
			return;
		}
		const start = performance.now();
		const vaults = b.vaults.map((v) => ({ ...v }));
		for (const v of bookEvent.vaults) {
			const cells = _.range(1, config.bonus.rows + 1)
				.map((row) => ({ row, cell: cellAt(v.reel, row) }))
				.filter(({ cell }) => (cell?.multiplier ?? 0) > 0);
			cells.forEach(({ row, cell }, i) =>
				fly('bonus', coinKey(cell!.multiplier!), gridCell({ reel: v.reel, row }), vaultCell(v.reel), i * 0.08, 0.45, CHIP * 0.7, `${cell!.multiplier}`),
			);
			vaults[v.reel] = { ...vaults[v.reel], value: vaults[v.reel].value, target: v.multiplier, countFrom: start, countTo: start + ms(0.45 + 0.08 * cells.length) };
		}
		b.vaults = vaults;
		cue('vault_collect');
		await wait(T.bonus.vaultCollect);
		b.vaults = b.vaults.map((v, col) => {
			const done = bookEvent.vaults.find((x) => x.reel === col);
			return done ? { open: true, value: done.multiplier, openedAt: v.openedAt } : v;
		});
		b.total = bookEvent.totalMultiplier;
		pruneFx();
	},

	wincap: async (bookEvent: BookEventOfType<'wincap'>, { bookEvents }: BookEventContext) => {
		stateGame.bonus.capped = true;
		// The board's own counters ran on past the cap (the maths stops the round,
		// not the sums it already wrote); TOTAL lands on the capped BONUS win.
		const end = bookEvents.find((e) => e.type === 'freeSpinEnd' && e.index > bookEvent.index) as
			| BookEventOfType<'freeSpinEnd'>
			| undefined;
		if (end && stateGame.scene === 'freegame') stateGame.bonus.total = end.amount / 100;
		const start = performance.now();
		fx.banner = { text: 'MAX WIN', start, end: start + ms(2) };
		cue('max_win');
		await wait(2);
		fx.banner = null;
		stateBet.winBookEventAmount = bookEvent.amount;
	},

	// Settlement: CONGRATULATIONS / the amount / IN BONUS GAME with a BACK button,
	// then the vault door closes back onto the mine (3.77 s).
	freeSpinEnd: async (bookEvent: BookEventOfType<'freeSpinEnd'>) => {
		// The board stands still settlementDelay after the big win (or the flash), then
		// the panel (in, its loop, out; BACK skips the loop); the return transition is
		// already running under the last returnUnderPanelOut of the panel's out.
		await Promise.all([eventEmitter.broadcastAsync({ type: 'uiHide' }), wait(T.panel.settlementDelay)]);
		await showPanel('settlement', bookEvent.amount, T.panel.returnUnderPanelOut);
		await transition('toBase', () => {
			stateGame.scene = 'basegame';
			stateUi.freeSpinCounterShow = false;
			stateGame.gameType = 'basegame';
			resetBonus();
			clearBaseOverlays();
			clearFx();
		});
		void eventEmitter.broadcastAsync({ type: 'uiShow' });
	},

	finalWin: async () => {
		stateUi.freeSpinCounterShow = false;
		if (stateGame.scene !== 'basegame') {
			stateGame.scene = 'basegame';
			resetBonus();
		}
		stateGame.gameType = 'basegame';
	},

	createBonusSnapshot: async (bookEvent: BookEventOfType<'createBonusSnapshot'>) => {
		// A round resumed inside the BONUS: rebuild the vault board from the last
		// reveal and the vault / counter events before it; the rest of the book
		// then plays from where it stopped.
		const events = bookEvent.bookEvents;
		const trigger = events.find((e) => e.type === 'freeSpinTrigger');
		const reveal = _.findLast(events, (e) => e.type === 'reveal' && e.gameType === 'freegame') as BookEventReveal | undefined;
		const total = _.findLast(events, (e) => e.type === 'setTotalWin') as BookEventOfType<'setTotalWin'> | undefined;
		if (total) stateBet.winBookEventAmount = total.amount;
		if (!trigger || !reveal) return;
		stateGame.scene = 'freegame';
		stateGame.gameType = 'freegame';
		stateUi.freeSpinCounterShow = true;
		resetBonus();
		applyBonusReveal(reveal.board, true);
		stateGame.bonus.round = events.filter((e) => e.type === 'reveal' && e.gameType === 'freegame').length;
		for (const e of events) {
			if (e.type === 'bonusVault' && e.action === 'open') for (const v of e.vaults) stateGame.bonus.vaults[v.reel].open = true;
			if (e.type === 'bonusVault' && e.action === 'collect')
				for (const v of e.vaults) stateGame.bonus.vaults[v.reel].value = v.multiplier;
			if (e.type === 'bonusRespins') {
				stateGame.bonus.respins = e.respins;
				stateGame.bonus.total = e.totalMultiplier;
			}
		}
	},
};

// ── a BONUS round's upper row: out to the left 0.4 -> switch 0.2 -> in from the right 0.95 ──
const bonusRound = async (bookEvent: BookEventReveal) => {
	const b = stateGame.bonus;
	stateGame.gameType = 'freegame';
	// each round is a resumable step of the bet
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
	recordBookEvent({ bookEvent });
	if (stateGame.scene !== 'freegame') {
		// resumed straight into a round, or a book with no trigger: no transition to ride on
		stateGame.scene = 'freegame';
		resetBonus();
		applyBonusReveal(bookEvent.board, true);
	}
	b.round += 1;
	if (b.round === 1) bigKickRound = -1;
	await wait(b.round === 1 ? T.bonus.firstRoundLead : paced(T.bonus.stopToNext) + T.bonus.roundRemainder);
	pruneFx();
	landedBlank.clear();
	given.clear();
	fx.spentUpper = [];
	fx.potBeat = null;
	fx.giving = [];
	const begins = performance.now();
	// the open cells to spin this round; bonusRespins starts them once the row has stopped
	fx.bonusSpin = {
		start: Infinity,
		stops: bookEvent.board.map(() => Infinity),
		cells: bookEvent.board.flatMap((col, c) => col.slice(1).flatMap((cell, row) => (cell.name === 'EMPTY' ? [cellKey(c, row + 1)] : []))),
	};
	b.dim = b.dim.map(() => false);
	let start = performance.now();
	fx.upperSlide = { phase: 'out', start, end: start + ms(T.bonus.upperOut) };
	// the teller presents every round (12-07: she stood still between her collects and stamps)
	castAct('freegame', 'respin', T.bonus.upperOut + T.bonus.upperSwitch + T.bonus.upperIn);
	cue('upper_out');
	await wait(T.bonus.upperOut);
	applyBonusReveal(bookEvent.board, true);
	fx.upperSlide = { phase: 'in', start: Infinity, end: Infinity };
	await wait(T.bonus.upperSwitch);
	start = performance.now();
	fx.upperSlide = { phase: 'in', start, end: start + ms(T.bonus.upperIn) };
	await wait(T.bonus.upperIn);
	fx.upperSlide = null;
	cue('upper_stop');
	roundStartPending = true;
};

/** CONGRATULATIONS panel: in 1.67 -> loop (the button skips it) -> out 1.67. With
 *  `handOver`, returns that long before the out ends (the next beat starts under it) and
 *  the panel finishes on its own. */
const showPanel = async (kind: 'entry' | 'settlement', amount?: number, handOver = 0) => {
	const start = performance.now();
	fx.panel = { kind, amount, start, outAt: null };
	cue(kind === 'entry' ? 'panel_bonus_in' : 'panel_settle_in');
	castAct(kind === 'entry' ? 'basegame' : 'freegame', 'panel', T.panel.in);
	if (kind === 'entry') await panelWait(T.panel.autoStart);
	else {
		await wait(T.panel.in);
		await panelWait(T.panel.settlementLoop);
	}
	// the in-animation is never cut short: a press during it leaves right after it
	const shown = (performance.now() - start) / 1000;
	if (shown < T.panel.in) await wait(T.panel.in - shown);
	fx.panel = { kind, amount, start, outAt: performance.now() };
	await wait(T.panel.out - handOver);
	if (handOver > 0) {
		setTimeout(() => {
			if (fx.panel?.start === start) fx.panel = null;
		}, ms(handOver));
		return;
	}
	fx.panel = null;
};

/** a full-screen transition; `cover` swaps the scene at its switch point */
const transition = async (dir: 'toBonus' | 'toBase', cover: () => void) => {
	const total = dir === 'toBonus' ? T.transition.toBonus : T.transition.toBase;
	const switchAt = dir === 'toBonus' ? T.transition.toBonusSwitch : T.transition.toBaseSwitch;
	const start = performance.now();
	fx.transition = { dir, start, total, switchAt };
	cue(dir === 'toBonus' ? 'transition_in' : 'transition_out');
	await wait(switchAt);
	cover();
	if (dir === 'toBonus') {
		// the round starts while the last of the blast clears (the reference's 4.3 s)
		await wait(T.transition.toBonusFirstRound - switchAt);
		const left = total - T.transition.toBonusFirstRound;
		setTimeout(() => {
			if (fx.transition?.start === start) fx.transition = null;
		}, ms(left));
		return;
	}
	await wait(total - switchAt);
	fx.transition = null;
};

/** seconds the big-win count takes for `amount` (x100 of the bet) ending at `level` */
export const bigWinSeconds = (amount: number, level: number) => {
	return bigWinDuration(level);
};

/**
 * The big-win screen. Its length is the schedule (bigWinSeconds) unless the player taps / presses
 * Space during the count (BigWin.svelte -> pressBigWinSkip): the count jumps to the final figure on the
 * last tier's plate, and the wait becomes the rest of the last tier's hold and the end, from the skip.
 * One skip a screen; a press in the hold or the end does nothing, and nothing carries into the next
 * round. The picture and the sound read the same clock (winLevelMap bigWinTime).
 */
const bigWin = async (amount: number, level: number) => {
	const start = performance.now();
	const total = bigWinSeconds(amount, level);
	const countEnd = bigWinCountEnd(level);
	fx.bigWin = { amount, level, start, fromFlash: !!fx.flash };
	fx.flash = null;
	castAct(stateGame.scene, 'big_win', total);
	const act = fx.cast[stateGame.scene];
	cue(`big_win_${level}`);
	await new Promise<void>((resolve) => {
		let timer = setTimeout(done, ms(total));
		function done() {
			clearTimeout(timer);
			setBigWinSkip(null);
			resolve();
		}
		setBigWinSkip(() => {
			const win = fx.bigWin;
			const now = performance.now();
			// only while the count runs (a few frames before its end there is nothing left to skip)
			if (!win || win.start !== start || win.skippedAt !== undefined || bigWinTime(win, now) >= countEnd - 0.1) return;
			setBigWinSkip(null);
			fx.bigWin = { ...win, skippedAt: now };
			const left = total - countEnd;
			// The beat's end moves with the screen; Cast.svelte reschedules the figure's win_big_end on it (12-04).
			if (act && fx.cast[stateGame.scene] === act) act.end = now + ms(left);
			clearTimeout(timer);
			timer = setTimeout(done, ms(left));
		});
	});
	fx.bigWin = null;
};
