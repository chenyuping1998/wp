/**
 * What shines behind the board, in the scene's art px (512 x 300): the shop sign, the work lamp on the water tower, the
 * fires in the town, the searchlights, the lorry, the parachute flare, a shot, the sun. Background.svelte draws the
 * answer. Three places a light can be in:
 *
 *   sky    behind everything that stands on the roof (front_<scene>.png)
 *   surf   on those things: a shape of light multiplied by what they give back (albedo_<scene>.png)
 *   air    in front of them: the glow round a lamp, a beam
 *
 * The shapes are design/build_scene_lights.py's. Strengths move in steps, positions in whole px, as the drawings do.
 */
export type SceneName = 'Mg' | 'Fg' | 'Sfg' | 'Dawn';
export type Light = { in: 'sky' | 'surf' | 'air'; shape: string; x: number; y: number; tint: number; a: number };
/** a wedge of light from (x, y); `angle` in degrees, 0 = to the right, -90 = up */
export type Beam = { in: 'sky' | 'air'; x: number; y: number; angle: number; spread: number; length: number; tint: number; a: number };
/** a light that is over in a moment: a shot, a shell; `at` and `t` in seconds */
export type Flash = { x: number; y: number; tint: number; power: number; at: number };
export type SceneState = {
	/** s since the scene began */
	t: number;
	/** 0..1 through the music's beat */
	beat: number;
	/** the board pays: the lamps follow the beat */
	pays: boolean;
	/** flares on the board: red light from both sides */
	scatters: number;
	/** how far the sign is lit, 0..1 (its drawing says) */
	sign: number;
	/** the parachute flare's flame, when it is in the sky */
	flare: { x: number; y: number } | null;
	flashes: readonly Flash[];
};
/** the lamp's swing for Background.svelte to draw: drawing 0..6, 3 = plumb */
export type Lamp = { x: number; y: number; pose: number; lit: boolean };
export type SceneLight = { lights: Light[]; beams: Beam[]; lamp: Lamp | null };

const FLOOR = 262;
const LAMP_AT: Record<SceneName, { x: number; y: number } | null> = { Mg: { x: 76, y: 42 }, Fg: { x: 76, y: 42 }, Sfg: { x: 102, y: 43 }, Dawn: null };
const MOON = { x: 438, y: 101 };
const SUN = { x: 341, y: 166 };
const LENS = { x: 21, y: 50 };
const HEADLIGHTS = [{ x: 435, y: 213 }, { x: 460, y: 212 }];

const TAU = Math.PI * 2;
/** the same number for the same step, 0..1 */
const roll = (n: number, seed = 0) => {
	const v = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453;
	return v - Math.floor(v);
};
/** a fire: it changes its mind ten times a second, between a breath and a flare-up */
const fire = (t: number, seed: number) => {
	const n = Math.floor(t * 10);
	return 0.62 + 0.2 * Math.sin(t * 1.7 + seed) + 0.28 * (roll(n, seed) - 0.5) + (roll(Math.floor(t / 1.3), seed + 5) > 0.75 ? 0.16 : 0);
};

