/**
 * The display face in the game: letters cut in metal and lit from the upper left, in the flat steps of a ramp, on the
 * board's dots (12-26, Stake: "standard fonts ... gradient fills"). The logo, the feature names, the big wins, the
 * amounts and the counts of free spins are set in it; labels and running text keep the 5x7 face (pixelText.ts).
 *
 * The letters come from design/lk_display_face.py, lit at every size by design/build_loot_knight_display.py.
 * DisplayText.svelte puts a line up in pixi, ui/DisplayWord.svelte on a canvas in the menus. A text with a letter the face
 * has not got (Cyrillic, Arabic, CJK) is set in the 5x7 face, or by the browser, at the same height.
 */
import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
import { DISPLAY_GLYPHS, DISPLAY_KERN, DISPLAY_RAMPS } from './displayGlyphs';
import { INK_DEEP } from './palette';
import { dotsWide, PixelLine } from './pixelText';

export type Metal = keyof typeof DISPLAY_RAMPS;
/** a capital's height in dots at size 1; dots between two letters */
export const DISPLAY_CAPS = 14;
const GAP = 2;
/** rows an accent may take above the capitals, and a comma or a tail below them */
const ABOVE = 4;
const BELOW = 2;
/** the ink round the letters: how wide, and how far it falls, in dots */
const INK: Record<number, { edge: number; drop: number }> = {
	1: { edge: 1, drop: 1 },
	2: { edge: 2, drop: 2 },
	3: { edge: 2, drop: 3 },
	4: { edge: 3, drop: 4 },
	6: { edge: 3, drop: 6 },
};
export const DISPLAY_SIZES = [6, 4, 3, 2, 1] as const;

// ── words ──────────────────────────────────────────────────────────────────────────────────────────────────────────
const letterOf = (character: string) => (character in DISPLAY_GLYPHS ? character : character === '\u00a0' ? ' ' : character.toUpperCase());
const spell = (text: string, size: number) => {
	const letters = [...text].map(letterOf);
	return letters.every((letter) => DISPLAY_GLYPHS[letter]?.[size] !== undefined) ? letters : undefined;
};
/** where each letter begins, in dots, and the line's width; `even`: every figure as wide as the widest, for one that counts */
const setLine = (letters: string[], size: number, even = false) => {
	let pen = 0;
	const at = letters.map((letter, i) => {
		const { w } = DISPLAY_GLYPHS[letter];
		const wide = even && letter >= '0' && letter <= '9' ? 10 : w;
		const x = pen + Math.floor((wide - w) / 2);
		pen += wide + GAP - (DISPLAY_KERN[letter + (letters[i + 1] ?? '')] ?? 0);
		return x * size;
	});
	return { at, width: Math.max(0, pen - GAP) * size };
};
/** how wide `text` is at a size, in dots */
export const displayWide = (text: string, size = 1, even = false) => {
	const letters = spell(text, size);
	return letters ? setLine(letters, size, even).width : dotsWide(text) * 2 * size;
};
/** the largest size up to `most` at which `text` stays within `width` dots */
export const displaySize = (text: string, width: number, most: number, even = false) =>
	DISPLAY_SIZES.find((size) => size <= most && (spell(text, size) || size <= 2) && displayWide(text, size, even) <= width) ?? 1;

// ── letters ────────────────────────────────────────────────────────────────────────────────────────────────────────
type Run = readonly [x: number, y: number, length: number, step: number];
const cuts = new Map<string, Run[]>();
/** a letter's dots at a size, row by row from the top of the capitals (an accent's lie above 0) */
const cut = (letter: string, size: number) => {
	const name = size + letter;
	let runs = cuts.get(name);
	if (!runs) {
		const glyph = DISPLAY_GLYPHS[letter];
		runs = glyph[size].split('/').flatMap((row, y) => {
			const out: Run[] = [];
			for (let i = 0, x = 0; i < row.length; i += 2) {
				const length = parseInt(row[i + 1], 36);
				if (row[i] !== '0') out.push([x, y - glyph.up * size, length, Number(row[i])]);
				x += length;
			}
			return out;
		});
		cuts.set(name, runs);
	}
	return runs;
};
const css = (colour: number) => `#${colour.toString(16).padStart(6, '0')}`;
/** a letter on a canvas, the top left of its capital at x, y: in a metal, or the ink under it */
const draw = (pen: CanvasRenderingContext2D, letter: string, size: number, x: number, y: number, coat: Metal | 'ink') => {
	const { edge, drop } = INK[size];
	for (const [dx, dy, length, step] of cut(letter, size)) {
		if (coat === 'ink') pen.fillRect(x + dx - edge, y + dy - edge, length + 2 * edge, 2 * edge + 1 + drop);
		else {
			pen.fillStyle = css(DISPLAY_RAMPS[coat][step - 1]);
			pen.fillRect(x + dx, y + dy, length, 1);
		}
	}
};

