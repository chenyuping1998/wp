import _ from 'lodash';
import { reelLandOptions, spraySpinOptions } from 'utils-slots';

import type { RawSymbol, SymbolState } from './types';

// 90 (not 100): with 4 rows the framed board must clear the bottom UI bar
// Board scale. Everything inside BoardContainer (frame, wilds, win lines,
// sticky coins, anticipation) derives from this, so raising it enlarges the
// whole board coherently. The bet bar's layout lives in components-ui-pixi and
// is shared with other games, so the board grows into the empty space above it
// rather than the bar being shrunk.
export const SYMBOL_SIZE = 118;

export const REEL_PADDING = 0.53;

// initial board — 4 visible rows padded top and bottom (6 symbols per reel)
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'L4' }, { name: 'L3' }, { name: 'H1' }, { name: 'L2' }],
	[{ name: 'H1' }, { name: 'H3' }, { name: 'H4' }, { name: 'L2' }, { name: 'L1' }, { name: 'H2' }],
	[{ name: 'H3' }, { name: 'H5' }, { name: 'L4' }, { name: 'L1' }, { name: 'H4' }, { name: 'L3' }],
	[{ name: 'L4' }, { name: 'L2' }, { name: 'H2' }, { name: 'L3' }, { name: 'L1' }, { name: 'H3' }],
	[{ name: 'L3' }, { name: 'H5' }, { name: 'L1' }, { name: 'H4' }, { name: 'L2' }, { name: 'H1' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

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

export const HIGH_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'H5'];

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

// Size tiers, widened so rank is legible at a glance. They used to sit at
// 0.95 / 0.85 / 1.05 — a 10% step between neighbouring tiers, which on a 118px
// cell is about 12px and reads as "slightly different art" rather than as a
// hierarchy. The gap that matters most is high-pay against the card royals,
// which make up the bulk of any board, so that one is roughly doubled.
//
// SPECIAL (Wild, Scatter, superspin Coin) deliberately overflows its cell — at
// 1.08 that is ~9px proud, up from ~6px — because those three are what the
// player is hunting and they should sit visually on top of the grid.
// ── how big a symbol is DRAWN, measured by its ink rather than its canvas ───
//
// 2026-08-25, on a report that "外框太大圖騰太小" next to the reference build.
// Measured, the premiums were fine and the royals were not:
//
//     premium art   ink fills 92% of its 512 canvas -> 89% of the cell
//     l1 / l2       ink fills 62%                   -> 57% of the cell
//     l3 / l4       ink fills 70%                   -> 65% of the cell
//     reference     its letters fill about 66% of their cell
//
// One number per TIER cannot fix that, because the tier says nothing about how
// much of its canvas a drawing actually uses: A and K were drawn at the same
// ratio as Q and J and came out a fifth smaller. The royals are also the most
// common symbols on the grid, so their ink is most of what the board looks like
// — which is why the whole board read as small.
//
// The ratios below are therefore per symbol, chosen so every royal's ink lands
// near 70% of the cell. design/check_parts.py measures the shipped PNGs and
// fails if any symbol drifts out of its band, so redrawn art cannot silently
// shrink again.
const HIGH_SYMBOL_SIZE = 0.97;
// 2026-08-13: 0.8 -> 0.92, on a report that the gaps between symbols were too
// wide. Measured rather than guessed, at the 132px on-screen cell pitch: a royal
// drew 89px of ink and left 43px of empty cell, against 118px and 14px for the
// top symbols. The royals are the most common symbols on the grid, so that gap
// is most of what makes the board read as sparse.
//
// They stay a little under the premiums, but the pay hierarchy is not carried by
// size here — it is carried by contrast, where the royals sit at 30-38% bright
// pixels against 55-80% for the premiums. Size only has to not fight it.
//
// Note this does NOT close the gap around the flamingo (h3) and the boombox
// (h4). Those two measure 61px and 59px of ink across, but that is the subject's
// own shape: both are 471px tall in a 512 square and fill their cell vertically,
// they are simply narrow. Widening them means redrawing the art, not changing
// this number.
const LOW_SYMBOL_SIZE = 0.92;
const SPECIAL_SYMBOL_SIZE = 1.08;

const SPIN_OPTIONS_SHARED = {
	reelBounceBackSpeed: 0.15,
	reelSpinSpeedBeforeBounce: 4,
	reelPaddingMultiplierNormal: 1.2,
	// 10 -> 5, and the speed halves with it (below). Same wall-clock tease, half
	// the speed: the Hacksaw spec is explicit that anticipation is a SLOWDOWN and
	// not a wait ("緊張感靠慢下來,不是靠停住等"), and distance alone was all this
	// had. Ten times the distance at full speed is a reel that blurs past for a
	// long time; five times at half speed is a reel the player can read.
	// 5 -> 3 (2026-10-12 audit): two teasing reels took ~6s, against Hacksaw's
	// 1-1.75s per reel (hacksaw-style-transcripts §5.1), on a tease that ends in
	// free spins only ~14% of the time. Same half-speed slowdown, ~1.8s a reel.
	reelPaddingMultiplierAnticipated: 3,
	// 25ms (2026-10-12, user OK). Reels start almost together and stop one by
	// one: the Hacksaw norm across 54 titles is a 0.025s start stagger against a
	// 0.2s stop stagger (hacksaw-style-transcripts §5.1). This was 200ms, copied
	// from The Luxe, one of the few titles that start-stagger.
	//
	// The STOP cadence does not come from this number: it falls out of the
	// accumulating padding (~280ms a reel) and is unchanged. What this number
	// did control is when the stops could begin, because utils-slots waits for
	// every reel to finish one pre-spin pass before it lands any of them - so
	// reel 5's 800ms start delay sat in front of reel 1's stop. 200 -> 25 takes
	// about 0.7s of dead spin out of every turn and leaves the stops alone.
	reelSpinDelay: 25,
	// Half of `reelSpinSpeed` (3 -> 1.5), matching their attentionSpeed/speed
	// ratio. Applies to every mode: turbo turns anticipation off elsewhere.
	reelSpinSpeedAnticipated: 1.5,
	// The squash happens when the reel hits, not a quarter of a second later.
	// Reported as 「第五輪停輪時符號的抖動會稍微慢一拍」 — measured at 265-269ms on
	// every reel, and the fifth is simply where it is naked: on reels 1-4 the next
	// reel arrives 282ms after this one, so the late squash lands about when the
	// eye has already moved on, and on the last reel there is nothing to hide it.
	landOnImpact: true,
};

// Match Go Bananeon's normal cadence, converting px/ms for 118px cells.
// Keep Hard Time's landOnImpact, anticipation and turbo profiles.
const NEON_SPEED_SCALE = SYMBOL_SIZE / 140;
export const SPIN_OPTIONS_DEFAULT = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 2.8 * NEON_SPEED_SCALE,
	reelSpinSpeed: 4.2 * NEON_SPEED_SCALE,
	reelSpinSpeedBeforeBounce: 2.8 * NEON_SPEED_SCALE,
	reelBounceBackSpeed: 0.22 * NEON_SPEED_SCALE,
	reelPaddingMultiplierNormal: 1,
	reelSpinDelay: 100,
	reelBounceSizeMulti: 0.12,
};