export const sceneLights = (scene: SceneName, s: SceneState): SceneLight => {
	const { t } = s;
	const lights: Light[] = [];
	const beams: Beam[] = [];
	const put = (where: Light['in'], shape: string, x: number, y: number, tint: number, a: number) => {
		const step = Math.round(Math.min(1, a) * 16) / 16;
		if (step > 0) lights.push({ in: where, shape, x: Math.round(x), y: Math.round(y), tint, a: step });
	};
	const beam = (b: Beam) => b.a > 0.02 && beams.push(b);
	/** what the music does to a lamp: nothing much until the board pays */
	const pulse = s.pays ? 0.72 + 0.28 * (1 - s.beat) ** 2 : 0.94 + 0.06 * (1 - s.beat) ** 2;

	// ── the work lamp: a gust takes it, and it swings itself out ──
	const hook = LAMP_AT[scene];
	let lamp: Lamp | null = null;
	if (hook) {
		const into = (t + 9) % 13;
		const swing = 3.4 * Math.exp(-into / 3.4) * Math.sin((into * TAU) / 1.9);
		const pose = Math.max(0, Math.min(6, 3 + Math.round(swing)));
		// its contact is as old as the tower
		const off = (t + 2) % 17;
		const lit = !(off < 0.07 || (off > 0.16 && off < 0.22));
		lamp = { ...hook, pose, lit };
		if (lit) {
			const dx = (pose - 3) * 2;
			const x = hook.x + dx * 1.4;
			const y = hook.y + 21;
			const a = pulse * (scene === 'Mg' ? 0.85 : 1);
			put('surf', 'glow110', x + dx * 2, y + 26, 0xff9a3c, 0.75 * a);
			put('surf', 'glow56', x + dx, y + 16, 0xffc870, 0.85 * a);
			put('surf', 'poolS', x + dx * 5, FLOOR - 18, 0xff9a3c, 0.6 * a);
			put('air', 'cone', x + dx / 2, y, 0xffb850, 0.3 * a);
			put('air', 'glow28', x, y, 0xffb850, 0.5 * a);
			put('air', 'glow12', x, y, 0xfff0b0, 0.9 * a);
		}
	}

	if (scene === 'Mg' && s.sign > 0) {
		// the shop sign: on the steel that carries it, the wall, the wet roof
		const a = s.sign * pulse;
		put('surf', 'glow190', 440, 104, 0xff2f8c, 0.7 * a);
		put('surf', 'glow110', 440, 78, 0xff4f9c, 0.8 * a);
		put('surf', 'pool', 444, FLOOR - 4, 0xff3f94, 0.75 * a);
		put('air', 'wet', 444, 238, 0xff3f94, 0.34 * a);
		put('air', 'glow110', 440, 74, 0xff2f8c, 0.34 * a);
	}

	if (scene === 'Fg' || scene === 'Sfg') {
		const big = scene === 'Sfg';
		// the town burns on both sides of the board
		const right = fire(t, 1) * (big ? 1 : 0.8);
		const left = fire(t, 2) * 0.8;
		put('sky', big ? 'glow110' : 'glow56', big ? 440 : 465, 176, 0xff6a1c, 0.62 * right);
		put('surf', big ? 'glow190' : 'glow110', big ? 440 : 465, 186, 0xff6a24, 0.8 * right);
		put('sky', 'glow56', 128, 174, 0xff6a1c, 0.5 * left);
		put('surf', 'glow56', 122, 186, 0xff6a24, 0.75 * left);

		if (big) {
			// the tower's searchlight looks over the board: along the sky, across the water tower, back again
			const angle = -11 + 10 * Math.sin((t * TAU) / 11);
			for (const [spread, a] of [[10, 0.1], [6, 0.13], [2.6, 0.16]] as const) beam({ in: 'air', ...LENS, angle, spread, length: 560, tint: 0xffe9a8, a });
			const hit = LENS.y + Math.tan((angle * Math.PI) / 180) * 62;
			put('surf', 'glow56', 83, hit, 0xfff0c0, 0.9);
			put('air', 'glow56', LENS.x, LENS.y, 0xffd870, 0.42);
			put('air', 'glow28', LENS.x, LENS.y, 0xfff4c8, 0.7);
			// the lorry's headlights, one of them loose
			HEADLIGHTS.forEach((h, i) => {
				const a = i === 1 && roll(Math.floor(t * 12), 9) > 0.93 ? 0.35 : 1;
				put('air', 'glow28', h.x, h.y, 0xffd870, 0.55 * a);
				put('air', 'glow12', h.x, h.y, 0xfff8dc, 0.9 * a);
			});
			put('surf', 'pool', 428, 256, 0xffe0a0, 0.5);
			put('surf', 'glow56', 412, 232, 0xffe0a0, 0.4);
			// guns far off: two thumps of light on the horizon, left and right in turn
			const n = Math.floor(t / 6.5);
			const into = t - n * 6.5 - 2 * roll(n, 3);
			const thump = Math.max(0, 1 - into / 0.3) * (into >= 0 ? 1 : 0) + Math.max(0, 1 - (into - 0.38) / 0.45) * (into >= 0.38 ? 0.7 : 0);
			if (thump > 0) {
				const x = n % 2 ? 486 : 132;
				put('sky', 'glow190', x, 168, 0xffc890, 0.7 * thump);
				put('surf', 'glow110', x, 150, 0xffd8a8, 0.6 * thump);
			}
		} else {
			// the moon breathes as the cloud goes over; its light is on the steel in front of it
			put('sky', 'glow110', MOON.x, MOON.y, 0x6f86ff, 0.4 + 0.12 * Math.sin((t * TAU) / 9));
			put('surf', 'glow110', MOON.x, MOON.y, 0xa8bcff, 0.4);
			// searchlights over the town
			for (const [x, period, phase, tint] of [[176, 15, 0, 0x9fb4ff], [392, 19, 2.2, 0xb8a8ff]] as const) {
				const angle = -90 + 34 * Math.sin((t * TAU) / period + phase);
				for (const [spread, a] of [[9, 0.11], [5, 0.13], [2, 0.16]] as const) beam({ in: 'sky', x, y: 190, angle, spread, length: 300, tint, a });
			}
		}
		if (s.flare) {
			// it burns unevenly, and everything under it turns red
			const { x, y } = s.flare;
			const a = 0.84 + 0.16 * roll(Math.floor(t * 14), 4);
			const near = Math.max(0, Math.min(1, y / 190));
			put('sky', 'glow110', x, y, 0xff4a30, 0.6 * a);
			put('surf', 'glow190', x, y, 0xff3c28, 1 * a);
			put('surf', 'glow110', x, y, 0xff7a50, 0.7 * a);
			put('surf', 'pool', x, FLOOR, 0xff3c28, (0.3 + 0.6 * near) * a);
			put('air', 'wet', x, 240, 0xff4a30, 0.4 * near * a);
			put('air', 'glow56', x, y, 0xff5a38, 0.5 * a);
			put('air', 'glow12', x, y, 0xffe8b0, 0.9 * a);
		}
	}

	if (scene === 'Dawn') {
		// the sun's rays turn slowly behind the steel
		const a = 0.85 + 0.15 * Math.sin((t * TAU) / 7);
		for (let i = 0; i < 11; i++) {
			const angle = -180 + ((i * 36 + t * 2.2) % 396) - 18;
			if (angle > 8 || angle < -188) continue;
			beam({ in: 'sky', ...SUN, angle, spread: 11, length: 480, tint: 0xffe07a, a: 0.15 * a });
			beam({ in: 'sky', ...SUN, angle, spread: 6, length: 480, tint: 0xffe07a, a: 0.15 * a });
		}
		put('sky', 'glow110', SUN.x, SUN.y, 0xffd060, 0.6 * a);
		put('surf', 'glow190', SUN.x + 30, SUN.y, 0xffb040, 0.65 * a);
		put('surf', 'glow190', 116, 130, 0xffb040, 0.4 * a);
		put('surf', 'pool', SUN.x + 60, FLOOR, 0xffc860, 0.6 * a);
	}

	if (s.scatters > 0) {
		const a = Math.min(3, s.scatters) * 0.24 * (0.86 + 0.14 * roll(Math.floor(t * 12), 6));
		for (const x of [56, 458]) {
			put('surf', 'glow190', x, 120, 0xff3420, a);
			put('surf', 'pool', x, FLOOR, 0xff3420, a);
		}
	}

	for (const f of s.flashes) {
		const into = t - f.at;
		if (into < 0) continue;
		const a = f.power * (into < 0.05 ? 1 : Math.max(0, 1 - (into - 0.05) / 0.26) ** 2);
		put('surf', 'glow190', f.x, f.y, f.tint, a);
		put('surf', 'glow110', f.x, f.y, 0xfff0d0, 0.7 * a);
		put('surf', 'pool', f.x, FLOOR, f.tint, 0.8 * a);
		put('air', 'glow56', f.x, f.y, f.tint, 0.5 * a);
	}
	return { lights, beams, lamp };
};
/** s after which a flash is over */
export const FLASH_SECONDS = 0.35;

