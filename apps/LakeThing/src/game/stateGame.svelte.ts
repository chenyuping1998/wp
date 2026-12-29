import { stateBet, stateBetDerived, stateModal } from 'state-shared';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { barBoost } from '../components/ui/mummyBarGeometry';
import type { CastCue } from './castActs';
import { INITIAL_BOARD } from './constants';
import { createTumbleReel, type ReelMotion, type Refill, type TumbleReel } from './createTumbleReel.svelte';
import { debugging } from './debug';
import { eventEmitter } from './eventEmitter';
import type { FullPage } from './fullPage';
import { pageLayout, type Scene } from './pageLayout';
import { emptyView, type RoundView } from './roundView';
import type { BeatLength } from './showClock';
import { showTier } from './showClock';
import { stateLayoutDerived } from './stateLayout';
import type { GameType, Position, RawSymbol, SymbolName } from './types';
import { stateXstateDerived } from './stateXstate';
import { winLevelMap } from './winLevelMap';

/**
 * The board, the table and what everybody has to know about the page. The lake's own show is in lakeShow.svelte.ts, the
 * features' in featureShow.svelte.ts.
 */

// ── the six reels ────────────────────────────────────────────────────────────────────────────────────────────────
/** the first reel to land after a clearing is heard, the others are the same thud */
let thudded = true;
let thud = 0;
/** this deal: the seconds every reel waits on top of its place in line */
let heldBack: readonly number[] = [];
const onLand = ({ reelIndex, motion }: { reelIndex: number; motion: ReelMotion }) => {
	if (motion === 'dealing') {
		// one stop for every reel, each a hair higher than the last; turbo drops the board at once and it is one sound, but a reel
		// that is waited for lands by itself
		if (showTier() === 0 || heldBack[reelIndex] > 0) eventEmitter.broadcast({ type: 'soundOnce', name: `reel_stop_${(reelIndex + 1) as 1 | 2 | 3 | 4 | 5 | 6}` });
		else if (reelIndex === 0) eventEmitter.broadcast({ type: 'soundOnce', name: 'reel_stop_all' });
		return;
	}
	if (thudded) return;
	thudded = true;
	thud = 1 - thud;
	eventEmitter.broadcast({ type: 'soundOnce', name: `tumble_land_${(thud + 1) as 1 | 2}` });
};
const reels: TumbleReel[] = INITIAL_BOARD.map((initialSymbols, reelIndex) => createTumbleReel({ reelIndex, initialSymbols, onLand }));
const rowsOf = (cells: readonly Position[], reelIndex: number) => cells.filter(({ reel }) => reel === reelIndex).map(({ row }) => row);

/** everything that moves the board as a whole. `onReel`: this reel has come to rest */
export const board = {
	reels,
	cellAt: ({ reel, row }: Position) => reels[reel]?.reelState.symbols[row],
	/** what is on the screen now, reel by reel from the top */
	names: () => reels.map((reel) => reel.reelState.symbols.map((cell) => cell.rawSymbol)),
	leave: () => reels.forEach((reel) => void reel.leave()),
	/** `held[reel]`: seconds that reel waits on top of its place in line */
	deal: (cells: RawSymbol[][], { held = [], onReel }: { held?: readonly number[]; onReel?: (reel: number) => void } = {}) => {
		heldBack = held;
		return Promise.all(reels.map((reel, index) => reel.deal(cells[index], held[index] ?? 0).then(() => onReel?.(index))));
	},
	clear: (cells: readonly Position[]) => reels.forEach((reel, index) => reel.clear(rowsOf(cells, index))),
	/** they are tipped out instead of going off */
	sink: (cells: readonly Position[], time: number) => Promise.all(reels.map((reel, index) => reel.sink(rowsOf(cells, index), time))),
	tumble: (incoming: RawSymbol[][], beatOf: BeatLength, { onReel }: { onReel?: (reel: number) => void } = {}) => {
		thudded = false;
		return Promise.all(reels.map((reel, index) => reel.tumble(incoming[index], beatOf).then(() => onReel?.(index))));
	},
	/** one reel alone, cell by cell, until the last one has landed. Heard twice, whatever they are: the last but one, and the last */
	refill: (reel: number, incoming: RawSymbol[], how: Omit<Refill, 'onCell'>) =>
		reels[reel].refill(incoming, { ...how, onCell: (left) => left < 2 && eventEmitter.broadcast({ type: 'soundOnce', name: left ? 'tumble_land_1' : 'tumble_land_2' }) }),
	raise: ({ reel, row }: Position, value: number) => reels[reel].raise(row, value),
	spend: ({ reel, row }: Position) => reels[reel].spend(row),
	settle: (cells: RawSymbol[][]) => reels.forEach((reel, index) => reel.settle(cells[index])),
	stop: () => reels.forEach((reel) => reel.stop()),
};

