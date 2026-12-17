import { setFontKit, setLocalFonts } from 'pixi-svelte';

export const BAR_FONT = '"Nunito", "Segoe UI", Arial, sans-serif';
setFontKit(null);
setLocalFonts(['800 16px "Nunito"', '900 16px "Nunito"']);
