import * as PIXI from 'pixi.js';

/**
 * Phone memory (opt-in, default off: games that never call setTextureMemory behave exactly as before).
 *
 * 2026-12-06 Engine live test: Sumo Monkey crashed on an iPhone 12 (iOS 18.6.2) as soon as the rules opened.
 * Measured in WebKit at 390x844 @3x the game sat at ~1.35 GB before any panel opened, and the largest single
 * block was decoded images held twice: pixi keeps every loaded ImageBitmap after it has been copied to the GPU,
 * so each texture that has been on screen costs its pixels once in the web process and again as a GL texture.
 *
 * releaseUploadedImages: once a URL-loaded image has been on the GPU for a frame, close its ImageBitmap and
 *   keep a 1x1 stand-in as the resource. The GPU copy is all pixi draws from. Released sources are excluded
 *   from pixi's texture GC (a GC unload would need the pixels again), and if the GL context is ever restored
 *   every released image is fetched and decoded again from its URL and re-uploaded.
 * maxResolution: cap the renderer resolution (a 3x phone renders at 2x; desktops and 2x screens unchanged).
 *
 * Code that needs an image's pixels on the CPU (e.g. a palette pass drawing the image into a canvas) must check
 * isReleased(source) first and call rehydrate(source) when it is; see SumoMonkey artFinish.ts.
 */
type Options = { releaseUploadedImages: boolean; maxResolution: number };
const options: Options = { releaseUploadedImages: false, maxResolution: Number.POSITIVE_INFINITY };

export const setTextureMemory = (next: Partial<Options>) => Object.assign(options, next);
export const textureMemoryOptions = (): Readonly<Options> => options;

const IMAGE_URL = /\.(png|webp|jpe?g|avif)(?:[?#].*)?$/i;

let standIn: HTMLCanvasElement | null = null;
const placeholder = () => {
	if (!standIn) {
		standIn = document.createElement('canvas');
		standIn.width = standIn.height = 1;
	}
	return standIn;
};

const released = new Map<PIXI.TextureSource, string>();
const checked = new WeakSet<PIXI.TextureSource>();
// first sighting on the GPU: released on a later frame, so a WebGPU copy queued this frame has been taken
const sighted = new WeakMap<PIXI.TextureSource, number>();
const holdUntil = new WeakMap<PIXI.TextureSource, number>();
const inflight = new Map<PIXI.TextureSource, Promise<boolean>>();
let frame = 0;

export const isReleased = (source: PIXI.TextureSource) => released.has(source);
export const releasedStats = () => {
	let pixels = 0;
	for (const source of released.keys()) pixels += source.pixelWidth * source.pixelHeight;
	return { count: released.size, megabytes: Math.round((pixels * 4) / 1e6) };
};

const isBitmap = (resource: unknown): resource is ImageBitmap =>
	typeof ImageBitmap !== 'undefined' && resource instanceof ImageBitmap;

function consider(source: PIXI.TextureSource) {
	if (checked.has(source) || source.destroyed) return;
	const resource = source.resource;
	const url = source.label;
	if (!isBitmap(resource) || !url || url.startsWith('data:') || !IMAGE_URL.test(url)) {
		checked.add(source);
		return;
	}
	if ((holdUntil.get(source) ?? 0) > frame) return;
	const seen = sighted.get(source);
	if (seen === undefined || seen >= frame) {
		if (seen === undefined) sighted.set(source, frame);
		return;
	}
	checked.add(source);
	source.autoGarbageCollect = false;
	released.set(source, url);
	source.resource = placeholder();
	resource.close();
}

/** Decode a released image again from its URL. upload: also send it to the GPU (needed after a context loss). */
export function rehydrate(source: PIXI.TextureSource, { upload = false, holdFrames = 30 } = {}): Promise<boolean> {
	const url = released.get(source);
	if (!url) return Promise.resolve(!source.destroyed);
	const running = inflight.get(source);
	if (running) return running;
	const job = (async () => {
		try {
			const response = await fetch(url);
			if (!response.ok) throw new Error(`${response.status} ${url}`);
			const blob = await response.blob();
			// the same decode pixi's loadTextures uses
			const bitmap =
				source.alphaMode === 'premultiplied-alpha'
					? await createImageBitmap(blob, { premultiplyAlpha: 'none' })
					: await createImageBitmap(blob);
			if (source.destroyed || released.get(source) !== url) {
				bitmap.close();
				return false;
			}
			released.delete(source);
			checked.delete(source);
			sighted.delete(source);
			holdUntil.set(source, frame + holdFrames);
			source.resource = bitmap;
			if (upload) source.emit('update', source);
			return true;
		} catch (error) {
			console.error('[textureMemory] could not decode a released image again', url, error);
			return false;
		} finally {
			inflight.delete(source);
		}
	})();
	inflight.set(source, job);
	return job;
}

export function startTextureMemory(app: PIXI.Application) {
	if (!options.releaseUploadedImages) return;
	const renderer = app.renderer as PIXI.Renderer;
	const textureSystem = renderer.texture as unknown as { managedTextures: PIXI.TextureSource[] };
	renderer.runners.postrender.add({
		postrender: () => {
			frame += 1;
			const list = textureSystem.managedTextures;
			for (let i = 0; i < list.length; i++) consider(list[i]);
		},
	});
	// A restored GL context has lost every texture; the released ones have nothing left to upload from.
	renderer.runners.contextChange.add({
		contextChange: () => {
			const all = [...released.keys()];
			Promise.all(all.map((source) => rehydrate(source, { upload: true }))).then((done) => {
				if (done.some((ok) => !ok)) location.reload();
			});
		},
	});
	(globalThis as unknown as { __TEXTURE_MEMORY__: unknown }).__TEXTURE_MEMORY__ = { releasedStats, options };
}
