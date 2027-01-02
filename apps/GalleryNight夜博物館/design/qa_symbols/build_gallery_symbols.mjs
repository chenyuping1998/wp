// Gallery Night's thirteen cards as Spine 4.3 skeletons, each with its own acts (2026-12-25, user: 加強獎圖動態).
//
//   python design/qa_symbols/cut_gallery_parts.py                      (once: the few small extra pieces)
//   node --experimental-strip-types design/qa_symbols/build_gallery_symbols.mjs [--only l1,h2] [--out dir]
//
// Replaces build_symbol_spine.mjs for this game. That one played one shared beat on every card (a pop, a tilt, the
// same three swells), so the lows were the same glyph pop four times and a landing was a 0.24 s twitch. Now a card
// does what the thing on it does:
//
//   L1 palette   tips back like a plate; its three dabs jump one after the other and come up red, blue and green
//   L2 brush     winds up, twirls once and leaves a ring of paint; the bristles drag behind and whip through
//   L3 bust      sinks on its two posts, shoots up on them like springs, sways and drops back onto the plinth
//   L4 key       goes in, turns a full turn in the lock (bow first, bit last), clacks and jumps back out
//   H1 prince    throws the cape open, chin up, and pats his chest twice
//   H2 lady      lifts the rose, closes her eyes over it; petals come loose and fall out of the picture
//   H3 scholar   raises the book, three pages turn, then he looks up from it and the hat's tail flips
//   H4 general   thumps his chest twice: the cap hops, the epaulettes fly out, the moustache curls up
//   WILD         the gold relief wakes with its person's own habit and W I L D hops along the plaque
//   SCATTER      the sunburst turns, the lit museum's doors swing open and the moon swings over the roof
//
// Through a win the person also comes out of the painting: the upper half of the frame goes behind them.
//
//   win 0.97 s   big, three beats, everything loose follows late
//   land 0.6 s   the same things taking the stop, most of it in the first 0.3 s (a win may start 0.36 s after)
//   idle 1.2 s   one small gesture; frames, plaque and sunburst stay still
//
// Every clip starts and ends exactly on the still card (Rig.clip refuses one that does not).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { D, K, Rig, blob, chase, clamp01, dent, hop, kick, late, pulse, ramp, smooth, sum, times, trail, withRegions } from './symbol_rig_kit.mjs';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const arg = (n) => { const i = process.argv.indexOf(n); return i < 0 ? null : process.argv[i + 1]; };
const only = arg('--only')?.split(',');
const outDir = arg('--out') ? path.resolve(arg('--out')) : path.join(app, 'static/assets/symbolSpine');
const read = (f) => JSON.parse(fs.readFileSync(path.join(app, f), 'utf8'));
const B = await import(pathToFileURL(path.join(app, 'src/game/symbolBody.ts')).href);
const bodies = read('src/game/symbolBodies.json').bodies;
const rigs = read('src/game/artBriefSymbols.json').rigs;
const cuts = read('design/qa_symbols/gallery_cuts.json');
fs.mkdirSync(outDir, { recursive: true });

const CLIPS = { win: 0.97, idle: 1.2, land: 0.6 };
const WIN = CLIPS.win, IDLE = CLIPS.idle, LAND = CLIPS.land;
const DEG = 180 / Math.PI;
const SPINE = 'f2c94cff', LOOSE = '27ae60ff', PROP = '56ccf2ff';
const span = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => a + ((b - a) * i) / n);
const one = () => 1;

/** the form light through a clip: the warm key swells with the act, the cool one crosses as things turn */
const light = (swell, cross) => ({ rimL: (t) => 0.302 + swell(t), ...(cross ? { rimR: cross } : {}) });
const actLight = light((t) => 0.34 * pulse(t, 0.12, 0.84, 0.16, 0.22), (t) => 0.34 * pulse(t, 0.3, 0.66, 0.14, 0.18));
const landLight = light((t) => 0.26 * pulse(t, 0.01, 0.3, 0.06, 0.22));
const idleLight = light((t) => 0.14 * Math.sin((Math.PI * t) / IDLE) ** 2);

const CARDS = {};

// ── L1: the palette ──────────────────────────────────────────────────────────
CARDS.l1 = (r) => {
	r.bone('base', 'content', 254, 259, 0, 60, SPINE);
	const dabs = cuts.l1_dabs.dabs, rects = Object.values(dabs).map((d) => d.card);
	for (const [n, { card: [x0, y0, x1, y1] }] of Object.entries(dabs)) r.bone(`dab${n}`, 'base', (x0 + x1) / 2, y1 - 6, 0, 20, PROP);
	const xs = [104, 146, 190, 230, 260, 268, 301, 321, 325, 362, 404], ys = [117, 144, 171, 200, 229, 234, 264, 295, 326, 356, 401];
	const inDab = (x, y) => rects.some(([x0, y0, x1, y1]) => x > x0 && x < x1 && y > y0 && y < y1);
	const quad = ([x0, y0, x1, y1]) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
	r.mesh('glyph', 'content', 'l1_glyph', [
		{ xs, ys, skip: inDab, bone: 'base' },
		...Object.entries(dabs).map(([n, d]) => ({ poly: quad(d.card), bone: `dab${n}` })),
	]);
	r.rims('glyph', 'l1_glyph');
	for (const [n, { card, uv }] of Object.entries(dabs)) {
		r.mesh(`paint${n}`, 'content', 'l1_dabs', [{ poly: quad(card), bone: `dab${n}`, uv: (x, y) => [uv[0] + x - card[0], uv[1] + y - card[1]] }], { alpha: 0, size: cuts.l1_dabs.size, name: `paint${n}` });
	}
	/** one dab's jump: off at t0, back at t1, then a small bounce */
	const jump = (t0, t1, h, b = 0.18) => {
		const t2 = t1 + (t1 - t0) * 0.42;
		return {
			dy: (t) => -hop(t, t0, t1, h) - hop(t, t1, t2, h * b),
			sy: (t) => 1 - 0.3 * dent(t, t1, 0.11) - 0.14 * dent(t, t2, 0.08) + 0.26 * pulse(t, t0, t0 + (t1 - t0) * 0.5, 0.03, 0.07) + 0.2 * pulse(t, t1 - 0.07, t1, 0.05, 0.02) - 0.16 * pulse(t, t0 - 0.08, t0 + 0.01, 0.05, 0.02),
			sx: (t) => 1 + 0.24 * dent(t, t1, 0.11) + 0.12 * dent(t, t2, 0.08) - 0.16 * pulse(t, t0, t0 + (t1 - t0) * 0.5, 0.03, 0.07) + 0.12 * pulse(t, t0 - 0.08, t0 + 0.01, 0.05, 0.02),
		};
	};
	{
		const T = WIN, J = { A: [0.2, 0.47], B: [0.3, 0.58], C: [0.4, 0.69] };
		const thud = (t) => Object.values(J).reduce((s, [, b]) => s + kick(t, b, 9, 5, 14, T), 0);
		const b = {
			base: {
				rot: chase(K([0, 0], [0.1, 7], [0.27, -17], [0.68, -13], [0.86, 5], [T, 0]), T, 0.03, 0.7),
				dy: sum(chase(K([0, 0], [0.1, 10], [0.27, -26], [0.68, -20], [0.86, 6], [T, 0]), T, 0.02, 0.8), thud),
				sx: K([0, 1], [0.1, 1.05], [0.27, 1.12], [0.68, 1.1], [0.86, 0.98], [T, 1]),
				sy: K([0, 1], [0.1, 0.93], [0.27, 1.03], [0.68, 1.02], [0.86, 0.98], [T, 1]),
			},
		};
		for (const [n, [a, z]] of Object.entries(J)) b[`dab${n}`] = jump(a, z, 104);
		const s = Object.fromEntries(Object.entries(J).map(([n, [a]], k) => [`paint${n}`, (t) => smooth((t - a + 0.02) / 0.05) * smooth((0.86 + 0.03 * k - t) / 0.1)]));
		r.clip('win', T, b, { ...s, ...light((t) => 0.5 * pulse(t, 0.12, 0.84, 0.14, 0.2), (t) => 0.4 * pulse(t, 0.24, 0.6, 0.1, 0.16)) });
	}
	{
		const T = LAND;
		const b = { base: {
			rot: (t) => kick(t, 0.03, 9, 3.4, 7.5, T),
			dy: chase(K([0, 0], [0.05, -10], [0.1, 9], [0.2, -5], [0.3, 1], [T, 0]), T, 0.015, 0.8),
			sy: K([0, 1], [0.05, 1.04], [0.1, 0.88], [0.2, 1.04], [0.32, 1], [T, 1]),
			sx: K([0, 1], [0.05, 0.98], [0.1, 1.07], [0.2, 0.98], [0.32, 1], [T, 1]),
		} };
		for (const [n, a, z] of [['A', 0.09, 0.27], ['B', 0.12, 0.32], ['C', 0.15, 0.38]]) b[`dab${n}`] = jump(a, z, 40);
		r.clip('land', T, b, landLight);
	}
	{
		const T = IDLE;
		const b = { base: { rot: chase(K([0, 0], [0.24, -7], [0.78, -6], [1.02, 1.5], [T, 0]), T, 0.05, 0.75), dy: K([0, 0], [0.26, -7], [0.78, -6], [1.02, 1], [T, 0]) } };
		for (const [n, a] of [['A', 0.26], ['B', 0.4], ['C', 0.54]]) b[`dab${n}`] = jump(a, a + 0.26, 26);
		r.clip('idle', T, b, idleLight);
	}
};

