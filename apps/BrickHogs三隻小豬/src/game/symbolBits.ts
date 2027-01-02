import { PIG_FX, type PigFx } from './pigFx';

/**
 * The small things a symbol throws while it acts: steam, feathers, leaves, seeds, paper, and the dust of a reel stop.
 * Plain pixel pictures on the art grid, thrown on fixed arcs (no random: a replay looks the same). Art px and ms.
 */
type Shape = { rows: readonly string[]; ink: Record<string, number> };
const SHAPES: Record<string, Shape> = {
	steam: { rows: ['.ss.', 'ssss', '.ss.'], ink: { s: 0xfbeecd } },
	feather: { rows: ['..y', '.yo', 'yo.'], ink: { y: 0xf8cf52, o: 0xdfa42e } },
	gust: { rows: ['.www', 'w...'], ink: { w: 0xd3f0f7 } },
	glow: { rows: ['yw', 'wy'], ink: { y: 0xf8cf52, w: 0xfff0b8 } },
	apple: { rows: ['.g.', 'rrr', 'rrr'], ink: { g: 0x4b8b46, r: 0xb5443a } },
	nut: { rows: ['bb', 'tt', '.t'], ink: { b: 0x925a33, t: 0xc58a50 } },
	leaf: { rows: ['.gg', 'gd.'], ink: { g: 0x8cc257, d: 0x4b8b46 } },
	spore: { rows: ['w'], ink: { w: 0xfffdf4 } },
	page: { rows: ['ppp', 'pkp', 'ppp'], ink: { p: 0xfbeecd, k: 0xc9a97c } },
	dust: { rows: ['dd', 'dd'], ink: { d: 0xc9a97c } },
	speck: { rows: ['d'], ink: { d: 0xecd3a5 } },
};

/** [shape, start ms, life ms, x, y, vx, vy per 100 ms, gravity per (100 ms)²] */
type Bit = readonly [string, number, number, number, number, number, number, number];

const fan = (shape: string, t: number, life: number, x: number, y: number, n: number, speed: number, lift: number, g = 1.6, gap = 0): Bit[] =>
	Array.from({ length: n }, (_, i) => {
		const k = n === 1 ? 0 : (i / (n - 1)) * 2 - 1;
		return [shape, t + i * gap, life - (i % 3) * 40, x, y, k * speed, -lift * (1 - 0.35 * Math.abs(k)) - (i % 2), g] as const;
	});

/** the dust of an object coming down, `t` ms into its act */
const dust = (t: number, far = 1): Bit[] => [
	['dust', t, 250, -12, 16, -6 * far, -2 * far, 0.5], ['dust', t, 250, 11, 16, 6 * far, -2 * far, 0.5],
	['speck', t, 300, -15, 15, -8 * far, -3.4 * far, 0.9], ['speck', t, 300, 15, 15, 8 * far, -3.4 * far, 0.9],
];
// Times follow design/build_interim_art.py: a win leaves the card at 0, 507 and 1013 and comes down on 1267; a stop comes
// down on 760.
const HITS = [60, 507, 1013];
const HOME = dust(1267, 1.3);
const WINS: Record<string, [string, number, number, number, number, number]> = {
	// [what, how many, sideways, up, gravity, life]
	H1: ['steam', 3, 4, 4, -0.3, 340], H2: ['feather', 4, 6, 5, 0.6, 480], H3: ['gust', 4, 10, 1, 0, 300], H4: ['glow', 4, 6, 5, 0.3, 380], H5: ['apple', 3, 6, 7, 1.9, 460],
	S: ['page', 4, 7, 6, 0.8, 460], L1: ['nut', 2, 5, 6, 1.9, 420], L2: ['leaf', 3, 5, 5, 0.9, 420], L3: ['spore', 6, 6, 4, 0.2, 420], L4: ['leaf', 4, 6, 5, 0.7, 440],
};
const WIN: Record<string, readonly Bit[]> = Object.fromEntries(
	Object.entries(WINS).map(([name, [shape, n, side, up, g, life]]) => [name, [...HITS.flatMap((t) => fan(shape, t, life, 0, -10, n, side, up, g, 20)), ...HOME]]),
);
const DUST: readonly Bit[] = [...dust(0), ...dust(760, 1.3)];
const LAND: Record<string, readonly Bit[]> = Object.fromEntries(
	Object.entries(WINS).map(([name, [shape, n, side, up, g, life]]) => [name, [...DUST, ...fan(shape, 790, life * 0.8, 0, -8, Math.ceil(n / 2), side, up, g, 20)]]),
);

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

/** The heavy moment of a win act, rendered (design/build_pig_fx.mjs). [effect, ms into the act, x, y from the cell's centre in art px, speed, mirrored] */
const EFFECTS: Record<string, readonly (readonly [PigFx, number, number, number, number, boolean])[]> = {
	H3: [['puff', 507, 26, 6, 1.5, false]],
};
export const effectAt = (name: string, t: number) =>
	(EFFECTS[name] ?? []).map(([fx, at, x, y, rate, flip]) => {
		const { frames, seconds } = PIG_FX[fx];
		const u = ((t - at) / 1000 / seconds) * rate;
		const on = u >= 0 && u < 1;
		return { key: `bhFx_${fx}${on ? Math.floor(u * frames) : 0}`, x, y, flip, on };
	});
