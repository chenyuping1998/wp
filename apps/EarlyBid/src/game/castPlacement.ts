import type { getContext } from './context';
import type { CastWho } from './castActs';
import { HOUSING_INK } from './stateGame.svelte';

/**
 * Where the auctioneer stands in landscape: in the strip right of the housing, feet behind the top edge of the bet bar.
 * The whole drawing stays in the strip, whatever the window's shape: a figure or one of its effects over the board has
 * been a finding before.
 */
const GAP = 14;
const TOP = 0.2;
/** std units: the bar's console covers this much at the bottom; the figure's base goes a little under it */
const BAR_TOP = 168;

/**
 * What a figure needs around the point between its feet, in its own units (y up): the crown at rest, and how far it reaches
 * to both sides while it breathes, coils and nods. Measured on the rigs by `measureClip` (idle, idle_fidget, ready,
 * react_small). The bigger clips reach further: components/CastRig.svelte lets
 * the figure step back for them, away from the board.
 */
export type CastShape = { height: number; left: number; right: number };
export const CAST_SHAPE: Record<CastWho | 'placeholder', CastShape> = {
	auctioneer: { height: 1495, left: 568, right: 598 },
	swan: { height: 1457, left: 461, right: 417 },
	// 700 x 1100 with 6 % air
	placeholder: { height: 1100, left: 329, right: 329 },
};

export const castPlacement = (context: ReturnType<typeof getContext>, shape: CastShape = CAST_SHAPE.auctioneer) => {
	const layout = context.stateGameDerived.boardLayout();
	const box = context.stateLayoutDerived.mainLayout();
	const std = context.stateLayoutDerived.mainLayoutStandard();
	const toStandard = (x: number) => std.width * 0.5 + ((x - box.width * 0.5) * box.scale) / std.scale;
	const boardInkRight = toStandard(layout.x + (layout.width * layout.scale * HOUSING_INK) / 2);
	// the strip ends at the screen's edge, which on a wide window lies outside the standard box
	const screenRight = std.width * 0.5 + context.stateLayoutDerived.canvasSizes().width / 2 / std.scale;
	const strip = Math.max(0, screenRight - boardInkRight - GAP * 2);
	const groundY = std.height - BAR_TOP;
	const height = Math.min(groundY - std.height * TOP, (strip / (shape.left + shape.right)) * shape.height);
	const scale = height / shape.height;
	const x = boardInkRight + GAP + strip / 2 + ((shape.left - shape.right) / 2) * scale;
	return {
		boardInkRight,
		height,
		/** standard px per unit of the figure */
		scale,
		x,
		/** standard px between the point it stands on and the housing */
		leftRoom: x - boardInkRight - GAP,
		topY: groundY - height,
		groundY,
		hasSideBand: (std.width - boardInkRight) / std.width >= 0.15,
	};
};
