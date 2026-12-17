/**
 * Where the side figure stands in landscape and how much room it takes (Stone 12-17「fishnet的人物跟盤面有點小」).
 *
 * One source for the figure's size and place (DragonCastView) and for the board's width limit (stateGame boardStage),
 * measured on this cast's own ink (dragonCastExtents.json for the rig idle, castDrawnData for the drawn acts), not a
 * constant carried over from the template's staff-holding priest (the old CAST_REACH 1076).
 *
 * Board units throughout: x from the board's left edge (the cells), y down from the board's top.
 *   - The figure is FIGURE_TO_BOARD of the board's height (its idle ink, headdress included), feet on the board's foot.
 *     The headliner's ink box is a third feathers and her arms span less than the singer's mic stand and open arms, so
 *     at the singer's 0.98 she read a size smaller and left part of the strip empty; at 1.12 her widest act fills the
 *     same strip the singer's does (castReach is still the singer's) and her body stands about as tall as the singer's.
 *   - At rest its ink stands REST_GAP off the painted frame (house rule D7: ~3% of the width, Wild Alchemy).
 *   - An act that reaches toward the board (the kiss of a chip throw, the FG change) may close that gap down to
 *     ACT_CLEAR from the frame's outer edge; it never touches the frame (cast-never-overlaps-board). In practice the
 *     acts set the place: at rest the headliner stands ~108 and the singer ~85 board units off the frame (5-7% of the
 *     width, above D7's ~3%), the price of no act ever touching the frame.
 *   - The widest outward reach of either figure (the FG singer's open arm) sets how far right the pair needs, so the
 *     board's limit is the same in MG and FG and free spins never resize the board.
 */
import { castDrawn, drawnExtents } from './castDrawn';
import extents from './dragonCastExtents.json';
import geometry from './artGeometry.json';
import { BOARD_SIZES } from './constants';

type Box = { minX: number; maxX: number; minY: number; maxY: number };
export type CastKind = 'mg' | 'fg';

/** every clip the side figure plays beside the board (dragonCastScene `reach`) */
export const REACH_CLIPS = ['idle', 'cast', 'cast_empty', 'ready', 'ready_loop', 'transform', 'win_big', 'win_big_loop', 'win_big_end'];

export const FIGURE_TO_BOARD: Record<CastKind, number> = { mg: 1.12, fg: 0.98 };
export const REST_GAP = 40;
export const ACT_CLEAR = 8; // 12-18: 0 left the singer's kiss fingertips ~3 px off the frame at 1440x900, reading as touching
export const FEET_BELOW_BOARD = 6;

const union = (a: Box, b: Box): Box => ({ minX: Math.min(a.minX, b.minX), maxX: Math.max(a.maxX, b.maxX), minY: Math.min(a.minY, b.minY), maxY: Math.max(a.maxY, b.maxY) });

/** ink box of one clip in rig units (x right, y down from the feet); neither figure is mirrored (dragonCastScene CAST) */
export const clipBox = (kind: CastKind, name: string): Box => {
	const table = (extents as unknown as Record<string, Record<string, Box>>)[kind];
	const box = drawnExtents(castDrawn(kind)[name]) ?? table[name] ?? table.idle;
	return { minX: box.minX, maxX: box.maxX, minY: box.minY, maxY: box.maxY };
};
export const castBoxes = (kind: CastKind) => ({ rest: clipBox(kind, 'idle'), reach: REACH_CLIPS.map((n) => clipBox(kind, n)).reduce(union) });

/** the painted frame's right bar past the cells (boardFrameScene draws the art at half size, its hole 2 art px inside) */
export const frameRight = (kind: CastKind) => Math.ceil((geometry.frame[kind].width - geometry.frame[kind].hole.right - 2) * 0.5);

/** the figure's scale (rig units → board units) and its root x in board units */
export const castPlacement = (kind: CastKind, rest: Box = castBoxes(kind).rest, reach: Box = castBoxes(kind).reach) => {
	const scale = (FIGURE_TO_BOARD[kind] * BOARD_SIZES.height) / (rest.maxY - rest.minY);
	const frameEdge = BOARD_SIZES.width + frameRight(kind);
	const x = Math.max(frameEdge + REST_GAP - rest.minX * scale, frameEdge + ACT_CLEAR - reach.minX * scale);
	return { scale, x, y: BOARD_SIZES.height + FEET_BELOW_BOARD, right: x + reach.maxX * scale, restGap: x + rest.minX * scale - frameEdge };
};

/** from the cells' left edge to the furthest right any act of either figure reaches, board units */
export const castReach = () => Math.max(castPlacement('mg').right, castPlacement('fg').right);

/**
 * Portrait has no side strip: the figure stands above the board's right part, everything below the hips tucked
 * behind the frame (cut at PORTRAIT_CLIP_Y), so arms and props still act. It may hang PORTRAIT_OVERHANG past the
 * board's right edge (the portrait screen is wider than the board) so its far arm stays clear of the wordmark, but its
 * idle ink stays PORTRAIT_EDGE inside the screen's right edge (12-18: the board now fills more of the width, and at
 * 390x844 the fixed overhang put the headdress on the screen edge). The widest outward acts (arms flung open) still
 * run past the screen edge in portrait, as they did before.
 * PORTRAIT_SCALE: rig units → board units (12-17: 0.36 → 0.42, Stone「人物跟盤面有點小」).
 */
export const PORTRAIT_SCALE = 0.42, PORTRAIT_CLIP_Y = -34, PORTRAIT_OVERHANG = 60, PORTRAIT_EDGE = 16;
/** canvas y of the hip joint per figure (design/cast_fishnet/build_runtime.py report); the rig origin is canvas y 1456 */
export const CAST_HIP_Y: Record<CastKind, number> = { mg: 858, fg: 700 };
export const hipDepth = (kind: CastKind) => 1456 - CAST_HIP_Y[kind];
/** portrait: how far above the board's top the highest act of either figure reaches, board units */
export const castAbovePortrait = () =>
	Math.max(...(['mg', 'fg'] as const).map((k) => -(PORTRAIT_CLIP_Y + (hipDepth(k) + castBoxes(k).reach.minY) * PORTRAIT_SCALE)));