// ── L2: the brush ────────────────────────────────────────────────────────────
CARDS.l2 = (r) => {
	// along the brush: s = 0 at the end of the handle, 397 at the point of the bristles
	const A = { x: 130, y: 398, angle: -Math.atan2(286, 275) * DEG };
	const at = (s) => [A.x + s * Math.cos(A.angle / DEG), A.y + s * Math.sin(A.angle / DEG)];
	const up = -A.angle; // world angle, y up
	const P = 196;
	r.bone('brush', 'content', ...at(P), 0, 60, SPINE);
	r.bone('grip', 'brush', ...at(150), up + 180, 140, LOOSE);
	r.bone('neck', 'brush', ...at(236), up, 34, LOOSE);
	r.bone('tuft', 'neck', ...at(270), up, 50, LOOSE);
	r.bone('tip', 'tuft', ...at(322), up, 70, LOOSE);
	const along = (x, y) => (x - A.x) * Math.cos(A.angle / DEG) + (y - A.y) * Math.sin(A.angle / DEG);
	const weights = (x, y) => {
		const s = along(x, y);
		if (s < 236) { const g = 1 - ramp(s, 70, 190); return [['grip', g], ['brush', 1 - g]]; }
		if (s < 262) { const u = ramp(s, 232, 262); return [['brush', 1 - u], ['neck', u]]; }
		if (s < 316) { const u = ramp(s, 262, 316); return [['neck', 1 - u], ['tuft', u]]; }
		const u = ramp(s, 316, 380); return [['tuft', 1 - u], ['tip', u]];
	};
	// the ring of paint: arcs over one picture, each its own slot, coming up as the bristles pass and drying off in order
	const N = 16, [cx, cy] = at(P), ring = cuts.l2_ring, k = ring.size[0] / ring.span;
	r.bone('ring', 'content', cx, cy, 0, 40, PROP);
	const arc = (i) => {
		const seg = 3, pts = [], tri = [];
		for (let q = 0; q <= seg; q++) {
			const a = (ring.start + (360 * (i + q / seg)) / N) / DEG;
			for (const rr of ring.r) pts.push([cx + rr * Math.cos(a), cy + rr * Math.sin(a)]);
			if (q) { const o = q * 2; tri.push([o - 2, o - 1, o], [o, o - 1, o + 1]); }
		}
		return { poly: pts, tri, bone: 'ring', uv: (x, y) => [(x - cx) * k + ring.size[0] / 2, (y - cy) * k + ring.size[1] / 2] };
	};
	for (let i = 0; i < N; i++) r.mesh(`stroke${i}`, 'content', 'l2_ring', [arc(i)], { alpha: 0, size: ring.size, name: `stroke${i}` });
	r.mesh('glyph', 'content', 'l2_glyph', [{ axis: A, ss: [-14, 40, 90, 130, 165, 200, 224, 240, 256, 274, 292, 312, 332, 354, 378, 410], ts: [-74, -34, 0, 34, 74], weights }]);
	r.rims('glyph', 'l2_glyph');
	/** the bristles and the handle's end bend against the way the brush is turned and whip through when it stops */
	const bend = (rot, T, k, cap) => {
		const rate = (t) => (rot(Math.min(T, t + 0.012)) - rot(Math.max(0, t - 0.012))) / 0.024;
		const push = (t) => Math.max(-cap, Math.min(cap, -k * rate(t))) * smooth(t / 0.03) * smooth((T - t) / 0.1);
		const f = (lag, z, g) => { const c = chase(push, T, lag, z); return (t) => g * c(t); };
		return { neck: { rot: f(0.03, 0.45, 0.35) }, tuft: { rot: f(0.045, 0.34, 0.75) }, tip: { rot: f(0.06, 0.28, 1) }, grip: { rot: f(0.04, 0.5, 0.35) } };
	};
	{
		const T = WIN, go = 0.13, stop = 0.55;
		const rot = K([0, 0], [go, -34], [0.34, 170], [stop, 374], [0.68, 354], [0.8, 363], [T, 360]);
		const b = {
			brush: {
				rot,
				dy: K([0, 0], [go, 12], [0.34, -20], [stop, -8], [0.7, 4], [T, 0]),
				sx: K([0, 1], [go, 0.96], [0.34, 1.12], [stop, 1.16], [0.72, 1.02], [T, 1]),
				sy: K([0, 1], [go, 0.96], [0.34, 1.12], [stop, 1.16], [0.72, 1.02], [T, 1]),
			},
			...bend(rot, T, 0.028, 26),
			// it lifts off as it dries, and comes home while nobody sees it
			ring: { rot: K([0, 0], [stop, 0], [0.88, 12], [T, 0]), sx: K([0, 1], [stop, 1], [0.88, 1.08], [T, 1]), sy: K([0, 1], [stop, 1], [0.88, 1.08], [T, 1]) },
		};
		const s = {};
		for (let i = 0; i < N; i++) {
			const want = (360 * (i + 0.2)) / N;
			let when = go; while (rot(when) < want && when < stop) when += 0.004;
			const dry = 0.7 + (0.17 * i) / N;
			s[`stroke${i}`] = (t) => smooth((t - when) / 0.03) * smooth((dry + 0.08 - t) / 0.09);
		}
		r.clip('win', T, b, { ...s, ...light((t) => 0.5 * pulse(t, 0.12, 0.84, 0.14, 0.2), (t) => 0.4 * pulse(t, 0.3, 0.66, 0.1, 0.16)) });
	}
	{
		// lands on the end of its handle: the handle gives, the bristles nod over and whip back
		const T = LAND;
		const rot = chase(K([0, 0], [0.04, -4], [0.12, 13], [0.24, -7], [0.36, 2.5], [T, 0]), T, 0.012, 0.8);
		r.clip('land', T, {
			brush: { rot, dy: K([0, 0], [0.04, -13], [0.1, 12], [0.2, -6], [0.32, 1], [T, 0]), dx: K([0, 0], [0.1, -5], [0.22, 3], [T, 0]) },
			neck: { rot: (t) => kick(t, 0.07, 9, 4.2, 9, T) }, tuft: { rot: (t) => kick(t, 0.075, 17, 4.2, 8, T) }, tip: { rot: (t) => kick(t, 0.085, 24, 4.2, 7.5, T) },
			grip: { rot: (t) => kick(t, 0.06, -9, 4.6, 10, T) },
		}, landLight);
	}
	{
		// one light flick
		const T = IDLE;
		const rot = chase(K([0, 0], [0.32, -11], [0.5, 13], [0.74, -2], [T, 0]), T, 0.03, 0.75);
		r.clip('idle', T, { brush: { rot, dy: K([0, 0], [0.34, 3], [0.52, -9], [0.8, 0], [T, 0]) }, ...bend(rot, T, 0.17, 24) }, idleLight);
	}
};

// ── L3: the bust ─────────────────────────────────────────────────────────────
CARDS.l3 = (r) => {
	r.bone('plinth', 'content', 255, 424, 0, 60, SPINE);
	r.bone('bust', 'plinth', 254, 384, 0, 60, SPINE);
	r.bone('head', 'bust', 252, 288, 0, 40, LOOSE);
	const weights = (x, y) => {
		if (y > 404) return [['plinth', 1]];
		if (y > 384) { const u = (404 - y) / 20; return [['plinth', 1 - u], ['bust', u]]; }
		const h = ramp(y, 318, 256);
		return [['bust', 1 - h], ['head', h]];
	};
	r.mesh('glyph', 'content', 'l3_glyph', [{ xs: [128, 162, 196, 222, 250, 278, 306, 342, 380], ys: [84, 112, 140, 168, 196, 222, 246, 266, 286, 306, 328, 356, 384, 404, 432], weights }]);
	r.rims('glyph', 'l3_glyph');
	{
		const T = WIN;
		// sinks, shoots up on its two posts, sways on them, is pulled back down
		const dy = K([0, 0], [0.13, 15], [0.29, -74], [0.4, -50], [0.51, -65], [0.62, -57], [0.79, 13], [0.88, -5], [T, 0]);
		const sway = (t) => 13 * Math.sin(2 * Math.PI * 2.7 * (t - 0.2)) * pulse(t, 0.2, 0.78, 0.1, 0.16);
		r.clip('win', T, {
			plinth: { sx: (t) => 1 + 0.09 * dent(t, 0.13, 0.14) + 0.12 * dent(t, 0.79, 0.13), sy: (t) => 1 - 0.12 * dent(t, 0.13, 0.14) - 0.16 * dent(t, 0.79, 0.13) },
			bust: {
				dy, rot: sway, dx: (t) => 1.7 * sway(t),
				sx: K([0, 1], [0.13, 1.1], [0.27, 0.93], [0.42, 1.08], [0.62, 1.06], [0.79, 1.1], [0.88, 0.99], [T, 1]),
				sy: K([0, 1], [0.13, 0.88], [0.27, 1.12], [0.42, 1.06], [0.62, 1.06], [0.79, 0.88], [0.88, 1.02], [T, 1]),
			},
			head: { rot: sum(trail(sway, T, 0.09, 0.3, 1.1), K([0, 0], [0.13, 9], [0.3, -12], [0.62, -8], [0.8, 8], [0.9, -2], [T, 0])) },
		}, light((t) => 0.5 * pulse(t, 0.14, 0.8, 0.14, 0.2), (t) => 0.4 * pulse(t, 0.3, 0.7, 0.1, 0.16)));
	}
	{
		// set down on its plinth: the posts give, the head nods a beat later
		const T = LAND;
		r.clip('land', T, {
			plinth: { sx: (t) => 1 + 0.1 * dent(t, 0.09, 0.16), sy: (t) => 1 - 0.14 * dent(t, 0.09, 0.16) },
			bust: { dy: K([0, 0], [0.045, -26], [0.1, 15], [0.19, -11], [0.28, 4], [0.38, 0], [T, 0]), sx: K([0, 1], [0.045, 0.96], [0.1, 1.08], [0.19, 0.98], [0.3, 1], [T, 1]), sy: K([0, 1], [0.045, 1.05], [0.1, 0.88], [0.19, 1.04], [0.3, 1], [T, 1]) },
			head: { rot: (t) => kick(t, 0.085, 15, 3.4, 8, T), dy: (t) => kick(t, 0.085, 7, 4, 9, T) },
		}, landLight);
	}
	{
		// lifts its chin and looks round
		const T = IDLE;
		const h = chase(K([0, 0], [0.16, 4], [0.44, -13], [0.76, -11], [1.0, 2], [T, 0]), T, 0.05, 0.7);
		r.clip('idle', T, {
			bust: { rot: K([0, 0], [0.42, -3], [0.78, -2.5], [T, 0]), dy: K([0, 0], [0.16, 4], [0.42, -13], [0.78, -11], [1.02, 2], [T, 0]) },
			head: { rot: h, dx: times(-0.35, h) },
		}, idleLight);
	}
};

