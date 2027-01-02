/** Written by design/build_pig_fx.mjs: drawings and running time of each effect (textures bhFx_<name><n>, anchored on its point) */
export const PIG_FX = {
	puff: { frames: 16, seconds: 0.98 },
	thud: { frames: 14, seconds: 0.65 },
	hay: { frames: 20, seconds: 1.2 },
	rubble: { frames: 16, seconds: 0.57 },
	twister: { frames: 24, seconds: 1.9 },
	confetti: { frames: 30, seconds: 2.4 },
	chip: { frames: 11, seconds: 0.34 }
} as const;
export type PigFx = keyof typeof PIG_FX;
