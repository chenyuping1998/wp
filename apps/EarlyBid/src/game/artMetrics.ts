/**
 * Measurements of the painted plates: the texture's size and where words may go, as shares of it (centre and size of the
 * field). One line per slot of new-games/early-bid/ASSET_SLOTS.md; a new drawing that keeps its slot's size and field needs
 * no change anywhere else.
 */
export type Plate = { key: string; w: number; h: number; fieldW: number; fieldH: number; fieldCy: number };

export const HUD_ART = {
	/** the multiplier's plate, rest and lit */
	number: { key: 'swNumberPlate', w: 1040, h: 320, fieldW: 0.72, fieldH: 0.55, fieldCy: 0.494 },
	freeSpins: { key: 'swFsPlate', w: 724, h: 243, fieldW: 0.76, fieldH: 0.57, fieldCy: 0.498 },
	title: { key: 'swTitlePlate', w: 1078, h: 364, fieldW: 0.62, fieldH: 0.38, fieldCy: 0.703 },
	panel: { key: 'swPanel', w: 1060, h: 662, fieldW: (1060 - 168) / 1060, fieldH: (662 - 168) / 662, fieldCy: 0.5 },
} as const satisfies Record<string, Plate>;

/** the panel when it has to be another shape: corners stay whole */
export const PANEL_SLICE = { slice: 125, inset: 84 };

/** the reserve blackboard: the numbers stand in one column, 9 at the top */
export const RESERVE_ART = { w: 380, h: 1052, field: { x: 48, y: 120, w: 285, h: 790 } };
export const SALE_ART = { w: 780, h: 336, field: { x: 50, y: 46, w: 680, h: 179 }, track: { x: 53, y: 246, w: 675, h: 43 } };

/** seats: 460 px squares drawn on one 115 unit cell */
export const SEAT_ART = { size: 460, niche: { x: 40, y: 36, w: 380, h: 354 }, railTop: 386 };
/** a bidder: the bust in the upper `size` px, then body to spare below it for when it stands up behind its paddle */
export const BIRD_ART = { size: 300, h: 400 };
/** paddle: the board is centred on (192, 190), its empty face is 270 across, the handle ends at y 472 */
export const PADDLE_ART = { w: 384, h: 480, cx: 192, cy: 190, face: 270, foot: 472 };
export const DIGIT_ART = { size: 256, ink: 230 };
/** the gavel turns about the end of its handle */
export const GAVEL_ART = { size: 520, pivot: { x: 480, y: 444 } };
export const SOLD_ART = { w: 960, h: 520 };

export const LOGO_ART = { w: 1200, h: 794, ink: { left: 0, top: 0, right: 1, bottom: 1 } };
export const DOOR_ART = { w: 960, h: 1200 };