// ── L4: the key ──────────────────────────────────────────────────────────────
CARDS.l4 = (r) => {
	r.bone('hang', 'content', 254, 106, 0, 40, SPINE);
	r.bone('key', 'hang', 254, 300, 0, 60, SPINE);
	// each turned on its own, side by side (one inside the other would divide by the other's edge-on)
	r.bone('shaft', 'key', 254, 300, 0, 30, LOOSE);
	r.bone('bow', 'key', 254, 244, 0, 40, LOOSE);
	r.bone('bit', 'key', 254, 340, 0, 40, LOOSE);
	const weights = (x, y) => {
		if (y < 300) { const u = ramp(y, 292, 250); return [['shaft', 1 - u], ['bow', u]]; }
		const u = ramp(y, 306, 334); return [['shaft', 1 - u], ['bit', u]];
	};
	r.mesh('glyph', 'content', 'l4_glyph', [{ xs: [168, 190, 222, 254, 286, 318, 340], ys: [84, 110, 140, 172, 204, 232, 252, 272, 292, 308, 324, 340, 364, 390, 430], weights }]);
	r.rims('glyph', 'l4_glyph');
	/** a turn round its own shaft, seen from the front */
	const face = (deg) => (t) => { const c = Math.cos(deg(t) / DEG); return Math.sign(c || 1) * Math.max(0.05, Math.abs(c)); };
	{
		const T = WIN;
		const turn = K([0, 0], [0.24, 0], [0.32, -22], [0.62, 372], [0.7, 360], [T, 360]);
		r.clip('win', T, {
			hang: { rot: (t) => kick(t, 0.63, 11, 4.2, 7, T) - 7 * pulse(t, 0.3, 0.62, 0.12, 0.05) },
			key: {
				dy: K([0, 0], [0.12, -30], [0.23, 30], [0.31, 24], [0.6, 26], [0.7, -26], [0.84, 5], [T, 0]),
				sx: K([0, 1], [0.12, 0.97], [0.23, 1.08], [0.32, 1.04], [0.62, 1.06], [0.7, 1.15], [0.84, 0.99], [T, 1]),
				sy: K([0, 1], [0.12, 1.06], [0.23, 0.9], [0.32, 0.97], [0.6, 0.97], [0.7, 1.14], [0.84, 0.99], [T, 1]),
			},
			bow: { sx: face(turn) }, shaft: { sx: face(late(turn, T, 0.008)) }, bit: { sx: face(late(turn, T, 0.018)) },
		}, light((t) => 0.35 * pulse(t, 0.14, 0.84, 0.1, 0.2) + 0.33 * pulse(t, 0.6, 0.82, 0.04, 0.18), (t) => 0.5 * pulse(t, 0.34, 0.62, 0.08, 0.1)));
	}
	{
		// drops onto its hook and swings from the bow
		const T = LAND;
		r.clip('land', T, {
			hang: { rot: (t) => kick(t, 0.05, 17, 2.7, 5.6, T), dy: K([0, 0], [0.04, -9], [0.09, 11], [0.17, -5], [0.27, 0], [T, 0]) },
			key: { rot: (t) => kick(t, 0.1, 5, 2.7, 6, T), sx: (t) => 1 - 0.2 * Math.sin(Math.PI * clamp01((t - 0.05) / 0.36)) ** 2 },
		}, landLight);
	}
	{
		// hangs, and turns a little one way and the other
		const T = IDLE, turn = K([0, 0], [0.34, 52], [0.74, -40], [T, 0]);
		r.clip('idle', T, { hang: { rot: chase(K([0, 0], [0.28, 6], [0.62, -6], [0.92, 2.5], [T, 0]), T, 0.04, 0.6) }, bow: { sx: face(turn) }, shaft: { sx: face(late(turn, T, 0.02)) }, bit: { sx: face(late(turn, T, 0.04)) } }, idleLight);
	}
};

// ── the people ───────────────────────────────────────────────────────────────
// The spine as before (itemBase hips, itemMid chest, itemTop head, look = the face sliding over the head: a turn), the
// weights from game/symbolBody.ts; on top of them each person's own loose ends and hands, as regions of the same mesh.
const person = (r, id, { regions = [], under } = {}) => {
	const spec = bodies[id], [hx, hy] = spec.head, neck = spec.neck, mid = neck + 0.45 * (512 - neck);
	r.bone('itemBase', 'content', hx, 512, 90, 512 - mid, SPINE);
	r.bone('itemMid', 'itemBase', hx, mid, 90, mid - neck, SPINE);
	r.bone('itemTop', 'itemMid', hx, neck, 90, Math.max(40, neck - (hy - spec.r)), SPINE);
	r.bone('look', 'itemTop', hx, hy, 90, 0, 'e67e22ff');
	// symbolBody.ts pins the picture to every side of the window; here the head has to leave by the top, and a WILD's
	// chest rides up behind the plaque, so only the foot stays sewn on, and the sides by half
	const at = new Float32Array(2);
	const field = (side) => (x, y) => {
		at[0] = x; at[1] = y;
		const w = B.bodyWeights({ ...spec, window: [spec.window[0] - side, -512, spec.window[2] + side, 475] }, at), head = w[0], keep = Math.min(w[2], head), chest = (1 - head) * w[1];
		return [['itemTop', head - keep], ['look', keep], ['itemMid', chest], ['plate', Math.max(0, 1 - head - chest)]].filter(([, k]) => k > 0);
	};
	const base = field(16), free = field(512);
	const loose = regions.map((g) => { const [first, ...rest] = g.at; const names = rest.length ? [g.bone, ...rest.map((_, i) => `${g.bone}${i + 2}`)] : [g.bone]; [first, ...rest].forEach(([x, y], i) => r.bone(names[i], i ? names[i - 1] : g.parent, x, y, 0, 20, LOOSE)); return { ...g, bones: names }; });
	return { spec, free, weights: withRegions(base, loose) };
};
/** the ink's box, padded, as grid lines */
const lines = ([x0, y0, x1, y1], cell, pad = 6) => {
	const a = Math.max(0, x0 - pad), b = Math.max(0, y0 - pad), c = Math.min(512, x1 + pad), d = Math.min(512, y1 + pad);
	return { xs: span(a, c, Math.max(2, Math.round((c - a) / cell))), ys: span(b, d, Math.max(2, Math.round((d - b) / cell))) };
};
/** how far along the line a → b a point is, 0..1 */
const along = (a, b) => (x, y) => ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2);
/** the painted frame over the picture, in two halves: a win takes the upper one away, so the head comes out in front of it */
const frame = (r, path) => {
	const Y = 262;
	r.mesh('frame', 'plate', path, [{ poly: [[0, Y], [512, Y], [512, 512], [0, 512]], bone: 'plate' }], { name: 'frame_low' });
	r.mesh('frameTop', 'plate', path, [{ poly: [[0, 0], [512, 0], [512, Y], [0, Y]], bone: 'plate' }], { name: 'frame_top' });
};
const OUT = { frameTop: { steps: [[0, 1], [0.03, 0], [0.93, 1]] } };
/** the picture coming forward: [t, 0..1] keys → rise and size from the foot of the window */
const forward = (T, amp, rise, ...keys) => { const k = chase(K(...keys), T, 0.018, 0.85); return { dy: (t) => -rise * k(t), sx: (t) => 1 + amp * 0.92 * k(t), sy: (t) => 1 + amp * k(t) }; };
const POP = [[0, 0], [0.11, -0.22], [0.29, 1.04], [0.42, 0.74], [0.57, 0.98], [0.72, 0.84], [0.87, -0.05], [WIN, 0]];
const LANDING = [[0, 0], [0.045, 0.32], [0.1, -0.62], [0.2, 0.26], [0.3, -0.06], [LAND, 0]];

