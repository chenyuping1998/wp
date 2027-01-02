/** Written by design/build_mecha_fx.mjs: drawings and running time of each effect (textures msFx_<name><n>, anchored on its point) */
export const MECH_FX = {
	step: { frames: 12, seconds: 0.5 },
	land: { frames: 14, seconds: 0.65 },
	spark: { frames: 11, seconds: 0.34 },
	zap: { frames: 12, seconds: 0.48 },
	gather: { frames: 18, seconds: 1.33 },
	burst: { frames: 12, seconds: 0.49 },
	clap: { frames: 14, seconds: 0.57 },
	slam: { frames: 22, seconds: 1.7 },
	steam: { frames: 14, seconds: 1.07 },
	grind: { frames: 12, seconds: 0.41 },
	quake: { frames: 20, seconds: 1.45 },
	shell: { frames: 16, seconds: 0.99 },
	jet: { frames: 10, seconds: 0.45 },
	gull: { frames: 12, seconds: 0.8 },
	pillar: { frames: 30, seconds: 2.41 },
	flare: { frames: 40, seconds: 2.4 },
	rocketGold: { frames: 24, seconds: 1.13 },
	rocketTeal: { frames: 24, seconds: 1.13 },
	blast: { frames: 24, seconds: 2.18 }
} as const;
export type MechFx = keyof typeof MECH_FX;
