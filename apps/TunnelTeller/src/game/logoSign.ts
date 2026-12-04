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