// ── H1: the prince ───────────────────────────────────────────────────────────
const hairH1 = { bone: 'hair', parent: 'itemTop', at: [[262, 112]], mask: (x, y) => ramp(x, 268, 186) * ramp(y, 250, 186) };
const patH1 = { bone: 'pat', parent: 'itemMid', at: [[300, 396]], mask: blob(300, 392, 118, 92, 0.42) };
const princeHead = (T, k) => {
	const head = chase(K([0, 0], [0.12, 7], [0.32, -10], [0.62, -8], [0.84, 2], [T, 0]), T, 0.03, 0.7);
	return {
		itemBase: { rot: times(k, K([0, 0], [0.11, 3], [0.3, -4.5], [0.6, -3.6], [0.84, 1], [T, 0])), sy: K([0, 1], [0.11, 0.975], [0.32, 1.055], [0.6, 1.05], [0.86, 0.995], [T, 1]) },
		itemTop: { rot: times(k, head) },
		look: { dx: times(k, K([0, 0], [0.12, -5], [0.32, 11], [0.6, 9], [0.86, 0], [T, 0])), dy: times(k, K([0, 0], [0.12, 9], [0.32, -15], [0.6, -12], [0.86, 0], [T, 0])) },
		hair: { rot: sum(trail(head, T, 0.1, 0.3, 1.5), (t) => 5 * Math.sin(2 * Math.PI * 2.6 * (t - 0.3)) * pulse(t, 0.3, 0.86, 0.1, 0.2)) },
	};
};
const princeLand = (T) => ({
	itemTop: { dy: (t) => kick(t, 0.075, 12, 3.6, 8, T), rot: (t) => kick(t, 0.075, 7, 3.2, 8, T) },
	hair: { rot: (t) => kick(t, 0.09, -16, 3.4, 6.5, T) },
});
const princeIdle = (T) => {
	const head = chase(K([0, 0], [0.34, 5], [0.72, 4.5], [0.98, -1], [T, 0]), T, 0.05, 0.75);
	return {
		itemBase: { sy: K([0, 1], [0.5, 1.022], [T, 1]), rot: K([0, 0], [0.4, 1.2], [0.8, 1], [T, 0]) },
		itemTop: { rot: head },
		look: { dx: K([0, 0], [0.28, 13], [0.74, 12], [1.02, 0], [T, 0]), dy: K([0, 0], [0.3, 4], [0.74, 3], [T, 0]) },
		hair: { rot: sum(trail(head, T, 0.1, 0.35, 1.2), (t) => 5.5 * Math.sin((2 * Math.PI * t) / 0.6) * Math.sin((Math.PI * t) / T) ** 2) },
	};
};
CARDS.h1 = (r, id) => {
	const { free, weights } = person(r, id, { regions: [hairH1, patH1] });
	r.mesh('body', 'content', 'h1_body', [{ ...lines([40, 35, 471, 511], 25), weights }]);
	r.mesh('eyes', 'content', 'h1_eyes', [{ ...lines([275, 125, 341, 163], 24), weights }], { alpha: 0 });
	r.rims('body', 'h1_body');
	// the cape: the shoulders ride the chest, below them each half hangs on its own two links and swings open
	const wing = (side, ax, bx) => {
		r.bone(`cape${side}`, 'itemMid', ax, 318, 0, 60, PROP);
		r.bone(`cape${side}2`, `cape${side}`, bx, 420, 0, 60, PROP);
	};
	wing('L', 158, 118); wing('R', 360, 402);
	const drape = (side) => { const half = withRegions(free, [{ bones: [`cape${side}`, `cape${side}2`], mask: () => 1, along: (x, y) => ramp(y, 308, 408) * 0.5 + 0.5 * ramp(y, 392, 500) }]); return half; };
	const L = drape('L'), R = drape('R');
	r.mesh('cape', 'content', 'h1_prop', [{ xs: [14, 48, 84, 122, 150, 172, 200, 256, 312, 346, 368, 396, 430, 462, 498], ys: [264, 292, 316, 338, 362, 388, 416, 446, 478, 512], weights: (x, y) => (x < 256 ? L : R)(x, y) }]);
	r.mesh('hand', 'content', 'h1_hand_occlusion', [{ ...lines([241, 347, 364, 444], 24), weights }]);
	frame(r, 'h1_frame');
	/** both halves of the cape by one angle: out is out on either side, the hems late */
	const capes = (T, f, lag = 0.09, z = 0.36) => { const hem = trail(f, T, lag, z, 0.95), g = late(f, T, 0.015), hem2 = trail(g, T, lag * 1.1, z, 0.95); return { capeL: { rot: f }, capeL2: { rot: hem }, capeR: { rot: (t) => -g(t) }, capeR2: { rot: (t) => -hem2(t) } }; };
	{
		const T = WIN;
		const open = K([0, 0], [0.12, -2], [0.3, 25], [0.45, 17], [0.6, 22], [0.84, -2], [T, 0]);
		r.clip('win', T, {
			content: forward(T, 0.13, 12, ...POP), ...princeHead(T, 1), ...capes(T, open),
			// two pats on the heart
			pat: { dx: (t) => -7 * pulse(t, 0.2, 0.34, 0.1, 0.03) - 8 * pulse(t, 0.36, 0.52, 0.1, 0.03), dy: (t) => -10 * pulse(t, 0.2, 0.34, 0.1, 0.03) + 6 * dent(t, 0.34, 0.12) - 12 * pulse(t, 0.37, 0.52, 0.1, 0.03) + 7 * dent(t, 0.52, 0.14), sx: (t) => 1 + 0.07 * pulse(t, 0.2, 0.34, 0.1, 0.03) + 0.08 * pulse(t, 0.37, 0.52, 0.1, 0.03), sy: (t) => 1 + 0.07 * pulse(t, 0.2, 0.34, 0.1, 0.03) + 0.08 * pulse(t, 0.37, 0.52, 0.1, 0.03) },
			itemMid: { sy: (t) => 1 - 0.03 * dent(t, 0.34, 0.14) - 0.035 * dent(t, 0.52, 0.16) },
		}, { ...OUT, eyes: (t) => pulse(t, 0.3, 0.6, 0.035, 0.04), ...actLight });
	}
	{
		const T = LAND;
		const billow = (t) => kick(t, 0.05, 32, 2.3, 5, T);
		r.clip('land', T, { content: forward(T, 0.07, 13, ...LANDING), ...princeLand(T), ...capes(T, billow, 0.07, 0.4), pat: { dy: (t) => kick(t, 0.08, 6, 4, 9, T) } }, landLight);
	}
	{
		const T = IDLE;
		const air = (t) => 6 * Math.sin((2 * Math.PI * t) / 1.2 - 0.4) * Math.sin((Math.PI * t) / T) ** 2 + 3 * Math.sin((Math.PI * t) / T) ** 2;
		r.clip('idle', T, { ...princeIdle(T), ...capes(T, air, 0.12, 0.4) }, { eyes: (t) => pulse(t, 0.5, 0.62, 0.03, 0.035), ...idleLight });
	}
	return ['plate', 'frame', 'frameTop'];
};

// ── H2: the lady ─────────────────────────────────────────────────────────────
const ribbonH2 = { bone: 'ribbon', parent: 'itemTop', at: [[340, 116], [352, 164]], mask: (x, y) => ramp(x, 280, 338) * ramp(y, 100, 128) * ramp(y, 246, 224), along: along([338, 112], [360, 214]) };
const curlH2 = { bone: 'curl', parent: 'itemTop', at: [[190, 116]], mask: (x, y) => ramp(x, 184, 171) * ramp(y, 104, 140) * ramp(y, 246, 192) };
const ladyHead = (T, head, k = 1) => ({
	itemTop: { rot: times(k, head) },
	ribbon: { rot: sum(trail(head, T, 0.1, 0.34, 1.3), (t) => 7 * Math.sin(2 * Math.PI * 2.4 * t) * pulse(t, 0.12, T - 0.02, 0.2, 0.25)) },
	ribbon2: { rot: sum(trail(head, T, 0.17, 0.3, 1.2), (t) => 11 * Math.sin(2 * Math.PI * 2.4 * (t - 0.09)) * pulse(t, 0.16, T - 0.02, 0.2, 0.25)) },
	curl: { rot: trail(head, T, 0.09, 0.36, 0.85) },
});
const ladyLand = (T) => ({
	itemTop: { dy: (t) => kick(t, 0.075, 11, 3.6, 8, T), rot: (t) => kick(t, 0.075, -6.5, 3.2, 8, T) },
	ribbon: { rot: (t) => kick(t, 0.08, 19, 2.8, 5.4, T) }, ribbon2: { rot: (t) => kick(t, 0.12, 27, 2.8, 5, T) }, curl: { rot: (t) => kick(t, 0.085, 13, 3.4, 6.5, T) },
});
const ladyIdle = (T) => {
	const head = chase(K([0, 0], [0.4, -6], [0.8, -5], [1.04, 1], [T, 0]), T, 0.05, 0.8);
	return {
		itemBase: { sy: K([0, 1], [0.5, 1.02], [T, 1]) },
		...ladyHead(T, head),
		look: { dx: K([0, 0], [0.42, -7], [0.8, -6], [T, 0]), dy: K([0, 0], [0.42, 9], [0.8, 8], [T, 0]) },
	};
};
CARDS.h2 = (r, id) => {
	const hands = { bone: 'hands', parent: 'itemMid', at: [[262, 420]], mask: blob(262, 404, 126, 132, 0.5) };
	const { weights } = person(r, id, { regions: [ribbonH2, curlH2, hands] });
	r.mesh('body', 'content', 'h2_body', [{ ...lines([42, 32, 470, 511], 25), weights }]);
	r.mesh('eyes', 'content', 'h2_eyes', [{ ...lines([184, 118, 250, 160], 24), weights }], { alpha: 0 });
	r.rims('body', 'h2_body');
	r.bone('rose', 'hands', 238, 430, 0, 60, PROP);
	r.bone('bloom', 'rose', 243, 322, 0, 40, PROP);
	r.mesh('flower', 'content', 'h2_prop', [{ xs: [182, 214, 240, 266, 292], ys: [260, 286, 310, 334, 366, 400, 440, 492], weights: (x, y) => { const u = ramp(y, 372, 318); return [['rose', 1 - u], ['bloom', u]]; } }]);
	r.mesh('hand', 'content', 'h2_hand_occlusion', [{ ...lines([184, 324, 312, 478], 24), weights }]);
	frame(r, 'h2_frame');
	// the petals fall in front of everything, out of the picture
	const [pw, ph] = cuts.h2_petal.size, petals = [
		{ x: 214, y: 236, t: 0.35, dx: -96, dy: 250, spin: -230, s: 1.15 },
		{ x: 252, y: 224, t: 0.41, dx: 74, dy: 270, spin: 260, s: 1 },
		{ x: 232, y: 230, t: 0.48, dx: -34, dy: 290, spin: 170, s: 1.25 },
		{ x: 262, y: 240, t: 0.54, dx: 118, dy: 210, spin: -190, s: 0.9 },
	];
	petals.forEach((p, i) => { r.bone(`petal${i}`, 'symbol', p.x, p.y, 0, 20, LOOSE); r.sprite(`petal${i}`, `petal${i}`, 'h2_petal', pw * p.s, ph * p.s, { alpha: 0 }); });
	{
		const T = WIN;
		const lift = K([0, 0], [0.11, 7], [0.34, -27], [0.62, -24], [0.86, 4], [T, 0]);
		const head = chase(K([0, 0], [0.12, 6], [0.38, -13], [0.58, -12], [0.76, 6], [T, 0]), T, 0.035, 0.75);
		const tilt = K([0, 0], [0.12, 5], [0.36, -17], [0.62, -14], [0.86, 4], [T, 0]);
		const b = {
			content: forward(T, 0.12, 8, ...POP),
			itemBase: { sy: K([0, 1], [0.12, 0.98], [0.44, 1.05], [0.62, 1.045], [0.86, 0.995], [T, 1]), rot: K([0, 0], [0.36, -1.5], [0.62, -1.2], [0.86, 0.8], [T, 0]) },
			...ladyHead(T, head),
			look: { dx: K([0, 0], [0.12, 5], [0.38, -13], [0.58, -11], [0.76, 6], [T, 0]), dy: K([0, 0], [0.12, -7], [0.38, 15], [0.58, 13], [0.76, -11], [T, 0]) },
			hands: { dy: lift }, rose: { rot: tilt, dy: times(1.05, lift) }, bloom: { rot: trail(tilt, T, 0.08, 0.35, 0.9), sx: K([0, 1], [0.36, 1.18], [0.5, 1.1], [0.62, 1.13], [0.86, 1], [T, 1]), sy: K([0, 1], [0.36, 1.18], [0.5, 1.1], [0.62, 1.13], [0.86, 1], [T, 1]) },
		};
		const s = { ...OUT, eyes: (t) => pulse(t, 0.3, 0.66, 0.04, 0.05), ...actLight };
		petals.forEach((p, i) => {
			const end = 0.95, u = (t) => clamp01((t - p.t) / (end - p.t)), home = (t) => 1 - smooth((t - 0.945) / 0.02);
			b[`petal${i}`] = {
				dx: (t) => (p.dx * u(t) + 26 * Math.sin(2 * Math.PI * 1.3 * u(t) + i)) * smooth(u(t) * 8) * home(t),
				dy: (t) => (-26 * Math.sin(Math.PI * Math.min(1, u(t) * 2.6)) + p.dy * u(t) ** 1.45) * home(t),
				rot: (t) => (p.spin * u(t) ** 0.85 + 24 * Math.sin(2 * Math.PI * 1.3 * u(t))) * home(t), turn: 1e9,
				sy: (t) => 1 - 0.55 * Math.sin(2 * Math.PI * 1.6 * u(t)) ** 2 * home(t),
			};
			s[`petal${i}`] = (t) => smooth((t - p.t) / 0.04) * smooth((0.94 - t) / 0.12);
		});
		r.clip('win', T, b, s);
	}
	{
		const T = LAND;
		r.clip('land', T, {
			content: forward(T, 0.07, 13, ...LANDING), ...ladyLand(T),
			hands: { dy: (t) => kick(t, 0.06, 13, 3, 7, T) }, rose: { rot: (t) => kick(t, 0.07, 12, 3, 6, T) }, bloom: { rot: (t) => kick(t, 0.1, 17, 3, 5.6, T) },
		}, landLight);
	}
	{
		const T = IDLE;
		r.clip('idle', T, { ...ladyIdle(T), hands: { dy: K([0, 0], [0.42, -14], [0.8, -12], [1.06, 2], [T, 0]) }, rose: { rot: K([0, 0], [0.44, -8], [0.8, -7], [1.06, 1.5], [T, 0]) }, bloom: { rot: K([0, 0], [0.5, -4], [0.84, 3], [T, 0]) } }, { eyes: (t) => pulse(t, 0.44, 0.84, 0.05, 0.06), ...idleLight });
	}
	return ['plate', 'frame', 'frameTop', ...petals.map((_, i) => `petal${i}`)];
};

