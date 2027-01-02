/** Written by design/build_caper_fx.mjs: drawings and running time of each effect (textures phCf_<name><n>, anchored on its point) */
export const CAPER_FX = {
	hack: { frames: 11, seconds: 0.33 },
	clash: { frames: 14, seconds: 0.6 },
	boom: { frames: 26, seconds: 0.9 },
	bang: { frames: 18, seconds: 0.58 },
	coins: { frames: 18, seconds: 0.73 },
	shards: { frames: 14, seconds: 0.56 },
	puff: { frames: 16, seconds: 0.55 },
} as const;
export type CaperFx = keyof typeof CAPER_FX;
