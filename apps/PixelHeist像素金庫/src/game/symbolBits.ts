/**
 * What a symbol sheds while it acts (the big things are in its drawings, design/cels/heist_capers.py): dust off the card,
 * chips where metal meets metal, a loose pearl, a cog. Plain pixel pictures on the art grid, thrown on fixed arcs (no
 * random: a replay looks the same). Art px and ms.
 */
type Shape = { rows: readonly string[]; ink: Record<string, number> };
const SHAPES: Record<string, Shape> = {
	dust: { rows: ['dd', 'dd'], ink: { d: 0xa5b2ce } },
	speck: { rows: ['d'], ink: { d: 0xd5d6e8 } },
	gold: { rows: ['gc', 'og'], ink: { g: 0xfedd23, c: 0xfee9a6, o: 0xfd7c13 } },
	chip: { rows: ['c'], ink: { c: 0xfee9a6 } },
	cog: { rows: ['.g.', 'gog', '.g.'], ink: { g: 0xfdab05, o: 0x0f0212 } },
	pearl: { rows: ['.w.', 'wws', '.s.'], ink: { w: 0xfdfdfd, s: 0xa5b2ce } },
	ice: { rows: ['w.', 'cw', '.c'], ink: { w: 0xfdfdfd, c: 0x49e7fb } },
	ruby: { rows: ['rp', 'rr'], ink: { r: 0xfc1f1f, p: 0xfee9a6 } },
	sapphire: { rows: ['cw', 'bc'], ink: { c: 0x49e7fb, w: 0xfdfdfd, b: 0x01a4f3 } },
	emerald: { rows: ['.g', 'gg'], ink: { g: 0x78dc90 } },
	ember: { rows: ['oy', 'yo'], ink: { o: 0xfd7c13, y: 0xfedd23 } },
};

/** [shape, start ms, life ms, x, y, vx, vy per 100 ms, gravity per (100 ms)²] */
type Bit = readonly [string, number, number, number, number, number, number, number];
const fan = (shape: string, t: number, life: number, x: number, y: number, n: number, speed: number, lift: number, g = 1.6, gap = 0): Bit[] =>
	Array.from({ length: n }, (_, i) => {
		const k = n === 1 ? 0 : (i / (n - 1)) * 2 - 1;
		return [shape, t + i * gap, life - (i % 3) * 40, x, y, k * speed, -lift * (1 - 0.35 * Math.abs(k)) - (i % 2), g] as const;
	});
const dust = (t: number, k = 1): Bit[] => [
	['dust', t, 250, -12, 18, -6 * k, -2, 0.5], ['dust', t, 250, 11, 18, 6 * k, -2, 0.5],
	['speck', t, 300, -15, 17, -8 * k, -3.4, 0.9], ['speck', t, 300, 15, 17, 8 * k, -3.4, 0.9],
];
const DOWN = 760;
const LAND: Record<string, readonly Bit[]> = {
	H1: [...dust(0), ...dust(730), ...fan('chip', DOWN, 300, 0, -6, 6, 9, 3.5, 1.5)],
	H2: [...dust(0), ...dust(DOWN, 0.6), ...fan('ice', DOWN, 420, 0, 16, 4, 6, 5.5, 1.7)],
	H3: [...dust(0), ...dust(DOWN), ...fan('cog', DOWN + 10, 420, 0, -12, 2, 7, 6, 1.8)],
	H4: [...dust(0), ...fan('pearl', 745, 480, 0, -4, 3, 8, 6.5, 1.9)],
	L1: [...dust(0), ...fan('ruby', DOWN, 380, 0, -10, 4, 7, 5, 1.7)],
	L2: [...dust(0), ...fan('sapphire', DOWN, 260, 0, 6, 2, 6, 3, 1.5), ...fan('sapphire', 950, 320, 0, 8, 3, 6, 4, 1.7)],
	L3: [...dust(0), ...dust(DOWN, 1.3), ...fan('emerald', DOWN, 380, 0, 6, 4, 8, 4.5, 1.6)],
	L4: [...dust(0), ...fan('ember', DOWN, 400, 0, -6, 5, 8, 5, 1.6)],
	W: [],
	V: [...dust(0, 1.4), ...fan('chip', 725, 300, 26, -8, 4, 5, 3, 1.4), ...fan('chip', 735, 260, 26, 2, 3, 5, 2, 1.4)],
};
const PINS = [[190, 24, -15], [330, -24, -22], [470, 25, 9], [610, -25, 13], [760, 0, -36]] as const;
const WIN: Record<string, readonly Bit[]> = {
	H1: [770, 870, 980].flatMap((t) => fan('gold', t, 380, t === 770 ? 10 : t === 870 ? -10 : 0, t === 980 ? -4 : 8, 4, 7, 5, 1.7)),
	H2: [...fan('ice', 390, 380, 0, 14, 4, 7, 5, 1.7)],
	H3: [...fan('cog', 230, 620, 0, -6, 5, 7, 7.5, 1.5, 25), ...fan('chip', 935, 300, 0, -4, 6, 8, 4, 1.5)],
	H4: [390, 620, 850].flatMap((t, i) => fan('pearl', t, 420, i % 2 ? 6 : -6, -8, 2, 6, 5.5, 1.8)),
	L1: PINS.flatMap(([t, x, y]) => fan('ruby', t, 300, x, y, 3, 5, 3.5, 1.5)).concat(fan('ruby', 930, 420, 0, -8, 5, 8, 6, 1.7)),
	L2: [...fan('sapphire', 110, 380, 0, -4, 4, 7, 5, 1.6), ...fan('sapphire', 900, 420, 0, -6, 6, 8, 5, 1.6)],
	L3: [250, 430, 610].flatMap((t) => fan('emerald', t, 300, 0, 14, 4, 7, 4, 1.5)).concat(dust(980, 1.4)),
	L4: [...fan('ember', 940, 460, 0, -4, 8, 9, 6, 1.6)],
	V: [],
};
WIN.V = LAND.V;

/** the bits up at `t` ms: a flat list of one-colour dots, [x, y, colour, alpha] in whole art px */
export const bitsAt = (name: string, phase: 'win' | 'land', t: number): readonly (readonly [number, number, number, number])[] => {
	const list = (phase === 'win' ? WIN : LAND)[name.startsWith('V') ? 'V' : name];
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