// ── H3: the scholar ──────────────────────────────────────────────────────────
const tailH3 = { bone: 'tail', parent: 'itemTop', at: [[194, 72], [148, 100]], mask: (x, y) => ramp(x, 196, 176) * ramp(y, 170, 144), along: along([196, 68], [108, 142]) };
const beardH3 = { bone: 'beard', parent: 'itemTop', at: [[196, 214]], mask: (x, y) => blob(197, 244, 44, 46, 0.45)(x, y) * ramp(y, 206, 226) };
const scholarHead = (T, head, flip) => ({
	itemTop: { rot: head },
	tail: { rot: sum(trail(head, T, 0.1, 0.3, 1.7), flip) },
	tail2: { rot: sum(trail(head, T, 0.17, 0.26, 2.2), times(1.25, late(flip, T, 0.05))) },
	beard: { rot: trail(head, T, 0.11, 0.3, 1.8) },
});
const scholarLand = (T) => ({
	itemTop: { dy: (t) => kick(t, 0.075, 11, 3.6, 8, T), rot: (t) => kick(t, 0.075, -7, 3.2, 8, T) },
	tail: { rot: (t) => kick(t, 0.07, 30, 2.6, 5.2, T) }, tail2: { rot: (t) => kick(t, 0.11, 38, 2.6, 5, T) }, beard: { rot: (t) => kick(t, 0.09, 16, 3.4, 6.5, T) },
});
CARDS.h3 = (r, id) => {
	const book = { bone: 'book', parent: 'itemMid', at: [[262, 430]], mask: blob(262, 402, 178, 124, 0.58) };
	const { weights } = person(r, id, { regions: [tailH3, beardH3, book] });
	r.mesh('body', 'content', 'h3_body', [{ ...lines([22, 35, 490, 511], 26), weights }]);
	r.mesh('eyes', 'content', 'h3_eyes', [{ ...lines([172, 138, 238, 180], 24), weights }], { alpha: 0 });
	r.rims('body', 'h3_body');
	const X = 262, tipX = 128;
	const pageLines = { xs: [128, 152, 176, 200, 222, 243, 262, 281, 302, 324, 348, 372, 396], ys: [314, 336, 360, 387] };
	// at a stop both halves of the open book flap; a page is a copy of the right one, carried over the spine to the left
	for (const side of ['L', 'R']) r.bone(`leaf${side}`, 'book', side === 'L' ? 134 : 390, 352, 0, 20, PROP);
	r.mesh('pages', 'content', 'h3_prop', [{ ...pageLines, weights: (x, y) => { const u = clamp01(Math.abs(x - X) / tipX) ** 1.5; const w = weights(x, y).map(([b, k]) => [b, k * (1 - u)]); return [...w, [x < X ? 'leafL' : 'leafR', u]]; } }]);
	const N = 3;
	for (let i = 0; i < N; i++) {
		r.bone(`page${i}`, 'book', X + tipX * 0.5, 350, 0, 20, PROP);
		r.bone(`edge${i}`, 'book', X + tipX, 350, 0, 20, PROP);
		r.mesh(`page${i}`, 'content', 'h3_prop', [{ xs: [262, 281, 302, 324, 348, 372, 396], ys: [314, 336, 360, 387], weights: (x) => { const u = (x - X) / tipX; return u < 0.5 ? [['book', 1 - 2 * u], [`page${i}`, 2 * u]] : [[`page${i}`, 2 - 2 * u], [`edge${i}`, 2 * u - 1]]; } }], { alpha: 0, name: `page${i}` });
	}
	/** a page over the spine between t0 and t1: a sheet bowed against its travel, its outer columns leaning, so that it is
	 * never seen as a bare edge */
	const over = (i, t0, t1) => {
		const at = (f) => (t) => { if (t <= t0 || t >= t1 + 0.012) return 0; const a = Math.PI * smooth((t - t0) / (t1 - t0)); return f(Math.cos(a), Math.sin(a)); };
		return {
			[`edge${i}`]: { dx: at((c) => tipX * (c - 1)), dy: at((c, s) => -64 * s), rot: at((c, s) => 24 * s) },
			[`page${i}`]: { dx: at((c, s) => (tipX / 2) * (c - 1) + 17 * s * s), dy: at((c, s) => -33 * s + 10 * s * c), rot: at((c, s) => 17 * s) },
		};
	};
	frame(r, 'h3_frame');
	{
		const T = WIN, turns = [[0.2, 0.37], [0.31, 0.48], [0.42, 0.59]];
		const head = chase(K([0, 0], [0.12, -8], [0.3, -5], [0.46, -7], [0.66, 11], [0.86, -2], [T, 0]), T, 0.03, 0.7);
		const flip = (t) => 34 * pulse(t, 0.56, 0.84, 0.09, 0.2) - 10 * pulse(t, 0.02, 0.24, 0.1, 0.12);
		const b = {
			content: forward(T, 0.12, 8, ...POP),
			itemBase: { sy: K([0, 1], [0.12, 0.98], [0.32, 1.02], [0.64, 1.05], [0.86, 0.995], [T, 1]), rot: K([0, 0], [0.3, -1.5], [0.64, 2], [0.86, -0.5], [T, 0]) },
			...scholarHead(T, head, flip),
			look: { dx: K([0, 0], [0.12, -4], [0.26, 8], [0.4, -8], [0.5, 5], [0.66, -8], [0.86, 0], [T, 0]), dy: K([0, 0], [0.12, 14], [0.46, 12], [0.66, -16], [0.86, 0], [T, 0]) },
			book: { dy: K([0, 0], [0.11, 8], [0.28, -25], [0.56, -22], [0.7, -9], [0.87, 3], [T, 0]), rot: (t) => 3 * Math.sin(2 * Math.PI * 3 * (t - 0.2)) * pulse(t, 0.2, 0.62, 0.05, 0.1) },
		};
		const s = { ...OUT, eyes: (t) => pulse(t, 0.56, 0.64, 0.03, 0.03), ...actLight };
		turns.forEach(([a, z], i) => { Object.assign(b, over(i, a, z)); s[`page${i}`] = { steps: [[0, 0], [a, 1], [z + 0.005, 0]] }; });
		r.clip('win', T, b, s);
	}
	{
		const T = LAND;
		const flap = (g) => (t) => -30 * hop(t, 0.06 + g, 0.27 + g, 1) - 9 * hop(t, 0.27 + g, 0.38 + g, 1);
		r.clip('land', T, {
			content: forward(T, 0.07, 13, ...LANDING), ...scholarLand(T), book: { dy: (t) => kick(t, 0.06, 9, 3.4, 8, T) },
			leafL: { dy: flap(0), dx: (t) => 16 * hop(t, 0.06, 0.27, 1) }, leafR: { dy: flap(0.025), dx: (t) => -16 * hop(t, 0.085, 0.295, 1) },
		}, landLight);
	}
	{
		// reads a line, the page's edge lifts
		const T = IDLE;
		const head = chase(K([0, 0], [0.3, -5], [0.84, -4], [1.06, 1], [T, 0]), T, 0.05, 0.8);
		r.clip('idle', T, {
			itemBase: { sy: K([0, 1], [0.5, 1.018], [T, 1]) }, ...scholarHead(T, head, (t) => 5 * Math.sin((2 * Math.PI * t) / 0.8) * Math.sin((Math.PI * t) / T) ** 2),
			look: { dx: K([0, 0], [0.26, 7], [0.76, -8], [1.04, 0], [T, 0]), dy: K([0, 0], [0.26, 10], [0.8, 9], [1.04, 0], [T, 0]) },
			leafR: { dy: K([0, 0], [0.42, 0], [0.66, -26], [0.86, -6], [1.0, 0], [T, 0]), dx: K([0, 0], [0.42, 0], [0.66, -12], [0.86, -2], [1.0, 0], [T, 0]) },
		}, { eyes: (t) => pulse(t, 0.9, 1.02, 0.03, 0.035), ...idleLight });
	}
	return ['plate', 'frame', 'frameTop'];
};