// ── pixi: one small sheet for each size and coat ───────────────────────────────────────────────────────────────────
const sheets = new Map<string, Map<string, Texture>>();
const sheetOf = (size: number, coat: Metal | 'ink') => {
	const name = size + coat;
	let sheet = sheets.get(name);
	if (!sheet) {
		const { edge, drop } = INK[size];
		const high = (ABOVE + DISPLAY_CAPS + BELOW) * size + 2 * edge + drop;
		let x = 0;
		let y = 0;
		const places = Object.keys(DISPLAY_GLYPHS)
			.filter((letter) => DISPLAY_GLYPHS[letter][size] !== undefined)
			.map((letter) => {
				const wide = DISPLAY_GLYPHS[letter].w * size + 2 * edge;
				if (x + wide > 512) {
					x = 0;
					y += high + 1;
				}
				const place = { letter, x, y, wide };
				x += wide + 1;
				return place;
			});
		const canvas = document.createElement('canvas');
		canvas.width = 512;
		canvas.height = y + high;
		const pen = canvas.getContext('2d')!;
		pen.fillStyle = '#fff';
		for (const place of places) draw(pen, place.letter, size, place.x + edge, place.y + edge + ABOVE * size, coat);
		const { source } = Texture.from(canvas);
		source.scaleMode = 'nearest';
		sheet = new Map(places.map(({ letter, x: left, y: top, wide }) => [letter, new Texture({ source, frame: new Rectangle(left, top, wide, high) })]));
		sheets.set(name, sheet);
	}
	return sheet;
};

export type DisplayLineStyle = {
	/** one dot of the board, in the parent's units */
	dot: number;
	/** the largest size to use; it comes down a size at a time to stay within `maxWidth` (in the parent's units) */
	size?: number;
	metal?: Metal;
	/** across: 0 begins at x, 0.5 is centred on it */
	anchor?: number;
	maxWidth?: number;
	ink?: number;
	/** figures of one width, for an amount that counts */
	even?: boolean;
};

/** One line, two sprites a letter, used again as it changes. The capitals stand centred on y, on whole dots. */
export class DisplayLine extends Container {
	private readonly under = this.addChild(new Container());
	private readonly face = this.addChild(new Container());
	private plain?: PixelLine;
	/** the letters' sprites and their inks, for a line that comes in letter by letter */
	letters: { face: Sprite; ink: Sprite; x: number; y: number }[] = [];

	set(text: string, x: number, y: number, { dot, size: most = 1, metal = 'gold', anchor = 0.5, maxWidth = Infinity, ink = INK_DEEP, even = false }: DisplayLineStyle) {
		const size = displaySize(text, maxWidth / dot, most, even);
		const letters = spell(text, size);
		this.under.visible = this.face.visible = letters !== undefined;
		if (this.plain) this.plain.visible = !letters;
		if (!letters) {
			this.plain ??= this.addChild(new PixelLine());
			this.plain.set(text, x, y, { dot, size: 2 * size, anchor, maxWidth, fill: DISPLAY_RAMPS[metal][4], shadow: ink, edge: true });
			this.letters = [];
			this.scale.set(1);
			this.position.set(0, 0);
			return;
		}
		const { at, width } = setLine(letters, size, even);
		const squeeze = Math.min(1, maxWidth / dot / Math.max(1, width));
		const snap = (value: number) => Math.round(value / dot) * dot;
		this.position.set(snap(x - width * anchor * squeeze * dot), snap(y - (DISPLAY_CAPS * size * squeeze * dot) / 2));
		this.scale.set(dot * squeeze);
		const { edge } = INK[size];
		for (const [layer, coat] of [[this.under, 'ink'], [this.face, metal]] as const) {
			const sheet = sheetOf(size, coat);
			letters.forEach((letter, i) => {
				const sprite = (layer.children[i] as Sprite | undefined) ?? layer.addChild(new Sprite());
				sprite.texture = sheet.get(letter)!;
				sprite.tint = coat === 'ink' ? ink : 0xffffff;
				sprite.position.set(at[i] - edge, -edge - ABOVE * size);
				sprite.visible = true;
			});
			for (let i = letters.length; i < layer.children.length; i++) layer.children[i].visible = false;
		}
		this.letters = letters.map((_, i) => ({ face: this.face.children[i] as Sprite, ink: this.under.children[i] as Sprite, x: at[i] - edge, y: -edge - ABOVE * size }));
	}

	override destroy() {
		super.destroy({ children: true });
	}
}

// ── the menus: a line on a canvas, a pixel to the dot ───────────────────────────────────────────────────────────────
/** draws `text` and returns the canvas' size in dots, or undefined where the face lacks a letter */
export const drawDisplay = (canvas: HTMLCanvasElement, text: string, { size = 1, metal = 'gold' as Metal, ink = INK_DEEP } = {}) => {
	const letters = spell(text, size);
	if (!letters) return undefined;
	const { edge, drop } = INK[size];
	const { at, width } = setLine(letters, size);
	const up = Math.max(0, ...letters.map((letter) => DISPLAY_GLYPHS[letter].up)) * size;
	const hang = letters.some((letter) => DISPLAY_GLYPHS[letter][1].split('/').length - DISPLAY_GLYPHS[letter].up > DISPLAY_CAPS) ? BELOW * size : 0;
	const box = { width: width + 2 * edge, height: DISPLAY_CAPS * size + 2 * edge + drop + up + hang, up, edge };
	canvas.width = box.width;
	canvas.height = box.height;
	const pen = canvas.getContext('2d')!;
	pen.fillStyle = css(ink);
	letters.forEach((letter, i) => draw(pen, letter, size, edge + at[i], edge + up, 'ink'));
	letters.forEach((letter, i) => draw(pen, letter, size, edge + at[i], edge + up, metal));
	return box;
};
