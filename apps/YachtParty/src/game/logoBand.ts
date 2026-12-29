import { FRAME_SCALE_X, FRAME_SCALE_Y, portraitBonusLogo } from './stageLayout';

/**
 * Where the logo floats over the board in the landscape base game (2026-12-06): centred in the band between the
 * bunting (its lowest swing, BUNTING_LOW on ypBgBase, drawn with `cover`) and the top of the board housing, when
 * that band is tall enough; otherwise null and Game.svelte keeps the corner logo. A short screen (4:3) sizes the
 * board down so the cast stays tall, which leaves that band; the logo fills it instead of empty sky.
 * Screen px: `x` centre, `y` top, `w` × `h` (ypLogo is 0.375 high).
 */
type Ctx = {
	stateGame: { scene: string };
	stateLayoutDerived: {
		layoutType: () => string;
		canvasSizes: () => { width: number; height: number };
		mainLayout: () => { x: number; y: number; width: number; height: number; scale: number; anchor: number };
	};
	stateGameDerived: { boardLayout: () => { x: number; y: number; width: number; height: number; scale: number } };
};
/** plate px: the lower bunting cord's lowest point as it sways (backgroundScene BASE swags), plus room */
const BUNTING_LOW = 122;
const GAP = 16;
const MIN_H = 70;
export const bandLogo = (context: Ctx) => {
	if (context.stateGame.scene !== 'basegame') return null;
	const canvas = context.stateLayoutDerived.canvasSizes();
	if (canvas.width / canvas.height < 0.8) return null;
	const s = Math.max(canvas.width / 1920, canvas.height / 1080);
	const top = Math.max(36, (canvas.height - 1080 * s) / 2 + BUNTING_LOW * s);
	const main = context.stateLayoutDerived.mainLayout();
	const b = context.stateGameDerived.boardLayout();
	const halfW = (b.width * b.scale * FRAME_SCALE_X) / 2;
	const halfH = (b.height * b.scale * FRAME_SCALE_Y) / 2;
	const housingTop = main.y + (b.y - halfH - main.height * main.anchor) * main.scale;
	const housingW = 2 * halfW * main.scale;
	const avail = housingTop - top - GAP;
	const h = Math.min(avail - 2 * GAP, (housingW * 0.62) * 0.375, 190);
	if (h < MIN_H) return null;
	return { x: main.x + (b.x - main.width * main.anchor) * main.scale, y: top + (avail - h) / 2, w: h / 0.375, h };
};

/** the corner logo (Game.svelte, in the bet bar's logo container 20 px in from the right edge): sized to the room
 *  beside or above the board housing, hidden below 0.4 so it never covers symbols (Deadwood review 2026-10-04) */
export const LOGO_W = 220;
export const LOGO_H = LOGO_W * 0.375;
const LOGO_INSET = 20;
export const cornerLogoScale = (context: Ctx) => {
	const canvas = context.stateLayoutDerived.canvasSizes();
	const main = context.stateLayoutDerived.mainLayout();
	const board = context.stateGameDerived.boardLayout();
	const halfW = (board.width * board.scale * FRAME_SCALE_X) / 2;
	const halfH = (board.height * board.scale * FRAME_SCALE_Y) / 2;
	const right = main.x + (board.x + halfW - main.width * main.anchor) * main.scale;
	const top = main.y + (board.y - halfH - main.height * main.anchor) * main.scale;
	const s = Math.min(1, Math.max((canvas.width - LOGO_INSET - right - 6) / LOGO_W, (top - 6) / LOGO_H));
	return s < 0.4 ? 0 : s;
};

/** the screen box the logo is drawn in right now, whichever of the three places it is (Background.svelte keeps the
 *  moving scenery out of it), or null when no logo is drawn */
export const logoBox = (context: Ctx) => {
	const canvas = context.stateLayoutDerived.canvasSizes();
	if (context.stateGame.scene === 'freegame' && context.stateLayoutDerived.layoutType() === 'portrait') {
		const L = portraitBonusLogo(canvas.width);
		return { x0: L.x, y0: L.y, x1: L.x + L.width, y1: L.y + L.height };
	}
	const band = bandLogo(context);
	if (band) return { x0: band.x - band.w / 2, y0: band.y, x1: band.x + band.w / 2, y1: band.y + band.h };
	const s = cornerLogoScale(context);
	if (!s) return null;
	return { x0: canvas.width - LOGO_INSET - LOGO_W * s, y0: 0, x1: canvas.width - LOGO_INSET, y1: LOGO_H * s };
};