// ── H4: the general ──────────────────────────────────────────────────────────
const capH4 = { bone: 'cap', parent: 'itemTop', at: [[262, 132]], mask: (x, y) => ramp(y - (x - 160) * -0.04, 158, 122) };
const tacheL = { bone: 'tacheL', parent: 'look', at: [[290, 214]], mask: blob(262, 232, 50, 44, 0.32) };
const tacheR = { bone: 'tacheR', parent: 'look', at: [[338, 212]], mask: blob(366, 226, 46, 44, 0.32) };
const generalHead = (T, k) => {
	const head = chase(K([0, 0], [0.16, 6], [0.28, 2], [0.38, -9], [0.48, -4], [0.62, -11], [0.86, 2], [T, 0]), T, 0.025, 0.7);
	const curl = chase(K([0, 0], [0.16, -9], [0.34, 17], [0.44, 5], [0.56, 21], [0.74, 16], [0.88, -5], [T, 0]), T, 0.03, 0.5);
	return {
		itemTop: { rot: times(k, head) },
		look: { dx: times(k, K([0, 0], [0.16, -4], [0.36, 8], [0.62, 9], [0.86, 0], [T, 0])), dy: times(k, K([0, 0], [0.16, 8], [0.36, -12], [0.62, -15], [0.86, 0], [T, 0])) },
		// each thump throws the cap up, the second one higher
		cap: { dy: (t) => -hop(t, 0.28, 0.43, 17) - hop(t, 0.49, 0.69, 30) - hop(t, 0.69, 0.79, 6) + 5 * dent(t, 0.43, 0.06) + 6 * dent(t, 0.69, 0.09), rot: (t) => -7 * hop(t, 0.49, 0.69, 1) + 3 * hop(t, 0.28, 0.43, 1) },
		tacheL: { rot: curl }, tacheR: { rot: (t) => -curl(t) },
	};
};
const generalLand = (T) => ({
	itemTop: { dy: (t) => kick(t, 0.075, 10, 3.6, 8, T), rot: (t) => kick(t, 0.075, 5, 3.2, 8, T) },
	cap: { dy: (t) => -hop(t, 0.075, 0.25, 26) + 9 * dent(t, 0.25, 0.12), rot: (t) => 6 * hop(t, 0.075, 0.25, 1) },
	tacheL: { rot: (t) => kick(t, 0.08, -24, 3.6, 6.5, T) }, tacheR: { rot: (t) => kick(t, 0.09, 24, 3.6, 6.5, T) },
});
const generalIdle = (T) => {
	const twitch = (t) => 13 * pulse(t, 0.34, 0.52, 0.06, 0.08) + 11 * pulse(t, 0.56, 0.74, 0.06, 0.09);
	return {
		itemBase: { sy: K([0, 1], [0.4, 1.03], [0.8, 1.024], [T, 1]) },
		itemTop: { rot: chase(K([0, 0], [0.34, -5], [0.84, -4], [1.06, 1], [T, 0]), T, 0.05, 0.8) },
		look: { dx: K([0, 0], [0.3, -9], [0.8, -8], [T, 0]), dy: K([0, 0], [0.32, -8], [0.8, -7], [T, 0]) },
		tacheL: { rot: twitch }, tacheR: { rot: (t) => -twitch(t - 0.03 * Math.min(1, t / 0.03)) },
	};
};
CARDS.h4 = (r, id) => {
	const fist = { bone: 'fist', parent: 'itemMid', at: [[298, 392]], mask: blob(300, 390, 120, 102, 0.4) };
	const { free, weights } = person(r, id, { regions: [tacheL, tacheR, capH4, fist] });
	r.mesh('body', 'content', 'h4_body', [{ ...lines([28, 35, 480, 511], 25), weights }]);
	r.mesh('eyes', 'content', 'h4_eyes', [{ ...lines([267, 145, 333, 183], 24), weights }], { alpha: 0 });
	r.rims('body', 'h4_body');
	// a fringe: three bones across, sewn to the shoulder along its top edge
	const strands = { L: [44, 86, 128], R: [470, 427, 384] }; // outer, middle, inner
	const isle = (side, x0, x1) => {
		strands[side].forEach((x, k) => r.bone(`fringe${side}${k}`, 'itemMid', x, 326, 0, 30, PROP));
		const cols = strands[side];
		return { xs: span(x0, x1, 7), ys: [316, 330, 346, 362, 380, 402], weights: (x, y) => {
			const u = ramp(y, 320, 372), a = clamp01((x - cols[0]) / (cols[1] - cols[0])), b = clamp01((x - cols[1]) / (cols[2] - cols[1]));
			return [...free(x, Math.min(y, 330)).map(([n, w]) => [n, w * (1 - u)]), [`fringe${side}0`, u * (1 - a)], [`fringe${side}1`, u * (a - b)], [`fringe${side}2`, u * b]].filter(([, w]) => w > 0);
		} };
	};
	r.mesh('fringes', 'content', 'h4_prop', [isle('L', 18, 154), isle('R', 360, 494)]);
	frame(r, 'h4_frame');
	/** both fringes by one swing (out = away from the body): the outer strands go further, the inner ones later */
	const swing = (f) => Object.fromEntries(['L', 'R'].flatMap((side) => [0, 1, 2].map((k) => [`fringe${side}${k}`, { rot: (t) => (side === 'L' ? 1 : -1) * (1 - 0.22 * k) * f(Math.max(0, t - 0.022 * k - (side === 'R' ? 0.012 : 0))), len: one }])));
	{
		const T = WIN;
		const fly = (t) => (kick(t, 0.27, 48, 2.1, 4.4, 0) + kick(t, 0.48, 66, 2.1, 4.2, 0)) * smooth((T - 0.06 - t) / 0.16);
		r.clip('win', T, {
			content: forward(T, 0.13, 10, ...POP),
			itemBase: { rot: K([0, 0], [0.16, 2], [0.36, -3], [0.62, -4], [0.86, 0.8], [T, 0]), sy: (t) => K([0, 1], [0.16, 0.97], [0.36, 1.05], [0.62, 1.07], [0.86, 0.995], [T, 1])(t) },
			itemMid: { sy: (t) => 1 - 0.05 * dent(t, 0.27, 0.12) - 0.06 * dent(t, 0.48, 0.14), sx: (t) => 1 + 0.035 * dent(t, 0.27, 0.12) + 0.045 * dent(t, 0.48, 0.14) },
			...generalHead(T, 1),
			fist: { dx: (t) => -9 * pulse(t, 0.1, 0.275, 0.12, 0.025) - 11 * pulse(t, 0.33, 0.485, 0.11, 0.025), dy: (t) => -15 * pulse(t, 0.1, 0.275, 0.12, 0.025) + 8 * dent(t, 0.27, 0.12) - 19 * pulse(t, 0.33, 0.485, 0.11, 0.025) + 10 * dent(t, 0.48, 0.14), sx: (t) => 1 + 0.1 * pulse(t, 0.1, 0.275, 0.12, 0.025) + 0.13 * pulse(t, 0.33, 0.485, 0.11, 0.025), sy: (t) => 1 + 0.1 * pulse(t, 0.1, 0.275, 0.12, 0.025) + 0.13 * pulse(t, 0.33, 0.485, 0.11, 0.025) },
			...swing(fly),
		}, { ...OUT, eyes: (t) => pulse(t, 0.24, 0.32, 0.025, 0.03) + pulse(t, 0.55, 0.76, 0.035, 0.04), ...actLight });
	}
	{
		const T = LAND;
		r.clip('land', T, { content: forward(T, 0.07, 13, ...LANDING), ...generalLand(T), ...swing((t) => kick(t, 0.06, 46, 2.5, 5.4, T - 0.05)), fist: { dy: (t) => kick(t, 0.08, 6, 4, 9, T) } }, landLight);
	}
	{
		const T = IDLE;
		r.clip('idle', T, { ...generalIdle(T), ...swing((t) => 7 * pulse(t, 0.14, 1.08, 0.3, 0.34)) }, { eyes: (t) => pulse(t, 0.76, 0.88, 0.03, 0.035), ...idleLight });
	}
	return ['plate', 'frame', 'frameTop'];
};

