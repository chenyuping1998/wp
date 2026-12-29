/**
 * No imports: plain node loads this file. Measurements of the painted plates: the texture's size and where words may go, as shares of it (centre and size of the
 * field). A new drawing that keeps its slot's size and field needs no change anywhere else (design/slots/slots.py).
 */
export type Plate = { key: string; w: number; h: number; fieldW: number; fieldH: number; fieldCy: number };
/** a sheet with a painted band along its top: its middle and how high letters in it may be, shares of the picture's height, and whether they are ink or paper (4.6 to 1 or better on it) */
export type Sheet = Plate & { band: { cy: number; h: number; ink: boolean } };
/** the paper of a sheet: under the band and its ragged edge, over the other sheet that shows at its foot */
const PAPER_FIELD = { w: 1060, h: 662, fieldW: 0.84, fieldH: 0.78, fieldCy: 0.55 } as const;
const BAND = { cy: 0.063, h: 0.1 } as const;

export const HUD_ART = {
	freeSpins: { key: 'lkFsPlate', w: 724, h: 243, fieldW: 0.86, fieldH: 0.7, fieldCy: 0.5 },
	panel: { key: 'lkPanel', ...PAPER_FIELD },
	/** the two features' opening sheets, and the closing one: only drawn whole */
	introHold: { key: 'lkIntroHold', ...PAPER_FIELD, band: { ...BAND, ink: false } },
	introBig: { key: 'lkIntroBig', ...PAPER_FIELD, band: { ...BAND, ink: true } },
	outro: { key: 'lkOutro', ...PAPER_FIELD, band: { ...BAND, ink: true } },
} as const satisfies Record<string, Plate | Sheet>;

/** the panel when it has to be another shape: corners and band stay whole. `inset`: from its edges to where words may stand, px of the picture */
export const PANEL_SLICE = { slice: 125, inset: { side: 56, top: 106, foot: 52 } } as const;
/**
 * A big win's sheet (win/upper, win/lower), in heights of a half: the green field the cabinet is printed in, from the upper edge down and in from either side; and
 * the upper edge of the green band at the foot of the lower one. The cabinet is `print` times as wide as high. design/slots/win_sheet.py measures the pictures.
 * `edge`: win/edge, the front edge of a fold as it goes, in heights of that picture: how wide it is, how far in the paper ends, and how thick the lip is before that.
 */
export const SHEET_ART = { print: 2.5, field: { top: 0.121, foot: 0.977, side: 0.0875 }, band: 0.879, edge: { wide: 0.1, at: 0.0417, lip: 0.0104 } } as const;
/** the board's frame: how wide the painted band is on the texture (left and right, top and bottom), and its corner */
export const FRAME_ART = { band: { x: 40, y: 50 }, slice: 128 };
/** a puff of dust; the low wall of an upright page, as wide as the page */
export const DUST_ART = { w: 480, h: 200 };
export const LOW_ART = { w: 1080, h: 1840 };
/** `line`: the empty row between its two lines */
export const LOGO_ART = { w: 1200, h: 450, line: 163, ink: { left: 0.01, top: 0.0267, right: 0.99, bottom: 0.9733 } };
