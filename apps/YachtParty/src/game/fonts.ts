import { setFontKit, setLocalFonts } from 'pixi-svelte';

// Ahoy Sweetheart's type, self-hosted (static/fonts/yacht, OFL; @font-face in app.html):
//   GAME_FONT    Josefin Sans, the geometric capitals of a 1930s Riviera travel poster (the royals' letters on the
//                symbols are set in it), for titles and labels; it has no Cyrillic, so those letters fall to Nunito
//   NUMBER_FONT  Nunito Black (Nunito at 900 as its own family): plain, wide, open figures at bar size
//   BODY_FONT    Nunito, for the rules and paytable paragraphs
// Scripts neither covers (CJK, Devanagari, Arabic) fall through to the system faces behind them, never tofu.
export const GAME_FONT = '"Josefin Sans", "Nunito", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const NUMBER_FONT = '"Nunito Black", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const BODY_FONT = '"Nunito", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const GAME_FONT_WEIGHT = '700' as const;

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
}

setFontKit(null);
setLocalFonts(['700 16px "Josefin Sans"', '400 16px "Nunito Black"', '400 16px "Nunito"', '800 16px "Nunito"']);
// the × face of 'Josefin Sans' (app.html: Nunito's sign by unicode-range) only loads for text that holds a ×; start it
// now so the startup wait on document.fonts covers it
if (typeof document !== 'undefined' && document.fonts) document.fonts.load('700 16px "Josefin Sans"', '\u00d7').catch(() => {});

/**
 * Letter spacing for pixi Text in the player's language. Any spacing makes pixi draw a line one character at a time,
 * which unjoins and reverses Arabic (and splits Devanagari conjuncts): the 12-06 press-to-continue sign here read its Arabic letters
 * one by one, unjoined and left to right (a sibling game's opening card first showed it). Those scripts get none.
 */
export const spacingFor = (lang: string, spacing: number) => (lang === 'ar' || lang === 'hi' ? 0 : spacing);

/**
 * Canvas text with Arabic (or Hebrew) letters is laid out right to left (12-06). pixi never sets the canvas `direction`, so its
 * detached text canvases lay every line out left to right: the opening cards read "3 بطاقات VIP: المكافأة" with the 3 on the
 * wrong end, where an Arabic reader, and the HTML panels with dir="rtl", read it right to left.
 * Only lines that contain such letters change; textAlign 'start' becomes 'left' so pixi's x is still the left edge.
 * Latin and number-only lines (amounts, mode names) draw exactly as before in every language.
 * Installed only when the game runs in Arabic, the one right-to-left language it ships: other languages never draw these
 * letters, so they keep the canvas's own fillText untouched. (12-06: the phone probe's raw peak after the third spin was
 * suspected of coming from this wrapper; it did not, the peak is short-lived garbage that comes and goes with or without it.)
 */
const RTL_LETTERS = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]/;
type DrawText = (this: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) => void;
type TextProto = { fillText: DrawText; strokeText: DrawText; __rtlText?: boolean };
if (typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('lang') === 'ar') {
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