// ── WILD: the gold reliefs ───────────────────────────────────────────────────
/** W I L D lifted off the plaque (the plaque without them lies under), each letter on its own foot */
const letters = (r) => {
	const { size, card: [x0, y0, x1, y1], letters: L } = cuts.wild_letters, h = y1 - y0;
	const box = (a, b, c, d) => [[a, b], [c, b], [c, d], [a, d]];
	r.mesh('plaque', 'plate', 'wild_letters', [{ poly: box(x0, y0, x1, y1), bone: 'plate', uv: (x, y) => [x - x0, y - y0 + h] }], { size, name: 'plaque' });
	for (const [n, [a, , c, d]] of Object.entries(L)) r.bone(`letter${n}`, 'plate', x0 + (a + c) / 2, y0 + d - 4, 90, 60, PROP);
	r.mesh('letters', 'plate', 'wild_letters', Object.entries(L).map(([n, [a, b, c, d]]) => ({ poly: box(x0 + a, y0 + b, x0 + c, y0 + d), bone: `letter${n}`, uv: (x, y) => [x - x0, y - y0] })), { size, name: 'letters' });
};
/** they hop one after the other from t0, `gap` apart; each lands with a squash and a small second hop */
const spell = (t0, gap, dur, h) => Object.fromEntries([...'WILD'].map((n, i) => {
	const a = t0 + gap * i, z = a + dur, y = z + dur * 0.5, lean = (i % 2 ? 1 : -1) * 7;
	return [`letter${n}`, {
		dy: (t) => -hop(t, a, z, h) - hop(t, z, y, h * 0.22),
		rot: (t) => lean * hop(t, a, z, 1),
		sy: (t) => 1 - 0.2 * pulse(t, a - 0.07, a + 0.012, 0.05, 0.02) + 0.2 * pulse(t, a, a + dur * 0.55, 0.03, 0.08) - 0.24 * dent(t, z, 0.1) - 0.1 * dent(t, y, 0.07),
		sx: (t) => 1 + 0.12 * pulse(t, a - 0.07, a + 0.012, 0.05, 0.02) - 0.1 * pulse(t, a, a + dur * 0.55, 0.03, 0.08) + 0.16 * dent(t, z, 0.1) + 0.06 * dent(t, y, 0.07),
	}];
}));
const wild = (regions, acts) => (r, id) => {
	const { weights } = person(r, id, { regions });
	const box = { w_h1: [18, 35, 493, 511], w_h2: [42, 32, 470, 511], w_h3: [22, 35, 490, 511], w_h4: [22, 35, 490, 511] }[id];
	// nothing under the plaque is ever seen
	r.mesh('body', 'content', `${id}_subject`, [{ ...lines([box[0], box[1], box[2], 420], 25), weights }]);
	r.rims('body', `${id}_subject`);
	frame(r, 'wild_frame');
	letters(r);
	const { win, land, idle } = acts;
	r.clip('win', WIN, { content: forward(WIN, 0.15, 12, ...POP), ...win(WIN), ...spell(0.1, 0.065, 0.3, 46) }, { ...OUT, ...light((t) => 0.42 * pulse(t, 0.12, 0.84, 0.16, 0.22), (t) => 0.5 * pulse(t, 0.3, 0.68, 0.14, 0.18)) });
	r.clip('land', LAND, { content: forward(LAND, 0.07, 13, ...LANDING), ...land(LAND), ...spell(0.075, 0.03, 0.2, 24) }, landLight);
	r.clip('idle', IDLE, idle(IDLE), idleLight);
	return ['plate', 'frame', 'frameTop', 'plaque', 'letters'];
};
CARDS.w_h1 = wild([hairH1], { win: (T) => princeHead(T, 1), land: princeLand, idle: princeIdle });
const bloomW2 = { bone: 'bloom', parent: 'itemMid', at: [[242, 356]], mask: (x, y) => blob(243, 310, 74, 84, 0.45)(x, y) * ramp(y, 232, 274) };
CARDS.w_h2 = wild([ribbonH2, curlH2, bloomW2], {
	win: (T) => {
		const head = chase(K([0, 0], [0.12, 6], [0.38, -13], [0.58, -12], [0.76, 6], [T, 0]), T, 0.035, 0.75);
		return {
			itemBase: { sy: K([0, 1], [0.12, 0.98], [0.44, 1.05], [0.62, 1.045], [0.86, 0.995], [T, 1]) }, ...ladyHead(T, head),
			look: { dx: K([0, 0], [0.12, 5], [0.38, -13], [0.58, -11], [0.76, 6], [T, 0]), dy: K([0, 0], [0.12, -7], [0.38, 12], [0.58, 10], [0.76, -11], [T, 0]) },
			bloom: { rot: K([0, 0], [0.12, 4], [0.36, -11], [0.62, -9], [0.86, 3], [T, 0]), dy: K([0, 0], [0.12, 4], [0.36, -17], [0.62, -14], [0.86, 3], [T, 0]) },
		};
	},
	land: (T) => ({ ...ladyLand(T), bloom: { rot: (t) => kick(t, 0.09, 13, 3, 5.6, T) } }),
	idle: ladyIdle,
});
CARDS.w_h3 = wild([tailH3, beardH3], {
	win: (T) => {
		const head = chase(K([0, 0], [0.12, -8], [0.3, 6], [0.46, 3], [0.62, 11], [0.86, -2], [T, 0]), T, 0.03, 0.7);
		return {
			itemBase: { sy: K([0, 1], [0.12, 0.98], [0.32, 1.045], [0.64, 1.05], [0.86, 0.995], [T, 1]), rot: K([0, 0], [0.3, 1.5], [0.64, 2.2], [0.86, -0.5], [T, 0]) },
			...scholarHead(T, head, (t) => 34 * pulse(t, 0.24, 0.5, 0.09, 0.14) + 26 * pulse(t, 0.54, 0.82, 0.09, 0.18)),
			look: { dx: K([0, 0], [0.12, -4], [0.34, -8], [0.62, -10], [0.86, 0], [T, 0]), dy: K([0, 0], [0.12, 11], [0.34, -12], [0.62, -16], [0.86, 0], [T, 0]) },
		};
	},
	land: scholarLand,
	idle: (T) => {
		const head = chase(K([0, 0], [0.36, 5], [0.84, 4], [1.06, -1], [T, 0]), T, 0.05, 0.8);
		return { itemBase: { sy: K([0, 1], [0.5, 1.018], [T, 1]) }, ...scholarHead(T, head, (t) => 6 * Math.sin((2 * Math.PI * t) / 0.8) * Math.sin((Math.PI * t) / T) ** 2), look: { dx: K([0, 0], [0.36, -9], [0.82, -8], [T, 0]), dy: K([0, 0], [0.36, -8], [0.82, -7], [T, 0]) } };
	},
});
CARDS.w_h4 = wild([tacheL, tacheR, capH4], {
	win: (T) => ({ itemBase: { rot: K([0, 0], [0.16, 2], [0.36, -3], [0.62, -4], [0.86, 0.8], [T, 0]), sy: K([0, 1], [0.16, 0.97], [0.36, 1.045], [0.62, 1.06], [0.86, 0.995], [T, 1]) }, ...generalHead(T, 1) }),
	land: generalLand, idle: generalIdle,
});

