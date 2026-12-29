import { setFontKit, setLocalFonts } from 'pixi-svelte';

/**
 * Two faces (app.html, SIL OFL): Limelight for the big titles only, Josefin Sans for every figure, caption, button and
 * paragraph. Limelight's hairlines close up small, and it has no won, rupee, dong, lira or rouble sign: it never carries
 * an amount. Swan Times is one glyph, a × that stands level with the figures (design/build_times_font.py).
 */
const SYSTEM = '"Avenir Next", "Trebuchet MS", "Segoe UI", Arial, sans-serif';

export const GAME_FONT = `"Swan Times", "Josefin Sans", ${SYSTEM}`;
export const GAME_FONT_WEIGHT = '700' as const;
/** figures */
export const DISPLAY_FONT = GAME_FONT;
export const DISPLAY_FONT_WEIGHT = '700' as const;
/** running text in the panels */
export const BODY_FONT = GAME_FONT;
/** words on plates and cards */
export const TITLE_FONT = GAME_FONT;
export const TITLE_FONT_WEIGHT = '700' as const;
/** the poster title: BIG WIN, a feature's name. Not under 34 px on screen */
export const POSTER_FONT = `"Limelight", "Swan Times", "Josefin Sans", ${SYSTEM}`;
export const POSTER_FONT_WEIGHT = '400' as const;

export const BAR_LABEL_FONT = TITLE_FONT;
export const BAR_LABEL_FONT_WEIGHT = '700' as const;
export const BAR_VALUE_FONT = DISPLAY_FONT;
export const BAR_VALUE_FONT_WEIGHT = '700' as const;

// the HTML panels
if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
	root.setProperty('--hm-title-font', TITLE_FONT);
	root.setProperty('--hm-number-font', DISPLAY_FONT);
}

setFontKit(null);
// every face is on the page before the first Text is drawn
setLocalFonts(['700 16px "Swan Times"', '400 16px "Limelight"', '600 16px "Josefin Sans"', '700 16px "Josefin Sans"']);
