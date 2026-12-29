/**
 * The poster's inks, once (SPEC section 5: a 1920s lithographed auction bill; flat tones, one dark brown contour).
 *
 * The DOM panels (rules, pay table, settings, confirm cards) read the CSS custom properties written at the bottom; the
 * `--swan-*` names are the template's and every panel uses them. The bar's words are in barKit.ts.
 */

/** the darkest green: behind the panels */
export const INK_DEEP = 0x12291f;
/** sale-room green: panels, control faces */
export const INK = 0x1c4236;
/** the same green in the light: cards on a panel, a hovered face */
export const INK_SOFT = 0x275848;
/** the contour of every drawing; words on paper */
export const CONTOUR = 0x2b211c;
/** signal red, its shadow */
export const WINE_DEEP = 0xa3331d;
/** signal red: actions and the ON state only */
export const WINE = 0xd9482b;
/** a red button's face: white words on it read at 5:1 */
export const WINE_BUTTON = 0xbf3a1f;
export const GOLD_DARK = 0xa87824;
/** gilt: rims, rules, lettering on green */
export const GOLD = 0xe0a52e;
/** lamplight */
export const GOLD_LIGHT = 0xffd978;
/** words on green */
export const BONE = 0xfaf1de;
export const GUNMETAL_DARK = 0x1f5968;
/** peacock */
export const GUNMETAL = 0x2f7f93;
/** the paper */
export const PARCHMENT = 0xf3e7cf;
/** a paddle nobody counts: ink washed out on paper */
export const MUTED = 0x8d8474;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

export const PALETTE_CSS_VARS: Record<string, string> = {
	'--swan-ink-deep': hex(INK_DEEP),
	'--swan-ink': hex(INK),
	'--swan-ink-soft': hex(INK_SOFT),
	'--swan-wine-deep': hex(WINE_DEEP),
	'--swan-wine': hex(WINE),
	'--swan-wine-button': hex(WINE_BUTTON),
	'--swan-gold-dark': hex(GOLD_DARK),
	'--swan-gold': hex(GOLD),
	'--swan-gold-light': hex(GOLD_LIGHT),
	'--swan-bone': hex(BONE),
	'--swan-gunmetal-dark': hex(GUNMETAL_DARK),
	'--swan-gunmetal': hex(GUNMETAL),
	'--swan-parchment': hex(PARCHMENT),
	// the triples, for rgba(var(--swan-gold-rgb), 0.3)
	'--swan-gold-rgb': rgb(GOLD),
	'--swan-gold-light-rgb': rgb(GOLD_LIGHT),
	'--swan-gold-dark-rgb': rgb(GOLD_DARK),
	'--swan-bone-rgb': rgb(BONE),
	'--swan-ink-rgb': rgb(INK),
	'--swan-ink-deep-rgb': rgb(INK_DEEP),
	'--swan-wine-rgb': rgb(WINE),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