// ── SCATTER: the museum by night ─────────────────────────────────────────────
CARDS.s = (r) => {
	const C = [253.5, 239], RING = 183;
	const circle = (cx, cy, rad, n = 40) => Array.from({ length: n }, (_, i) => [cx + rad * Math.cos((2 * Math.PI * i) / n), cy + rad * Math.sin((2 * Math.PI * i) / n)]);
	// while the sunburst turns: sixteen copies of its top ray, the round window over them, the ribbon over that;
	// at rest the painted card itself
	r.bone('sun', 'symbol', ...C, 0, 60, PROP);
	const ray = (i, bone = 'sun', far = (p) => p) => {
		const turn = (22.5 * i) / DEG, a = -89.4 / DEG, half = 11.3 / DEG, at = (rad, ang) => [C[0] + rad * Math.cos(ang), C[1] + rad * Math.sin(ang)];
		const home = [at(150, a - half), at(247, a - half), at(247, a + half), at(150, a + half)];
		const put = home.map(([x, y]) => { const dx = x - C[0], dy = y - C[1]; return [C[0] + dx * Math.cos(turn) - dy * Math.sin(turn), C[1] + dx * Math.sin(turn) + dy * Math.cos(turn)]; });
		const at2 = put.map(far);
		return { poly: at2, bone, uv: (x, y) => home[at2.findIndex(([px, py]) => px === x && py === y)] };
	};
	const BANNER = [[55, 394], [457, 394], [457, 407], [486, 407], [486, 485], [26, 485], [26, 407], [55, 407]], bannerTri = [[0, 1, 2], [0, 2, 7], [6, 7, 5], [7, 2, 5], [2, 4, 5], [2, 3, 4]];
	// its shadow and its dark edge have to turn with it: SymbolArt.svelte draws both from the still picture, and leaves
	// them to the skeleton while the sunburst moves (the same sizes: 1.07 at 3,9 px, 1.05; a cell's scatter is 103.7 px)
	const under = [['shade', 1.07, 3 * 512 / 103.7, 9 * 512 / 103.7, '000000'], ['edge', 1.05, 0, 0, '12071f']].flatMap(([name, k, ox, oy, rgb]) => {
		const far = ([x, y]) => [256 + k * (x - 256) + ox, 256 + k * (y - 256) + oy];
		r.bone(`${name}Sun`, 'symbol', ...far(C), 0, 60, PROP);
		r.bone(`${name}Banner`, 'symbol', ...far([256, 440]), 0, 60, PROP);
		r.mesh(name, 'symbol', 's_plate', Array.from({ length: 16 }, (_, i) => ray(i, `${name}Sun`, far)), { alpha: 0, rgb, name });
		const put = BANNER.map(far);
		r.mesh(`${name}Banner`, 'symbol', 's_frame', [{ poly: put, tri: bannerTri, bone: `${name}Banner`, uv: (x, y) => BANNER[put.findIndex(([px, py]) => px === x && py === y)] }], { alpha: 0, rgb, name: `${name}Banner` });
		return [name, `${name}Banner`];
	});
	r.j.slots = [...under.map((n) => r.j.slots.find((q) => q.name === n)), ...r.j.slots.filter((q) => !under.includes(q.name))];
	const lit2 = { shade: { steps: [[0, 0.5]] }, shadeBanner: { steps: [[0, 0.5]] }, edge: { steps: [[0, 1]] }, edgeBanner: { steps: [[0, 1]] } };
	/** the shadow and the edge do what the sunburst and the ribbon do */
	const follow2 = (b) => ({ shadeSun: b.sun, edgeSun: b.sun, shadeBanner: b.ribbon, edgeBanner: b.ribbon });
	r.mesh('sunburst', 'symbol', 's_plate', Array.from({ length: 16 }, (_, i) => ray(i)), { alpha: 0, name: 'sunburst' });
	r.mesh('window', 'symbol', 's_plate', [{ poly: circle(...C, RING), bone: 'symbol' }], { alpha: 0, name: 'window' });
	// the moon on a long arm round the window's centre, and plain sky where it was painted
	const M = [328.5, 139.5];
	r.bone('orbit', 'content', C[0], 262, 0, 40, PROP);
	r.mesh('sky', 'content', 's_plate', [{ poly: circle(...M, 29, 24), bone: 'content', uv: (x, y) => [x - 122, y + 36] }], { alpha: 0, name: 'sky' });
	r.mesh('moon', 'content', 's_plate', [{ poly: circle(...M, 25.5, 28), bone: 'orbit' }], { alpha: 0, name: 'moon' });
	// the museum, its doors in two leaves
	r.bone('itemBase', 'content', 257, 398, 90, 120, SPINE);
	r.bone('roof', 'itemBase', 257, 244, 90, 50, LOOSE);
	const A = [258, 308], R = 33, y1 = 366.5;
	const rim = (from, to, n = 8) => Array.from({ length: n + 1 }, (_, i) => { const a = (from + ((to - from) * i) / n) / DEG; return [A[0] + R * Math.cos(a), A[1] + R * Math.sin(a)]; });
	r.bone('leafL', 'itemBase', A[0] - R, 330, 0, 24, PROP);
	r.bone('leafR', 'itemBase', A[0] + R, 330, 0, 24, PROP);
	const [tx, ty] = cuts.texels.s_subject, plain = () => [tx, ty];
	const hole = [A[0] - R, A[1] - R, A[0] + R, y1];
	const rows = [180, 206, 226, 244, hole[1], 300, 330, hole[3], 384, 408], cols = [96, 140, 180, 204, hole[0], A[0], hole[2], 312, 336, 376, 420];
	const house = (x, y) => { const u = ramp(y, 252, 238); return [['itemBase', 1 - u], ['roof', u]]; };
	// the stone round the arch, inside the hole's square corners
	const corner = (side) => { const arc = side < 0 ? rim(-180, -90) : rim(0, -90); return { poly: [[A[0] + side * R, A[1] - R], ...arc], bone: 'itemBase' }; };
	r.mesh('hall', 'content', 's_subject', [{ poly: [...rim(-180, 0, 16), [hole[2], y1], [hole[0], y1]], bone: 'itemBase', uv: plain }], { alpha: 0, rgb: 'ffc861', name: 'hall' });
	r.mesh('body', 'content', 's_subject', [
		{ xs: cols, ys: rows, skip: (x, y) => x > hole[0] && x < hole[2] && y > hole[1] && y < hole[3], weights: house },
		corner(-1), corner(1),
		{ poly: [...rim(-180, -90), [A[0], y1], [hole[0], y1]], bone: 'leafL' },
		{ poly: [...rim(0, -90), [A[0], y1], [hole[2], y1]], bone: 'leafR' },
	]);
	// the windows light up (under the stone's own light)
	const pane = (x, y) => [...Array.from({ length: 11 }, (_, i) => { const a = (-180 + 18 * i) / DEG; return [x + 9.2 * Math.cos(a), y + 9.2 * Math.sin(a)]; }), [x + 9.2, 329], [x - 9.2, 329]];
	r.mesh('lampL', 'content', 's_subject', [{ poly: pane(158.4, 299), bone: 'itemBase', uv: plain }], { alpha: 0, rgb: 'ffd270', name: 'lampL' });
	r.mesh('lampR', 'content', 's_subject', [{ poly: pane(359, 299), bone: 'itemBase', uv: plain }], { alpha: 0, rgb: 'ffd270', name: 'lampR' });
	r.rims('body', 's_subject');
	// the light that comes out of the door and lies on the steps
	const glow = (name, x, y, w, h) => { r.bone(name, 'itemBase', x, y, 0, 20, LOOSE); r.sprite(name, name, 's_glow', w, h, { alpha: 0, rgb: 'ffb648', add: true }); };
	glow('spill', 258, 372, 210, 74);
	glow('doorway', 258, 322, 150, 170);
	r.picture('frame', 'plate', 's_frame');
	r.bone('ribbon', 'symbol', 256, 440, 0, 60, PROP);
	r.mesh('banner', 'symbol', 's_frame', [{ poly: BANNER, tri: bannerTri, bone: 'ribbon' }], { alpha: 0, name: 'banner' });
	/** the painted card out, its moving parts in; and the other way round at the end */
	const swap = (T) => ({ ...lit2, plate: { steps: [[0, 1], [0.02, 0], [T - 0.012, 1]] }, frame: { steps: [[0, 1], [0.02, 0], [T - 0.012, 1]] }, ...Object.fromEntries(['sunburst', 'window', 'sky', 'moon', 'banner'].map((n) => [n, { steps: [[0, 0], [0.016, 1], [T, 0]] }])) });
	const leaf = (open) => ({ leafL: { sx: (t) => 1 - open(t) }, leafR: { sx: (t) => 1 - open(t) } });
	{
		const T = WIN;
		const turn = chase(K([0, 0], [0.1, -7], [0.5, 53], [0.66, 43.5], [0.78, 45], [T, 45]), T, 0.02, 0.8);
		const open = K([0, 0], [0.24, 0], [0.38, 0.86], [0.46, 0.74], [0.54, 0.82], [0.72, 0.8], [0.85, 0], [0.89, 0.09], [0.93, 0], [T, 0]);
		const lit = (a, z) => (t) => pulse(t, a, z, 0.05, 0.07);
		const b = {
			sun: { rot: turn, turn: 45, sx: K([0, 1], [0.1, 0.96], [0.36, 1.1], [0.62, 1.05], [0.86, 0.99], [T, 1]), sy: K([0, 1], [0.1, 0.96], [0.36, 1.1], [0.62, 1.05], [0.86, 0.99], [T, 1]) },
			orbit: { rot: chase(K([0, 0], [0.1, 5], [0.46, -58], [0.62, -54], [0.9, 2], [T, 0]), T, 0.025, 0.8) },
			// it gathers itself, jumps, and throws its doors open as it comes down
			itemBase: { dy: (t) => 5 * pulse(t, 0.03, 0.17, 0.08, 0.04) - hop(t, 0.14, 0.34, 34) - hop(t, 0.34, 0.45, 6), sy: (t) => 1 - 0.09 * pulse(t, 0.03, 0.17, 0.08, 0.04) + 0.1 * pulse(t, 0.14, 0.32, 0.05, 0.1) - 0.13 * dent(t, 0.34, 0.14) - 0.05 * dent(t, 0.85, 0.09), sx: (t) => 1 + 0.05 * pulse(t, 0.03, 0.17, 0.08, 0.04) - 0.04 * pulse(t, 0.14, 0.32, 0.05, 0.1) + 0.08 * dent(t, 0.34, 0.14) + 0.03 * dent(t, 0.85, 0.09) },
			roof: { dy: (t) => -hop(t, 0.36, 0.5, 12) - hop(t, 0.86, 0.94, 4), rot: (t) => 2.5 * hop(t, 0.36, 0.5, 1) },
			...leaf(open),
			spill: { sx: K([0, 1], [0.34, 0.7], [0.5, 1.12], [0.7, 1.05], [T, 1]) }, doorway: { sx: K([0, 1], [0.34, 0.8], [0.5, 1.1], [0.7, 1], [T, 1]) },
			ribbon: { sx: (t) => 1 + 0.07 * dent(t, 0.34, 0.2) + 0.05 * dent(t, 0.56, 0.2), sy: (t) => 1 + 0.1 * dent(t, 0.34, 0.2) + 0.07 * dent(t, 0.56, 0.2) },
		};
		r.clip('win', T, { ...b, ...follow2(b) }, {
			...swap(T), hall: { steps: [[0, 0], [0.2, 1], [0.95, 0]] }, lampL: lit(0.12, 0.88), lampR: lit(0.18, 0.92),
			spill: (t) => 0.85 * pulse(t, 0.27, 0.86, 0.12, 0.13), doorway: (t) => 0.5 * pulse(t, 0.27, 0.86, 0.14, 0.13),
			...light((t) => 0.35 * pulse(t, 0.12, 0.84, 0.16, 0.22), (t) => 0.35 * pulse(t, 0.3, 0.66, 0.14, 0.18)),
		});
	}
	{
		// the sunburst ticks one ray on, the museum drops onto its steps and the doors jump in their frame
		const T = LAND;
		const b = {
			sun: { rot: chase(K([0, 0], [0.05, -3], [0.17, 28], [0.27, 20.5], [0.37, 23.2], [0.46, 22.5], [T, 22.5]), T, 0.014, 0.85), turn: 22.5, sx: (t) => 1 + 0.06 * dent(t, 0.08, 0.2), sy: (t) => 1 + 0.06 * dent(t, 0.08, 0.2) },
			orbit: { rot: (t) => kick(t, 0.07, 13, 2.2, 5.4, T) },
			itemBase: { dy: (t) => -14 * pulse(t, 0.0, 0.085, 0.045, 0.03) - hop(t, 0.12, 0.24, 9), sy: (t) => 1 - 0.13 * dent(t, 0.085, 0.13) - 0.05 * dent(t, 0.24, 0.09), sx: (t) => 1 + 0.08 * dent(t, 0.085, 0.13) + 0.03 * dent(t, 0.24, 0.09) },
			roof: { dy: (t) => -hop(t, 0.1, 0.23, 14) },
			...leaf((t) => 0.42 * hop(t, 0.09, 0.26, 1) + 0.14 * hop(t, 0.26, 0.36, 1)),
			ribbon: { sx: (t) => 1 + 0.06 * dent(t, 0.085, 0.2), sy: (t) => 1 + 0.1 * dent(t, 0.085, 0.2) },
		};
		r.clip('land', T, { ...b, ...follow2(b) }, { ...swap(T), hall: { steps: [[0, 0], [0.08, 1], [0.38, 0]] }, lampL: (t) => pulse(t, 0.07, 0.36, 0.03, 0.12), lampR: (t) => pulse(t, 0.09, 0.4, 0.03, 0.12), spill: (t) => 0.6 * pulse(t, 0.09, 0.36, 0.06, 0.12), ...landLight });
	}
	{
		// somebody walks through with a lamp: one window, a crack of the door, the other window
		const T = IDLE;
		r.clip('idle', T, { ...leaf((t) => 0.2 * pulse(t, 0.4, 0.82, 0.12, 0.12)), itemBase: { sy: K([0, 1], [0.3, 1.012], [0.8, 1.01], [T, 1]) } }, {
			hall: { steps: [[0, 0], [0.38, 1], [0.84, 0]] }, lampL: (t) => 0.95 * pulse(t, 0.12, 0.52, 0.12, 0.14), lampR: (t) => 0.95 * pulse(t, 0.68, 1.1, 0.12, 0.16), spill: (t) => 0.4 * pulse(t, 0.4, 0.82, 0.14, 0.14), ...idleLight,
		});
	}
	return [...under, 'plate', 'sunburst', 'window', 'frame', 'banner'];
};

// ── build ────────────────────────────────────────────────────────────────────
export { CARDS, CLIPS };
const index = fs.existsSync(path.join(outDir, 'index.json')) ? JSON.parse(fs.readFileSync(path.join(outDir, 'index.json'), 'utf8')) : { symbols: {} };
for (const [id, make] of Object.entries(CARDS)) {
	if (only && !only.includes(id)) continue;
	const card = rigs[id], r = new Rig(`gallery_${id}`);
	r.bone('symbol', 'root', 256, 256, 0, 0, '6fcf97ff');
	r.bone('plate', 'symbol', 256, 256);
	r.bone('content', 'symbol', 256, 480);
	r.picture('plate', 'plate', card.plate.replace(/\.png$/, ''));
	const still = make(r, id) ?? ['plate'];
	const problems = D.validate(r.j);
	if (problems.length) throw new Error(`${id}: ${problems.join('; ')}`);
	// `still`: the slots the frame's window does not cut (src/components/ArtBriefSymbol.svelte)
	r.j.wildAlchemy = { prefix: '', symbol: id, built: '2026-12-25', clips: CLIPS, still };
	const text = JSON.stringify(r.j);
	fs.writeFileSync(path.join(outDir, `${id}.json`), text);
	index.symbols[id] = { file: `${id}.json`, kind: card.kind, clips: CLIPS };
	const meshes = Object.values(r.j.skins[0].attachments).flatMap((s) => Object.values(s)).filter((a) => a.type === 'mesh');
	console.log(id.padEnd(5), `${(text.length / 1024).toFixed(0)} KB`, r.j.bones.length, 'bones', r.j.slots.length, 'slots', meshes.reduce((s, m) => s + m.uvs.length / 2, 0), 'points');
}
fs.writeFileSync(path.join(outDir, 'index.json'), JSON.stringify({ built: '2026-12-25', theme: 'gallery', symbols: index.symbols }, null, 1));
