/**
 * The page's colours, once: gouache, flat, two steps of every colour. Ink and cocoa for what is dark, birch and paper for what is written on it,
 * tomato for what a press does, mustard for what is chosen, leaf green for the instruction sheets.
 *
 * The names say what a colour is for, never what it looks like. The DOM panels (rules, pay table, settings, confirm cards)
 * read the CSS custom properties written at the bottom. The bar's words are in barKit.ts.
 */

/** the darkest: behind the panels */
export const INK_DEEP = 0x2b1b20;
/** panels, control faces, and the board behind its cells */
export const INK = 0x38262c;
/** cards on a panel, a hovered face; small words on a light sheet */
export const INK_SOFT = 0x4c3537;
/** words and lines on a light ground */
export const CONTOUR = 0x2b1b20;
/** a figure that has to stand out on a light ground (5.8 to 1 on paper) */
export const ACTION_DEEP = 0xb63424;
/** actions and the ON state only */
export const ACTION = 0xe8583f;
/** an action button's face: white words on it read at 5:1 or better */
export const ACTION_BUTTON = 0xb63424;
export const LINE_DARK = 0x7b351f;
/** rims, rules, lettering on a dark ground */
export const LINE = 0xe3c09c;
/** lit */
export const LINE_LIGHT = 0xf8e3c1;
/** words on a dark ground */
export const PAPER = 0xfffaf0;
export const ACCENT_DARK = 0xc1821c;
/** chosen */
export const ACCENT = 0xf0b83c;
/**
 * A tint: the room behind the low wall of an upright page, so that its wall is a step farther away than the low one. By scene, decided on the finished
 * rooms: by day a little, in the middle of the night more, and nothing at dawn: the wall of TALLER THAN THE DOOR is the lightest thing on the page.
 */
export const FARTHER = { mg: 0xe7ecd7, hold: 0xd6d6d6, big: 0xffffff } as const;
/** a tree outside, on the wall (components/TreeShade.svelte): its shadow, and in the night the moon through its leaves. No more than one sees when one looks for it */
export const TREE_SHADE = { mg: { colour: 0x4f7358, alpha: 0.15 }, hold: { colour: 0x9fc3cf, alpha: 0.15 }, big: { colour: 0x33401f, alpha: 0.2 } } as const;
/** a big win's sheet, as it is printed: the paper beyond its folds, that paper and the sheet's own while they are turned, and the title on it. `table`: what it lies on from
 *  MEGA WIN on, the night's slate; under BIG and SUPER it is the green of the picture (win/room_mega is that picture in this colour: design/slots/win_table.py) */
export const SHEET = { beyond: 0xe3e6d3, table: 0x3f5866, turned: 0x9fae9a, title: 0xb63424 } as const;
/** the light on a fold as it comes down: in the shade while it stands on its edge (0), all of it once it lies (1) */
export const foldLight = (flat: number) => {
	const u = Math.min(1, Math.max(0, flat));
	const part = (by: number) => {
		const from = (SHEET.turned >> by) & 255;
		return Math.round(from + (255 - from) * u) << by;
	};
	return part(16) | part(8) | part(0);
};
/** the sky outside the window at night, behind the house across the way */
export const NIGHT_SKY = 0x3f5866;
/** the wall by day: the page behind the opening card */
export const PAGE = 0xdbe6c8;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

export const PALETTE_CSS_VARS: Record<string, string> = {
	'--lake-ink-deep': hex(INK_DEEP),
	'--lake-ink': hex(INK),
	'--lake-ink-soft': hex(INK_SOFT),
	'--lake-action-deep': hex(ACTION_DEEP),
	'--lake-action': hex(ACTION),
	'--lake-action-button': hex(ACTION_BUTTON),
	'--lake-line-dark': hex(LINE_DARK),
	'--lake-line': hex(LINE),
	'--lake-line-light': hex(LINE_LIGHT),
	'--lake-paper': hex(PAPER),
	'--lake-accent-dark': hex(ACCENT_DARK),
	'--lake-accent': hex(ACCENT),
	'--lake-page': hex(PAGE),
	// the triples, for rgba(var(--lake-line-rgb), 0.3)
	'--lake-line-rgb': rgb(LINE),
	'--lake-line-light-rgb': rgb(LINE_LIGHT),
	'--lake-line-dark-rgb': rgb(LINE_DARK),
	'--lake-paper-rgb': rgb(PAPER),
	'--lake-ink-rgb': rgb(INK),
	'--lake-ink-deep-rgb': rgb(INK_DEEP),
	'--lake-action-rgb': rgb(ACTION),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
