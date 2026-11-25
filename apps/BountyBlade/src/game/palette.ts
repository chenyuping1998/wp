/**
 * Bounty Blade — the game's colour table, once. Source: the approved style
 * frame's palette (new-games/bounty-blade/art/2026-11-13-styleframe-duel/
 * README.md): cel-animation, locked colours, vermilion reserved.
 *
 *   ink #1b1a1f · washi #f2e8d5 · indigo #2b3a67 · bamboo #5e8c61
 *   old gold #d9a441 · steel blue #8fa3b0 · skin #e2b48c
 *   VERMILION #d7362b is reserved for the payoff beats only: multipliers,
 *   WILD, the bounty seal and the flame frames. No UI surface takes it.
 *
 * Two consumers, one source: pixi (uiTheme.ts, featureStage.ts and the
 * components) reads the numbers; the DOM modals read the CSS custom properties
 * written at the bottom. The constant NAMES are inherited from the app this was
 * forked from (every consumer imports them); the VALUES are this game's.
 */

/** deepest ink: the bet strip, modal backdrops */
export const INK_DEEP = 0x121117;
/** #1b1a1f ink: outlines, panels, control faces */
export const INK = 0x1b1a1f;
/** deep indigo: shadow side of the indigo */
export const WINE_DEEP = 0x1c274a;
/** #2b3a67 indigo (藍染): accent blocks, the ON state */
export const WINE = 0x2b3a67;
/** shadow side of old gold */
export const GOLD_DARK = 0x9a7230;
/** #d9a441 old gold (古金): borders, rules, lettering on ink */
export const GOLD = 0xd9a441;
/** old-gold highlight: edges, never fields */
export const GOLD_LIGHT = 0xecd08f;
/** #f2e8d5 washi (和紙): figures and text on dark grounds */
export const BONE = 0xf2e8d5;
/** deep bamboo */
export const GUNMETAL_DARK = 0x3f6142;
/** #5e8c61 bamboo (青竹): the cool corrective; the Bet readout's border */
export const GUNMETAL = 0x5e8c61;
/** #f2e8d5 washi, the ground of the paper panels */
export const PARCHMENT = 0xf2e8d5;
/** #8fa3b0 steel blue (鐵灰藍) */
export const STEEL = 0x8fa3b0;
/** #d7362b vermilion (朱紅): RESERVED, payoff beats only */
export const VERMILION = 0xd7362b;

/** The palette by role, for the presentation layer. */
export const UI_COLORS = {
	ink: INK,
	inkDeep: INK_DEEP,
	paper: BONE,
	indigo: WINE,
	gold: GOLD,
	bamboo: GUNMETAL,
	steel: STEEL,
	vermilion: VERMILION,
	/** neutral grey of the interim art (design/INTERIM.md) */
	interim: 0x6b6e75,
	interimDark: 0x3a3c41,
	interimLight: 0xa7aab0,
} as const;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--capo-*` (inherited) rather than reusing the inherited `--gb-*` / `--hm-*` font
 * prefixes: those two exist because this app was reskinned twice and their names
 * are now archaeology. New properties get the current game's name so the next
 * person greping for "which of these is ours" has an answer.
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
