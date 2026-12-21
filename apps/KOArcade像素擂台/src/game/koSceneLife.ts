/**
 * KO Arcade backdrop life placement (12-18, 美術需求單 §6-3), in plate pixels of the 512×300 landscape and
 * 292×512 portrait plates (sprites/koArcade/scene). Played by components/KoSceneLife.svelte.
 * Only the side bands: the board covers the middle of every plate.
 * Where the portrait plate already has an object painted in (the MG lantern string, the FG lamps and crowd)
 * nothing is laid over it: a second copy would double.
 */
export type KoObj = {
	key: string;
	x: number;
	y: number;
	/** 0 = hangs from its top edge, 0.5 = centre, 1 = stands on its bottom edge */
	anchorY: number;
	fps: number;
	/** ping-pong swing (lanterns, lamps) */
	swing?: boolean;
	/** a one-shot every N s, resting on drawing 1 in between (the cat's stretch) */
	every?: number;
	phase?: number;
	flip?: boolean;
};
export type KoLife = {
	objects: KoObj[];
	neonOff?: string;
	/** 12-19: the cat's walk along the tower rim, feet at y, between x0 and x1 (plate px) */
	cat?: { x0: number; x1: number; y: number };
	/** 12-19: the neon (and the tower / puddles it lights) shimmers and changes colour: A dim, B, B dim, C, C dim */
	neonCycle?: string;
	plane?: { from: readonly number[]; to: readonly number[]; every: number };
	flashes?: readonly (readonly number[])[];
	rain?: readonly (readonly number[])[];
	rainCount?: number;
	lightning?: number;
};

export const KO_SCENE: Record<'mg' | 'fg' | 'sfg', { land: KoLife; port: KoLife }> = {
	// night-market rooftop
	mg: {
		land: {
			objects: [
				// lantern string under the stall awning (left): 12-19 rope fixed, each lantern sways on its own
				// (design/cels/build_ko_lantern_sway.py, 8 drawings looped)
				{ key: 'koObjLanterns', x: 54, y: 163, anchorY: 0, fps: 4 },
			],
			// 12-19: the cat walks the water tower's roof rim (KoSceneLife cat actor)
			cat: { x0: 420, x1: 488, y: 76 },
			neonOff: 'koSceneMgNeonOffFar',
			neonCycle: 'koSceneMgNeonCycleFar',
			plane: { from: [372, 46], to: [520, 30], every: 23 },
		},
		port: {
			objects: [],
			cat: { x0: 228, x1: 274, y: 57 },
			neonOff: 'koSceneMgNeonOffPort',
			neonCycle: 'koSceneMgNeonCyclePort',
			plane: { from: [150, 30], to: [300, 18], every: 23 },
		},
	},
	// underground ring
	fg: {
		land: {
			objects: [
				// the caged lamps hang where the plate's own were erased (build_ko_batch3_cels.py FG_LAMP_BODY)
				{ key: 'koObjLamp', x: 91, y: -2, anchorY: 0, fps: 1.6, swing: true },
				{ key: 'koObjLamp', x: 422, y: -2, anchorY: 0, fps: 1.6, swing: true, phase: 2 },
				// a cheering group in front of each fence, out of step with each other
				{ key: 'koObjCrowdA', x: 60, y: 226, anchorY: 1, fps: 7, every: 6, phase: 0 },
				{ key: 'koObjCrowdB', x: 452, y: 226, anchorY: 1, fps: 7, every: 7, phase: 3.5 },
			],
			flashes: [[0, 80, 150, 50], [360, 80, 152, 50]],
		},
		port: {
			objects: [],
			flashes: [[0, 95, 80, 50], [212, 95, 80, 50]],
		},
	},
	// storm rooftop
	sfg: {
		land: {
			objects: [{ key: 'koObjBeacon', x: 162, y: 122, anchorY: 0.5, fps: 5 }],
			rain: [[0, 0, 150, 300], [362, 0, 150, 300]],
			rainCount: 36,
			lightning: 11,
		},
		port: {
			objects: [{ key: 'koObjBeacon', x: 25, y: 162, anchorY: 0.5, fps: 5 }],
			rain: [[0, 0, 70, 512], [222, 0, 70, 512]],
			rainCount: 26,
			lightning: 11,
		},
	},
};
