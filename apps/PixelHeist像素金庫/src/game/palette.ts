/**
 * Pixel Heist: the game's colour table, once (design/palette_heist.json): a bank at night, brushed steel, brass and
 * red alarm lamps. pixi reads the numbers; the DOM modals read the CSS custom properties written at the bottom.
 * The constant names are older than the values: WINE is the night blue, GUNMETAL the teal, STEEL_PALE pale steel.
 */

export const SLATE = 0x211441;
export const STONE = 0x322e6c;
export const EDGE = 0x4a6185;

export const INK_DEEP = 0x0f0212;
export const INK = 0x20172e;
export const WINE_DEEP = 0x211441;
export const WINE = 0x322e6c;
export const GOLD_DARK = 0xd76002;
export const GOLD = 0xfdab05;
export const GOLD_LIGHT = 0xfedd23;
export const BONE = 0xfee9a6;
export const GUNMETAL_DARK = 0x013c46;
export const GUNMETAL = 0x1b7b8c;
export const STEEL_PALE = 0xbdc2d9;
export const STEEL = 0xbdc2d9;
export const VERMILION = 0xfc1f1f;
export const SKY = 0x01a4f3;
export const GRASS = 0x3aa060;
export const ASPHALT = 0x4a6185;
export const SAND = 0xfca968;
export const LEATHER = 0x983e1c;
export const WARM_GREY = 0x7582a0;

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
	interimDark: 0x322e6c,
	interimLight: 0x7582a0,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--ph-ui-*` (inherited) rather than renamed: every modal stylesheet reads
 * these names. The values are this game's.
 */
export const PALETTE_CSS_VARS: Record<string, string> = {
	'--ph-ui-ink-deep': hex(INK_DEEP),
	'--ph-ui-ink': hex(INK),
	'--ph-ui-wine-deep': hex(WINE_DEEP),
	'--ph-ui-wine': hex(WINE),
	'--ph-ui-gold-dark': hex(GOLD_DARK),
	'--ph-ui-gold': hex(GOLD),
	'--ph-ui-gold-light': hex(GOLD_LIGHT),
	'--ph-ui-bone': hex(BONE),
	'--ph-ui-gunmetal-dark': hex(GUNMETAL_DARK),
	'--ph-ui-gunmetal': hex(GUNMETAL),
	'--ph-ui-steel': hex(STEEL_PALE),
	'--ph-ui-sky': hex(SKY),
	'--ph-ui-asphalt': hex(ASPHALT),
	// The rgb triples, for the many places the modals need an alpha on one of
	// these — rgba(var(--ph-ui-gold-rgb), 0.3). Derived from the numbers above,
	// not typed a second time.
	'--ph-ui-gold-rgb': rgb(GOLD),
	'--ph-ui-gold-light-rgb': rgb(GOLD_LIGHT),
	'--ph-ui-gold-dark-rgb': rgb(GOLD_DARK),
	'--ph-ui-bone-rgb': rgb(BONE),
	'--ph-ui-ink-rgb': rgb(INK),
	'--ph-ui-ink-deep-rgb': rgb(INK_DEEP),
	'--ph-ui-wine-rgb': rgb(WINE),
	'--ph-px-slate': hex(SLATE),
	'--ph-px-steel': hex(STONE),
	'--ph-px-edge': hex(EDGE),
	'--ph-px-ruby': hex(VERMILION),
	'--ph-px-slate-rgb': rgb(SLATE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
