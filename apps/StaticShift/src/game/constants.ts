import _ from 'lodash';

import type { RawSymbol, SymbolState } from './types';

// Board scale. Everything inside BoardContainer (frame, splits, win highlights,
// sticky coins, anticipation) derives from this, so raising it enlarges the
// whole board coherently. The bet bar's layout lives in components-ui-pixi and
// is shared with other games, so the board grows into the empty space above it
// rather than the bar being shrunk.
//
// 140, up from the 118 this was while the board had 5 rows. Height was the
// binding constraint then — the framed board had to clear the bottom UI bar —
// and dropping to 4 rows released it. At 140 the board is 700x560 where it used
// to be 590x590: wider, shorter, and with visibly larger symbols, which is what
// a 4x5 board should look like. Width was never the constraint.
export const SYMBOL_SIZE = 140;

export const REEL_PADDING = 0.53;

// initial board — 4 visible rows padded top and bottom (6 symbols per reel).
// BOARD_DIMENSIONS.y is derived from this length, so the padding pair is what
// makes 6 mean 4.
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'L5' }, { name: 'L4' }, { name: 'H1' }, { name: 'L2' }],
	[{ name: 'H1' }, { name: 'H3' }, { name: 'H4' }, { name: 'L2' }, { name: 'L1' }, { name: 'H2' }],
	[{ name: 'H3' }, { name: 'H1' }, { name: 'L4' }, { name: 'L1' }, { name: 'L3' }, { name: 'L5' }],
	[{ name: 'L4' }, { name: 'L2' }, { name: 'H2' }, { name: 'L3' }, { name: 'H3' }, { name: 'L4' }],
	[{ name: 'L3' }, { name: 'L5' }, { name: 'L1' }, { name: 'H4' }, { name: 'H1' }, { name: 'L1' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

/** How far the 2026-11-05 frame art reaches past the cards on each side, in
 *  board units: its 1640×1400 source is drawn at half scale around the
 *  1400×1120 opening at (120,170). The cast and the portrait WIN plate stand
 *  clear of THIS edge (VU columns, nameplate bar, fader row), not the cards'. */
export const BOARD_FRAME_REACH = { left: 120 * 0.5, right: (1640 - 120 - 1400) * 0.5, top: 170 * 0.5, bottom: (1400 - 170 - 1120) * 0.5 };

export const BOARD_SIZES = {
	width: SYMBOL_SIZE * BOARD_DIMENSIONS.x,
	height: SYMBOL_SIZE * BOARD_DIMENSIONS.y,
};

export const BACKGROUND_RATIO = 2039 / 1000;
export const PORTRAIT_BACKGROUND_RATIO = 1242 / 2208;
const PORTRAIT_RATIO = 800 / 1422;
const LANDSCAPE_RATIO = 1600 / 900;
const DESKTOP_RATIO = 1422 / 800;

const DESKTOP_HEIGHT = 800;
const LANDSCAPE_HEIGHT = 900;
const PORTRAIT_HEIGHT = 1422;
export const DESKTOP_MAIN_SIZES = { width: DESKTOP_HEIGHT * DESKTOP_RATIO, height: DESKTOP_HEIGHT };
export const LANDSCAPE_MAIN_SIZES = {
	width: LANDSCAPE_HEIGHT * LANDSCAPE_RATIO,
	height: LANDSCAPE_HEIGHT,
};
export const PORTRAIT_MAIN_SIZES = {
	width: PORTRAIT_HEIGHT * PORTRAIT_RATIO,
	height: PORTRAIT_HEIGHT,
};

export const HIGH_SYMBOLS = ['H1', 'H2', 'H3', 'H4'];

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

// All one size in gen-2, and it has to stay that way.
//
// Gen-1 sized the tiers apart (0.97 high / 0.8 low / 1.08 special) to make rank
// legible: the symbols were transparent cut-outs floating on a board that drew
// its own grid, so a smaller royal just sat in a bigger gap and the Wild could
// overflow its cell to sit proud of everything.
//
// Gen-2 art is opaque riveted plates and BoardFrame no longer draws separators,
// so the symbols ARE the grid. Anything below 1 opens a visible hole in the wall
// — at 0.8 that is a 24px gap around every royal, and royals are most of the
// board — and anything above 1 overlaps the neighbouring plate's bezel.
//
// Rank is carried by the art instead: high-pay, Wild and Scatter plates have a
// brass bevel, the royals are plain steel. See design/GEN2_ART_SPEC.md §2.4.
// Frameless art needs a gap; framed art must not have one.
//
// The royals still carry their riveted plate, and those plates ARE the grid —
// anything under 1 opens a visible hole in the wall between them. The high
// symbols, the Wild and the Scatter have had their frames cropped away, so at 1
// their artwork runs edge to edge and touches the neighbouring tile with nothing
// between them. 0.88 gives them their own air without breaking the royals' wall.
// Review 2026-11-13: every symbol is now a framed card of the same frame family
// (house rule C3), so they all take the same share of the cell and the board
// reads as a grid of cards with a thin dark seam between them (BoardFrame). The
// Scatter is a star badge, not a card (C6); its art already leaves its own air.
const HIGH_SYMBOL_SIZE = 0.94;
const LOW_SYMBOL_SIZE = 0.94;
const SPECIAL_SYMBOL_SIZE = 1.0;
const WILD_SYMBOL_SIZE = 0.94;

const SPIN_OPTIONS_SHARED = {
 landOnImpact: true,
 presentationTravelMs: 1900,
	reelBounceBackSpeed: 0.15,
	reelSpinSpeedBeforeBounce: 4,
	reelPaddingMultiplierNormal: 0.8,
	// Each teased reel travels this many reel-lengths more than the one before.
	// It was 10: 60 cells at 3px/ms is 2.8s per teased reel, so a tease across
	// reels 4 and 5 held the round for nearly six seconds. 4 is ~1.1s a reel —
	// long enough to lean in, short enough not to drag.
	reelPaddingMultiplierAnticipated: 4,
	reelSpinDelay: 90,
};

export const SPIN_OPTIONS_DEFAULT = {
	...SPIN_OPTIONS_SHARED,
	// 12-06 (diag vs Sumo v50: the last reel stopped at ~2.9 s against Sumo's ~2.0 s): reel 1 travels 1.25 s
	// instead of 1.9 s and the strip runs faster (1.54 → 2.4 px/ms, Sumo 4.2), so a spin lands ~0.65 s sooner
	// with the reel-by-reel stops still ~0.12 s apart (2 cells at 2.4 px/ms).
	// 12-06b (Stone 「做」, re-measured calm on the same page clock: Static 2.14 s against Sumo v50's 2.06 s for the
	// last reel of a dead spin): reel 1 travels 0.95 s, so the last reel stops at ~1.85 s; stops stay ~0.12 s apart.
	// 12-14 (review "Poor animations ×2" on v29; Stone 「轉輪動態像相撲猴那樣」): Sumo Monkey's reel pace — the strip
	// runs at 4.2 px/ms (was 2.4) under the speed-measured blur (ReelMotion), the press winds up (backIn) at 2.8, the
	// columns start 70 ms apart (reelStartStagger, this copy's own option) and land on Sumo's heavier rebound. The
	// spin starts once the LAST column's wind-up lands (createEnhanceBoardSpin waits for every reel), ~0.2 s later
	// than with all five starting together, so reel 1 travels 0.7 s instead of 0.95 s: reel 1 still stops at
	// ~1.3 s, the stops ~0.1 s apart (3 cells at 4.2 px/ms).
	presentationTravelMs: 700,
	reelStartStagger: 70,
	reelPreSpinSpeed: 2.8,
	reelSpinSpeed: 4.2,
	reelSpinSpeedBeforeBounce: 2.8,
	reelBounceBackSpeed: 0.22,
	// 0.1 of a cell was Iron Jaw's measured ease-out rebound (iron-jaw-transcript); 0.12 with the quicker return is
	// Sumo's, which reads as weight arriving at the new speed.
	reelBounceSizeMulti: 0.12,
};

export const SPIN_OPTIONS_FAST = {
	...SPIN_OPTIONS_SHARED,
 reelStaggerInTurbo:true,
 reelSpinDelay:40,
	reelPreSpinSpeed: 5,
	reelSpinSpeed: 3.5,
	reelBounceSizeMulti: 0.05,
};

// Feature spins carry their own quicker pulse, with readable column stops.
// 12-14: the same 4.2 px/ms strip (with the blur) and Sumo's rebound; the free spin keeps its travel (reel 1 lands
// at ~1.15 s, the stops 3 cells = ~0.1 s apart, as at 2.8 px/ms with 2 cells).
export const SPIN_OPTIONS_FREEGAME = {
 ...SPIN_OPTIONS_SHARED, reelPreSpinSpeed:2.8,reelSpinSpeed:4.2,reelSpinSpeedBeforeBounce:2.8,reelBounceBackSpeed:.22,
 reelBounceSizeMulti:.12,reelSpinDelay:90,presentationTravelMs:1150,
};

// Turbo inside the free game. Quicker than the base pace, but still a spin.
//
// This used to be SPIN_OPTIONS_FAST_FREEGAME, reached only when spinType was
// 'fast' — and 'fast' is the problem, not the speed. A fast spin is given zero
// padding, so the reels have no strip to travel through, and the slide is then
// skipped outright: every reel jumped to its final symbols on the same frame.
// No sweep, no reel-by-reel stops, nothing to watch. A losing free spin was over
// before the eye could find the board, which is most of an 18-spin feature.
//
// The free game now spins NORMALLY under turbo (reveal passes isTurboOverride)
// and takes these timings instead. Roughly a third quicker than the base game
// rather than instant: reelSpinDelay 90 against 145 keeps the reels landing one
// after another, which is the part that reads as a spin at all. The stop button
// still cuts it short for anyone who does want it gone.
export const SPIN_OPTIONS_TURBO_FREEGAME = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 3.2,
	reelSpinSpeed: 4.6,
	reelSpinSpeedBeforeBounce: 5.5,
	reelBounceBackSpeed: 0.2,
	reelSpinDelay: 60,
 presentationTravelMs: 700,
	reelBounceSizeMulti: 0.035,
};

// Superspin (the 50x hold-and-spin) gets its own profile, and it is the only
// mode that never takes a fast one — see stateGame.spinOptions.
//
// The round is three respins long and every one of them is the whole event: the
// player is watching individual cells to see whether a Coin lands. On the shared
// timings that lasted well under a second, and in turbo it was over before the
// eye had picked out which cells were new. Speeds come down and, more
// importantly, reelSpinDelay goes up — that value is multiplied by the reel
// index, so it is the gap between one reel stopping and the next, i.e. the
// rhythm itself. At 145 the last reel lands 580ms after the first; at 300 it
// lands 1.2s after, which is the pace the reveal actually needs.
export const MOTION_BLUR_VELOCITY = 31;

// Signal Pack grading. Values are book units (100 = 1x bet); 10x and up is
// worth calling out. Symbol.svelte and BanditCollect.svelte both grade with
// this so a sack cannot change colour between the reel and the collection.
export const BIG_PRIZE_FROM = 10 * 100;
export const isBigPrize = (prize: number) => prize >= BIG_PRIZE_FROM;

// The board's own cell colour.
export const BOARD_CELL_COLOR = 0x1e290e;



export const zIndexes = {
	background: {
		backdrop: -3,
		normal: -2,
		feature: -1,
	},
};

// GoBananas symbols use PNG for static/spin/land/postWinStatic and generated
// Spine assets for win state so winning symbols always animate via Spine.
const HIGH_RATIOS = { width: HIGH_SYMBOL_SIZE, height: HIGH_SYMBOL_SIZE };
const LOW_RATIOS = { width: LOW_SYMBOL_SIZE, height: LOW_SYMBOL_SIZE };
const SPECIAL_RATIOS = { width: SPECIAL_SYMBOL_SIZE, height: SPECIAL_SYMBOL_SIZE };
const WILD_RATIOS = { width: WILD_SYMBOL_SIZE, height: WILD_SYMBOL_SIZE };

const symbolSprite = (assetKey: string, ratios: { width: number; height: number }) => ({
	type: 'sprite' as const,
	assetKey,
	sizeRatios: ratios,
});

const symbolSpine = (
	assetKey: string,
	animationName: string,
	ratios: { width: number; height: number },
) => ({
	type: 'spine' as const,
	assetKey,
	animationName,
	sizeRatios: ratios,
});

// EVERY STATE IS THE SAME SPRITE, INCLUDING `win`.
//
// It used to be `win: symbolSpine(...)`, and that one line was showing the wrong
// game. The win spines under assets/spines/goBananasSymbolsV3 carry gen-2's
// 256x256 military art baked into their atlases, so the instant a symbol won it
// swapped from the new 1024 rainforest tile to the old picture — plus the
// `payframe` gold outline SymbolSpine draws alongside it. The reported "old win
// effect" was both of those at once.
//
// Routing `win` through a sprite sends it to SymbolWinAnim instead, which plays
// GB100's per-symbol win move on the CURRENT art (game/winMoves.ts holds the
// keys, lifted out of those same spines) and draws its own frame, moving with
// the tile. The spine assets and the gbSp* registry entries are dead once
// nothing points at them.
const mixedSymbol = (spriteAssetKey: string, ratios: { width: number; height: number }) => ({
	static: symbolSprite(spriteAssetKey, ratios),
	spin: symbolSprite(spriteAssetKey, ratios),
	land: symbolSprite(spriteAssetKey, ratios),
	postWinStatic: symbolSprite(spriteAssetKey, ratios),
	win: symbolSprite(spriteAssetKey, ratios),
});

export const SYMBOL_INFO_MAP = {
	H1: mixedSymbol('gbH1', HIGH_RATIOS),
	H2: mixedSymbol('gbH2', HIGH_RATIOS),
	H3: mixedSymbol('gbH3', HIGH_RATIOS),
	H4: mixedSymbol('gbH4', HIGH_RATIOS),
	L1: mixedSymbol('gbL1', LOW_RATIOS),
	L2: mixedSymbol('gbL2', LOW_RATIOS),
	L3: mixedSymbol('gbL3', LOW_RATIOS),
	L4: mixedSymbol('gbL4', LOW_RATIOS),
	L5: mixedSymbol('gbL5', LOW_RATIOS),
	W: mixedSymbol('gbW', WILD_RATIOS),
	S: mixedSymbol('gbS', SPECIAL_RATIOS),
	P: mixedSymbol('gbP', HIGH_RATIOS),

} as const;

export const SCATTER_LAND_SOUND_MAP = {
	1: 'sfx_scatter_stop_1',
	2: 'sfx_scatter_stop_2',
	3: 'sfx_scatter_stop_3',
	4: 'sfx_scatter_stop_4',
	5: 'sfx_scatter_stop_5',
} as const;
