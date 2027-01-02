/**
 * The pixel face as this game sets it on its plates: letters drawn dot by dot on the board's grid, one solid colour over
 * a hard shadow. (12-25: they were the browser's text, hollow ink letters made for cream paper on plates that are all dark
 * now, sized in shares of the plate; then the same face as text, whose soft edges and uneven gaps lay between the dots.)
 * PixelText.svelte puts it up in a Svelte tree, pixelText() in a plain pixi one.
 */
import { CanvasTextMetrics, Container, NineSliceSprite, Rectangle, Sprite, Text, TextStyle, Texture } from 'pixi.js';
import { DISPLAY_FONT } from './fonts';
import { BONE, INK_DEEP } from './palette';
import { PIXEL_GLYPHS } from './pixelGlyphs';

/** the letters in their own dots: the em, and a capital's (or a figure's) height */
export const EM = 10;
export const CAPS = 7;

// ── the letters ────────────────────────────────────────────────────────────────────────────────────────────────────
type Glyph = {
	rows: string[];
	/** how many of them stand above the capitals: an accent */
	up: number;
	width: number;
	/** blank columns of ink's side: a 1 stands in the middle of its five */
	left: number;
	right: number;
};
const GLYPHS = new Map<string, Glyph>(
	Object.entries(PIXEL_GLYPHS).map(([letter, drawn]) => {
		const [dots, up = '0'] = drawn.split('^');
		const rows = dots.split('/');
		const width = rows[0].length;
		const ink = [...rows[0]].map((_, x) => rows.some((row) => row[x] === '1'));
		const left = Math.max(0, ink.indexOf(true));
		return [letter, { rows, up: Number(up), width, left, right: ink.includes(true) ? width - 1 - ink.lastIndexOf(true) : 0 }];
	}),
);
/** the face's letter for a character: the small ones share the capitals */
const letterOf = (character: string) => (GLYPHS.has(character) ? character : GLYPHS.has(character.toUpperCase()) ? character.toUpperCase() : undefined);
const spell = (text: string) => {
	const letters = [...text].map(letterOf);
	return letters.every((letter) => letter !== undefined) ? (letters as string[]) : undefined;
};

// ── what the browser sets for scripts the face has no letters for: the game's text face at the same size ─────────────
const RULER = new TextStyle({ fontFamily: DISPLAY_FONT, fontSize: 10 * EM });
/** pixi centres the text box; the middle of the capitals lies this much lower, in dots */
const SINK = 0.3;

/** how wide a text is, in its own dots (the gap after its last letter left out) */
export const dotsWide = (text: string) => {
	const letters = spell(text);
	return letters ? letters.reduce((sum, letter) => sum + GLYPHS.get(letter)!.width + 1, -1) : CanvasTextMetrics.measureText(text, RULER).width / 10 - 1;
};
/** the most dots of the board one of the letters' may have for `text` to stay within `width` of them */
export const dotsFor = (text: string, width: number, most: number, least = 1) =>
	Math.max(least, Math.min(most, Math.floor(width / dotsWide(text))));

/**
 * Lines under one another round y = 0, in dots: `sizes` the dots of each one's letters, spread over `height` with at least
 * 5 and at most 16 between two. Returns the middle of each one's capitals.
 */
export const stacked = (sizes: readonly number[], height: number) => {
	const letters = sizes.reduce((sum, size) => sum + CAPS * size, 0);
	const gap = Math.round(Math.max(5, Math.min(16, (height - letters) / sizes.length)));
	let y = -Math.round((letters + gap * (sizes.length - 1)) / 2);
	return sizes.map((size) => {
		const middle = y + (CAPS * size) / 2;
		y += CAPS * size + gap;
		return middle;
	});
};
/** css pixels to a dot, brought down to a half where that leaves the letters even; the smallest screens take what there is */
export const evenDot = (css: number) => (css >= 2 ? Math.floor(css * 2) / 2 : css);

// ── every letter in three coats on one small sheet, white, a texel to the dot ───────────────────────────────────────
type Coat = 'face' | 'shadow' | 'edge';
/** where the ink copies lie under the letters: a hard shadow, or a line all round for figures that stand on nothing */
const COATS: Record<Coat, readonly (readonly [number, number])[]> = {
	face: [[0, 0]],
	shadow: [[0, 1], [1, 0], [1, 1]],
	edge: [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, 1], [1, 1], [0, 2], [1, 2]],
};
/** a letter's place on the sheet: one dot in, its capitals' top five down (an accent stands up to four above them); the
 *  widest is 8, the lowest hangs two below the line */
const CELL = { width: 12, height: 17, across: 21, top: 5 };
let sheet: Map<string, Texture> | undefined;
const cel = (letter: string, coat: Coat) => {
	if (!sheet) {
		const letters = [...GLYPHS.keys()];
		const coats = Object.keys(COATS) as Coat[];
		const canvas = document.createElement('canvas');
		canvas.width = CELL.across * CELL.width;
		canvas.height = Math.ceil((letters.length * coats.length) / CELL.across) * CELL.height;
		const pen = canvas.getContext('2d')!;
		pen.fillStyle = '#fff';
		const places = letters.flatMap((name, i) => coats.map((kind, k) => ({ name, kind, at: i * coats.length + k })));
		const spot = (at: number) => ({ x: (at % CELL.across) * CELL.width, y: Math.floor(at / CELL.across) * CELL.height });
		for (const { name, kind, at } of places) {
			const { x, y } = spot(at);
			const { rows, up } = GLYPHS.get(name)!;
			rows.forEach((row, down) =>
				[...row].forEach((dot, over) => {
					if (dot === '1') for (const [dx, dy] of COATS[kind]) pen.fillRect(x + 1 + over + dx, y + CELL.top - up + down + dy, 1, 1);
				}),
			);
		}
		const { source } = Texture.from(canvas);
		source.scaleMode = 'nearest';
		sheet = new Map(
			places.map(({ name, kind, at }) => {
				const { x, y } = spot(at);
				return [name + kind, new Texture({ source, frame: new Rectangle(x, y, CELL.width - 1, CELL.height - 1) })];
			}),
		);
	}
	return sheet.get(letter + coat)!;
};

