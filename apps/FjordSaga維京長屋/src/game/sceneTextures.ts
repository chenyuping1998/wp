import { Assets, type Texture } from 'pixi.js';

/**
 * Shared, reference-counted texture loading for the backdrop scenes (2026-12-19).
 *
 * The first iPhone 12 fix let each SceneLife call Assets.unload on its own URLs when it
 * unmounted. Engine then got a BLACK SCREEN on opening: FadeContainer mounts its child,
 * snaps its alpha to 0 (unmounting it) and fades back in (mounting it again), so the base
 * scene is torn down and rebuilt in the same moment. pixi's Loader.unload waits for an
 * in-flight load and then destroys the texture — the very texture the rebuilt scene got
 * from the same load promise. The scene then drew destroyed textures.
 *
 * Here a URL is only unloaded when nothing has held it for RELEASE_MS: a remount inside
 * that window keeps the texture, and an unload never races a load that is still wanted.
 */
const RELEASE_MS = 4000;
const holds = new Map<string, number>();
const pending = new Map<string, ReturnType<typeof setTimeout>>();

/** load a texture and hold it until `release` */
export const acquire = (url: string): Promise<Texture> => {
	holds.set(url, (holds.get(url) ?? 0) + 1);
	const t = pending.get(url);
	if (t !== undefined) {
		clearTimeout(t);
		pending.delete(url);
	}
	return Assets.load<Texture>(url);
};

/** drop one hold on each URL; a URL nobody holds for RELEASE_MS is unloaded */
export const release = (urls: Iterable<string>) => {
	for (const url of urls) {
		const n = (holds.get(url) ?? 0) - 1;
		if (n > 0) {
			holds.set(url, n);
			continue;
		}
		holds.delete(url);
		if (pending.has(url)) continue;
		pending.set(
			url,
			setTimeout(() => {
				pending.delete(url);
				if (holds.has(url)) return;
				void Assets.unload(url).catch(() => {});
			}, RELEASE_MS),
		);
	}
};