export type Cloud = { shape: string; x: number; y: number };
/** banks of cloud going over, a whole px at a time. High up only: lower down the sky is orange and a violet bank in the gap beside the board reads as a stain */
const BANKS = [
	{ i: 2, y: 26, speed: 5, from: 40 },
	{ i: 0, y: 41, speed: 7.5, from: 300 },
	{ i: 1, y: 18, speed: 4, from: 470 },
] as const;
const SKY_OF: Record<SceneName, string> = { Mg: 'Mg', Fg: 'Night', Sfg: 'Night', Dawn: 'Dawn' };
export const sceneClouds = (scene: SceneName, t: number): Cloud[] =>
	BANKS.map((b) => ({ shape: `cloud${SKY_OF[scene]}${b.i}`, x: Math.floor((b.from + t * b.speed) % 672) - 80, y: b.y }));

/** three crows cross the sky by day, a few wing beats and a glide */
export const sceneCrows = (scene: SceneName, t: number): Cloud[] => {
	if (scene === 'Fg' || scene === 'Sfg') return [];
	const into = (t + 10) % 16;
	const x = -30 + into * 52;
	if (x > 580) return [];
	return [[0, 30, 0], [-26, 21, 0.21], [-41, 38, 0.43]].map(([dx, y, late]) => {
		const wing = (into + late) % 1.3;
		return { shape: `crow${wing < 0.72 ? Math.floor(wing / 0.09) % 4 : 1}`, x: Math.round(x + dx), y: Math.round(y + 2 * Math.sin((into + late) * 2.4)) };
	});
};
