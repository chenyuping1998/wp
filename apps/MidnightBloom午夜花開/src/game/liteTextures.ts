import lite from './liteTextureMap';

/**
 * Phones and tablets load the half-size texture set (2026-12-19).
 *
 * Engine review, iPhone 12 (iOS 18.7.8): "intermittent crashes when changing the bet
 * amount, opening Game Info, and during gameplay, with no consistent trigger". iOS
 * kills a tab that outgrows its memory, and the full art set decodes to ~508 MB —
 * whatever allocates next (a bet change, the rules page) tips it over. That is why
 * the trigger looked random.
 *
 * design/build_lite_textures.py writes `<name>@0.5x.webp` copies (0.75 for
 * backdrops) and `<atlas>.lite.atlas` files and lists them in liteTextureMap.ts.
 * The `@0.5x` suffix makes pixi give the texture resolution 0.5, so it still reports
 * the original width/height and nothing that sizes, cuts or maps it changes.
 * Desktop keeps the full set. Guarded by design/check_memory_budget.mjs.
 */
const MAP: Record<string, string> = lite;

const isHandheld = (): boolean => {
	if (typeof window === 'undefined') return false;
	const device = new URLSearchParams(window.location.search).get('device');
	if (device === 'mobile' || device === 'tablet') return true;
	if (device === 'desktop') return false;
	// no param: a touch-first device with a phone/tablet-sized screen
	const coarse = window.matchMedia?.('(pointer: coarse)').matches ?? false;
	return coarse && Math.min(window.screen.width, window.screen.height) <= 1024;
};

export const USE_LITE_TEXTURES = isHandheld();

const swap = (url: string): string => {
	const i = url.lastIndexOf('/assets/');
	if (i < 0) return url;
	const rel = url.slice(i + '/assets/'.length);
	const to = MAP[rel];
	return to ? url.slice(0, i + '/assets/'.length) + to : url;
};

type Src = string | { atlas: string; skeleton: string; scale?: number };

export const liteForHandhelds = <T extends Record<string, { src: Src }>>(assets: T): T => {
	if (!USE_LITE_TEXTURES) return assets;
	const out: Record<string, unknown> = {};
	for (const [key, asset] of Object.entries(assets)) {
		const src = asset.src;
		out[key] =
			typeof src === 'string'
				? { ...asset, src: swap(src) }
				: { ...asset, src: { ...src, atlas: swap(src.atlas) } };
	}
	return out as T;
};

/** The same swap for an HTML <img> path under static/assets (rules page, feature menu art). */
export const liteUrl = (url: string): string => (USE_LITE_TEXTURES ? swap(url) : url);
