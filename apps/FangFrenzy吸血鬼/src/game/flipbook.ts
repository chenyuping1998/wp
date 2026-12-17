// Sprite sequences rendered in Blender (wp/tools/blender-fx). Frame layout of each atlas; see packed/life.json.
import { Rectangle, Texture } from 'pixi.js';

export type Flipbook = { frames: number; cols: number; w: number; h: number; fps: number };
export const FLIPBOOKS = {
	scarab: { frames: 24, cols: 6, w: 192, h: 192, fps: 24 },
	fish: { frames: 24, cols: 6, w: 224, h: 128, fps: 24 },
	jelly: { frames: 32, cols: 8, w: 160, h: 256, fps: 20 },
	moth: { frames: 12, cols: 4, w: 128, h: 128, fps: 30 },
	sheen: { frames: 24, cols: 6, w: 256, h: 256, fps: 40 },
	dust: { frames: 20, cols: 5, w: 384, h: 192, fps: 30 },
	winBloom: { frames: 18, cols: 6, w: 256, h: 256, fps: 30 },
	winAmountFlare: { frames: 18, cols: 3, w: 512, h: 128, fps: 30 },
} as const satisfies Record<string, Flipbook>;

/** One Texture per frame, all sharing the atlas source. Destroy them with destroy(false) when done. */
export function cutFrames(atlas: Texture | undefined, book: Flipbook): Texture[] {
	if (!atlas) return [];
	return Array.from({ length: book.frames }, (_, i) =>
		new Texture({ source: atlas.source, frame: new Rectangle((i % book.cols) * book.w, Math.floor(i / book.cols) * book.h, book.w, book.h) }));
}
