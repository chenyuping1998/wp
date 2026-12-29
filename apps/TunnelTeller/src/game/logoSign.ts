import { BOARD_SIZES } from './constants';
import { FRAME_SCALE } from './stageLayout';

/**
 * Where the logo hangs from the base plate's front beam, centred over the board (2026-12-04):
 * landscape base game only, when the band between the beam's underside and the board housing's
 * top is tall enough; otherwise null and Game.svelte keeps the corner logo.
 * Screen px: `x` centre, `top` the beam's underside (chains start), `chain` chain length, `y` the
 * sign's top, `w` x `h` the sign (ttLogo is 0.375 high).
 */
type Ctx = {
	stateLayoutDerived: { canvasSizes: () => { width: number; height: number }; mainLayout: () => { width: number; height: number; scale: number } };
	stateGameDerived: { boardLayout: () => { x: number; y: number; scale: number } };
};
const BEAM_UNDERSIDE = 108; // plate px, ttBgBase
const MIN_H = 70;
export const hangingLogo = (context: Ctx) => {
	const canvas = context.stateLayoutDerived.canvasSizes();
	if (canvas.width / canvas.height < 0.8) return null;
	const s = Math.max(canvas.width / 1920, canvas.height / 1080);
	const top = (canvas.height - 1080 * s) / 2 + BEAM_UNDERSIDE * s;
	const main = context.stateLayoutDerived.mainLayout();
	const b = context.stateGameDerived.boardLayout();
	const housingTop = canvas.height / 2 + (b.y - (BOARD_SIZES.height * b.scale * FRAME_SCALE) / 2 - main.height / 2) * main.scale;
	// the sign hangs just over the housing (GAP above it); the chains take up whatever is left to the beam
	const GAP = 18;
	const avail = housingTop - top - GAP;
	const h = Math.min(avail - 14, avail * 0.78, canvas.width * 0.27 * 0.375, 190);
	if (h < MIN_H) return null;
	const chain = avail - h;
	return { x: canvas.width / 2, top, chain, y: top + chain, w: h / 0.375, h };
};

/** the corner logo (top right) where the sign cannot hang: its scale, sized to the room beside or above the board
 *  housing; 0 (hidden) below 40 % so it never covers symbols (Deadwood review 2026-10-04) */
export const LOGO_W = 220;
export const LOGO_H = LOGO_W * 0.375;
type CornerCtx = {
	stateLayoutDerived: { canvasSizes: () => { width: number; height: number }; mainLayout: () => { x: number; y: number; width: number; height: number; scale: number; anchor: number } };
	stateGameDerived: { boardLayout: () => { x: number; y: number; scale: number; width: number; height: number } };
};
export const cornerLogoScale = (context: CornerCtx) => {
	const canvas = context.stateLayoutDerived.canvasSizes();
	const main = context.stateLayoutDerived.mainLayout();
	const board = context.stateGameDerived.boardLayout();
	const halfW = (board.width * board.scale * 1.1) / 2;
	const halfH = (board.height * board.scale * 1.1) / 2;
	const right = main.x + (board.x + halfW - main.width * main.anchor) * main.scale;
	const top = main.y + (board.y - halfH - main.height * main.anchor) * main.scale;
	const s = Math.min(1, Math.max((canvas.width - 20 - right - 6) / LOGO_W, (top - 6) / LOGO_H));
	return s < 0.4 ? 0 : s;
};
