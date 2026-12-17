/**
 * Loot Knight — the game's colour table, once. Source: the locked 32-colour
 * pixel palette (design/build_loot_knight_art.py PALETTE, style sample 01/A):
 * a torch-lit dungeon.
 *
 *   ink #151321 / #1e2234 · slate #2c3148 · stone #3a425e · edge #535870
 *   steel blue #293c65 / #405988 · torch gold #b87b39 / #e6a64b / #ffce73
 *   bone #fff0d2 · parchment #e7d8bc · moss #304c49 / #507471 · ruby #d34242
 *
 * Two consumers, one source: pixi (uiTheme.ts, featureStage.ts and the
 * components) reads the numbers; the DOM modals read the CSS custom properties
 * written at the bottom. The constant NAMES are inherited from the apps this was
 * forked from (WINE = the steel-blue accent, GUNMETAL = moss, BONE / PARCHMENT =
 * bone, VERMILION = ruby); the VALUES are this game's palette indices only.
 */

/** #2c3148 slate: pixel panel fields */
export const SLATE = 0x2c3148;
/** #3a425e stone: raised pixel blocks, the lit side of a panel */
export const STONE = 0x3a425e;
/** #535870 edge: the one-pixel bevel highlight on stone */
export const EDGE = 0x535870;

/** deepest ink: modal backdrops, the bar's shadow */
export const INK_DEEP = 0x151321;
/** #1c1c22 ink: outlines, panels, icons on the cream discs */
export const INK = 0x1e2234;
/** shadow side of the racing blue */
export const WINE_DEEP = 0x293c65;
/** #24457d deep racing blue: the bar, the BET box, the ON state, accent blocks */
export const WINE = 0x405988;
/** shadow side of old gold */
export const GOLD_DARK = 0xb87b39;
/** #dba63c old gold: borders, rules, lettering on ink and blue */
export const GOLD = 0xe6a64b;
/** old-gold highlight: edges, never fields */
export const GOLD_LIGHT = 0xffce73;
/** #f4ead2 cream: figures and text on dark grounds, the disc faces */
export const BONE = 0xfff0d2;
/** deep sea teal */
export const GUNMETAL_DARK = 0x304c49;
/** #2e8f9a sea teal: the cool corrective; the Bet readout's border */
export const GUNMETAL = 0x507471;
/** #f4ead2 cream, the ground of the paper panels */
export const PARCHMENT = 0xe7d8bc;
/** #c9cfd4 chrome: rims, the disabled-but-present */
export const STEEL = 0xa3b7c9;
/** #d8352a racing red: RESERVED (see above) */
export const VERMILION = 0xd34242;
/** #7fc4e6 sky */
export const SKY = 0x637796;
/** #6fae5b grass */
export const GRASS = 0x7da17f;
/** #6d7078 asphalt */
export const ASPHALT = 0x535870;
/** #e0c08a sand */
export const SAND = 0xd4c4a9;
/** #8a5a3c leather */
export const LEATHER = 0x825331;
/** a warm grey for a control that cannot act right now (never a cold grey) */
export const WARM_GREY = 0xa0918a;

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
	/** racing red (name inherited) — reserved, see the header */
	vermilion: VERMILION,
	sky: SKY,
	grass: GRASS,
	asphalt: ASPHALT,
	sand: SAND,
	leather: LEATHER,
	warmGrey: WARM_GREY,
	/** neutral grey of the interim art (design/INTERIM.md) */
	interim: ASPHALT,
	interimDark: 0x3a425e,
	interimLight: 0xa0918a,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--hs-ui-*` (inherited) rather than renamed: every modal stylesheet reads
 * these names. The values are this game's.
 */
export const PALETTE_CSS_VARS: Record<string, string> = {
	'--hs-ui-ink-deep': hex(INK_DEEP),
	'--hs-ui-ink': hex(INK),
	'--hs-ui-wine-deep': hex(WINE_DEEP),
	'--hs-ui-wine': hex(WINE),
	'--hs-ui-gold-dark': hex(GOLD_DARK),
	'--hs-ui-gold': hex(GOLD),
	'--hs-ui-gold-light': hex(GOLD_LIGHT),
	'--hs-ui-bone': hex(BONE),
	'--hs-ui-gunmetal-dark': hex(GUNMETAL_DARK),
	'--hs-ui-gunmetal': hex(GUNMETAL),
	'--hs-ui-parchment': hex(PARCHMENT),
	'--hs-ui-sky': hex(SKY),
	'--hs-ui-asphalt': hex(ASPHALT),
	// The rgb triples, for the many places the modals need an alpha on one of
	// these — rgba(var(--hs-ui-gold-rgb), 0.3). Derived from the numbers above,
	// not typed a second time.
	'--hs-ui-gold-rgb': rgb(GOLD),
	'--hs-ui-gold-light-rgb': rgb(GOLD_LIGHT),
	'--hs-ui-gold-dark-rgb': rgb(GOLD_DARK),
	'--hs-ui-bone-rgb': rgb(BONE),
	'--hs-ui-ink-rgb': rgb(INK),
	'--hs-ui-ink-deep-rgb': rgb(INK_DEEP),
	'--hs-ui-wine-rgb': rgb(WINE),
	// Loot Knight's pixel-UI stones (the DOM menus draw their stepped frames with these)
	'--hs-px-slate': hex(SLATE),
	'--hs-px-stone': hex(STONE),
	'--hs-px-edge': hex(EDGE),
	'--hs-px-ruby': hex(VERMILION),
	'--hs-px-slate-rgb': rgb(SLATE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
