/**
 * Brick Hogs: the game's colour table, once (design/palette_pigs.json): cut paper, straw, wood and brick,
 * meadow green and a night-blue wolf. pixi reads the numbers; the DOM modals read the CSS custom properties written at the bottom.
 * The constant names are older than the values: WINE is wood, GUNMETAL the green, STEEL_PALE paper.
 */

export const SLATE = 0x5c3524;
export const STONE = 0x925a33;
export const EDGE = 0xc58a50;

export const INK_DEEP = 0x2b1a1e;
export const INK = 0x3b2a3a;
export const WINE_DEEP = 0x5c3524;
export const WINE = 0x925a33;
export const GOLD_DARK = 0xa8701a;
export const GOLD = 0xf8cf52;
export const GOLD_LIGHT = 0xf8cf52;
export const BONE = 0xfbeecd;
export const GUNMETAL_DARK = 0x2c5a3c;
export const GUNMETAL = 0x4b8b46;
export const STEEL_PALE = 0xecd3a5;
export const STEEL = 0xecd3a5;
export const VERMILION = 0xb5443a;
export const SKY = 0x4b8b46;
export const GRASS = 0x8cc257;
export const ASPHALT = 0xc58a50;
export const SAND = 0xe9c6a8;
export const LEATHER = 0x925a33;
export const WARM_GREY = 0xecd3a5;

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
	interimDark: 0x925a33,
	interimLight: 0xecd3a5,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--bh-ui-*` (inherited) rather than renamed: every modal stylesheet reads
 * these names. The values are this game's.
 */
export const PALETTE_CSS_VARS: Record<string, string> = {
	'--bh-ui-ink-deep': hex(INK_DEEP),
	'--bh-ui-ink': hex(INK),
	'--bh-ui-wine-deep': hex(WINE_DEEP),
	'--bh-ui-wine': hex(WINE),
	'--bh-ui-gold-dark': hex(GOLD_DARK),
	'--bh-ui-gold': hex(GOLD),
	'--bh-ui-gold-light': hex(GOLD_LIGHT),
	'--bh-ui-bone': hex(BONE),
	'--bh-ui-gunmetal-dark': hex(GUNMETAL_DARK),
	'--bh-ui-gunmetal': hex(GUNMETAL),
	'--bh-ui-steel': hex(STEEL_PALE),
	'--bh-ui-sky': hex(SKY),
	'--bh-ui-asphalt': hex(ASPHALT),
	// The rgb triples, for the many places the modals need an alpha on one of
	// these — rgba(var(--bh-ui-gold-rgb), 0.3). Derived from the numbers above,
	// not typed a second time.
	'--bh-ui-gold-rgb': rgb(GOLD),
	'--bh-ui-gold-light-rgb': rgb(GOLD_LIGHT),
	'--bh-ui-gold-dark-rgb': rgb(GOLD_DARK),
	'--bh-ui-bone-rgb': rgb(BONE),
	'--bh-ui-ink-rgb': rgb(INK),
	'--bh-ui-ink-deep-rgb': rgb(INK_DEEP),
	'--bh-ui-wine-rgb': rgb(WINE),
	'--bh-px-slate': hex(SLATE),
	'--bh-px-steel': hex(STONE),
	'--bh-px-edge': hex(EDGE),
	'--bh-px-ruby': hex(VERMILION),
	'--bh-px-slate-rgb': rgb(SLATE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
