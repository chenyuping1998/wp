/**
 * The scriptorium's colours, once: parchment, iron gall ink, dark leather, and four flat mineral paints.
 *
 * The DOM panels (rules, pay table, settings, confirm cards) read the CSS custom properties written at the bottom. The bar's
 * words are in barKit.ts.
 */

/** the darkest leather: behind the panels */
export const INK_DEEP = 0x1f150e;
/** leather: panels, control faces */
export const INK = 0x35251a;
/** the same leather in the light: cards on a panel, a hovered face */
export const INK_SOFT = 0x4d3727;
/** iron gall ink: the contour of every drawing; words on parchment */
export const CONTOUR = 0x2a1b12;
/** vermilion, its shadow */
export const VERMILION_DEEP = 0x8c2a17;
/** vermilion: actions and the ON state only */
export const VERMILION = 0xc8402a;
/** a red button's face: white words on it read at 5:1 */
export const VERMILION_BUTTON = 0xb0371f;
export const GOLD_DARK = 0x97712a;
/** rims, rules, lettering on leather */
export const GOLD = 0xd2a340;
/** candle light */
export const GOLD_LIGHT = 0xf4d67c;
/** words on leather */
export const VELLUM = 0xf6ecd4;
export const AZURE_DARK = 0x1f3f6b;
/** ultramarine */
export const AZURE = 0x2f5c9a;
/** the page */
export const PARCHMENT = 0xefe0bd;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

export const PALETTE_CSS_VARS: Record<string, string> = {
	'--marg-ink-deep': hex(INK_DEEP),
	'--marg-ink': hex(INK),
	'--marg-ink-soft': hex(INK_SOFT),
	'--marg-vermilion-deep': hex(VERMILION_DEEP),
	'--marg-vermilion': hex(VERMILION),
	'--marg-vermilion-button': hex(VERMILION_BUTTON),
	'--marg-gold-dark': hex(GOLD_DARK),
	'--marg-gold': hex(GOLD),
	'--marg-gold-light': hex(GOLD_LIGHT),
	'--marg-vellum': hex(VELLUM),
	'--marg-azure-dark': hex(AZURE_DARK),
	'--marg-azure': hex(AZURE),
	'--marg-parchment': hex(PARCHMENT),
	// the triples, for rgba(var(--marg-gold-rgb), 0.3)
	'--marg-gold-rgb': rgb(GOLD),
	'--marg-gold-light-rgb': rgb(GOLD_LIGHT),
	'--marg-gold-dark-rgb': rgb(GOLD_DARK),
	'--marg-vellum-rgb': rgb(VELLUM),
	'--marg-ink-rgb': rgb(INK),
	'--marg-ink-deep-rgb': rgb(INK_DEEP),
	'--marg-vermilion-rgb': rgb(VERMILION),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PALETTE_CSS_VARS)) root.setProperty(name, value);
}
