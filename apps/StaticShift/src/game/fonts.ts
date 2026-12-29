import { setFontKit, setLocalFonts } from 'pixi-svelte';
import { CanvasTextMetrics } from 'pixi.js';

// Static Shift's three locally bundled screenprint type roles. CJK text falls
// through to the system sans stack because Bungee and Anton have no CJK glyphs.
// Permanent Marker has no Ą Ę Ż / Ğ İ Ş / Ơ Ư Ễ: Polish, Turkish and Vietnamese words came out in two faces
// ("THƯỞNG" with thin system letters in the middle, 12-29). Anton has every letter of the three and sits close to
// the Oswald that Russian falls to. Read from the address: this module runs before SvelteKit's page state.
const query = typeof location === 'undefined' ? null : new URLSearchParams(location.search);
const markerLacks = query?.get('social') !== 'true' && ['pl', 'tr', 'vi'].includes(query?.get('lang') ?? '');
// Vietnamese stacks marks above and below its capitals (Ở, Ộ): two lines need more room between them
export const STACKED_ACCENTS = markerLacks && query?.get('lang') === 'vi';
export const GAME_FONT = `${markerLacks ? '"Anton"' : '"Permanent Marker"'}, "OswaldCyr", "Noto Sans CJK TC", "PingFang TC", sans-serif`;
export const NUMBER_FONT = '"Anton", "OswaldCyr", "Arial Narrow", sans-serif';
export const BODY_FONT = '"Archivo", "OswaldCyr", "Noto Sans CJK TC", "PingFang TC", sans-serif';
export const GAME_FONT_WEIGHT = '400' as const;

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
}

setFontKit(null);
setLocalFonts(['400 16px "Permanent Marker"', '400 16px "Bungee"', '400 16px "Anton"', '400 16px "Archivo"', '400 16px "OswaldCyr"']);

/**
 * Letter spacing for pixi Text, from Tunnel Teller (12-29). Any spacing makes pixi draw a line one character at a time,
 * which unjoins and reverses Arabic and splits Devanagari conjuncts: the opening "press anywhere" line and the ways plate
 * were unreadable in Arabic. Those two languages get none.
 */
const joined = query?.get('social') !== 'true' && ['ar', 'hi'].includes(query?.get('lang') ?? '');
export const spaced = (px: number) => (joined ? 0 : px);

// pixi sizes a text's canvas from these letters in the Latin face, so the dots under ي ج ب and the marks above फ्री were cut
// off (12-29). The language's own tallest and deepest letters are measured with them.
if (joined) CanvasTextMetrics.METRICS_STRING += query?.get('lang') === 'ar' ? 'إيجحّ' : 'र्कीफ्रूँ';

/** Hindi hangs from its top line: at the Latin size a card title crossed the frame drawn round it. Smaller and lower. */
const hanging = joined && query?.get('lang') === 'hi';
export const CARD_TITLE = { scale: hanging ? 0.84 : 1, drop: hanging ? 0.012 : 0 };

/**
 * Canvas text with Arabic (or Hebrew) letters is laid out right to left (Tunnel Teller 12-06). pixi never sets the canvas `direction`, so its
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
