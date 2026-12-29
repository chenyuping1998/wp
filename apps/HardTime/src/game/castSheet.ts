import { Assets, Rectangle, Texture } from 'pixi.js';

type SheetFrames = { frames: Record<string, { frame: { x: number; y: number; w: number; h: number } }> };

const sheets = new Map<string, Promise<Record<string, Texture>>>();

export const fetchJson = async <T>(url: string): Promise<T> => {
	const response = await fetch(url);
	if (!response.ok) throw new Error(`Unable to load Spine cast: ${response.status}`);
	return response.json() as Promise<T>;
};

/**
 * One v7 figure's pictures (2026-12-22): picture name -> texture cut from his
 * sheet. Kept for the session, so coming back from the warden's free games
 * neither fetches nor uploads the sheet again. A failed load is forgotten, so
 * the next mount tries once more.
 */
export const loadCastSheet = ({ frames, image }: { frames: string; image: string }) => {
	let pending = sheets.get(image);
	if (!pending) {
		pending = Promise.all([Assets.load<Texture>(image), fetchJson<SheetFrames>(frames)]).then(([page, sheet]) =>
			Object.fromEntries(
				Object.entries(sheet.frames).map(([name, { frame: f }]) => [
					name,
					new Texture({ source: page.source, frame: new Rectangle(f.x, f.y, f.w, f.h) }),
				]),
			),
		);
		pending.catch(() => sheets.delete(image));
		sheets.set(image, pending);
	}
	return pending;
};