/** a paying group's amount, over the middle of it; `at`: shown since then (show time) */
export type GroupTag = { id: number; symbol: SymbolName; amount: number; cells: Position[]; at: number };

export const stateGame = $state({
	gameType: 'basegame' as GameType,
	/**
	 * The table as the book has it so far (game/roundView.ts), one event ahead of the show while a handler runs; `before`
	 * is the table that handler starts from. Written in one place, the wrapper round every handler (game/utils.ts).
	 */
	view: emptyView() as RoundView,
	before: emptyView() as RoundView,
	/** which page is open */
	scene: 'mg' as Scene,
	/** the mode the round on the table was played in, its key in capitals. Written where a round begins (game/utils.ts playBet) */
	mode: 'BASE',
	/** how many rounds in a row have been played by themselves in a mode where every round looks into a gap again, this one with them;
	 *  0: not such a mode, or started by hand */
	hand: 0,
	/** the clearings of this spin so far, and whether the lake has changed the board since the last one */
	clearing: 0,
	fresh: false,
	/** book total of the clearing on the screen (100 = 1x bet) */
	currentWinTotal: 0,
	/** the cells the show is about right now, or empty: every other cell steps back */
	winningCells: [] as Position[],
	/** the reel that is waited for: two scatters are down, or it is the last one and the five before it are open */
	teased: null as number | null,
	groups: [] as GroupTag[],
	/** how long the group on the screen stays lit, ms */
	lightMs: 575,
	/** a full-screen card is up: the lead and the logo stand down */
	featureSplashShow: false,
	/** the win banner is on the screen: nothing behind it may be dimmed */
	winCelebrationShow: false,
	/** ... and it hides everything behind it */
	winCovers: false,
	/** the banner's page is on its way up, and the lead that stood on it is still to be seen: the one at the wall waits, or there would be two */
	leadOnPage: false,
	/** where the neighbour stands on the card of a feature, or stood on the last one; null: it had no room for her */
	leadOnCard: null as FullPage['lead'] | null,
	castReaction: { kind: 'idle' as CastCue, seq: 0 },
});

/** what the lead does now (game/castActs.ts) */
export const cast = (kind: CastCue) => {
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1 };
};

/** where everything stands, canvas px (game/pageLayout.ts) */
const pageOf = (scene: Scene) => {
	const canvas = stateLayoutDerived.canvasSizes();
	return pageLayout(canvas, scene, barBoost(canvas));
};
const page = () => pageOf(stateGame.scene);

export const { getWinLevelDataByWinLevelAlias } = createGetWinLevelDataByWinLevelAlias({ winLevelMap });
export const stateGameDerived = { page, pageOf, getWinLevelDataByWinLevelAlias };

// ── debug probes ─────────────────────────────────────────────────────────────────────────────────────────────────
// Only in dev, with ?lakedebug=1 (game/debug.ts). They read the show or set the page's own switches; none of them can touch the wallet or a book.
if (debugging) {
	const probe = window as unknown as Record<string, unknown>;
	probe.__LAKE_REELS__ = () =>
		reels.map(({ reelState }, index) => ({
			reel: index,
			motion: reelState.motion,
			names: reelState.symbols.map((symbol) => `${symbol.rawSymbol.name}${symbol.rawSymbol.value ?? ''}`),
			states: reelState.symbols.map((symbol) => symbol.symbolState),
		}));
	probe.__LAKE_GAME__ = () => ({
		gameType: stateGame.gameType,
		scene: stateGame.scene,
		isTurbo: stateBet.isTurbo,
		turboLevel: stateBet.turboLevel,
		betMode: stateBet.activeBetModeKey,
		clearing: stateGame.clearing,
		dimmedBy: stateGame.winningCells.length,
		view: $state.snapshot(stateGame.view),
	});
	probe.__LAKE_PAGE__ = () => page();
	probe.__LAKE_BETMODE__ = (key: string) => (stateBet.activeBetModeKey = key as typeof stateBet.activeBetModeKey);
	// 0 normal, 1 turbo, 2 super turbo; through the switch's own door: a bet puts an unlocked turbo back to off
	probe.__LAKE_TURBO__ = (tier: boolean | number) => {
		stateBetDerived.updateIsTurbo(!!tier, { persistent: true });
		stateBet.turboLevel = tier === 2 ? 2 : 1;
		return [stateBet.isTurbo, stateBet.turboLevel];
	};
	probe.__LAKE_EMIT__ = (event: unknown) => eventEmitter.broadcast(event as Parameters<typeof eventEmitter.broadcast>[0]);
	probe.__LAKE_PANEL__ = (modal: typeof stateModal.modal) => {
		stateModal.modal = modal;
	};
	probe.__LAKE_IDLE__ = () => stateXstateDerived.isIdle();
	probe.__LAKE_CUE__ = (kind: CastCue) => cast(kind);
}
