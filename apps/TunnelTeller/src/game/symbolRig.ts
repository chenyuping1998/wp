/**
 * The base-game symbols taken apart (2026-12-24, sixth review: "The symbol win animations could be improved").
 *
 * Each object is a handful of drawn parts (new-games/tunnel-teller/art/2026-12-24-life/bake_symbols.py) that stand
 * exactly where the resting drawing has them. An act moves those parts every frame - lift, hit, throw, settle - and
 * only what changes shape is drawn in stages (flames, sparks, the uncoiling rope). At both ends of an act every part
 * is back at rest, so the resting sprite takes over without a step.
 *
 * Units: one cell plate = 1, x right, y down, origin the middle of the cell; time in ms; angles in radians.
 */
export type RigFrame = [number, number, number, number, number, number, number, number];
export type RigData = {
	cell: number;
	page: [number, number];
	frames: Record<string, RigFrame>;
	sym: Record<string, { u: number; parts: Record<string, [number, number, number]> }>;
};
/** one part this frame: frame name, centre, angle, scale x / y */
export type Draw = { f: string; x: number; y: number; r: number; sx: number; sy: number; edge: boolean };
export type ActKind = 'win' | 'land' | 'idle';

/** OP is the face of an ore that turned into a prize */
export const RIG_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'W', 'S', 'POT', 'C', 'OP'] as const;
/** the part each printed word rides on (its clean field: inkCentre PLATE_FIELDS) */
export const LABEL_PART: Record<string, string> = { W: 'W.banner', S: 'S.ribbon', OP: 'OP.plate' };
export const hasRig = (name: string) => (RIG_SYMBOLS as readonly string[]).includes(name);
export const RIG_MS: Record<ActKind, number> = { win: 800, land: 400, idle: 1000 };

// ── curves ──────────────────────────────────────────────────────────────────
/** a smooth curve through [ms, value] keys that never overshoots a key (monotone cubic), flat at both ends */
const kf = (t: number, ...k: [number, number][]) => {
	const n = k.length;
	if (t <= k[0][0]) return k[0][1];
	if (t >= k[n - 1][0]) return k[n - 1][1];
	let i = 0;
	while (t > k[i + 1][0]) i++;
	const d = (j: number) => (k[j + 1][1] - k[j][1]) / (k[j + 1][0] - k[j][0]);
	const m = (j: number) => {
		if (j === 0 || j === n - 1) return 0;
		const a = d(j - 1);
		const b = d(j);
		return a * b <= 0 ? 0 : (2 * a * b) / (a + b);
	};
	const h = k[i + 1][0] - k[i][0];
	const s = (t - k[i][0]) / h;
	const s2 = s * s;
	const s3 = s2 * s;
	return (2 * s3 - 3 * s2 + 1) * k[i][1] + (s3 - 2 * s2 + s) * h * m(i) + (-2 * s3 + 3 * s2) * k[i + 1][1] + (s3 - s2) * h * m(i + 1);
};
/** a struck thing ringing down */
const ring = (t: number, t0: number, amp: number, hz: number, tau: number) =>
	t < t0 ? 0 : amp * Math.sin(((t - t0) / 1000) * hz * Math.PI * 2) * Math.exp(-(t - t0) / tau);
/** opens and closes a ring so the act ends exactly at rest */
const close = (t: number, end: number, ms = 120) => Math.max(0, Math.min(1, (end - t) / ms));

export class RigActs {
	private out: Draw[] = [];
	constructor(private readonly d: RigData) {}