// Base-game turbo. Still turbo — the reels are fast and the bounce is almost
// gone — but the board no longer lands as one block.
//
// That was a deliberate choice here and the Hacksaw spec says it is the wrong
// one: The Luxe's turbo keeps a 150ms stop stagger (`reelStopDelay` 0.15,
// against 0.3 at normal speed) and only superTurbo collapses it to nothing. A
// board that lands all at once reads as a screenshot appearing rather than as
// reels stopping, and it costs about 600ms to fix.
export const SPIN_OPTIONS_FAST = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 5,
	reelSpinSpeed: 5,
	reelBounceSizeMulti: 0.05,
	// 150 -> 25 (2026-10-12): Hacksaw's turbo starts together too (reelDelay
	// 0.025). The stops stay staggered (~170ms) through reelStaggerInTurbo's
	// accumulating padding, which is where the reel-by-reel landing comes from.
	reelSpinDelay: 25,
	reelStaggerInTurbo: true,
};

// Turbo INSIDE the feature - free spins, and every bought feature once it gets
// there. Fast, but still one reel at a time.
//
// Base-game turbo drops all five reels as one block, which is the whole point of
// turbo when you are grinding. In a feature the same thing reads as the feature
// being over before it started: ten free spins arrive as ten single thuds, and
// the round the player paid 100x-500x for is gone. `reelStaggerInTurbo` keeps
// turbo's speeds and gives the reels back their order (utils-slots; the flag is
// optional and every other app is unaffected by it).
//
// reelSpinDelay was 185 here, to make the START read as a sequence at turbo
// speed. Since 2026-10-12 it is 25 like the other two sets: the order the
// player reads is the STOP order, and reelStaggerInTurbo's accumulating padding
// keeps that (~225ms a reel at this speed); a wide start offset only pushed
// every stop later (utils-slots lands no reel until all have started).
export const SPIN_OPTIONS_FAST_FREEGAME = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 4.2,
	reelSpinSpeed: 3.8,
	reelSpinDelay: 25,
	reelBounceSizeMulti: 0.08,
	reelStaggerInTurbo: true,
};

