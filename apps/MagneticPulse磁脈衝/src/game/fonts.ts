import { setFontKit, setLocalFonts } from 'pixi-svelte';

export const BAR_FONT = '"Nunito", "Segoe UI", Arial, sans-serif';
export const GAME_FONT = BAR_FONT;
export const GAME_FONT_WEIGHT = '800' as const;
export const TITLE_FONT = GAME_FONT;
export const BODY_FONT = '"Segoe UI", Arial, sans-serif';

if (typeof document !== 'undefined') {
 const root = document.documentElement.style;
 root.setProperty('--gb-display-font', GAME_FONT);
 root.setProperty('--gb-body-font', BODY_FONT);
}

setFontKit(null);
setLocalFonts(['800 16px "Nunito"','900 16px "Nunito"']);
