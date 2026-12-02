/**
 * Hairpin Heat — the game's colour table, once. Source: the approved style frame
 * (new-games/hairpin-heat/art/2026-11-23-styleframe/picked/, brief 1123C): 1950s
 * Riviera grand prix, clean-line poster, locked colours.
 *
 *   ink #1c1c22 · cream #f4ead2 · sky #7fc4e6 · sea teal #2e8f9a · grass #6fae5b
 *   asphalt #6d7078 · sand #e0c08a · leather #8a5a3c · chrome #c9cfd4
 *   old gold #dba63c · deep racing blue #24457d
 *   RACING RED #d8352a is reserved: the cars, the WILD kerb, the numbers on the
 *   multiplier plates, the SCATTER ribbon and the Spin button. No other UI
 *   surface takes it.
 *
 * Two consumers, one source: pixi (uiTheme.ts, featureStage.ts and the
 * components) reads the numbers; the DOM modals read the CSS custom properties
 * written at the bottom. The constant NAMES are inherited from the apps this was
 * forked from (every consumer imports them: WINE = the accent blue, GUNMETAL =
 * the teal, BONE / PARCHMENT = cream, VERMILION = racing red); the VALUES are
 * this game's.
 */

/** deepest ink: modal backdrops, the bar's shadow */
export const INK_DEEP = 0x121216;
/** #1c1c22 ink: outlines, panels, icons on the cream discs */
export const INK = 0x1c1c22;
/** shadow side of the racing blue */
export const WINE_DEEP = 0x172e55;
/** #24457d deep racing blue: the bar, the BET box, the ON state, accent blocks */
export const WINE = 0x24457d;
/** shadow side of old gold */
export const GOLD_DARK = 0x9c7425;
/** #dba63c old gold: borders, rules, lettering on ink and blue */
export const GOLD = 0xdba63c;
/** old-gold highlight: edges, never fields */
export const GOLD_LIGHT = 0xedd08e;
/** #f4ead2 cream: figures and text on dark grounds, the disc faces */
export const BONE = 0xf4ead2;
/** deep sea teal */
export const GUNMETAL_DARK = 0x1f6870;
/** #2e8f9a sea teal: the cool corrective; the Bet readout's border */
export const GUNMETAL = 0x2e8f9a;
/** #f4ead2 cream, the ground of the paper panels */
export const PARCHMENT = 0xf4ead2;
/** #c9cfd4 chrome: rims, the disabled-but-present */
export const STEEL = 0xc9cfd4;
/** #d8352a racing red: RESERVED (see above) */
export const VERMILION = 0xd8352a;
/** #7fc4e6 sky */
export const SKY = 0x7fc4e6;
/** #6fae5b grass */
export const GRASS = 0x6fae5b;
/** #6d7078 asphalt */
export const ASPHALT = 0x6d7078;
/** #e0c08a sand */
export const SAND = 0xe0c08a;
/** #8a5a3c leather */
export const LEATHER = 0x8a5a3c;
/** a warm grey for a control that cannot act right now (never a cold grey) */
export const WARM_GREY = 0x9a917f;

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
	interimDark: 0x3b3d43,
	interimLight: 0xa7aab0,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--capo-*` (inherited) rather than renamed: every modal stylesheet reads
 * these names. The values are this game's.
 */
export const PALETTE_CSS_VARS: Record<string, string> = {
	'--capo-ink-deep': hex(INK_DEEP),
	'--capo-ink': hex(INK),
	'--capo-wine-deep': hex(WINE_DEEP),
	'--capo-wine': hex(WINE),
	'--capo-gold-dark': hex(GOLD_DARK),
	'--capo-gold': hex(GOLD),
	'--capo-gold-light': hex(GOLD_LIGHT),
	'--capo-bone': hex(BONE),
	'--capo-gunmetal-dark': hex(GUNMETAL_DARK),
	'--capo-gunmetal': hex(GUNMETAL),
	'--capo-parchment': hex(PARCHMENT),
	'--capo-sky': hex(SKY),
	'--capo-asphalt': hex(ASPHALT),
	// The rgb triples, for the many places the modals need an alpha on one of
	// these — rgba(var(--capo-gold-rgb), 0.3). Derived from the numbers above,
	// not typed a second time.
	'--capo-gold-rgb': rgb(GOLD),
	'--capo-gold-light-rgb': rgb(GOLD_LIGHT),
	'--capo-gold-dark-rgb': rgb(GOLD_DARK),
	'--capo-bone-rgb': rgb(BONE),
	'--capo-ink-rgb': rgb(INK),
	'--capo-ink-deep-rgb': rgb(INK_DEEP),
	'--capo-wine-rgb': rgb(WINE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
