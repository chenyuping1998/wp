/**
 * The interface's own art (12-26, design/build_ui_kit.py): plates that are cut to any size on the dot grid, corners as they
 * are, edges and face repeated and never stretched; and the icons beside them, `ui_<name>` in the kit's atlas.
 * Plate.svelte puts a plate up in pixi; the menus take the same files as border-images (pixelFrames.ts).
 */
import { Texture } from 'pixi.js';
import { KIT_PLATES } from './kitPlates';

export type PlateName = keyof typeof KIT_PLATES;

/** the pieces a side is made of: the first corner, the middle over and over, the last corner */
const spans = (art: number, corner: number, size: number) => {
	const first = Math.min(corner, Math.ceil(size / 2));
	const last = Math.min(corner, size - first);
	const middle = Math.max(1, art - 2 * corner);
	const out = [{ from: 0, to: 0, length: first }];
	for (let to = first; to < size - last; to += middle) out.push({ from: corner, to, length: Math.min(middle, size - last - to) });
	if (last) out.push({ from: art - last, to: size - last, length: last });
	return out;
};

/** a plate `width` x `height` dots large as a texture of its own, a texel to the dot; whoever asks for it destroys it */
export const cutPlate = (art: Texture, name: PlateName, width: number, height: number) => {
	const canvas = document.createElement('canvas');
	canvas.width = width;
	canvas.height = height;
	const pen = canvas.getContext('2d')!;
	const [across, down] = KIT_PLATES[name];
	const image = art.source.resource as CanvasImageSource;
	for (const column of spans(art.frame.width, across, width))
		for (const row of spans(art.frame.height, down, height))
			pen.drawImage(image, art.frame.x + column.from, art.frame.y + row.from, column.length, row.length, column.to, row.to, column.length, row.length);
	const texture = Texture.from(canvas, true);
	texture.source.scaleMode = 'nearest';
	return texture;
};
