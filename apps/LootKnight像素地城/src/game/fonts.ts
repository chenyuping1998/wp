import { setFontKit, setLocalFonts } from 'pixi-svelte';
import { stateUrlDerived } from 'state-shared';

/**
 * The game's lettering is its own, dot by dot (12-26; Stake: "standard fonts"). Three faces:
 *
 *   Loot Knight Pixels   5x7 capitals: labels, the bar, buttons, captions        design/build_loot_knight_font.py
 *   Loot Knight Text     the same with small letters, plain and bold: paragraphs     "
 *   the display face     metal letters 14 dots high: titles, amounts, counts     displayText.ts, not a font file
 *
 * They cover the Latin languages and Russian. Arabic, Hindi, Vietnamese, Chinese, Japanese and Korean paragraphs stay in
 * Saira (figures, Latin words) and the system's letters: a line half in dots and half not is worse than either.
 *
 * `Loot Knight Text` is declared with size-adjust 125 % (app.html): at 16 css px its dot is 2 px, and a line that falls
 * back to the system's letters is 16 px and not 20.
 */
const PIXEL = '"Loot Knight Pixels"';
const REST = '"Saira", "Arial Narrow", Arial, sans-serif';
const DOTTED = !['ar', 'hi', 'ja', 'ko', 'vi', 'zh'].includes(stateUrlDerived.lang());

/** titles, captions, figures: capitals whatever the case */
export const DISPLAY_FONT = `${PIXEL}, ${REST}`;
export const DISPLAY_FONT_WEIGHT = '700' as const;
export const TITLE_FONT = DISPLAY_FONT;
export const TITLE_FONT_WEIGHT = '700' as const;
/** running text */
export const BODY_FONT = DOTTED ? `"Loot Knight Text", ${REST}` : `"Saira", "Trebuchet MS", "Segoe UI", Tahoma, Arial, sans-serif`;
export const GAME_FONT = BODY_FONT;
export const GAME_FONT_WEIGHT = '400' as const;
/** the bet bar (game/uiTheme.ts reads these four names) */
export const BAR_LABEL_FONT = TITLE_FONT;
export const BAR_LABEL_FONT_WEIGHT = '700' as const;
export const BAR_VALUE_FONT = DISPLAY_FONT;
export const BAR_VALUE_FONT_WEIGHT = '700' as const;

// The menus are DOM, not pixi: they take the same stacks from custom properties, so there is one list of fonts.
if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
	root.setProperty('--hm-title-font', TITLE_FONT);
	root.setProperty('--hm-number-font', DISPLAY_FONT);
}

// Skip the template's Typekit request: nothing here needs it, and it removes both the 404 and the "Web font load
// inactive" console error.
setFontKit(null);

// Block startup until the faces are in: pixi measures a Text once, and one laid out on the fallback's widths stays so.
setLocalFonts([
	`700 16px ${PIXEL}`,
	...(DOTTED ? ['400 16px "Loot Knight Text"', '700 16px "Loot Knight Text"'] : ['400 16px "Saira"', '700 16px "Saira"']),
]);
