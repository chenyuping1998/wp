import { setFontKit, setLocalFonts } from 'pixi-svelte';
import { stateUrlDerived } from 'state-shared';

/**
 * Two faces (app.html): Snails Display, the game's own lettering, for English titles and the features' names; Josefin Sans
 * for every figure, caption, button and paragraph. Marg Times is one glyph, a × that stands level with the figures
 * (design/build_times_font.py).
 */
const SYSTEM = '"Avenir Next", "Trebuchet MS", "Segoe UI", Arial, sans-serif';

export const GAME_FONT = `"Marg Times", "Josefin Sans", ${SYSTEM}`;
export const GAME_FONT_WEIGHT = '700' as const;
/** figures */
export const DISPLAY_FONT = GAME_FONT;
export const DISPLAY_FONT_WEIGHT = '700' as const;
/** running text in the panels */
export const BODY_FONT = GAME_FONT;
/** words on plates and cards */
export const TITLE_FONT = GAME_FONT;
export const TITLE_FONT_WEIGHT = '700' as const;
/** the big titles: BIG WIN, a feature's name */
const HEADING_FONT = `"Snails Display", "Josefin Sans", ${SYSTEM}`;
export const HEADING_FONT_WEIGHT = '800' as const;
/** all it has: no currency sign, no plus, no accent */
const LETTERS = /^[A-Za-z0-9 !%&',\-.:?×’]+$/;
/** other languages set their titles in the game's own face, whole: two faces never share a line. The features' names are the same words in every language */
export const headingFont = (title: string, isName = false) => ((isName || stateUrlDerived.lang() === 'en') && LETTERS.test(title) ? HEADING_FONT : GAME_FONT);

export const BAR_LABEL_FONT = TITLE_FONT;
export const BAR_LABEL_FONT_WEIGHT = '700' as const;
export const BAR_VALUE_FONT = DISPLAY_FONT;
export const BAR_VALUE_FONT_WEIGHT = '700' as const;

// the HTML panels
if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
	// labels, buttons and small headings; the panels' titles, and the features' names, have their own
	root.setProperty('--hm-title-font', TITLE_FONT);
	root.setProperty('--marg-name-font', HEADING_FONT);
	root.setProperty('--hm-number-font', DISPLAY_FONT);
}

setFontKit(null);
// every face is on the page before the first Text is drawn
setLocalFonts(['700 16px "Marg Times"', '800 16px "Snails Display"', '600 16px "Josefin Sans"', '700 16px "Josefin Sans"']);
