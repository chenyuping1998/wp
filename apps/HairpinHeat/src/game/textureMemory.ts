import * as PIXI from 'pixi.js';

/**
 * Phone memory for Hairpin Heat (house-rules G10, preflight B16), app-local.
 *
 * A copy of wp-banandit/packages/pixi-svelte/src/lib/textureMemory.ts (Sumo Monkey front v51, 2026-12-06: the game
 * crashed on an iPhone 12 as soon as the rules opened). wp-bounty's pixi-svelte does not have it, and that package is
 * shared with Bounty Blade, which is live and hands-off, so Hairpin starts it from its own component
 * (components/EnableTextureMemory.svelte) instead of InitialiseApplication.
 *
 * 2026-12-07 measured in WebKit at 390x844 @3x (phone_memory_probe.py, after a forced JS GC): Hairpin v12 1,202 MB idle /
 * 1,400 rules, the 12-07 build 1,256 / 1,426, against a budget of 1,150 / 1,250 (Sumo v50, which crashed: 1,357 /
 * 1,452).
 *
 * releaseUploadedImages: once a URL-loaded image has been on the GPU for a frame, close its ImageBitmap and keep a
 *   1x1 stand-in as the resource. The GPU copy is all pixi draws from. Released sources are excluded from pixi's
 *   texture GC (a GC unload would need the pixels again), and if the GL context is ever restored every released
 *   image is fetched and decoded again from its URL and re-uploaded.
 * maxResolution: cap the renderer resolution (a 3x phone renders at 2x; desktops and 2x screens unchanged). Applied
 *   after init here (renderer.resolution), since InitialiseApplication is the shared package's.
 *
 * Nothing in Hairpin or the packages it uses reads an image's pixels on the CPU (no drawImage / getImageData /
 * source.resource, checked 12-07). Code that ever does must check isReleased(source) first and rehydrate(source).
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
	const renderer = app.renderer as PIXI.Renderer;
	if (renderer.resolution > options.maxResolution) renderer.resolution = options.maxResolution;
	if (!options.releaseUploadedImages) return;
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