	private put(f: string, x: number, y: number, r = 0, sx = 1, sy = sx, edge = true) {
		if (Math.abs(sx) > 0.01 && Math.abs(sy) > 0.01) this.out.push({ f, x, y, r, sx, sy, edge });
	}
	/** a part of symbol k under a move: turned by r and scaled about (px, py), then shifted */
	private part(k: string, n: string, m: { px: number; py: number; r?: number; sx?: number; sy?: number; dx?: number; dy?: number }, own: { r?: number; dx?: number; dy?: number; s?: number } = {}) {
		const [x0, y0] = this.d.sym[k].parts[n];
		const sx = m.sx ?? 1;
		const sy = m.sy ?? 1;
		const r = m.r ?? 0;
		const x = (x0 + (own.dx ?? 0) - m.px) * sx;
		const y = (y0 + (own.dy ?? 0) - m.py) * sy;
		const c = Math.cos(r);
		const s = Math.sin(r);
		this.put(`${k}.${n}`, m.px + x * c - y * s + (m.dx ?? 0), m.py + x * s + y * c + (m.dy ?? 0), r + (own.r ?? 0), sx * (own.s ?? 1), sy * (own.s ?? 1));
	}
	private size(f: string) {
		const q = this.d.frames[f];
		return { w: q[2] / this.d.cell, h: q[3] / this.d.cell };
	}
	private rest(k: string, n: string) {
		const [x, y] = this.d.sym[k].parts[n];
		const { w, h } = this.size(`${k}.${n}`);
		return { x, y, w, h, l: x - w / 2, r: x + w / 2, t: y - h / 2, b: y + h / 2 };
	}
	/** a hit: three drawn stars growing into each other, then the rays flying off; `ms` its whole length */
	private hit(t: number, x: number, y: number, s: number, turn = 0, ms = 330) {
		const u = (t / ms) * 330;
		if (u < 0 || u > 330) return;
		if (u < 165) {
			const f = u < 24 ? 0 : u < 56 ? 1 : 2;
			this.put(`spark${f}`, x, y, turn + u * 0.0012, s * kf(u, [0, 0.6], [56, 1.05], [105, 1.2], [165, 0.8]) * [1.35, 1, 1][f], undefined, false);
		}
		if (u > 90) {
			const p = (u - 90) / 240;
			const reach = s * (0.15 + 0.21 * (1 - (1 - p) * (1 - p)));
			for (let i = 0; i < 8; i++) {
				const a = turn + (i * Math.PI) / 4 + 0.2;
				// the ray drawings lie along their own direction: all are turned from the upright one
				this.put('ray0', x + Math.cos(a) * reach, y + Math.sin(a) * reach, a + Math.PI / 2, s * 1.7 * (1 - p * 0.45), s * 1.25 * (1 - p * p * 0.75), false);
			}
		}
	}
	/** something thrown: up and back down on a real arc, turning */
	private throwUp(f: string, t: number, t0: number, ms: number, a: [number, number], b: [number, number], h: number, spin: number, s = 1, edge = true) {
		const p = (t - t0) / ms;
		if (p <= 0 || p >= 1) return;
		this.put(f, a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p - 4 * h * p * (1 - p), spin * p, s * Math.min(1, p * 9, (1 - p) * 9), undefined, edge);
	}

	draw(name: string, kind: ActKind, t: number): Draw[] {
		this.out = [];
		(this as unknown as Record<string, (kind: ActKind, t: number) => void>)[name](kind, Math.max(0, t));
		return this.out;
	}

