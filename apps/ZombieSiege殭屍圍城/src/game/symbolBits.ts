/**
 * The small things a symbol throws while it acts (the big ones, shells and cereal, are in its drawings): hearts, foam, sparks, tape, and the dust of a reel stop.
 * Plain pixel pictures on the art grid, thrown on fixed arcs (no random: a replay looks the same). Art px and ms.
 */
type Shape = { rows: readonly string[]; ink: Record<string, number> };
const SHAPES: Record<string, Shape> = {
	blast: { rows: ['..y..', '.yyy.', 'yywwy', '.yyy.', '..o..'], ink: { y: 0xfdcb25, w: 0xfeef6f, o: 0xcd7f03 } },
	heart: { rows: ['r.r', 'rrr', '.r.'], ink: { r: 0xfc2422 } },
	lid: { rows: ['.ss.', 'sSSs', '.ss.'], ink: { s: 0xc8c3cc, S: 0xffffff } },
	wave: { rows: ['g.', '.g', '.g', 'g.'], ink: { g: 0xa4d22c } },
	waveL: { rows: ['.g', 'g.', 'g.', '.g'], ink: { g: 0xa4d22c } },
	foam: { rows: ['ww', 'wc'], ink: { w: 0xffffff, c: 0xfde5b9 } },
	drop: { rows: ['w'], ink: { w: 0xfde5b9 } },
	zap: { rows: ['.yy', 'yy.', '.y.'], ink: { y: 0xfdcb25 } },
	strip: { rows: ['sSs', 'sss'], ink: { s: 0xa3b0cd, S: 0xc8c3cc } },
	ember: { rows: ['oy', 'yo'], ink: { o: 0xcd7f03, y: 0xfeef6f } },
	dust: { rows: ['dd', 'dd'], ink: { d: 0xa3b0cd } },
	speck: { rows: ['d'], ink: { d: 0xc8c3cc } },
};

/** [shape, start ms, life ms, x, y, vx, vy per 100 ms, gravity per (100 ms)²] */
type Bit = readonly [string, number, number, number, number, number, number, number];

const fan = (shape: string, t: number, life: number, x: number, y: number, n: number, speed: number, lift: number, g = 1.6, gap = 0): Bit[] =>
	Array.from({ length: n }, (_, i) => {
		const k = n === 1 ? 0 : (i / (n - 1)) * 2 - 1;
		return [shape, t + i * gap, life - (i % 3) * 40, x, y, k * speed, -lift * (1 - 0.35 * Math.abs(k)) - (i % 2), g] as const;
	});

const WIN: Record<string, readonly Bit[]> = {
	H1: [['blast', 900, 110, 24, -15, 1, -1, 0]],
	H2: [...fan('heart', 220, 560, 0, -18, 5, 5.5, 6, 1.1, 40), ...fan('heart', 560, 480, 0, -16, 3, 4, 5.5, 1.1, 40)],
	H3: [...fan('lid', 230, 460, 0, -16, 3, 5, 5.5, 1.7), ...fan('speck', 1010, 260, 0, 16, 6, 7, 1.8, 0.7)],
	H4: [300, 480, 660, 840].flatMap((t) => [['wave', t, 220, 15, -12, 5, -1, 0], ['waveL', t, 220, -15, -12, -5, -1, 0]] as Bit[]),
	S: [...fan('dust', 260, 380, 0, 17, 6, 8, 1.6, 0.5), ...fan('ember', 560, 620, 0, -40, 9, 7.5, 5, 1, 12)],
	L1: [...fan('drop', 90, 260, 0, -16, 4, 5, 4, 1.6, 80), ...fan('foam', 620, 560, 0, -28, 8, 6.5, 6.5, 1.7, 14)],
	L3: [...fan('zap', 540, 260, 0, -32, 5, 8, 3, 0.3, 20), ...fan('zap', 740, 220, 0, -28, 4, 8, 2, 0.3, 20)],
	L4: [...fan('dust', 560, 280, 14, 14, 3, 5, 2.5, 0.6), ...fan('strip', 870, 420, 16, 6, 3, 5, 5, 1.6, 50)],
};
const DUST: readonly Bit[] = [
	['dust', 0, 250, -12, 16, -6, -2, 0.5], ['dust', 0, 250, 11, 16, 6, -2, 0.5],
	['speck', 0, 300, -15, 15, -8, -3.4, 0.9], ['speck', 0, 300, 15, 15, 8, -3.4, 0.9],
];
/** ms of a landing act at which the object is down again (symbolFrameAct.ts LAND_DOWN_MS) */
const DOWN = 760;
const AGAIN: readonly Bit[] = DUST.map(([shape, t, life, x, y, vx, vy, g]) => [shape, t + DOWN, life, x, y, vx * 1.15, vy * 1.3, g] as const);
const LAND: Record<string, readonly Bit[]> = {
	H1: [...DUST, ...AGAIN],
	H2: [...DUST, ...AGAIN, ...fan('heart', 1000, 300, 0, -18, 2, 4, 4, 0.8, 80)],
	H3: [...DUST, ...AGAIN, ...fan('drop', 430, 400, 0, -24, 4, 5, 3, 1.9, 20)],
	H4: [...DUST, ...AGAIN, ...[850, 1010].flatMap((t) => [['wave', t, 200, 15, -12, 5, -1, 0], ['waveL', t, 200, -15, -12, -5, -1, 0]] as Bit[])],
	S: [...DUST, ...AGAIN, ...fan('ember', 560, 460, 0, -38, 7, 7, 4, 1.3, 10)],
	L1: [...DUST, ...AGAIN, ...fan('drop', 830, 360, 0, -26, 5, 5, 5, 1.9, 12), ...fan('foam', 850, 340, 0, -26, 3, 3, 4, 1.7, 30)],
	L3: [...DUST, ...AGAIN, ...fan('zap', 765, 200, 0, -18, 5, 8, 3, 0.3, 10)],
	L4: [...DUST, ...AGAIN, ...fan('strip', 930, 320, 18, 6, 2, 3, 4.5, 1.6, 50)],
};
/** survivors and zombies stay in their cell: one cloud as they drop in, one as they come down from their reach */
const FIGURE: readonly Bit[] = [...DUST, ...AGAIN];

/** the bits up at `t` ms: a flat list of one-colour dots, [x, y, colour, alpha] in whole art px */
export const bitsAt = (name: string, phase: 'win' | 'land', t: number): readonly (readonly [number, number, number, number])[] => {
	const list = phase === 'win' ? WIN[name] : (LAND[name] ?? FIGURE);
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
