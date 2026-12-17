import { setFontKit, setLocalFonts } from 'pixi-svelte';

// Titan One (OFL, static/fonts) is the game's display face: titles, win counts,
// cell multipliers. Nunito (OFL) is the bet bar's face (bar v4).
export const GAME_FONT = '"Titan One", "Trebuchet MS", "Segoe UI", Arial, sans-serif';
// Titan One is single-weight; asking for bold only smears it.
export const GAME_FONT_WEIGHT = '400' as const;
export const TITLE_FONT = GAME_FONT;
export const BAR_FONT = '"Nunito", "Arial Rounded MT Bold", "Segoe UI", Arial, sans-serif';
export const BODY_FONT = '"Segoe UI", Arial, sans-serif';

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
}

setFontKit(null);
// Block startup until both faces are resident, so Pixi measures real glyphs.
setLocalFonts(['400 16px "Titan One"', '700 16px "Nunito"', '800 16px "Nunito"', '900 16px "Nunito"']);