	// ── H1 the lantern: it flares up, blows its cap off, rocks, and the cap clanks home ──
	H1(kind: ActKind, t: number) {
		const B = this.rest('H1', 'body');
		const C = this.rest('H1', 'cap');
		const F = this.rest('H1', 'flame');
		const E = RIG_MS[kind];
		let rock = 0;
		let sy = 1;
		let cap = 0;
		let capR = 0;
		let glass = 1;
		let flue = 0;
		let hop = 0;
		let whole = 1;
		if (kind === 'win') {
			sy = kf(t, [0, 1], [95, 0.84], [185, 1.07], [290, 0.97], [400, 1], [585, 1], [635, 0.93], [710, 1.03], [800, 1]);
			whole = kf(t, [0, 1], [95, 0.93], [230, 0.86], [470, 0.86], [600, 1], [800, 1]);
			hop = -kf(t, [0, 0], [95, 0], [200, 0.03], [300, 0], [800, 0]);
			rock = kf(t, [0, 0], [100, 0], [225, -0.17], [365, 0.16], [495, -0.11], [610, 0.05], [710, -0.02], [800, 0]);
			cap = -kf(t, [0, 0], [100, -0.012], [215, 0.27], [330, 0.31], [450, 0.27], [590, 0], [645, 0.035], [700, 0], [800, 0]);
			capR = kf(t, [0, 0], [100, 0], [230, 0.5], [370, -0.46], [490, 0.24], [590, 0], [800, 0]);
			glass = kf(t, [0, 1], [95, 0.55], [200, 1.3], [470, 1.2], [610, 0.8], [710, 1.1], [800, 1]);
			flue = kf(t, [105, 0], [215, 1], [330, 0.86], [430, 0.95], [575, 0]);
		} else if (kind === 'land') {
			sy = 1 + ring(t, 0, -0.09, 4, 130) * close(t, E);
			rock = ring(t, 0, 0.09, 3.6, 170) * close(t, E);
			cap = -Math.abs(ring(t, 0, 0.05, 3.6, 130)) * close(t, E);
			glass = 1 + ring(t, 0, 0.28, 4, 170) * close(t, E);
		} else {
			rock = 0.05 * Math.sin((t / E) * Math.PI * 4) * Math.sin((t / E) * Math.PI);
			glass = 1 + 0.2 * Math.sin((t / E) * Math.PI * 6) * Math.sin((t / E) * Math.PI);
			cap = -0.022 * Math.max(0, Math.sin((t / E) * Math.PI * 4)) * Math.sin((t / E) * Math.PI);
		}
		const m = { px: Math.sign(rock) * B.w * 0.33, py: B.b, r: rock, sy: sy * whole, sx: (1 + (1 - sy) * 0.7) * whole, dy: hop };
		const mouth = { x: 0, y: B.t + 0.02 };
		const at = (x: number, y: number) => {
			const X = (x - m.px) * m.sx;
			const Y = (y - m.py) * m.sy;
			return { x: m.px + X * Math.cos(rock) - Y * Math.sin(rock), y: m.py + X * Math.sin(rock) + Y * Math.cos(rock) + hop };
		};
		if (flue > 0.02) {
			const f = `flame${[3, 4, 5][Math.floor(t / 62) % 3]}`;
			const h = this.size(f).h;
			const s = (0.36 * flue) / h;
			const p = at(mouth.x, mouth.y);
			const lean = rock * 0.6 + 0.09 * Math.sin(t / 45);
			this.put(f, p.x + Math.sin(lean) * 0.18 * flue, p.y - Math.cos(lean) * (0.18 * flue - 0.03), lean, s * 1.05, s, false);
			this.throwUp('drop0', t, 190, 300, [-0.05, C.y - 0.06], [-0.2, C.y - 0.16], 0.07, -0.9, 0.95, false);
			this.throwUp('drop1', t, 240, 300, [0.05, C.y - 0.06], [0.21, C.y - 0.13], 0.08, 0.9, 0.95, false);
		}
		this.part('H1', 'cap', m, { dy: cap, r: capR, dx: capR * 0.16 });
		this.part('H1', 'body', m);
		// the flame in the glass stands on its burner; at rest it is the resting drawing
		const g = kind === 'win' ? t > 60 && t < 740 : t > 40 && t < E - 60;
		const f = g ? `flame${[1, 0, 2][Math.floor(t / 66) % 3]}` : 'flame1';
		const k = F.h / this.size('flame1').h;
		const p = at(F.x, F.b);
		const lean = rock * -0.5 + (g ? 0.1 * Math.sin(t / 50) : 0);
		const fh = this.size(f).h * k * glass * (f === 'flame0' ? 1.35 : 1);
		this.put(f, p.x + Math.sin(rock + lean) * (fh / 2) * whole, p.y - Math.cos(rock + lean) * (fh / 2) * whole, rock + lean, k * (f === 'flame0' ? 1.35 : 1) * (0.6 + 0.4 * glass) * whole, (fh / this.size(f).h) * whole, false);
		if (kind === 'win') this.hit(t - 588, 0.13, C.b + 0.01, 0.42, 0, 212);
	}

	// ── H2 pickaxe and shovel: thrown apart, clashed together, rebound, a second tap ──
	H2(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		let o = 0;
		let dy = 0;
		let s = 1;
		if (kind === 'win') {
			o = kf(t, [0, 0], [60, -0.03], [190, 0.46], [225, 0.44], [290, -0.17], [320, -0.13], [420, 0.24], [525, -0.08], [620, 0.07], [710, -0.02], [800, 0]);
			dy = kf(t, [0, 0], [190, 0.035], [290, -0.045], [420, 0.02], [525, -0.012], [640, 0], [800, 0]);
			s = kf(t, [0, 1], [190, 0.96], [290, 1.05], [420, 1], [800, 1]);
		} else if (kind === 'land') o = ring(t, 0, 0.16, 4, 140) * close(t, E);
		else o = 0.1 * Math.sin((t / E) * Math.PI * 4) * Math.sin((t / E) * Math.PI);
		const m = { px: 0, py: 0.06, sx: s, sy: s, dy };
		this.part('H2', 'pick', { ...m, r: -o, dx: -Math.max(0, o) * 0.09 });
		this.part('H2', 'shovel', { ...m, r: o, dx: Math.max(0, o) * 0.09 });
		if (kind === 'win') {
			this.hit(t - 278, 0, -0.27, 0.95);
			this.hit(t - 515, 0.01, -0.24, 0.5, 0.4, 280);
		} else if (kind === 'idle') this.hit((t - 330) * 0.7, 0.28, -0.27, 0.42);
	}

