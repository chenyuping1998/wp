/**
 * Mecha Squad: the game's colour table, once (design/palette_mecha.json): a garage hangar, painted steel and rivets,
 * teal, amber and core magenta. pixi reads the numbers; the DOM modals read the CSS custom properties written at the bottom.
 * The constant names are older than the values: WINE is steel, GUNMETAL the teal, STEEL_PALE pale steel.
 */

export const SLATE = 0x26383a;
export const STONE = 0x3b5349;
export const EDGE = 0x60776c;

export const INK_DEEP = 0x240a0c;
export const INK = 0x1f2530;
export const WINE_DEEP = 0x26383a;
export const WINE = 0x3b5349;
export const GOLD_DARK = 0xbd680c;
export const GOLD = 0xfcad13;
export const GOLD_LIGHT = 0xfcad13;
export const BONE = 0xfde5c4;
export const GUNMETAL_DARK = 0x124a5c;
export const GUNMETAL = 0x14808b;
export const STEEL_PALE = 0xb9c1bf;
export const STEEL = 0xb9c1bf;
export const VERMILION = 0xc73324;
export const SKY = 0x14808b;
export const GRASS = 0x5ac2c5;
export const ASPHALT = 0x60776c;
export const SAND = 0xfca878;
export const LEATHER = 0x693b2d;
export const WARM_GREY = 0xb9c1bf;

/** The palette by role, for the presentation layer. */
export const UI_COLORS = {
	ink: INK,
	inkDeep: INK_DEEP,
	paper: BONE,
	/** the accent blue (name inherited) */
	indigo: WINE,
	gold: GOLD,
	/** the teal (name inherited) */
	bamboo: GUNMETAL,
	steel: STEEL,
	vermilion: VERMILION,
	sky: SKY,
	grass: GRASS,
	asphalt: ASPHALT,
	sand: SAND,
	leather: LEATHER,
	warmGrey: WARM_GREY,
	interim: ASPHALT,
	interimDark: 0x3b5349,
	interimLight: 0xb9c1bf,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--ms-ui-*` (inherited) rather than renamed: every modal stylesheet reads
 * these names. The values are this game's.
 */
export const PALETTE_CSS_VARS: Record<string, string> = {
	'--ms-ui-ink-deep': hex(INK_DEEP),
	'--ms-ui-ink': hex(INK),
	'--ms-ui-wine-deep': hex(WINE_DEEP),
	'--ms-ui-wine': hex(WINE),
	'--ms-ui-gold-dark': hex(GOLD_DARK),
	'--ms-ui-gold': hex(GOLD),
	'--ms-ui-gold-light': hex(GOLD_LIGHT),
	'--ms-ui-bone': hex(BONE),
	'--ms-ui-gunmetal-dark': hex(GUNMETAL_DARK),
	'--ms-ui-gunmetal': hex(GUNMETAL),
	'--ms-ui-steel': hex(STEEL_PALE),
	'--ms-ui-sky': hex(SKY),
	'--ms-ui-asphalt': hex(ASPHALT),
	// The rgb triples, for the many places the modals need an alpha on one of
	// these — rgba(var(--ms-ui-gold-rgb), 0.3). Derived from the numbers above,
	// not typed a second time.
	'--ms-ui-gold-rgb': rgb(GOLD),
	'--ms-ui-gold-light-rgb': rgb(GOLD_LIGHT),
	'--ms-ui-gold-dark-rgb': rgb(GOLD_DARK),
	'--ms-ui-bone-rgb': rgb(BONE),
	'--ms-ui-ink-rgb': rgb(INK),
	'--ms-ui-ink-deep-rgb': rgb(INK_DEEP),
	'--ms-ui-wine-rgb': rgb(WINE),
	'--ms-px-slate': hex(SLATE),
	'--ms-px-steel': hex(STONE),
	'--ms-px-edge': hex(EDGE),
	'--ms-px-ruby': hex(VERMILION),
	'--ms-px-slate-rgb': rgb(SLATE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
