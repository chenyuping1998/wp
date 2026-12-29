import { Texture, type TextureSource } from 'pixi.js';
import { isReleased, rehydrate } from 'pixi-svelte';

// Approved 2026-11-30 ivory/ink hierarchy. The same transform is applied to
// resting symbols and every drawn frame; alpha and the drawing remain intact.
export const ART_FINISH = {
	low: 0.8,
	high: 1.06,
	frame: 1.08,
	objects: 0.65,
	wells: 0.8,
} as const;

export type ArtRole = keyof typeof ART_FINISH;

export const symbolArtRole = (name = ''): ArtRole => /^L[1-5]$/.test(name) ? 'low' : 'high';

const paper = [239, 234, 220];
const sources = new WeakMap<TextureSource, Map<number, TextureSource>>();
const textures = new WeakMap<Texture, Map<number, Texture>>();
const originals = new WeakMap<Texture, Texture>();

// Cache the palette on the loaded texture, outside the board's live stencil
// mask. Per-symbol offscreen filters in Pixi 8.8.1 retained the departing FS
// card in their render targets. This keeps the same RGB transform without
// involving the filter/clip stack. Never change alpha, trim, UVs or geometry.
export function finishTexture(input: Texture, gain: number): Texture {
	const original = originals.get(input) ?? input;
	if (original === Texture.EMPTY || !original.source.resource) return original;
	let byGain = textures.get(original);
	if (!byGain) textures.set(original, byGain = new Map());
	const existing = byGain.get(gain);
	if (existing) return existing;
	let sourceGains = sources.get(original.source);
	if (!sourceGains) sources.set(original.source, sourceGains = new Map());
	let source = sourceGains.get(gain);
	// 12-06 phone memory: an image already shown elsewhere may have had its CPU pixels released after upload
	// (pixi-svelte textureMemory). Draw it unfinished for the frames it takes to decode it again; InkFinish
	// asks again every tick and the finished copy replaces it as soon as the pixels are back.
	if (!source && isReleased(original.source)) {
		void rehydrate(original.source);
		return original;
	}
	if (!source) {
		const canvas = document.createElement('canvas');
		canvas.width = original.source.pixelWidth;
		canvas.height = original.source.pixelHeight;
		const ctx = canvas.getContext('2d', { willReadFrequently: true });
		if (!ctx) throw new Error('Cannot prepare the ink palette');
		ctx.drawImage(original.source.resource as CanvasImageSource, 0, 0, canvas.width, canvas.height);
		const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
		for (let i = 0; i < pixels.data.length; i += 4) {
			if (!pixels.data[i + 3]) continue;
			for (let c = 0; c < 3; c++) pixels.data[i + c] = Math.round(paper[c] + gain * (pixels.data[i + c] - paper[c]));
		}
		ctx.putImageData(pixels, 0, 0);
		source = Texture.from(canvas).source;
		source.resolution = original.source.resolution;
		source.scaleMode = original.source.scaleMode;
		sourceGains.set(gain, source);
	}
	const result = new Texture({ source, frame: original.frame.clone(), orig: original.orig.clone(),
		trim: original.trim?.clone(), rotate: original.rotate, defaultAnchor: original.defaultAnchor });
	byGain.set(gain, result);
	originals.set(result, original);
	return result;
}