	// ── H3 the mine cart: rolls back, rams the stop, tips and throws its gold, drops back ──
	H3(kind: ActKind, t: number) {
		const W = this.rest('H3', 'wr');
		const G = this.rest('H3', 'gold');
		const E = RIG_MS[kind];
		let dx = 0;
		let tip = 0;
		let up = 0;
		let heap = 1;
		if (kind === 'win') {
			dx = kf(t, [0, 0], [160, -0.1], [290, 0.075], [330, 0.085], [420, 0.06], [600, -0.01], [720, 0], [800, 0]);
			tip = kf(t, [280, 0], [410, 0.27], [455, 0.26], [565, 0], [625, 0.06], [680, 0], [800, 0]);
			up = -kf(t, [280, 0], [400, 0.03], [565, 0], [800, 0]);
			heap = kf(t, [0, 1], [160, 1.03], [290, 0.86], [400, 0.9], [565, 0.82], [660, 1.07], [740, 0.99], [800, 1]);
		} else if (kind === 'land') {
			up = -Math.abs(ring(t, 0, 0.045, 3.4, 130)) * close(t, E);
			tip = ring(t, 40, 0.07, 3.4, 130) * close(t, E);
			heap = 1 + ring(t, 0, -0.16, 4.4, 130) * close(t, E);
		} else {
			dx = 0.045 * Math.sin((t / E) * Math.PI * 4) * Math.sin((t / E) * Math.PI);
			heap = 1 + 0.05 * Math.sin((t / E) * Math.PI * 8) * Math.sin((t / E) * Math.PI);
		}
		const m = { px: W.x, py: W.y, r: tip, dx, dy: up };
		const turn = dx / (W.w / 2);
		this.part('H3', 'rail', { px: 0, py: 0 });
		this.part('H3', 'back', m);
		if (kind === 'win') {
			const from: [number, number][] = [[-0.2, 0.05], [-0.1, 0], [0, -0.02], [0.1, 0], [0.2, 0.05], [-0.05, 0.03], [0.13, 0.05]];
			for (let i = 0; i < 7; i++) {
				const [x, y] = from[i];
				this.throwUp(`nug${i}`, t, 300 + ((i * 3) % 7) * 13, 330 + (i % 3) * 38, [G.x + x + dx, G.y + y - 0.02], [G.x + x * 0.7 + 0.02, G.y + y], 0.2 + 0.055 * ((i * 2) % 4), (i % 2 ? 1 : -1) * (2.4 + i * 0.5));
			}
		} else if (kind === 'idle') this.throwUp('nug2', t, 260, 420, [G.x - 0.03, G.t + 0.05], [G.x + 0.05, G.t + 0.06], 0.12, 3.1);
		{
			// the heap jolts in the box: it squashes toward its own foot
			const c = Math.cos(tip);
			const s = Math.sin(tip);
			const X = G.x - m.px;
			const Y = G.b - m.py - (G.h / 2) * heap;
			this.put('H3.gold', m.px + X * c - Y * s + dx, m.py + X * s + Y * c + up, tip, 1 + (1 - heap) * 0.25, heap);
		}
		this.part('H3', 'box', m);
		this.part('H3', 'wl', m, { r: turn - tip });
		this.part('H3', 'wr', m, { r: turn - tip });
		if (kind === 'win') {
			this.hit(t - 288, W.r + 0.075, W.b - 0.02, 0.5);
			this.hit(t - 562, this.rest('H3', 'wl').x, W.b - 0.01, 0.42, 0.3, 236);
		}
	}