// Reel FX v1 (2026-12-21, SPEC「轉輪效果第一版要怎麼接」, Stone 選「整套接」): the collaborator's Silver Ricochet
// timing (wp/tools/reel-fx-v1 on origin/wip/20261129-wp-updates). The three opt-in reel options live in the
// shared utils-slots (reelStartRamp, reelStopSchedule, reelLandOvershoot); games that do not set them are
// unchanged. What each profile takes:
//   normal and base-game turbo: the whole set - the back.in ramp start (pulls up ~0.23 cell), stops on a time
//     table (260 + 235·i ms after the result; turbo halves it, still reel by reel), and the landing that shoots
//     past and springs back (+0.06 cell, 170 ms out, 300 ms backOut). landOnImpact stays: the squash and the
//     stop click are on the impact.
//   a teased reel and free-game turbo: only the landing. The tease keeps its half-speed padding slowdown, and
//     the feature's turbo keeps its slower one-reel-at-a-time cadence (the round the player paid for).
export const SPIN_OPTIONS_DEFAULT_FX = { ...SPIN_OPTIONS_DEFAULT, ...spraySpinOptions(SYMBOL_SIZE, 0) };
export const SPIN_OPTIONS_FAST_FX = { ...SPIN_OPTIONS_FAST, ...spraySpinOptions(SYMBOL_SIZE, 1) };
export const SPIN_OPTIONS_ANTICIPATED_FX = {
	...SPIN_OPTIONS_DEFAULT,
	reelBounceSizeMulti: 0,
	reelLandOvershoot: reelLandOptions(0),
};
export const SPIN_OPTIONS_FAST_FREEGAME_FX = {
	...SPIN_OPTIONS_FAST_FREEGAME,
	reelBounceSizeMulti: 0,
	reelLandOvershoot: reelLandOptions(1),
};

// Reel FX v1 light colour (the column beams, frame flash and landing sparks on every spin). Stone 2026-12-21 chose
// the warm sodium-lamp amber over the searchlight's cold white: ART_AUDIO_BRIEF §0 keeps cold white for the
// searchlight alone, and the beams light every spin. Side-by-side shots: design/qa/reelfx_1221/beam_colour_compare.jpg.
export const SPIN_LIGHT_COLOR = 0xf2b661;

export const MOTION_BLUR_VELOCITY = 31;


// Superspin coin grading. Prizes are in book units where 100 = 1x total bet and
// the strip pays 1/2/3/5/10/25/50/100/500/1000/10000x, so 10x up is the point
// where a hit is worth calling out. Shared by both places a coin value is drawn
// — Symbol.svelte on the reel and StickyPrizes.svelte once held — so a coin
// cannot change colour at the moment it sticks.
export const BIG_PRIZE_FROM = 10 * 100;
export const isBigPrize = (prize: number) => prize >= BIG_PRIZE_FROM;
export const BIG_PRIZE_FILL = [0xfff0c0, 0xffa93a, 0xd44a12];
export const BIG_PRIZE_STROKE = 0x5a1f06;

