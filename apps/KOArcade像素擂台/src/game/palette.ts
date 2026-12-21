/**
 * KO Arcade — the game's colour table, once (12-18). Source: the locked 32-colour
 * pixel palette design/palette_koarcade.json (第 0／1 批定稿): a neon night arcade.
 *
 *   ink #15021c / #25052a · night #1e1e48 / #2e3470 / #46549a
 *   neon pink #600f3e / #f03d8a / #f965c5 · neon cyan #197a88 / #27b4b3 / #35f4f5
 *   gold #a8600e / #fca912 / #fdd127 · red #a2011b / #d41d10 · cloth #fcd1ac / #faeee7
 *
 * The constant NAMES are inherited (WINE = the deep neon-pink accent field, GUNMETAL = cyan,
 * BONE / PARCHMENT = cloth, VERMILION = red); the VALUES are this game's palette only.
 * Two consumers: pixi (uiTheme.ts, featureStage.ts, components) reads the numbers; the DOM
 * modals read the CSS custom properties written at the bottom.
 */
/** #f03d8a neon pink: the arcade's accent (rims, the lit edge of a pressed control) */
export const NEON_PINK = 0xf03d8a;
/** #35f4f5 neon cyan: the cool accent (the lit / ON state) */
export const NEON_CYAN = 0x35f4f5;
/** #5ad65a / #1e7a3a: a fighter's life (FightHud, the loading bar) */
export const HP_GREEN = 0x5ad65a;
export const HP_GREEN_DARK = 0x1e7a3a;

/** #2c3148 slate: pixel panel fields */
export const SLATE = 0x1e1e48;
/** #3a425e stone: raised pixel blocks, the lit side of a panel */
export const STONE = 0x2e3470;
/** #535870 edge: the one-pixel bevel highlight on stone */
export const EDGE = 0x46549a;

/** deepest ink: modal backdrops, the bar's shadow */
export const INK_DEEP = 0x15021c;
/** #1c1c22 ink: outlines, panels, icons on the cream discs */
export const INK = 0x25052a;
/** shadow side of the racing blue */
export const WINE_DEEP = 0x25052a;
/** #24457d deep racing blue: the bar, the BET box, the ON state, accent blocks */
export const WINE = 0x600f3e;
/** shadow side of old gold */
export const GOLD_DARK = 0xa8600e;
/** #dba63c old gold: borders, rules, lettering on ink and blue */
export const GOLD = 0xfca912;
/** old-gold highlight: edges, never fields */
export const GOLD_LIGHT = 0xfdd127;
/** #f4ead2 cream: figures and text on dark grounds, the disc faces */
export const BONE = 0xfaeee7;
/** deep sea teal */
export const GUNMETAL_DARK = 0x197a88;
/** #2e8f9a sea teal: the cool corrective; the Bet readout's border */
export const GUNMETAL = 0x27b4b3;
/** #f4ead2 cream, the ground of the paper panels */
export const PARCHMENT = 0xfcd1ac;
/** #c9cfd4 chrome: rims, the disabled-but-present */
export const STEEL = 0xbdabc6;
/** #d8352a racing red: RESERVED (see above) */
export const VERMILION = 0xd41d10;
/** #7fc4e6 sky */
export const SKY = 0x46549a;
/** #6fae5b grass */
export const GRASS = 0x5ad65a;
/** #6d7078 asphalt */
export const ASPHALT = 0x746884;
/** #e0c08a sand */
export const SAND = 0x92839c;
/** #8a5a3c leather */
export const LEATHER = 0xa4311e;
/** a warm grey for a control that cannot act right now (never a cold grey) */
export const WARM_GREY = 0x746884;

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
	interimDark: 0x2e3470,
	interimLight: 0x92839c,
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
	'--ko-neon-pink': hex(NEON_PINK),
	'--ko-neon-cyan': hex(NEON_CYAN),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