	// ── H4 the scales: the gold pan slams down, the beam sees-saws, the pans swing after it ──
	H4(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		const M = this.rest('H4', 'beam');
		const L = this.rest('H4', 'panl');
		const R = this.rest('H4', 'panr');
		const S = this.rest('H4', 'stand');
		const at = (u: number) =>
			kind === 'win'
				? kf(u, [0, 0], [110, 0.1], [245, -0.4], [390, 0.3], [525, -0.18], [640, 0.08], [730, -0.025], [800, 0])
				: kind === 'land'
					? ring(Math.max(0, u), 0, -0.2, 3, 170) * close(u, E)
					: -0.13 * Math.sin((u / E) * Math.PI * 4) * Math.sin(Math.max(0, Math.min(1, u / E)) * Math.PI);
		const b = at(t);
		const fade = Math.min(1, t / 60) * close(t, E, 90);
		// a hanging pan trails its hook: the angle the beam had a moment ago against the one it has now
		const swing = (at(Math.max(0, t - 75)) - b) * 0.55 * fade;
		const sy = kind === 'win' ? kf(t, [0, 1], [110, 0.95], [245, 1.03], [330, 1], [800, 1]) : 1;
		const foot = { px: 0, py: S.b, sy, sx: 1 + (1 - sy) * 0.6 };
		const hub = { x: M.x, y: S.b + (M.y - S.b) * sy };
		const pan = (P: typeof L, n: string) => {
			const hx = P.x - M.x;
			const hy = P.t + 0.022 - M.y;
			const X = hub.x + hx * Math.cos(b) - hy * Math.sin(b);
			const Y = hub.y + hx * Math.sin(b) + hy * Math.cos(b);
			const l = P.h / 2 - 0.022;
			this.put(`H4.${n}`, X - Math.sin(swing) * l, Y + Math.cos(swing) * l, swing);
			return { x: X - Math.sin(swing) * (P.h - 0.09), y: Y + Math.cos(swing) * (P.h - 0.09) };
		};
		if (kind === 'win') {
			// two lumps jump out of the falling pan and are caught again
			const y = L.b - 0.1;
			this.throwUp('nug4', t, 225, 330, [L.x - 0.02, y], [L.x + 0.01, y + 0.02], 0.23, -3.4, 0.82);
			this.throwUp('nug1', t, 262, 350, [L.x + 0.05, y], [L.x + 0.03, y + 0.02], 0.31, 3.8, 0.76);
		}
		pan(L, 'panl');
		pan(R, 'panr');
		this.part('H4', 'stand', foot);
		this.put('H4.beam', hub.x, hub.y, b);
		if (kind === 'win') {
			this.hit(t - 240, S.x, S.t + 0.035, 0.6);
			this.hit(t - 385, R.x, R.b + 0.02, 0.36, 0.4);
		} else if (kind === 'idle') this.hit((t - 380) * 0.7, S.x, S.t + 0.035, 0.4);
	}

	// ── L1 the ore rock: shivers, cracks open on its crystal, shuts again ──
	L1(_kind: ActKind, t: number) {
		const shake = t < 170 ? (t / 170) * 0.022 : 0;
		const x = Math.sin(t * 0.17) * shake;
		if (t < 170 || t > 628) {
			const s = t > 628 ? kf(t, [628, 0.9], [690, 1.05], [750, 0.985], [800, 1]) : 1 - (t / 170) * 0.05;
			this.part('L1', 'whole', { px: 0, py: 0.3, sy: s, sx: 1 + (1 - s) * 0.8, dx: x, r: x * 1.6 });
			if (t > 628) this.hit(t - 628, 0.24, -0.08, 0.4, 0, 170);
			return;
		}
		const o = kf(t, [170, 0.12], [280, 1], [450, 0.9], [628, 0]);
		const star = kf(t, [170, 0.2], [300, 1.16], [380, 1], [470, 1.02], [600, 0.25], [628, 0]);
		this.part('L1', 'low', { px: 0, py: 0.2, r: 0.14 * o, dx: 0.02 * o, dy: -0.055 + 0.15 * o });
		for (let i = 0; i < 6; i++) this.throwUp(`stone${i}`, t, 175 + i * 6, 300 + (i % 3) * 50, [(-0.15 + i * 0.06), 0], [(-0.44 + i * 0.176), 0.16 + (i % 2) * 0.12], 0.2 + 0.05 * ((i * 2) % 3), (i % 2 ? 4 : -4), 1.05);
		this.put('L1.core', 0.02, 0.0, (t - 170) * 0.0024, star * 1.4);
		this.part('L1', 'top', { px: -0.1, py: -0.1, r: -0.2 * o, dx: -0.03 * o, dy: 0.055 - 0.2 * o });
		this.hit(t - 172, 0.02, 0, 0.85);
	}

	// ── L2 the gear: winds back a tooth, whips a full turn, bites and rings ──
	L2(_kind: ActKind, t: number) {
		const r = kf(t, [0, 0], [130, -0.42], [560, Math.PI * 2 + 0.2], [640, Math.PI * 2 - 0.07], [715, Math.PI * 2 + 0.025], [800, Math.PI * 2]);
		const s = kf(t, [0, 1], [130, 0.9], [330, 1.17], [560, 1.08], [660, 0.98], [800, 1]);
		const R = this.rest('L2', 'gear').w / 2;
		for (let i = 0; i < 6; i++) {
			// sparks off the rim while it runs
			const p = (t - 230 - i * 48) / 200;
			if (p <= 0 || p >= 1) continue;
			const a = -0.9 + i * 1.9;
			const d = R * s * (0.98 + 0.42 * p);
			this.put(i % 2 ? 'dia' : 'chip', Math.cos(a) * d - Math.sin(a) * 0.16 * p, Math.sin(a) * d + Math.cos(a) * 0.16 * p, a + p * 3, 2.1 * (1 - p * p * 0.7), undefined, false);
		}
		this.part('L2', 'gear', { px: 0, py: 0, r, sx: s, sy: s });
		this.hit(t - 552, R * 0.8, -R * 0.62, 0.55, 0, 246);
	}