export type PixelLineStyle = {
	/** one dot of the board, in the parent's units */
	dot: number;
	/** how many of them one of the letters' has */
	size?: number;
	/** across: 0 begins at x, 0.5 is centred on it */
	anchor?: number;
	/** in the parent's units: the letters come down a dot at a time to stay within it */
	maxWidth?: number;
	fill?: number;
	shadow?: number;
	/** a line of ink all round, for figures that stand on nothing */
	edge?: boolean;
	/** centred by its ink: for a figure that stands still (one that counts would sway with every 1) */
	still?: boolean;
};

/** One line of letters, two sprites each, used again as it changes. The capitals stand centred on y, on whole dots. */
export class PixelLine extends Container {
	private readonly under = this.addChild(new Container());
	private readonly face = this.addChild(new Container());

	set(text: string, x: number, y: number, { dot, size: most = 1, anchor = 0.5, maxWidth = Infinity, fill = BONE, shadow = INK_DEEP, edge = false, still = false }: PixelLineStyle) {
		const letters = spell(text);
		const wide = dotsWide(text);
		const size = Math.max(1, Math.min(most, Math.floor(maxWidth / dot / wide)));
		// (a halfway place goes up and left: the shadow hangs out below and to the right)
		const snap = (value: number) => Math.ceil(value - 0.5 - 1e-6);
		const lean = still && letters?.length ? (GLYPHS.get(letters[0])!.left - GLYPHS.get(letters.at(-1)!)!.right) / 2 : 0;
		const squeeze = Math.min(1, maxWidth / dot / (wide * size));
		this.position.set(snap(x / dot - (wide * anchor + lean) * size * squeeze) * dot, snap(y / dot - (CAPS * size * squeeze) / 2) * dot);
		this.scale.set(squeeze);
		if (letters) this.spelled(letters, size * dot, edge ? 'edge' : 'shadow', fill, shadow);
		else this.typed(text, size * dot, edge ? 'edge' : 'shadow', fill, shadow);
	}

	private spelled(letters: string[], unit: number, coat: Coat, fill: number, ink: number) {
		for (const [layer, kind, colour] of [[this.under, coat, ink], [this.face, 'face', fill]] as const) {
			if (layer.children[0] instanceof Text) layer.removeChildren().forEach((child) => child.destroy());
			let pen = -1;
			letters.forEach((letter, i) => {
				const sprite = (layer.children[i] as Sprite | undefined) ?? layer.addChild(new Sprite());
				sprite.texture = cel(letter, kind);
				sprite.tint = colour;
				sprite.scale.set(unit);
				sprite.position.set(pen * unit, -CELL.top * unit);
				sprite.visible = true;
				pen += GLYPHS.get(letter)!.width + 1;
			});
			for (let i = letters.length; i < layer.children.length; i++) layer.children[i].visible = false;
		}
	}

	private typed(text: string, unit: number, coat: Coat, fill: number, ink: number) {
		for (const [layer, offsets, colour] of [[this.under, COATS[coat], ink], [this.face, COATS.face, fill]] as const) {
			if (!(layer.children[0] instanceof Text)) layer.removeChildren().forEach((child) => child.destroy());
			offsets.forEach(([dx, dy], i) => {
				const label = (layer.children[i] as Text | undefined) ?? layer.addChild(new Text({ anchor: { x: 0, y: 0.5 } }));
				label.text = text;
				label.style = { fontFamily: DISPLAY_FONT, fontSize: unit * EM, fill: colour };
				// (half a dot of its own before the first letter)
				label.position.set((dx - 0.5) * unit, (CAPS / 2 + dy - SINK) * unit);
			});
			while (layer.children.length > offsets.length) layer.children.at(-1)!.destroy();
		}
	}

	override destroy() {
		super.destroy({ children: true });
	}
}

/** a line that never changes, centred on 0, 0 */
export const pixelText = (text: string, dot: number, size: number, fill: number = BONE) => {
	const line = new PixelLine();
	line.set(text, 0, 0, { dot, size, fill });
	return line;
};

// ── the plates (hud/*.png): drawn at four texels to the dot, all with the same frame: four dots, eight with the rivets ─
export const PLATE_TEXELS = 4;
export const PLATE_CORNER = 8;
/** a plate cut to `width` × `height` dots round its middle, its frame unstretched */
export const pixelPlate = (texture: Texture, width: number, height: number, dot: number) => {
	const corner = PLATE_CORNER * PLATE_TEXELS;
	const plate = new NineSliceSprite({ texture, leftWidth: corner, topHeight: corner, rightWidth: corner, bottomHeight: corner });
	plate.width = width * PLATE_TEXELS;
	plate.height = height * PLATE_TEXELS;
	plate.scale.set(dot / PLATE_TEXELS);
	plate.position.set((-width * dot) / 2, (-height * dot) / 2);
	return plate;
};
