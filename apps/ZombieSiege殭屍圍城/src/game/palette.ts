/**
 * Zombie Siege: the game's colour table, once (design/palette_zombie.json): a rooftop at dusk, taped steel and planks,
 * zombie green and dawn orange. pixi reads the numbers; the DOM modals read the CSS custom properties written at the bottom.
 * The constant names are older than the values: WINE is steel, GUNMETAL the teal, STEEL_PALE pale steel.
 */

export const SLATE = 0x3a1f5c;
export const STONE = 0x4a4556;
export const EDGE = 0x596b83;

export const INK_DEEP = 0x1c0618;
export const INK = 0x2e2436;
export const WINE_DEEP = 0x3a1f5c;
export const WINE = 0x4a4556;
export const GOLD_DARK = 0xcd7f03;
export const GOLD = 0xfdcb25;
export const GOLD_LIGHT = 0xfeef6f;
export const BONE = 0xfde5b9;
export const GUNMETAL_DARK = 0x145b64;
export const GUNMETAL = 0x3db0ae;
export const STEEL_PALE = 0xc8c3cc;
export const STEEL = 0xc8c3cc;
export const VERMILION = 0xfc2422;
export const SKY = 0x3db0ae;
export const GRASS = 0xa4d22c;
export const ASPHALT = 0x596b83;
export const SAND = 0xfdb07d;
export const LEATHER = 0x8f3e1e;
export const WARM_GREY = 0xa3b0cd;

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
	interimDark: 0x4a4556,
	interimLight: 0xa3b0cd,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--zs-ui-*` (inherited) rather than renamed: every modal stylesheet reads
 * these names. The values are this game's.
 */
export const PALETTE_CSS_VARS: Record<string, string> = {
	'--zs-ui-ink-deep': hex(INK_DEEP),
	'--zs-ui-ink': hex(INK),
	'--zs-ui-wine-deep': hex(WINE_DEEP),
	'--zs-ui-wine': hex(WINE),
	'--zs-ui-gold-dark': hex(GOLD_DARK),
	'--zs-ui-gold': hex(GOLD),
	'--zs-ui-gold-light': hex(GOLD_LIGHT),
	'--zs-ui-bone': hex(BONE),
	'--zs-ui-gunmetal-dark': hex(GUNMETAL_DARK),
	'--zs-ui-gunmetal': hex(GUNMETAL),
	'--zs-ui-steel': hex(STEEL_PALE),
	'--zs-ui-sky': hex(SKY),
	'--zs-ui-asphalt': hex(ASPHALT),
	// The rgb triples, for the many places the modals need an alpha on one of
	// these — rgba(var(--zs-ui-gold-rgb), 0.3). Derived from the numbers above,
	// not typed a second time.
	'--zs-ui-gold-rgb': rgb(GOLD),
	'--zs-ui-gold-light-rgb': rgb(GOLD_LIGHT),
	'--zs-ui-gold-dark-rgb': rgb(GOLD_DARK),
	'--zs-ui-bone-rgb': rgb(BONE),
	'--zs-ui-ink-rgb': rgb(INK),
	'--zs-ui-ink-deep-rgb': rgb(INK_DEEP),
	'--zs-ui-wine-rgb': rgb(WINE),
	'--zs-px-slate': hex(SLATE),
	'--zs-px-steel': hex(STONE),
	'--zs-px-edge': hex(EDGE),
	'--zs-px-ruby': hex(VERMILION),
	'--zs-px-slate-rgb': rgb(SLATE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