	// ── L3 the rope: presses down, springs up, throws a loop, drops back into its coil ──
	L3(_kind: ActKind, t: number) {
		const rest = this.rest('L3', 'f0');
		/** each drawing's stay and the height the rope has while it shows (cells): one curve runs through them all */
		const H = kf(t, [0, rest.h], [110, rest.h * 0.62], [235, rest.h * 1.52], [330, rest.h * 1.62], [500, rest.h * 1.58], [590, rest.h * 1.2], [680, rest.h * 0.8], [750, rest.h * 1.04], [800, rest.h]);
		const n = t < 55 ? 0 : t < 150 ? 1 : t < 262 ? 2 : t < 372 ? 3 : t < 505 ? 4 : t < 600 ? 5 : t < 705 ? 6 : 0;
		const f = n === 0 ? 'L3.f0' : `rope${n}`;
		const q = this.size(f);
		const sy = H / q.h;
		// the coil gives its width to its height
		const w = kf(t, [0, rest.w], [110, rest.w * 1.12], [235, rest.w * 0.8], [330, rest.w * 0.84], [500, rest.w * 0.84], [590, rest.w * 0.86], [680, rest.w * 1.05], [800, rest.w]);
		const lean = t > 235 && t < 600 ? 0.12 * Math.sin((t - 235) / 58) * close(t, 600, 90) : 0;
		const foot = rest.b + kf(t, [0, 0], [235, 0.055], [500, 0.055], [680, 0.01], [800, 0]);
		this.put(f, rest.x + Math.sin(lean) * (H / 2), foot - Math.cos(lean) * (H / 2), lean, w / q.w, sy);
	}

	// ── W the nugget WILD: the nugget leaps off its medal, the rays swing, coins spray, it slams home ──
	W(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		const N = this.rest('W', 'nugget');
		let turn = 0;
		let up = 0;
		let s = 1;
		let r = 0;
		let kick = 0;
		if (kind === 'win') {
			turn = kf(t, [0, 0], [120, -0.16], [430, 0.62], [620, 0.1], [800, 0]);
			up = kf(t, [0, 0], [110, -0.012], [270, 0.17], [340, 0.175], [470, 0], [560, 0.03], [630, 0], [800, 0]);
			s = kf(t, [0, 1], [110, 0.9], [270, 1.14], [360, 1.14], [470, 0.93], [570, 1.04], [660, 1]);
			r = kf(t, [0, 0], [110, 0.03], [250, -0.13], [370, 0.12], [470, 0], [800, 0]);
			kick = ring(t, 470, 0.09, 4.2, 110) * close(t, E);
		} else if (kind === 'land') {
			up = Math.abs(ring(t, 0, 0.06, 3.2, 140)) * close(t, E);
			turn = ring(t, 0, 0.2, 2.5, 200) * close(t, E);
			kick = ring(t, 0, 0.07, 4, 130) * close(t, E);
		} else {
			turn = 0.13 * Math.sin((t / E) * Math.PI * 2);
			up = 0.02 * Math.max(0, Math.sin((t / E) * Math.PI * 3)) * Math.sin((t / E) * Math.PI);
		}
		this.part('W', 'medal', { px: 0, py: 0 }, { r: turn });
		if (kind === 'win') {
			for (let i = 0; i < 5; i++) this.throwUp(`coin${i}`, t, 150 + i * 14, 340 + (i % 2) * 40, [(i - 2) * 0.05, -0.02], [(i - 2) * 0.24, 0.02 + (i % 2) * 0.07], 0.32 - Math.abs(i - 2) * 0.05, (i % 2 ? 5 : -5), 1);
		}
		this.part('W', 'nugget', { px: N.x, py: N.b, r, sx: s, sy: s * (kind === 'win' && t > 440 && t < 560 ? 0.96 : 1), dy: -up });
		this.part('W', 'banner', { px: 0, py: this.rest('W', 'banner').y, r: kick, dy: Math.abs(kick) * 0.35 });
		if (kind === 'win') {
			this.hit(t - 140, N.x - 0.02, N.b - 0.04, 0.55);
			this.hit(t - 470, -0.3, 0.12, 0.42, 0, 300);
			this.hit(t - 470, 0.3, 0.12, 0.42, 0.4, 300);
		} else if (kind === 'idle') this.hit((t - 420) * 0.7, 0.13, -0.24, 0.4);
	}

