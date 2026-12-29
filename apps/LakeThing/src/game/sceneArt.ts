/**
 * The things that move behind the board (house rule C2), each a picture of its own, cut to the thing: how large each one is on a
 * 1920 x 1080 page, px, and the point it hangs from or stands on (`ax`, `ay`, shares of the picture). Its file is SHARP times that
 * (design/slots/slots.py takes the sizes from here). Where they are: game/sceneLayout.ts.
 *
 * No imports: plain node loads this file.
 */
export type Piece = { readonly w: number; readonly h: number; readonly ax: number; readonly ay: number };
/** px of a file for one px of a 1920 x 1080 page: enough for a 1440 x 900 window at two px to one */
export const SHARP = 1.6;

const piece = (w: number, h: number, ax = 0.5, ay = 0.5): Piece => ({ w, h, ax, ay });
export const SCENE_ART = {
	// ── the day, main game ──
	/** the cord goes on over the page's edge: it is longer than what is seen of it. At night and at dawn it is this picture, tinted */
	day_lamp: piece(140, 250, 0.5, 0),
	/** by its nail */
	day_picture: piece(96, 66, 0.5, 0.06),
	/** with the rod on top of it; the openings are holes */
	day_window: piece(208, 318, 0.5, 0),
	/** three moments of one gust: their outlines are in game/curtainSides.ts */
	day_curtain1: piece(190, 220, 0.32, 0),
	day_curtain2: piece(190, 220, 0.32, 0),
	day_curtain3: piece(190, 220, 0.32, 0),
	/** put together upside down: it stands on its shade */
	day_standlamp: piece(184, 540, 0.5, 1),
	day_pot: piece(88, 88, 0.5, 1),
	/** the stalks begin at one point, at the lower right, and lean to the left */
	day_leaves: piece(120, 170, 0.8, 1),
	// ── the middle of the night, LEAVE IT UP ──
	/** two tall openings, holes: what is behind them is drawn first */
	night_window: piece(200, 304, 0.5, 0),
	/** the house across the way, all its windows dark: BLOCK */
	night_block: piece(170, 323, 0.5, 0),
	night_lit1: piece(30, 38),
	night_lit2: piece(30, 38),
	night_moon: piece(72, 72),
	night_cloud1: piece(150, 42),
	night_cloud2: piece(106, 34),
	/** the moon on the wall and the floor: one flat patch, stretched as it needs */
	night_light: piece(260, 188),
	// ── dawn, TALLER THAN THE DOOR ──
	dawn_chip1: piece(44, 44),
	dawn_chip2: piece(44, 44),
	dawn_chip3: piece(44, 44),
	dawn_chip4: piece(44, 44),
	dawn_cloud1: piece(300, 80),
	dawn_cloud2: piece(200, 56),
	dawn_sun: piece(170, 170),
	dawn_light: piece(300, 217),
} as const satisfies Record<string, Piece>;
export type PieceName = keyof typeof SCENE_ART;
export const pieceKey = (name: PieceName) => `lkScene_${name}` as const;
/** px of the file */
export const fileOf = (name: PieceName): [number, number] => [Math.round(SCENE_ART[name].w * SHARP), Math.round(SCENE_ART[name].h * SHARP)];

/** the fifteen windows of the house across the way, shares of its picture: their middles */
export const BLOCK = { columns: [0.24, 0.5, 0.76], rows: [0.14, 0.32, 0.5, 0.68, 0.86] } as const;
/** the night window's openings with a little of the wood round them, shares of its picture: what is behind it is seen in there only, and reaches under the wood on every side */
export const PANE = { x: 0.041, y: 0.033, width: 0.917, height: 0.921 } as const;
/**
 * The red door at the left of the middle of the night's room, painted on scenes/hold_wide: a share of its width, with the line beside it, from the picture's left edge. Whoever
 * stands in that room stands clear of it (game/pageLayout.ts). There is none on scenes/hold_tall. design/slots/win_sheet.py measures both.
 */
export const NIGHT_DOOR = { wide: 0.0413, tall: null } as const;
/**
 * The door of TALLER THAN THE DOOR as it is painted on scenes/big_wide: its frame from side to side, shares of the picture's width; and where the floor begins on both of that
 * scene's rooms, shares of their heights. The morning's light lies on the floor or on the wall beside the door, never over it (game/sceneLayout.ts).
 */
export const DAWN_DOOR = { from: 0.746, to: 0.878, floor: 0.78 } as const;
/** px of a page, from its left edge, that the door takes: the room covers the page, so on most windows the door is cut off, or outside altogether */
export const nightDoor = ({ width, height }: { width: number; height: number }, door: { wide: number | null; tall: number | null } = NIGHT_DOOR) => {
	const tall = height > width;
	const [w, h] = tall ? [1080, 1920] : [1920, 1080];
	const at = door[tall ? 'tall' : 'wide'];
	return at === null ? 0 : Math.max(0, width / 2 + (at - 0.5) * w * Math.max(width / w, height / h));
};
