import { setFontKit, setLocalFonts } from 'pixi-svelte';

// Theme type (2026-12-11 review round, Stone picked A+D): Rye for titles, Alfa Slab One for labels and buttons,
// Archivo for body paragraphs, Anton for amounts. OswaldCyr and system CJK faces cover the remaining scripts.
// Scripts none of these faces carry (Arabic, Devanagari) end on the same system sans-serif as v22.
export const GAME_FONT = '"Alfa Slab One", "OswaldCyr", "Noto Sans CJK TC", "PingFang TC", sans-serif';
/** Rye has no Vietnamese, Turkish (ğ İ Ş) or Polish (ą ć ę ś ż) letters: the browser would take those few from
 *  the next face and mix two typefaces inside one word, so those languages set their titles in Alfa Slab One. */
const RYE_LACKS = ['vi', 'tr', 'pl'];
const urlLang = typeof location === 'undefined' ? '' : new URLSearchParams(location.search).get('lang') ?? '';
export const TITLE_FONT = RYE_LACKS.includes(urlLang) ? GAME_FONT : '"Rye", ' + GAME_FONT;
export const NUMBER_FONT = '"Anton", "OswaldCyr", "Arial Narrow", sans-serif';
export const BODY_FONT = '"Archivo", "OswaldCyr", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const GAME_FONT_WEIGHT = '800' as const;

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-title-font', TITLE_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
}

setFontKit(null);
setLocalFonts(['800 16px "Rye"', '800 16px "Alfa Slab One"', '800 16px "Archivo"', '400 16px "Anton"', '400 16px "OswaldCyr"']);

/**
 * Letter spacing for pixi Text in the player's language. Any spacing makes pixi draw a line one character at a time,
 * which unjoins and reverses Arabic (and splits Devanagari conjuncts): the 12-06 opening card read "ت ا م ا خ ل ا" for
 * "الخامات" and the press-to-continue sign was broken the same way. Those scripts get none.
 */
export const spacingFor = (lang: string, spacing: number) => (lang === 'ar' || lang === 'hi' ? 0 : spacing);

/**
 * Canvas text with Arabic (or Hebrew) letters is laid out right to left (12-06). pixi never sets the canvas `direction`, so its
 * detached text canvases lay every line out left to right: the opening sign read "×خطوط / أقصى فوز 15,000 50" (the 50 lines
 * glued to the 15,000) where an Arabic reader, and the HTML panels with dir="rtl", read "50 خطوط / أقصى فوز 15,000×".
 * Only lines that contain such letters change; textAlign 'start' becomes 'left' so pixi's x is still the left edge.
 * Latin and number-only lines (amounts, "Assay Spin 30×") draw exactly as before in every language.
 */
const RTL_LETTERS = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]/;
type DrawText = (this: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) => void;
type TextProto = { fillText: DrawText; strokeText: DrawText; __rtlText?: boolean };
if (typeof window !== 'undefined') {
	const g = globalThis as unknown as Record<string, { prototype: unknown } | undefined>;
	for (const ctor of [g.CanvasRenderingContext2D, g.OffscreenCanvasRenderingContext2D]) {
		const proto = ctor?.prototype as TextProto | undefined;
		if (!proto || proto.__rtlText) continue;
		proto.__rtlText = true;
		for (const name of ['fillText', 'strokeText'] as const) {
			const draw = proto[name];
			const call = (ctx: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) =>
				maxWidth === undefined ? draw.call(ctx, text, x, y) : draw.call(ctx, text, x, y, maxWidth);
			proto[name] = function (this: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) {
				if (typeof text !== 'string' || !RTL_LETTERS.test(text)) return call(this, text, x, y, maxWidth);
				const { direction, textAlign } = this;
				this.direction = 'rtl';
				if (textAlign === 'start') this.textAlign = 'left';
				else if (textAlign === 'end') this.textAlign = 'right';
				call(this, text, x, y, maxWidth);
				this.direction = direction;
				this.textAlign = textAlign;
			};
		}
	}
}