	// ── S the dynamite: the fuse burns down, the bundle jumps with the bang, a fresh fuse springs up ──
	S(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		const D = this.rest('S', 'dyna');
		const F = this.rest('S', 'fuse');
		const foot = { x: F.l + 0.035, y: F.b - 0.01 };
		let up = 0;
		let r = 0;
		let s = 1;
		let turn = 0;
		let flap = 0;
		let f = 'S.fuse';
		let fs = 1;
		if (kind === 'win') {
			const tremble = t < 270 ? (t / 270) * 0.035 * Math.sin(t * 0.16) : 0;
			up = kf(t, [0, 0], [270, -0.012], [390, 0.13], [440, 0.13], [555, 0], [620, 0.025], [680, 0], [800, 0]);
			r = tremble + kf(t, [270, 0], [390, -0.16], [555, 0.04], [650, 0], [800, 0]);
			s = kf(t, [0, 1], [260, 0.92], [380, 1.12], [555, 0.95], [650, 1.02], [800, 1]);
			turn = kf(t, [0, 0], [270, -0.1], [480, 0.55], [660, 0.06], [800, 0]);
			flap = ring(t, 285, 0.11, 3.8, 150) * close(t, E);
			f = t < 120 ? 'S.fuse' : t < 285 ? 'fuse2' : 'S.fuse';
			fs = t < 120 ? 1 + 0.1 * Math.sin(t * 0.07) : t < 285 ? kf(t, [120, 0.8], [180, 1], [235, 1.05], [285, 0.3]) : kf(t, [500, 0], [600, 1.18], [680, 0.94], [760, 1]);
		} else if (kind === 'land') {
			up = Math.abs(ring(t, 0, 0.055, 3.2, 140)) * close(t, E);
			r = ring(t, 0, 0.07, 3.2, 150) * close(t, E);
			flap = ring(t, 0, 0.06, 4, 130) * close(t, E);
			fs = 1 + ring(t, 0, 0.16, 4, 150) * close(t, E);
		} else {
			const e = Math.sin((t / E) * Math.PI);
			fs = 1 + 0.12 * Math.sin(t * 0.032) * e;
			r = 0.025 * Math.sin(t * 0.02) * e;
			turn = 0.1 * Math.sin((t / E) * Math.PI * 2);
		}
		this.part('S', 'medal', { px: this.rest('S', 'medal').x, py: this.rest('S', 'medal').y }, { r: turn });
		const m = { px: D.x, py: D.b, r, sx: s, sy: s, dy: -up };
		// the fuse stands on the bundle: its foot rides with it, the flame end whips about
		const X = (foot.x - m.px) * s;
		const Y = (foot.y - m.py) * s;
		const fx = m.px + X * Math.cos(r) - Y * Math.sin(r);
		const fy = m.py + X * Math.sin(r) + Y * Math.cos(r) - up;
		if (fs > 0.02) {
			const q = this.size(f);
			const a = r * 1.6 + 0.06 * Math.sin(t * 0.05) * Math.min(1, t / 80) * close(t, E);
			// the drawings' cord starts at their lower left corner
			const lx = (f === 'fuse2' ? 0.035 : F.x - foot.x - q.w / 2) + q.w / 2;
			const ly = -q.h / 2 + 0.01;
			this.put(f, fx + (lx * Math.cos(a) - ly * Math.sin(a)) * fs, fy + (lx * Math.sin(a) + ly * Math.cos(a)) * fs, a, fs);
		}
		if (kind === 'win') for (let i = 0; i < 6; i++) this.throwUp(i % 2 ? 'chip' : 'dia', t, 290 + i * 6, 330 + (i % 3) * 30, [D.x, D.y], [(i - 2.5) * 0.2, 0.05 + (i % 2) * 0.12], 0.3, 7, 2.4, false);
		this.part('S', 'dyna', m);
		if (kind === 'win') this.hit(t - 282, D.x, D.y - 0.03, 1.25, 0.1, 320);
		const R = this.rest('S', 'ribbon');
		this.part('S', 'ribbon', { px: R.x, py: R.y, r: flap * 0.6, sy: 1 + flap * 0.9, dy: Math.abs(flap) * 0.25 });
	}

