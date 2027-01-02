import { MECH_FX, type MechFx } from './mechFx';

/**
 * The small things a symbol throws while it acts: bolts, sparks, oil, steam, and the dust of a reel stop.
 * Plain pixel pictures on the art grid, thrown on fixed arcs (no random: a replay looks the same). Art px and ms.
 */
type Shape = { rows: readonly string[]; ink: Record<string, number> };
const SHAPES: Record<string, Shape> = {
	bolt: { rows: ['aAa', '.s.', '.s.'], ink: { a: 0xb9c1bf, A: 0xfdfdfd, s: 0x8b8f94 } },
	nut: { rows: ['.a.', 'a.a', '.a.'], ink: { a: 0xb9c1bf } },
	spark: { rows: ['ow', 'wo'], ink: { o: 0xfd8a18, w: 0xfde5c4 } },
	hot: { rows: ['w'], ink: { w: 0xfcad13 } },
	oil: { rows: ['.k', 'kk', 'kh'], ink: { k: 0xde860d, h: 0xfde5c4 } },
	steam: { rows: ['.ss.', 'ssss', '.ss.'], ink: { s: 0xfde5c4 } },
	wave: { rows: ['g.', '.g', '.g', 'g.'], ink: { g: 0x5ac2c5 } },
	waveL: { rows: ['.g', 'g.', 'g.', '.g'], ink: { g: 0x5ac2c5 } },
	flame: { rows: ['yo', 'oo'], ink: { o: 0xfb6538, y: 0xfcad13 } },
	charge: { rows: ['.p', 'pw'], ink: { p: 0xff94d4, w: 0xfdfdfd } },
	dust: { rows: ['dd', 'dd'], ink: { d: 0xa99076 } },
	speck: { rows: ['d'], ink: { d: 0xf0cca2 } },
};

/** [shape, start ms, life ms, x, y, vx, vy per 100 ms, gravity per (100 ms)²] */
type Bit = readonly [string, number, number, number, number, number, number, number];

const fan = (shape: string, t: number, life: number, x: number, y: number, n: number, speed: number, lift: number, g = 1.6, gap = 0): Bit[] =>
	Array.from({ length: n }, (_, i) => {
		const k = n === 1 ? 0 : (i / (n - 1)) * 2 - 1;
		return [shape, t + i * gap, life - (i % 3) * 40, x, y, k * speed, -lift * (1 - 0.35 * Math.abs(k)) - (i % 2), g] as const;
	});