// (BOARD_CELL_COLOR removed: it was 0x1e290e, dark olive, documented as "sampled
// from frame_bg.png (#1c270d at centre)" — that is GoBananas' frame. Hot Miami's
// frame_bg.png centre pixel is (41,10,67). The constant had zero references
// anywhere in src/, so it was dead code carrying a wrong measurement.)

export const zIndexes = {
	background: {
		backdrop: -3,
		normal: -2,
		feature: -1,
	},
};

// Hot Miami symbols use PNG for static/spin/land/postWinStatic and generated
// Spine assets for win state so winning symbols always animate via Spine.
const HIGH_RATIOS = { width: HIGH_SYMBOL_SIZE, height: HIGH_SYMBOL_SIZE };
const LOW_RATIOS = { width: LOW_SYMBOL_SIZE, height: LOW_SYMBOL_SIZE };
const SPECIAL_RATIOS = { width: SPECIAL_SYMBOL_SIZE, height: SPECIAL_SYMBOL_SIZE };

const symbolSprite = (assetKey: string, ratios: { width: number; height: number }) => ({
	type: 'sprite' as const,
	assetKey,
	sizeRatios: ratios,
});

// Hot Miami ships static PNG art only - there are no Spine skeletons, so every
// symbol state renders from the same sprite. Win emphasis is done in the
// component layer (scale/tint pulse) rather than by swapping to a Spine track.
const spriteSymbol = (assetKey: string, ratios: { width: number; height: number }) => ({
	static: symbolSprite(assetKey, ratios),
	spin: symbolSprite(assetKey, ratios),
	land: symbolSprite(assetKey, ratios),
	postWinStatic: symbolSprite(assetKey, ratios),
	win: symbolSprite(assetKey, ratios),
});

export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('hmH1', HIGH_RATIOS),
	H2: spriteSymbol('hmH2', HIGH_RATIOS),
	H3: spriteSymbol('hmH3', HIGH_RATIOS),
	H4: spriteSymbol('hmH4', HIGH_RATIOS),
	H5: spriteSymbol('hmH5', HIGH_RATIOS),
	// The suit PNGs draw their ink in only the middle third of the 512 canvas
	// (27-33% across, ~33% tall). 1.13/1.0 were Hot Miami's letter royals, whose
	// ink filled 62-70% — kept here they left the suits at 25-31% of the cell and
	// half the board looking empty (2026-10-12 audit). 2.0 lands every suit at
	// ~66% of the cell, under the premiums' ~85-90%.
	L1: spriteSymbol('hmL1', { width: 2.0, height: 2.0 }),
	L2: spriteSymbol('hmL2', { width: 2.0, height: 2.0 }),
	L3: spriteSymbol('hmL3', { width: 2.0, height: 2.0 }),
	L4: spriteSymbol('hmL4', { width: 2.0, height: 2.0 }),
	W: spriteSymbol('hmW', SPECIAL_RATIOS),
	S: spriteSymbol('hmS', SPECIAL_RATIOS),
	SW: spriteSymbol('hmSw', SPECIAL_RATIOS),
} as const;

export const SCATTER_LAND_SOUND_MAP = {
	1: 'sfx_scatter_stop_1',
	2: 'sfx_scatter_stop_2',
	3: 'sfx_scatter_stop_3',
	4: 'sfx_scatter_stop_4',
	5: 'sfx_scatter_stop_5',
} as const;

/**
 * What counts as a BIG win, in multiples of the stake.
 *
 * 15x is the game's own BIG WIN banner threshold — winLevelMap.ts level 6 opens
 * there. Everything that reacts to "this one is big" has to read this number and
 * not its own copy: the symbol's rare face (SymbolWinAnim), the banner, and the
 * character standing beside the board (bookEventHandlerMap -> skinnedFigure)
 * must never disagree about what the player just won. A wink under a banner that
 * says nothing special reads as a bug, and so does a man who celebrates a 2x.
 *
 * Book win totals are in hundredths of the bet, hence BIG_WIN_UNITS.
 */
export const BIG_WIN_MULTIPLE = 15;
export const BIG_WIN_UNITS = BIG_WIN_MULTIPLE * 100;