	// ── POT the sack: squats, bursts open and throws its coins, swallows them and ties itself shut ──
	POT(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		const S = this.rest('POT', 'shut');
		const T = this.rest('POT', 'tag');
		let sy = 1;
		let r = 0;
		let tag = 0;
		const open = kind === 'win' && t > 165 && t < 610;
		if (kind === 'win') {
			sy = kf(t, [0, 1], [110, 0.8], [190, 1.14], [280, 0.95], [370, 1.03], [520, 1], [610, 0.84], [690, 1.07], [750, 0.985], [800, 1]);
			r = kf(t, [0, 0], [110, 0], [250, -0.09], [390, 0.08], [520, -0.05], [640, 0.02], [800, 0]);
			tag = ring(t, 120, 0.75, 2.7, 230) * close(t, E, 160);
		} else if (kind === 'land') {
			sy = 1 + ring(t, 0, -0.13, 3.6, 130) * close(t, E);
			tag = ring(t, 0, 0.45, 3, 200) * close(t, E, 160);
		} else {
			const e = Math.sin((t / E) * Math.PI);
			r = 0.045 * Math.sin((t / E) * Math.PI * 4) * e;
			tag = -0.22 * Math.sin((t / E) * Math.PI * 4 - 0.7) * e;
			sy = 1 + 0.03 * Math.sin((t / E) * Math.PI * 4) * e;
		}
		const m = { px: S.x, py: S.b, r, sy, sx: 1 + (1 - sy) * 0.8 };
		if (open) {
			const mouth = S.b - (this.size('POT.open').h - 0.1) * sy;
			// the coins leave the open mouth behind its front lip
			this.part('POT', 'open', { ...m, py: this.rest('POT', 'open').b, dy: S.b - this.rest('POT', 'open').b });
			for (let i = 0; i < 7; i++) this.throwUp(`coin${i}`, t, 170 + ((i * 3) % 7) * 17, 300 + (i % 3) * 32, [S.x + (i - 3) * 0.03, mouth + 0.02], [S.x + (i - 3) * 0.035, mouth + 0.04], 0.15 + 0.035 * ((i * 2) % 4), (i % 2 ? 6 : -6), 1.05);
		} else this.part('POT', 'shut', m);
		{
			// the tag hangs from its ring on the cord
			const hx = T.x - S.x;
			const hy = T.t + 0.02 - S.b;
			const X = hx * m.sx;
			const Y = hy * m.sy;
			const x = S.x + X * Math.cos(r) - Y * Math.sin(r);
			const y = S.b + X * Math.sin(r) + Y * Math.cos(r);
			const l = T.h / 2 - 0.02;
			this.put('POT.tag', x - Math.sin(tag) * l, y + Math.cos(tag) * l, tag);
		}
		if (kind === 'win') this.hit(t - 165, S.x, S.t + 0.07, 0.75);
	}

	// ── C the ore: a rock that will not sit still (what is inside wants out) ──
	C(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		const K = this.rest('C', 'rock');
		const e = kind === 'land' ? 1 : Math.sin((Math.min(t, E) / E) * Math.PI);
		const r = kind === 'land' ? ring(t, 0, 0.09, 3.4, 150) * close(t, E) : 0.07 * Math.sin((t / E) * Math.PI * 7) * e;
		const sy = kind === 'land' ? 1 + ring(t, 0, -0.1, 3.8, 120) * close(t, E) : 1 + 0.03 * Math.sin((t / E) * Math.PI * 6) * e;
		this.part('C', 'rock', { px: Math.sign(r) * K.w * 0.28, py: K.b, r, sy, sx: 1 + (1 - sy) * 0.7 });
		if (kind === 'idle') this.hit((t - 300) * 0.75, 0.12, -0.06, 0.42);
		if (kind === 'win') this.hit(t - 200, 0, 0, 0.8);
	}

	// ── OP the prize ore: hops off the board with a turn, coins jump from behind it, it stamps down ──
	OP(kind: ActKind, t: number) {
		const E = RIG_MS[kind];
		let up = 0;
		let s = 1;
		let r = 0;
		if (kind === 'win') {
			up = kf(t, [0, 0], [110, -0.012], [270, 0.085], [340, 0.085], [450, 0], [800, 0]);
			s = kf(t, [0, 1], [110, 0.9], [270, 1.09], [350, 1.09], [450, 0.94], [540, 1.03], [620, 1]);
			r = kf(t, [0, 0], [110, 0.05], [240, -0.17], [370, 0.15], [470, -0.05], [560, 0.02], [660, 0]);
			for (let i = 0; i < 7; i++) this.throwUp(`coin${i}`, t, 150 + i * 9, 360 + (i % 3) * 40, [(i - 3) * 0.1, -0.05], [(i - 3) * 0.19, 0.1 + Math.abs(i - 3) * 0.05], 0.52 - Math.abs(i - 3) * 0.07, (i % 2 ? 6 : -6), 1.15);
		} else {
			r = kind === 'land' ? ring(t, 0, 0.08, 3.2, 150) * close(t, E) : 0;
		}
		this.part('OP', 'plate', { px: 0, py: 0, r, sx: s, sy: s, dy: -up });
		if (kind === 'win') {
			this.hit(t - 450, -0.36, 0.3, 0.45, 0, 300);
			this.hit(t - 450, 0.36, 0.3, 0.45, 0.4, 300);
		}
	}
}