/** rings going out from (x, y) to both sides */
const waves = (t: number, x: number, y: number): Bit[] => [['wave', t, 220, x + 4, y, 5, -1, 0], ['waveL', t, 220, x - 4, y, -5, -1, 0]];
/** the dust of an object coming down, `t` ms into its act */
const dust = (t: number, far = 1): Bit[] => [
	['dust', t, 250, -12, 16, -6 * far, -2 * far, 0.5], ['dust', t, 250, 11, 16, 6 * far, -2 * far, 0.5],
	['speck', t, 300, -15, 15, -8 * far, -3.4 * far, 0.9], ['speck', t, 300, 15, 15, 8 * far, -3.4 * far, 0.9],
];
// Times follow design/cels/mecha_symbol_motion.py: a win's hits are on 253, 507, 760, 1013 and it comes down on 1267;
// a stop comes down on 760.
const HITS = [253, 507, 760];
const HOME = dust(1267, 1.3);
const WIN: Record<string, readonly Bit[]> = {
	H1: [...fan('steam', 1267, 320, 0, -6, 3, 5, 3, -0.3, 30), ...HOME],
	H2: [...fan('spark', 253, 320, 28, -3, 6, 6, 5, 1.6, 30), ...fan('spark', 640, 340, 29, -3, 8, 7, 5, 1.6, 30), ...HOME],
	H3: [...fan('spark', 560, 300, 0, -8, 6, 9, 5, 1.2), ...fan('spark', 887, 300, 0, -8, 6, 9, 5, 1.2), ...HOME],
	H4: [...HITS.flatMap((t) => waves(t, -11, -22)), ...HOME],
	H5: [...HITS.flatMap((t) => fan('oil', t + 20, 400, 19, -16, 3, 4, 5, 1.8, 25)), ...HOME],
	S: [...HITS.flatMap((t) => fan('spark', t, 340, 0, -2, 6, 8, 5, 1.2, 10)), ...HOME],
	L1: [...[300, 507, 760, 950].flatMap((t) => fan('hot', t, 300, 17, 3, 4, 4, 5, 1.6, 20)), ...HOME],
	L2: [...fan('bolt', 253, 420, 0, -20, 2, 5, 6, 1.8, 30), ...HOME],
	L3: [...HITS.flatMap((t) => fan('hot', t, 240, 14, -14, 4, 5, 3, 1.4)), ...fan('nut', 890, 420, 13, -14, 2, 6, 5, 1.8, 40), ...HOME],
	L4: [...fan('hot', 253, 240, -16, 16, 5, 6, 3, 0.6), ...fan('hot', 507, 240, 16, 16, 5, 6, 3, 0.6), ...HOME],
};
const DUST: readonly Bit[] = [...dust(0), ...dust(760, 1.3)];
const LAND: Record<string, readonly Bit[]> = {
	H2: [...DUST, ...fan('hot', 887, 220, 27, -6, 4, 5, 4, 1.5, 15), ...fan('hot', 1013, 220, 26, -6, 4, 5, 4, 1.5, 15)],
	H3: [...DUST, ...fan('hot', 760, 240, 0, 0, 5, 7, 3, 1.3)],
	H5: [...DUST, ...fan('oil', 907, 360, 19, -16, 2, 4, 5, 1.9, 30)],
	L1: dust(0).concat(dust(760, 1)),
	L3: [...DUST, ...fan('hot', 1013, 220, 14, -14, 4, 5, 3, 1.4)],
	L4: [...DUST, ...fan('hot', 633, 220, 0, 0, 5, 7, 2, 0.5)],
	S: [...DUST, ...fan('hot', 850, 300, 0, -6, 5, 6, 4, 1.2, 15)],
	CORE: [...DUST, ...fan('charge', 760, 380, 0, 2, 6, 7, 6, 0.8, 12)],
};

/** the bits up at `t` ms: a flat list of one-colour dots, [x, y, colour, alpha] in whole art px */
export const bitsAt = (name: string, phase: 'win' | 'land', t: number): readonly (readonly [number, number, number, number])[] => {
	const list = phase === 'win' ? WIN[name] : (LAND[name] ?? DUST);
	if (!list || t < 0) return [];
	const out: [number, number, number, number][] = [];
	for (const [shape, from, life, x, y, vx, vy, g] of list) {
		const age = t - from;
		if (age < 0 || age >= life) continue;
		const s = age / 100;
		const art = SHAPES[shape];
		const px = Math.round(x + vx * s - art.rows[0].length / 2);
		const py = Math.round(y + vy * s + (g * s * s) / 2 - art.rows.length / 2);
		const alpha = age > life * 0.75 ? 0.5 : 1;
		art.rows.forEach((row, j) => {
			for (let i = 0; i < row.length; i++) if (row[i] !== '.') out.push([px + i, py + j, art.ink[row[i]], alpha]);
		});
	}
	return out;
};

/**
 * The heavy moment of a win act, rendered (design/build_mecha_fx.mjs): the drill bites, the fist lands, the radio and
 * the magnet arc. [effect, ms into the act, x, y from the cell's centre in art px, speed, mirrored]
 */
const EFFECTS: Record<string, readonly (readonly [MechFx, number, number, number, number, boolean])[]> = {
	H2: [['grind', 253, 30, 2, 1.2, false], ['grind', 640, 31, 2, 1, false]],
	H3: [['step', 1267, 0, 20, 1.2, false]],
	H4: [['zap', 760, -12, -20, 1.2, true]],
	S: [['burst', 760, 0, -4, 1.1, false]],
	L1: [['grind', 300, 18, 8, 1.1, false]],
	L4: [['zap', 760, 0, 18, 1.2, false]],
};
export const effectAt = (name: string, t: number) =>
	(EFFECTS[name] ?? []).map(([fx, at, x, y, rate, flip]) => {
		const { frames, seconds } = MECH_FX[fx];
		const u = ((t - at) / 1000 / seconds) * rate;
		const on = u >= 0 && u < 1;
		return { key: `msFx_${fx}${on ? Math.floor(u * frames) : 0}`, x, y, flip, on };
	});
