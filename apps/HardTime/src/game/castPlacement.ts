import type { getContext } from './context';
import { barShapes } from '../components/ui/mummyBarGeometry';
import { SYMBOL_SIZE } from './constants';

/**
 * Where the cast stands, in the STANDARD layout box (the space CastFigureV6
 * maps to canvas px). Shared by the board's figure (Cast.svelte) and the
 * free-game card, so the card draws the warden exactly where the player is
 * about to see him (2026-11-12: Turf War's placement, one figure at a time).
 *
 * The figure fills the band between the board's ink and the right screen edge:
 * CastFigureV6 scales it by the smallest of its natural size, the room between
 * `topY` and the ground line, and the width its whole motion envelope needs.
 */
const FRAME_SCALE = 1280 / 1110;
const FRAME_INK = 0.938;
const OVERLAP = 10;
const BLEED = 1.12; // natural size before the envelope fit
/** the figure's art box, w/h (both rigs' figure boxes are ~0.36 wide) */
const ASPECT = 0.36;

/** how far into the last reel's cell a strike may end, as a fraction of the cell:
 *  the gap a picture symbol leaves there (its ink ends at 0.445 of 0.5) */
const STRIKE_INTO_CELL = 0.05;

/** standard-box units between the figure's feet and the bar piece under them */
const BAR_CLEAR = 12;

const groundY = (context: ReturnType<typeof getContext>, boardInkRight: number) => {
	const std = context.stateLayoutDerived.mainLayoutStandard();
	const canvas = context.stateLayoutDerived.canvasSizes();
	const { panel, discs } = barShapes(canvas, std);
	const toStdX = (x: number) => (x - std.x) / std.scale + std.width * std.anchor;
	const toStdY = (y: number) => (y - std.y) / std.scale + std.height * std.anchor;
	const band = { x0: boardInkRight, x1: std.width };
	const tops: number[] = [];
	if (toStdX(panel.x1) > band.x0 && toStdX(panel.x0) < band.x1) tops.push(toStdY(panel.y0));
	for (const d of discs) {
		if (toStdX(d.x + d.r) > band.x0 && toStdX(d.x - d.r) < band.x1) tops.push(toStdY(d.y - d.r));
	}
	return (tops.length ? Math.min(...tops) : std.height) - BAR_CLEAR;
};

export const castPlacement = (context: ReturnType<typeof getContext>) => {
	const layout = context.stateGameDerived.boardLayout();
	const box = context.stateLayoutDerived.mainLayout();
	const std = context.stateLayoutDerived.mainLayoutStandard();
	const toStandard = (xInGameBox: number) =>
		std.width * 0.5 + ((xInGameBox - box.width * 0.5) * box.scale) / std.scale;
	// The board's ink edge: BoardFrame draws the housing FRAME_SCALE larger
	// than the reel area and its ink ends at FRAME_INK of that.
	const boardInkRight = toStandard(
		layout.x + layout.width * layout.scale * FRAME_SCALE * 0.5 * FRAME_INK,
	);
	const width = (std.width - (boardInkRight - OVERLAP)) * BLEED;
	// Stone 2026-12-23, option B of 拳手大小_三選一: the bruiser's punch lands ON the
	// housing's rail and stops short of the symbols (which are drawn over him).
	const strikeEdge = toStandard(layout.x + (layout.width * 0.5 - SYMBOL_SIZE * STRIKE_INTO_CELL) * layout.scale);
	return {
		boardInkRight,
		strikeEdge,
		height: width / ASPECT,
		topY: std.height * 0.11,
		x: boardInkRight - OVERLAP + width * 0.5,
		// feet just above the highest piece of the bet bar under the figure's
		// band (the Spin plate rises over the console there), so the figure has
		// a floor and never stands on a control
		groundY: groundY(context, boardInkRight),
		// below ~15% of the width there is no side band to stand in (portrait)
		hasSideBand: (std.width - boardInkRight) / std.width >= 0.15,
	};
};
