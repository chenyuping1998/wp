import liteTextures from './liteTextureMap.json';

const device = typeof location === 'undefined' ? null : new URLSearchParams(location.search).get('device');

export const isHandheld = device === 'mobile' || device === 'tablet' || (
	typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches &&
	Math.min(window.screen.width, window.screen.height) <= 1024
);

const texturePaths: Record<string, string> = liteTextures;

export function handheldTexture(url: string): string {
	if (!isHandheld) return url;
	const start = url.lastIndexOf('assets/');
	if (start < 0) return url;
	const pathStart = start + 'assets/'.length;
	const litePath = texturePaths[url.slice(pathStart)];
	return litePath ? url.slice(0, pathStart) + litePath : url;
}
