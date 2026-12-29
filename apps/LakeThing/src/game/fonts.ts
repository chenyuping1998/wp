import { setFontKit, setLocalFonts } from 'pixi-svelte';
import { stateUrlDerived } from 'state-shared';

/**
 * One face (app.html): Josefin Sans. PROVISIONAL: the game has no lettering of its own for its titles yet; when it has,
 * HEADING_FONT gets it, with LETTERS set to what it can write. Lake Times is one glyph, a × that stands level with the figures
 * (design/build_times_font.py).
 */
/**
 * Japanese and Chinese have the same code for characters and commas that are written differently. The page is told its language (+layout.svelte), a
 * canvas is not: it asks the system, and Japanese came with a Chinese comma. So the faces are named. Read from the address itself: this file is there before the page knows it.
 */
const HAN: Record<string, string> = {
	ja: '"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", Meiryo, "Noto Sans JP", "Noto Sans CJK JP", ',
	zh: '"PingFang TC", "Microsoft JhengHei", "Noto Sans TC", "Noto Sans CJK TC", ',
};
const asked = typeof window === 'undefined' ? '' : (new URLSearchParams(window.location.search).get('lang') ?? '');
const SYSTEM = `${HAN[asked] ?? ''}"Avenir Next", "Trebuchet MS", "Segoe UI", Arial, sans-serif`;

export const GAME_FONT = `"Lake Times", "Josefin Sans", ${SYSTEM}`;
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
const HEADING_FONT = GAME_FONT;
export const HEADING_FONT_WEIGHT = '700' as const;
/** what a heading font of its own can write: no currency sign, no plus, no accent */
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
	root.setProperty('--lake-title-font', TITLE_FONT);
	root.setProperty('--lake-name-font', HEADING_FONT);
	root.setProperty('--lake-number-font', DISPLAY_FONT);
}

setFontKit(null);
// every face is on the page before the first Text is drawn
setLocalFonts(['700 16px "Lake Times"', '600 16px "Josefin Sans"', '700 16px "Josefin Sans"']);
