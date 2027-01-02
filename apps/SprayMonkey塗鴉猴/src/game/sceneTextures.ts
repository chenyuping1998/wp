import { Assets, type Texture } from 'pixi.js';

const RELEASE_MS = 4000;
type Entry = {
	texture: Promise<Texture>;
	holds: number;
	timer?: ReturnType<typeof setTimeout>;
};
const entries = new Map<string, Entry>();
const unloading = new Map<string, Promise<void>>();

export function holdSceneTextures(prefix: string) {
	const held = new Map<string, Entry>();
	return {
		load(file: string) {
			const url = prefix + file;
			const previous = held.get(url);
			if (previous) return previous.texture;
			let entry = entries.get(url);
			if (!entry) {
				const texture = (unloading.get(url) ?? Promise.resolve()).then(() => Assets.load<Texture>(url));
				entry = { texture, holds: 0 };
				entries.set(url, entry);
			}
			clearTimeout(entry.timer);
			entry.holds++;
			held.set(url, entry);
			return entry.texture;
		},
		release() {
			for (const [url, entry] of held) {
				if (--entry.holds > 0) continue;
				// FadeContainer can briefly unmount the scene and immediately remount it.
				entry.timer = setTimeout(() => {
					if (entry.holds > 0) return;
					entries.delete(url);
					const done = entry.texture.then(() => Assets.unload(url)).catch(() => {});
					unloading.set(url, done);
					void done.then(() => {
						if (unloading.get(url) === done) unloading.delete(url);
					});
				}, RELEASE_MS);
			}
			held.clear();
		},
	};
}
