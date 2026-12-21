<script lang="ts" module>
	/** The paying symbol whose WAY is written: a key that changes when another symbol takes its turn, and its cells. */
	export type InkWin = { key: string; positions: { reel: number; row: number }[] };
</script>

<script lang="ts">
	/**
	 * THE WAY, WRITTEN IN GOLD INK (2026-11-23, Stake: "The line win animations are too simple").
	 *
	 * A ways win has no line, and inventing a polyline for it would draw a shape the maths does not have (see
	 * WinWays). What a ways win DOES have is a reading order: reel by reel, left to right. So the teahouse writes it
	 * the way a calligrapher would — one brush stroke in gold ink with a thin ink keyline (the game's two materials,
	 * the ink-line print and the gold leaf of its signboards), through one paying cell on every reel:
	 *
	 *   touch-down   the brush lands just left of the first reel, loaded and narrow, and swells
	 *   the pull     it travels with the reveal (never ahead of a reel that has not lit), pressing harder — wider —
	 *                as it passes through each paying cell, its tip rounded and moving
	 *   branches     a reel with more than one paying cell gets a thinner side stroke to each extra cell, written as
	 *                the main stroke reaches that reel (that IS a ways win: every combination pays)
	 *   the flick    past the last reel it lifts off upward and runs dry (the texture's 飛白, build_win_brush.py)
	 *   drying       held, it settles a little lighter so the symbols' own acts read through it; when the badge
	 *                turns to the next symbol the stroke fades as the next one is written
	 *
	 * No glow, no light, no particles (user, 11-22: the light on Putt was too heavy). Normal blending only; the
	 * grain is in the texture, the shape (width, taper, pressure) in the mesh, rebuilt every frame (~300 vertices).
	 *
	 * 2026-12-19 (task: strengthen the ways presentation, unlike Spray Monkey's aerosol line or Swing Monkey's):
	 * the scholar's marks round the gold —
	 *   圈點        as the brush reaches a reel, every paying cell on it is ringed in vermilion (the red brush an
	 *              editor circles key characters with): one tapered stroke, pressed at its start, lifting off thin,
	 *              a little open, each ring starting at its own angle and slightly out of round
	 *   落款蓋印    when the stroke has run dry, a small vermilion seal is pressed down at its tail: it comes in a
	 *              little large and light, presses (squashes) into the paper, springs back, and rests a few degrees
	 *              off square, its carved border and cross showing paper through the red
	 * Thin lines, flat colour, normal blending; both dry and fade with the stroke they belong to.
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container, Graphics, MeshSimple, Texture } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { SYMBOL_SIZE, REEL_PADDING } from '../game/constants';

	type Props = {
		/** the symbol being written; undefined lets every stroke dry away */
		win: InkWin | undefined;
		/** how many reels the reveal has reached (WinWays.revealedReels): the brush never runs ahead of it */
		reach: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const S = SYMBOL_SIZE;
	const GOLD = 0xe4c06a;
	const INK = 0x1a1206;
	const WIDTH = S * 0.072;                 // the gold at full pressure, ~10 px: a fine line, not a band
	const KEY = 1.5;                         // the keyline's width over the gold's
	const WRITE_MS = 560;
	const FADE_MS = 280;
	const SETTLE_AFTER_MS = 900;
	const SAMPLES_PER_SPAN = 16;
	const BRANCH_SAMPLES = 14;
	const VERMILION = 0xc23a22;
	const PAPER = 0xf4eacb;
	const RING_MS = 320;
	const SEAL_MS = 420;

	type Pt = { x: number; y: number };
	const cell = (reel: number, row: number): Pt => ({ x: S * (reel + REEL_PADDING), y: (row - 0.5) * S });
	const smooth = (u: number) => { const v = Math.max(0, Math.min(1, u)); return v * v * (3 - 2 * v); };
	const easeOut = (u: number) => 1 - (1 - Math.max(0, Math.min(1, u))) ** 2.2;

	function catmull(pts: Pt[], per: number): Pt[] {
		const out: Pt[] = [];
		for (let i = 0; i < pts.length - 1; i++) {
			const p0 = pts[Math.max(0, i - 1)];
			const p1 = pts[i];
			const p2 = pts[i + 1];
			const p3 = pts[Math.min(pts.length - 1, i + 2)];
			for (let k = 0; k < per; k++) {
				const t = k / per;
				const t2 = t * t;
				const t3 = t2 * t;
				out.push({
					x: 0.5 * (2 * p1.x + (-p0.x + p2.x) * t + (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 + (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3),
					y: 0.5 * (2 * p1.y + (-p0.y + p2.y) * t + (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 + (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3),
				});
			}
		}
		out.push(pts[pts.length - 1]);
		return out;
	}

	/** one tapered brush line: the samples, their arc length, and a gold mesh over an ink keyline */
	type Line = { pts: Pt[]; len: number[]; total: number; gold: MeshSimple; key: MeshSimple; scale: number; nodes: number[] };
	function makeLine(pts: Pt[], scale: number, nodes: number[], texture: Texture, holder: Container): Line {
		const len = [0];
		for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
		const n = pts.length;
		const indices = new Uint32Array((n - 1) * 6);
		for (let i = 0; i < n - 1; i++) indices.set([2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2], i * 6);
		const uvs = new Float32Array(n * 4);
		for (let i = 0; i < n; i++) { const u = 0.01 + 0.97 * (len[i] / len[n - 1]); uvs.set([u, 0, u, 1], i * 4); }
		const mk = (tint: number, alpha: number) => {
			const m = new MeshSimple({ texture, vertices: new Float32Array(n * 4), uvs, indices });
			m.tint = tint; m.alpha = alpha;
			holder.addChild(m);
			return m;
		};
		const key = mk(INK, 0.7);
		const gold = mk(GOLD, 1);
		return { pts, len, total: len[n - 1], gold, key, scale, nodes };
	}

	/** write the line up to arc length `head` (the rest collapses onto the tip) */
	function shapeLine(l: Line, head: number, alpha: number) {
		const n = l.pts.length;
		const gv = l.gold.vertices;
		const kv = l.key.vertices;
		const done = head >= l.total - 0.5;
		for (let i = 0; i < n; i++) {
			const at = Math.min(l.len[i], head);
			// position: the sample, or the tip where the brush has not reached yet
			let j = i;
			if (l.len[i] > head) { j = 0; while (j < n - 1 && l.len[j + 1] < head) j++; }
			const a = l.pts[j];
			const b = l.pts[Math.min(n - 1, j + 1)];
			const seg = Math.max(1e-6, (l.len[Math.min(n - 1, j + 1)] - l.len[j]));
			const f = l.len[i] > head ? Math.max(0, Math.min(1, (head - l.len[j]) / seg)) : 0;
			const px = l.len[i] > head ? a.x + (b.x - a.x) * f : l.pts[i].x;
			const py = l.len[i] > head ? a.y + (b.y - a.y) * f : l.pts[i].y;
			// direction for the normal
			const p = l.pts[Math.max(0, Math.min(n - 1, i - 1))];
			const q = l.pts[Math.min(n - 1, i + 1)];
			let dx = q.x - p.x;
			let dy = q.y - p.y;
			const dl = Math.hypot(dx, dy) || 1; dx /= dl; dy /= dl;
			const s = at / l.total;
			// width: touch-down swell, pressure through each cell, the flick off, a moving rounded tip
			let w = (0.42 + 0.58 * smooth(s / 0.08)) * (1 - 0.86 * smooth((s - 0.84) / 0.16));
			for (const node of l.nodes) w *= 1 + 0.32 * Math.exp(-(((at - node) / (S * 0.16)) ** 2));
			w *= 1 + 0.07 * Math.sin(at * 0.07) + 0.04 * Math.sin(at * 0.19 + 1.3);
			if (!done) w *= 0.45 + 0.55 * smooth((head - at) / (S * 0.18));
			if (l.len[i] > head) w = 0;
			const half = (w * WIDTH * l.scale) / 2;
			const nx = -dy;
			const ny = dx;
			gv[i * 4] = px + nx * half; gv[i * 4 + 1] = py + ny * half; gv[i * 4 + 2] = px - nx * half; gv[i * 4 + 3] = py - ny * half;
			const kh = half * KEY + (half > 0 ? 0.6 : 0);
			kv[i * 4] = px + nx * kh; kv[i * 4 + 1] = py + ny * kh; kv[i * 4 + 2] = px - nx * kh; kv[i * 4 + 3] = py - ny * kh;
		}
		l.gold.alpha = alpha;
		l.key.alpha = 0.7 * alpha;
	}

	type Stroke = {
		key: string;
		root: Container;
		main: Line;
		/** arc length on the main line at each reel's paying cell, in reel order, and the reel numbers */
		nodeLen: number[];
		reels: number[];
		branches: { line: Line; from: number; to: number }[];
		born: number;
		fadeFrom: number | null;
		/** the vermilion marks: a ring round each paying cell, the seal at the tail */
		marks: Graphics;
		rings: { c: Pt; node: number; seed: number; at: number | null }[];
		seal: { at: number | null; p: Pt; seed: number };
	};
	let strokes: Stroke[] = [];

	function build(win: InkWin, texture: Texture, layer: Container): Stroke | null {
		const byReel = new Map<number, number[]>();
		for (const p of win.positions) {
			if (!byReel.has(p.reel)) byReel.set(p.reel, []);
			byReel.get(p.reel)!.push(p.row);
		}
		const reels = [...byReel.keys()].sort((a, b) => a - b);
		if (reels.length < 2) return null;
		// one cell per reel for the main stroke: on the first reel the middle of its cells, then always the cell
		// nearest the last one (the calmest line through the way); the others are branches
		const chosen: number[] = [];
		reels.forEach((reel, i) => {
			const rows = byReel.get(reel)!.slice().sort((a, b) => a - b);
			const prev = i ? chosen[i - 1] : rows[Math.floor((rows.length - 1) / 2)];
			chosen.push(rows.reduce((best, r) => (Math.abs(r - prev) < Math.abs(best - prev) ? r : best), rows[0]));
		});
		const centres = reels.map((reel, i) => cell(reel, chosen[i]));
		const first = centres[0];
		const last = centres[centres.length - 1];
		const start = { x: first.x - S * 0.44, y: first.y + S * 0.05 };
		const end = { x: last.x + S * 0.46, y: last.y - S * 0.16 };
		const pts = catmull([start, ...centres, end], SAMPLES_PER_SPAN);
		const root = new Container();
		root.label = `win ink ${win.key}`;
		layer.addChild(root);
		// arc length at each centre: sample index (i + 1) * SAMPLES_PER_SPAN on the spline
		const tmp: number[] = [0];
		for (let i = 1; i < pts.length; i++) tmp.push(tmp[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
		const nodeLen = centres.map((_, i) => tmp[(i + 1) * SAMPLES_PER_SPAN]);
		const branchRoot = new Container();
		root.addChild(branchRoot);
		const main = makeLine(pts, 1, nodeLen, texture, root);
		const branches: Stroke['branches'] = [];
		reels.forEach((reel, i) => {
			for (const row of byReel.get(reel)!) {
				if (row === chosen[i]) continue;
				const a = i ? centres[i - 1] : start;
				const b = cell(reel, row);
				// a gentle bow, away from the main stroke
				const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
				const bow = (b.y - centres[i].y) * 0.18;
				const ctrl = { x: mid.x - bow * 0.3, y: mid.y + bow };
				const bp: Pt[] = [];
				for (let k = 0; k <= BRANCH_SAMPLES; k++) {
					const t = k / BRANCH_SAMPLES;
					bp.push({ x: (1 - t) ** 2 * a.x + 2 * (1 - t) * t * ctrl.x + t * t * b.x, y: (1 - t) ** 2 * a.y + 2 * (1 - t) * t * ctrl.y + t * t * b.y });
				}
				const line = makeLine(bp, 0.62, [], texture, branchRoot);
				branches.push({ line, from: i ? nodeLen[i - 1] : 0, to: nodeLen[i] });
			}
		});
		const marks = new Graphics();
		root.addChild(marks);
		const rings = win.positions.map((p) => ({
			c: cell(p.reel, p.row),
			node: nodeLen[reels.indexOf(p.reel)],
			seed: ((p.reel * 7 + p.row * 13) % 11) / 11,
			at: null as number | null,
		}));
		const seal = { at: null as number | null, p: { x: end.x - S * 0.04, y: end.y + S * 0.2 }, seed: (reels.length * 5 + chosen[0]) % 7 / 7 };
		return { key: win.key, root, main, nodeLen, reels, branches, born: performance.now(), fadeFrom: null, marks, rings, seal };
	}

	/** a vermilion ring round a paying cell: one tapered stroke, pressed at its start, lifting off thin */
	function ring(g: Graphics, c: Pt, seed: number, p: number, alpha: number) {
		if (p <= 0 || alpha <= 0.01) return;
		const full = Math.PI * 2 * 0.93;
		const a0 = -2.3 + seed * 1.1;
		const steps = 26;
		const drawn = Math.max(1, Math.ceil(steps * p));
		const at = (k: number) => {
			const th = a0 + (full * k) / steps;
			const r = S * 0.43 * (1 + 0.04 * Math.sin(3 * th + seed * 6)) * (1 - 0.05 * (k / steps));
			return { x: c.x + Math.cos(th) * r, y: c.y + Math.sin(th) * r * 0.97 };
		};
		for (let k = 0; k < drawn; k++) {
			const u = k / steps;
			const a = at(k), b = at(Math.min(k + 1, steps * p));
			const width = 3.6 * (0.35 + 0.65 * Math.min(1, u / 0.06 + 0.3)) * (1 - 0.72 * u);
			g.moveTo(a.x, a.y).lineTo(b.x, b.y).stroke({ width, color: VERMILION, alpha: alpha * 0.86, cap: 'round' });
		}
	}

	/** the seal pressed at the stroke's tail */
	function sealMark(g: Graphics, at: Pt, seed: number, age: number, alpha: number) {
		if (age <= 0 || alpha <= 0.01) return;
		const u = Math.min(1, age / SEAL_MS);
		// comes in large and light, presses down (squashed), springs back, rests
		const scale = u < 0.3 ? 1.35 - 0.47 * smooth(u / 0.3) : u < 0.55 ? 0.88 + 0.16 * smooth((u - 0.3) / 0.25) : 1.04 - 0.04 * smooth((u - 0.55) / 0.45);
		const press = u < 0.3 ? smooth(u / 0.3) : 1;
		const rot = ((-5 - seed * 4) * Math.PI) / 180;
		const half = S * 0.1 * scale;
		const cos = Math.cos(rot), sin = Math.sin(rot);
		const P = (x: number, y: number) => [at.x + x * cos - y * sin, at.y + x * sin + y * cos];
		const quad = (h: number, wob: number) => [
			...P(-h + wob, -h), ...P(h, -h + wob * 0.6), ...P(h - wob * 0.4, h), ...P(-h, h - wob),
		];
		g.poly(quad(half, half * 0.06)).fill({ color: VERMILION, alpha: alpha * 0.9 * press });
		// the carving: a border and a cross showing the paper through the red
		const ink = alpha * 0.85 * press;
		const ih = half * 0.72;
		g.poly(quad(ih, 0)).stroke({ width: Math.max(1, half * 0.11), color: PAPER, alpha: ink });
		g.moveTo(...(P(-ih, ih * 0.05) as [number, number])).lineTo(...(P(ih, -ih * 0.04) as [number, number])).stroke({ width: Math.max(1, half * 0.1), color: PAPER, alpha: ink });
		g.moveTo(...(P(ih * 0.06, -ih) as [number, number])).lineTo(...(P(-ih * 0.03, ih) as [number, number])).stroke({ width: Math.max(1, half * 0.1), color: PAPER, alpha: ink });
	}

	onMount(() => {
		const layer = new Container();
		layer.label = 'win ink';
		parent.addToParent(layer);
		const texture = (app.stateApp.loadedAssets ?? {}).jadeWinBrush as Texture | undefined;
		const tick = () => {
			const now = performance.now();
			const speed = Math.max(1, stateBetDerived.timeScale());
			const win = props.win;
			// a new symbol's turn: the old stroke starts drying away and the new one is laid down
			if (texture && win && (!strokes.length || strokes[strokes.length - 1].key !== win.key || strokes[strokes.length - 1].fadeFrom !== null)) {
				for (const s of strokes) s.fadeFrom ??= now;
				const s = build(win, texture, layer);
				if (s) strokes.push(s);
			}
			if (!win) for (const s of strokes) s.fadeFrom ??= now;
			for (const s of strokes) {
				// the brush is never ahead of the reveal: it may pass a reel's cell only once that reel has lit
				const lit = s.reels.filter((r) => r < props.reach).length;
				const cap = lit >= s.reels.length ? s.main.total : lit > 0 ? s.nodeLen[lit - 1] + S * 0.12 : S * 0.2;
				const written = easeOut(((now - s.born) * speed) / WRITE_MS) * s.main.total;
				const head = Math.min(written, cap);
				const settled = head >= s.main.total - 0.5 ? 1 - 0.3 * smooth((now - s.born - SETTLE_AFTER_MS / speed) / 500) : 1;
				const fade = s.fadeFrom === null ? 1 : 1 - smooth(((now - s.fadeFrom) * speed) / FADE_MS);
				shapeLine(s.main, head, settled * fade);
				for (const b of s.branches) {
					const k = Math.max(0, Math.min(1, (head - b.from) / Math.max(1, b.to - b.from)));
					shapeLine(b.line, easeOut(k) * b.line.total, settled * fade);
				}
				// the vermilion marks
				s.marks.clear();
				for (const r of s.rings) {
					if (r.at === null && head >= r.node - S * 0.06) r.at = now;
					if (r.at !== null) ring(s.marks, r.c, r.seed, easeOut(((now - r.at) * speed) / RING_MS), settled * fade);
				}
				if (s.seal.at === null && head >= s.main.total - 0.5) s.seal.at = now + 140 / speed;
				if (s.seal.at !== null) sealMark(s.marks, s.seal.p, s.seal.seed, (now - s.seal.at) * speed, settled * fade);
			}
			const gone = strokes.filter((s) => s.fadeFrom !== null && (now - s.fadeFrom) * speed > FADE_MS);
			for (const s of gone) s.root.destroy({ children: true });
			strokes = strokes.filter((s) => !gone.includes(s));
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(tick);
		return () => {
			ticker.remove(tick);
			for (const s of strokes) s.root.destroy({ children: true });
			strokes = [];
			layer.destroy({ children: true });
		};
	});
</script>
