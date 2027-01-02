import { CanvasTextMetrics, Container, Rectangle, Text, TextStyle, type Application, type Texture } from 'pixi.js';
import { GAME_FONT, GAME_FONT_WEIGHT } from './fonts';
import { verticalFill } from './gradientFill';

// The house gold numbers, drawn once per character. GoldText is three canvas Texts, and a Text draws itself again and
// uploads a picture every time its string changes: on a count-up that is three big pictures a frame, and the big win
// dropped frames for as long as the amount rolled. Here every character is drawn once in the same passes and the
// count only moves pictures about. `under` = cast shadow and outline, `face` = the gold and the sheen; two layers, so an
// outline never covers the face of the character before it.
export type GoldGlyph = { under: Texture; face: Texture };
type Renderer = Application['renderer'];

const SPACING = 1;
const cache = new Map<string, GoldGlyph>();
let owner: Renderer | undefined;
let pen: CanvasRenderingContext2D | null = null;

/** scripts that join or reorder their letters cannot be set one character at a time: those stay with GoldText */
export const canSetByGlyph = (text: string) => /^[\u0020-\u024f\u2000-\u206f\u20a0-\u20cf]*$/.test(text) && !/[\u200e\u200f\u202a-\u202e]/.test(text);

export const goldGlyph = (renderer: Renderer, char: string, fontSize: number): GoldGlyph => {
	if (owner !== renderer) { cache.clear(); owner = renderer; }
	const key = `${char}|${fontSize}`, known = cache.get(key);
	if (known) return known;
	const base = { fontFamily: GAME_FONT, fontSize, fontWeight: GAME_FONT_WEIGHT, letterSpacing: SPACING }, bevel = Math.max(1, fontSize * 0.05);
	const pass = (style: ConstructorParameters<typeof TextStyle>[0], y: number, alpha: number) => {
		const text = new Text({ text: char, style: new TextStyle({ ...base, ...style }), anchor: 0.5, alpha });
		text.y = y;
		return text;
	};
	const shadow = { color: 0x000000, alpha: 1, angle: Math.PI / 6, blur: Math.max(4, fontSize * 0.12), distance: Math.max(1.5, fontSize * 0.045) };
	const draw = (...parts: Text[]) => {
		const target = new Container();
		target.addChild(...parts);
		const pad = fontSize * 0.35, w = Math.ceil(Math.max(...parts.map((t) => t.width)) / 2 + pad), h = Math.ceil(Math.max(...parts.map((t) => t.height)) / 2 + pad);
		const texture = renderer.textureGenerator.generateTexture({ target, frame: new Rectangle(-w, -h, w * 2, h * 2), resolution: renderer.resolution });
		target.destroy({ children: true });
		return texture;
	};
	const glyph = {
		under: draw(
			pass({ fill: 0x2b120b, stroke: { color: 0x2b120b, width: Math.max(2, fontSize * 0.13) } }, bevel, 0.85),
			pass({ fill: 0x2b120b, stroke: { color: 0x2b120b, width: Math.max(2, fontSize * 0.1) }, dropShadow: shadow }, 0, 1),
		),
		face: draw(
			pass({ fill: verticalFill([0xfff6e0, 0xffc45a, 0xc07a14], fontSize) }, 0, 1),
			pass({ fill: verticalFill([0xffffff, 0xfff3bd, 0xfff3bd], fontSize) }, -bevel * 0.55, 0.3),
		),
	};
	cache.set(key, glyph);
	return glyph;
};

/** where each character's middle falls, from the middle of the line, and how wide the line is */
export const setLine = (text: string, fontSize: number) => {
	pen ??= document.createElement('canvas').getContext('2d');
	if (!pen) return { width: 0, height: 0, at: [] as number[] };
	pen.font = `${GAME_FONT_WEIGHT} ${fontSize}px ${GAME_FONT}`;
	const chars = [...text], at: number[] = [];
	let run = '', left = 0;
	for (const char of chars) {
		run += char;
		const right = pen.measureText(run).width; // the whole run, so kerning counts
		at.push((left + right) / 2 + SPACING * at.length);
		left = right;
	}
	const width = left + SPACING * chars.length;
	return { width, height: CanvasTextMetrics.measureFont(pen.font).fontSize, at: at.map((x) => x - (width - SPACING) / 2) };
};

/** the figures an amount is made of, drawn one at a time in quiet moments, so the first big win does not stop to draw them */
export const warmGlyphs = (renderer: () => Renderer | undefined, sizes: number[]) => {
	const jobs = sizes.flatMap((size) => [...'0123456789.,$'].map((char) => [char, size] as const));
	let timer = setTimeout(function next() {
		const on = renderer(), job = jobs[0];
		if (!job) return;
		if (on) { jobs.shift(); goldGlyph(on, job[0], job[1]); }
		timer = setTimeout(next, on ? 90 : 500);
	}, 2500);
	return () => clearTimeout(timer);
};
