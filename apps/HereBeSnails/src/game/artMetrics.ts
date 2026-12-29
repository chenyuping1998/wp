/**
 * Measurements of the painted plates: the texture's size and where words may go, as shares of it (centre and size of the
 * field). A new drawing that keeps its slot's size and field needs no change anywhere else (design/slots/slots.py).
 */
export type Plate = { key: string; w: number; h: number; fieldW: number; fieldH: number; fieldCy: number };

export const HUD_ART = {
	/** HEAD COUNT's multiplier, GILT TRIP's */
	headcount: { key: 'maHeadcountPlate', w: 720, h: 222, fieldW: 0.73, fieldH: 0.69, fieldCy: 0.5 },
	gilt: { key: 'maGiltPlate', w: 720, h: 222, fieldW: 0.85, fieldH: 0.54, fieldCy: 0.5 },
	freeSpins: { key: 'maFsPlate', w: 724, h: 243, fieldW: 0.77, fieldH: 0.69, fieldCy: 0.496 },
	title: { key: 'maTitlePlate', w: 1078, h: 364, fieldW: 0.78, fieldH: 0.7, fieldCy: 0.5 },
	panel: { key: 'maPanel', w: 1060, h: 662, fieldW: (1060 - 168) / 1060, fieldH: (662 - 168) / 662, fieldCy: 0.5 },
	/** the two features' opening sheets: their frames are not the same all round */
	introHeadcount: { key: 'maIntroHeadcount', w: 1060, h: 662, fieldW: 0.665, fieldH: 0.607, fieldCy: 0.588 },
	introGilt: { key: 'maIntroGilt', w: 1060, h: 662, fieldW: 0.722, fieldH: 0.714, fieldCy: 0.475 },
	/** the features' closing sheet, a book's cover with two straps: only drawn whole */
	outro: { key: 'maOutro', w: 1060, h: 662, fieldW: 0.637, fieldH: 0.685, fieldCy: 0.539 },
	bossPrize: { key: 'maBossPrize', w: 760, h: 300, fieldW: 0.92, fieldH: 0.4, fieldCy: 0.688 },
	prize: { key: 'maRewardPrize', w: 400, h: 190, fieldW: 0.8, fieldH: 0.62, fieldCy: 0.5 },
	/** a tag on a string: the words stand under its hole */
	spins: { key: 'maRewardSpins', w: 256, h: 160, fieldW: 0.52, fieldH: 0.3, fieldCy: 0.73 },
} as const satisfies Record<string, Plate>;

/** the four holes for the marks a boss was brought to, in the wood over the amount: middles and width */
export const BOSS_MARKS = { x: [140, 301, 460, 621], y: 70, size: 88 };

/**
 * GILT TRIP's ladder of twelve rungs: the middle of the first one from the top, the way to the next, a rung's height and
 * sides; `seam`: where the picture is cut to leave rungs out, under the leaves in its upper corners
 */
export const LADDER_ART = { key: 'maGiltLadder', w: 320, h: 887, rungs: 12, first: 67.5, step: 68.27, rung: 57, x0: 27, x1: 292, seam: 50 };
/** the panel when it has to be another shape: corners stay whole */
export const PANEL_SLICE = { slice: 125, inset: 84 };
/** the board's frame: how wide the painted band is on the texture (left and right, top and bottom), and its corner */
export const FRAME_ART = { band: { x: 40, y: 50 }, slice: 128 };
/** a health bar and the part of its track that health fills: clear of the round ends */
export const HP_ART = {
	beast: { key: 'maHpFrame', w: 360, h: 72, x0: 32, x1: 333, y0: 18, y1: 55 },
	boss: { key: 'maHpFrameBoss', w: 360, h: 88, x0: 32, x1: 333, y0: 30, y1: 71 },
} as const;
/** one stretch of health: white, tinted by the game; drawn as a nine-slice, its line stays as thick at any length */
export const SEG_ART = { h: 40, slice: 10 };
/** the hand's half of the picture: the sleeve goes on for as much again at its right (game/quillPlan.ts) */
export const QUILL_ART = { w: 640, h: 960 };
export const STRUCK_ART = { w: 960, h: 360 };
export const LOGO_ART = { w: 1200, h: 450, ink: { left: 0.01, top: 0.0267, right: 0.99, bottom: 0.9733 } };
/** the page that turns over the whole screen; `clear`: how much of its width, from the left, the vine down its edge leaves free */
export const LEAF_ART = { w: 1920, h: 1200, clear: 0.89 };
