import { setFontKit, setLocalFonts } from 'pixi-svelte';

// Final OFL type pairing: Archivo for woodcut plates, Anton for amounts.
// OswaldCyr and system CJK faces cover the remaining scripts.
export const GAME_FONT = '"Archivo", "OswaldCyr", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const NUMBER_FONT = '"Anton", "OswaldCyr", "Arial Narrow", sans-serif';
export const BODY_FONT = '"Archivo", "OswaldCyr", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const GAME_FONT_WEIGHT = '800' as const;

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
}

setFontKit(null);
setLocalFonts(['800 16px "Archivo"', '400 16px "Anton"', '400 16px "OswaldCyr"']);
