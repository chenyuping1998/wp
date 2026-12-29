/**
 * Optical centring for pixi Text (Tunnel Teller 2026-12-02, Stone: 「翻出的倍數沒有置中」「這個數字也沒置中」).
 *
 * `anchor={0.5}` centres the font's LINE BOX, not the ink: Anton's line box carries a deep
 * descent and an accent zone above the caps, so a figure at anchor 0.5 sits a few px off the
 * point it was meant for, and every plate had been tuned by eye with hand offsets on top
 * (`y={C * 0.08}` on the BONUS coins put the figure on the coin's lower rim).
 *
 * `ink(text, style)` returns, for a single-line Text at anchor 0.5 and scale 1:
 *   x, y   what to ADD to the Text's position so its ink box is centred on that position
 *   w, h   the ink box (stroke included)
 * Measured with the same baseline pixi's CanvasTextSystem uses
 * (strokeWidth / 2 + ascent + (lineHeight - fontSize) / 2) and the 2D canvas's actual glyph bounds.
 *
 * `PLATE_FIELDS` are the clean fields measured on the art (new-games/tunnel-teller/
 * revision-1202-cast-numbers/tools/measure_fields.py), as fractions of the sprite's drawn size,
 * centre relative to the sprite centre.
 */
import { CanvasTextMetrics, TextStyle, fontStringFromTextStyle, type TextStyleOptions } from 'pixi.js';

export type Ink = { x: number; y: number; w: number; h: number };

const cache = new Map<string, Ink>();
let ctx: CanvasRenderingContext2D | null = null;

export const ink = (text: string, options: TextStyleOptions): Ink => {
	const style = new TextStyle(options);
	const font = fontStringFromTextStyle(style);
	const sw = (style as unknown as { _stroke?: { width?: number } })._stroke?.width ?? 0;
	const key = `${font}|${style.letterSpacing}|${sw}|${style.lineHeight}|${text}`;
	const hit = cache.get(key);
	if (hit) return hit;
	const m = CanvasTextMetrics.measureText(text || ' ', style);
	ctx ??= document.createElement('canvas').getContext('2d');
	if (!ctx) return { x: 0, y: 0, w: m.width, h: m.height };
	ctx.font = font;
	// Same as pixi's default path (CanvasTextMetrics._measureText without experimentalLetterSpacing): the glyphs are
	// measured with no canvas letter spacing and (graphemes - 1) x letterSpacing is added by hand, so the result
	// does not depend on whether the browser supports ctx.letterSpacing (older Safari does not).
	if ('letterSpacing' in ctx) (ctx as unknown as { letterSpacing: string }).letterSpacing = '0px';
	const a = ctx.measureText(text);
	const spacing = style.letterSpacing ? (CanvasTextMetrics.graphemeSegmenter(text).length - 1) * style.letterSpacing : 0;
	const base = sw / 2 + m.fontProperties.ascent + (m.lineHeight - m.fontProperties.fontSize) / 2;
	const top = base - a.actualBoundingBoxAscent - sw / 2;
	const bottom = base + a.actualBoundingBoxDescent + sw / 2;
	const left = sw / 2 - a.actualBoundingBoxLeft - sw / 2;
	const right = sw / 2 + a.actualBoundingBoxRight + spacing + sw / 2;
	const out = { x: m.width / 2 - (left + right) / 2, y: m.height / 2 - (top + bottom) / 2, w: right - left, h: bottom - top };
	// only keep what was measured in the real face (a fallback face measured before the load would stick)
	if (typeof document === 'undefined' || !document.fonts || document.fonts.check(font)) cache.set(key, out);
	return out;
};

/** scale that keeps an ink box inside w x h (never enlarges) */
export const fitInk = (i: Ink, w: number, h: number) => Math.min(1, w / Math.max(1, i.w), h / Math.max(1, i.h));

/** clean fields on the art: centre (cx, cy) and size (w, h) as fractions of the sprite's drawn width / height */
export const PLATE_FIELDS = {
	/** base-game prize ore: the cream label inside the gold coin */
	orePrize: { cx: 0, cy: -0.012, w: 0.55, h: 0.378 },
	/** gold-nugget WILD: the blank banner across the bottom of the coin */
	wildBanner: { cx: -0.006, cy: 0.223, w: 0.5, h: 0.105 },
	/** dynamite scatter: the red ribbon's flat middle */
	scatterRibbon: { cx: 0, cy: 0.272, w: 0.46, h: 0.146 },
	/** BONUS lower coins (bronze / silver / gold): the cream label */
	bonusCoin: { cx: 0, cy: -0.014, w: 0.54, h: 0.385 },
} as const;
