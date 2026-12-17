/**
 * Tan Lines — the game's colour table, once (ART_BRIEF.md §0: P2 gouache beach —
 * navy dusk, sun yellow, teal sea, coral, sand cream).
 *
 * One consumer: the DOM modals (rules, paytable, settings, confirm cards, bet
 * menu) read the CSS custom properties written at the bottom. The pixi bar takes
 * its colours from its painted kit (barKit.ts), not from here.
 *
 *   · Fields are navy (dark grounds) or sand cream (light grounds).
 *   · Sun yellow is the lettering and border colour on navy; coral is the action
 *     and ON colour; teal is the cool corrective. The epic red #c8423a stays
 *     reserved for the epic win art and is not in this table.
 *
 * The constant NAMES are inherited (Capo Nostra → Hard Time → Wild Alchemy →
 * here) because every consumer imports them; the VALUES and comments are this
 * game's.
 */

/** #14203A — deepest navy. Modal backdrops. */
export const INK_DEEP = 0x14203a;
/** #1D2B4A — navy (the outline colour of the art). Panels, control faces, text on cream. */
export const INK = 0x1d2b4a;
/** #A8392C — coral shadow. Deep accents. */
export const WINE_DEEP = 0xa8392c;
/** #E0533F — coral. Action buttons and the ON state only. */
export const WINE = 0xe0533f;
/** #B8862A — the shadow side of sun yellow. */
export const GOLD_DARK = 0xb8862a;
/** #F6C445 — sun yellow. Borders, rules, the standard lettering colour on navy. */
export const GOLD = 0xf6c445;
/** #FFE08A — sun highlight. Edges and points, never fields. */
export const GOLD_LIGHT = 0xffe08a;
/** #FAF7F0 — sand white. Figures and text on dark grounds. */
export const BONE = 0xfaf7f0;
/** #17605A — deep teal. */
export const GUNMETAL_DARK = 0x17605a;
/** #2FB3A8 — sea teal. The cool corrective. */
export const GUNMETAL = 0x2fb3a8;
/** #F3E6C8 — sand cream, the light ground. */
export const PARCHMENT = 0xf3e6c8;

const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const rgb = (n: number) => `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;

/**
 * Mirror the table into CSS custom properties for the DOM modals (rules,
 * paytable, settings, Buy Bonus), which cannot import numbers.
 *
 * Named `--capo-*` rather than reusing the inherited `--gb-*` / `--hm-*` font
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
