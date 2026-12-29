import { stateBet, stateBetDerived, stateModal } from 'state-shared';
import { createGetWinLevelDataByWinLevelAlias } from 'utils-shared/winLevel';

import { barBoost } from '../components/ui/mummyBarGeometry';
import type { CastCue } from './castActs';
import { INITIAL_BOARD } from './constants';
import { createTumbleReel, type ReelMotion, type TumbleReel } from './createTumbleReel.svelte';
import { debugging } from './debug';
import { eventEmitter } from './eventEmitter';
import { pageLayout, type Scene } from './marginLayout';
import { emptyView, type RoundView } from './roundView';
import type { BeatLength } from './showClock';
import { showTier } from './showClock';
import { stateLayoutDerived } from './stateLayout';
import type { GameType, Position, RawSymbol, SymbolName } from './types';
import { winLevelMap } from './winLevelMap';

/**
 * The board, the table and what everybody has to know about the page. The beasts' own show is in beastShow.svelte.ts, the
 * features' in featureShow.svelte.ts.
 */

// ── the seven reels ──────────────────────────────────────────────────────────────────────────────────────────────
/** the first reel to land after a clearing is heard, the other six are the same thud */
let thudded = true;
let thud = 0;
const onLand = ({ reelIndex, motion }: { reelIndex: number; motion: ReelMotion }) => {
	if (motion === 'dealing') {
		// one stop for every reel, each a hair higher than the last; turbo drops the board at once and it is one sound
		if (showTier() === 0) eventEmitter.broadcast({ type: 'soundOnce', name: `reel_stop_${(reelIndex + 1) as 1 | 2 | 3 | 4 | 5 | 6 | 7}` });
		else if (reelIndex === 0) eventEmitter.broadcast({ type: 'soundOnce', name: 'reel_stop_all' });
		return;
	}
	if (thudded) return;
	thudded = true;
	thud = 1 - thud;
	eventEmitter.broadcast({ type: 'soundOnce', name: `tumble_land_${(thud + 1) as 1 | 2}` });
};
const reels: TumbleReel[] = INITIAL_BOARD.map((initialSymbols, reelIndex) => createTumbleReel({ reelIndex, initialSymbols, onLand }));

/** everything that moves the board as a whole */
export const board = {
	reels,
	cellAt: ({ reel, row }: Position) => reels[reel]?.reelState.symbols[row],
	/** what is on the screen now, reel by reel from the top */
	names: () => reels.map((reel) => reel.reelState.symbols.map((cell) => cell.rawSymbol)),
	leave: () => reels.forEach((reel) => void reel.leave()),
	deal: (cells: RawSymbol[][]) => Promise.all(reels.map((reel, index) => reel.deal(cells[index]))),
	clear: (cells: readonly Position[]) => reels.forEach((reel, index) => reel.clear(cells.filter((cell) => cell.reel === index).map((cell) => cell.row))),
	tumble: (incoming: RawSymbol[][], beatOf: BeatLength) => {
		thudded = false;
		return Promise.all(reels.map((reel, index) => reel.tumble(incoming[index], beatOf)));
	},
	change: ({ reel, row }: Position, symbol: RawSymbol) => reels[reel].change(row, symbol),
	settle: (cells: RawSymbol[][]) => reels.forEach((reel, index) => reel.settle(cells[index])),
	stop: () => reels.forEach((reel) => reel.stop()),
};

/** a paying group's amount, over the middle of it; `at`: shown since then (margin time), null = not yet */
export type GroupTag = { id: number; symbol: SymbolName; amount: number; cells: Position[]; at: number | null };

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
	/** the clearings of this spin so far, and whether a reward has changed the board since the last one */
	clearing: 0,
	fresh: false,
	/** book total of the clearing on the screen (100 = 1x bet) */
	currentWinTotal: 0,
	/** the cells that pay right now, or empty: every other cell steps back */
	winningCells: [] as Position[],
	groups: [] as GroupTag[],
	/** how long the group on the screen stays lit, ms */
	lightMs: 575,
	/** a full-screen card is up: the lead and the logo stand down */
	featureSplashShow: false,
	/** the win banner is on the screen: nothing behind it may be dimmed */
	winCelebrationShow: false,
	/** ... and it hides everything behind it */
	winCovers: false,
	castReaction: { kind: 'idle' as CastCue, seq: 0, hitIn: undefined as number | undefined, symbol: undefined as SymbolName | undefined },
});

/** what the lead does now (game/castActs.ts); `hitIn` = seconds until what is thrown (`symbol`) leaves the hand */
export const cast = (kind: CastCue, hitIn?: number, symbol?: SymbolName) => {
	stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1, hitIn, symbol };
};

/** where everything stands, canvas px (game/marginLayout.ts) */
const pageOf = (scene: Scene) => {
	const canvas = stateLayoutDerived.canvasSizes();
	return pageLayout(canvas, scene, barBoost(canvas));
};
const page = () => pageOf(stateGame.scene);

export const { getWinLevelDataByWinLevelAlias } = createGetWinLevelDataByWinLevelAlias({ winLevelMap });
export const stateGameDerived = { page, pageOf, getWinLevelDataByWinLevelAlias };

// ── debug probes ─────────────────────────────────────────────────────────────────────────────────────────────────
// Only in dev, with ?hmdebug=1 (game/debug.ts). They read the show or set the page's own switches; none of them can touch the wallet or a book.
if (debugging) {
	const probe = window as unknown as Record<string, unknown>;
	probe.__HM_REELS__ = () =>
		reels.map(({ reelState }, index) => ({
			reel: index,
			motion: reelState.motion,
			names: reelState.symbols.map((symbol) => symbol.rawSymbol.name),
			states: reelState.symbols.map((symbol) => symbol.symbolState),
		}));
	probe.__HM_GAME__ = () => ({
		gameType: stateGame.gameType,
		scene: stateGame.scene,
		isTurbo: stateBet.isTurbo,
		turboLevel: stateBet.turboLevel,
		betMode: stateBet.activeBetModeKey,
		clearing: stateGame.clearing,
		dimmedBy: stateGame.winningCells.length,
		view: $state.snapshot(stateGame.view),
	});
	probe.__HM_PAGE__ = () => page();
	probe.__HM_BETMODE__ = (key: string) => (stateBet.activeBetModeKey = key as typeof stateBet.activeBetModeKey);
	// 0 normal, 1 turbo, 2 super turbo; through the switch's own door: a bet puts an unlocked turbo back to off
	probe.__HM_TURBO__ = (tier: boolean | number) => {
		stateBetDerived.updateIsTurbo(!!tier, { persistent: true });
		stateBet.turboLevel = tier === 2 ? 2 : 1;
		return [stateBet.isTurbo, stateBet.turboLevel];
	};
	probe.__HM_EMIT__ = (event: unknown) => eventEmitter.broadcast(event as Parameters<typeof eventEmitter.broadcast>[0]);
	probe.__SNAILS_PANEL__ = (modal: typeof stateModal.modal) => {
		stateModal.modal = modal;
	};
	probe.__HM_CAST__ = (kind: CastCue) => cast(kind);
}
