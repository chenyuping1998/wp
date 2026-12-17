/**
 * The framed symbols' body cut-out as a bendable mesh (2026-11-23).
 *
 * Until now the figure on a high or WILD symbol was one rigid sprite: the win
 * act moved its props (chain, knot, tablet, hammer) and nudged the whole
 * picture, but the person never turned their head or took a breath. Skill
 * slot-motion-recipes §1.2 puts the soul of a win in the body chain, the
 * fake-3D look and the follow-through, so the body is now a 17×17 grid over
 * the 512 px rig space that bends around four things found from its alpha
 * (design/qa_symbols/build_symbol_bodies.py → symbolBodies.json):
 *
 *   head    turns and nods about the neck (the chin line); the band across
 *           the chin bends, the shoulders far to the side stay put
 *   look    a Gaussian share of the head (0.5 at its centre, <0.1 at the
 *           outline) slides with lookX/lookY, so the face moves more than the
 *           silhouette — reads as the head turning or lifting its chin (§3 A)
 *   torso   leans about a point below the card and breathes, both growing
 *           from 0 at the bottom edge to 1 at the neck
 *   edges   every weight fades to 0 within EDGE px of the frame window, so
 *           art the window crops never pulls away from the frame
 *
 * Parts that sit on the body (headphones, the closed-eye layer, a collar) are
 * carried by the same field at their pivot (bodyPointMove). Pure math, no
 * imports: design/qa_symbols/body_frames.mjs runs it offline for contact sheets.
 */
export type BodySpec = { head: number[]; r: number; neck: number; window: number[] };
export type BodyPose = {
	/** head turn about the neck, radians (+ = clockwise on screen) */
	head: number;
	/** torso lean about a point below the card, radians */
	torso: number;
	/** fake-3D look, px the face centre slides (its outline moves ~1/5 of it) */
	lookX: number;
	lookY: number;
	/** head bob along y, px (- = up) */
	nod: number;
	/** chest rise, fraction of the torso height */
	breath: number;
};
export const REST_BODY: BodyPose = { head: 0, torso: 0, lookX: 0, lookY: 0, nod: 0, breath: 0 };

const N = 16; // cells per side
const SIZE = 512;
const EDGE = 36;
const smooth = (x: number) => {
	const u = x <= 0 ? 0 : x >= 1 ? 1 : x;
	return u * u * (3 - 2 * u);
};

export function bodyGrid(): { positions: Float32Array; uvs: Float32Array; indices: Uint32Array } {
	const n = N + 1;
	const positions = new Float32Array(n * n * 2);
	const uvs = new Float32Array(n * n * 2);
	for (let j = 0; j < n; j++)
		for (let i = 0; i < n; i++) {
			const k = (j * n + i) * 2;
			uvs[k] = i / N;
			uvs[k + 1] = j / N;
			positions[k] = (i / N) * SIZE;
			positions[k + 1] = (j / N) * SIZE;
		}
	const indices = new Uint32Array(N * N * 6);
	let q = 0;
	for (let j = 0; j < N; j++)
		for (let i = 0; i < N; i++) {
			const a = j * n + i;
			const b = a + 1;
			const c = a + n;
			const d = c + 1;
			indices.set([a, b, d, a, d, c], q);
			q += 6;
		}
	return { positions, uvs, indices };
}

type W = { head: number; torso: number; keep: number };
const weightAt = (s: BodySpec, x: number, y: number): W => {
	const [hx, hy] = s.head;
	const [x0, y0, x1, y1] = s.window;
	const edge = smooth(Math.min(x - x0, x1 - x, y - y0, y1 - y) / EDGE);
	// head: above the chin band, and not out at the shoulders
	const band = smooth((s.neck + 0.25 * s.r - y) / (0.5 * s.r));
	const side = 1 - smooth((Math.abs(x - hx) - 1.25 * s.r) / (0.5 * s.r));
	const torso = smooth((SIZE - y) / (SIZE - s.neck));
	const rr = ((x - hx) ** 2 + (y - hy) ** 2) / (s.r * s.r);
	return { head: band * side * edge, torso: torso * edge, keep: 0.5 * Math.exp(-rr / 0.4) * edge };
};

/** per-vertex weights for a grid's rest positions: [head, torso, keep] × vertices */
export function bodyWeights(s: BodySpec, rest: Float32Array): Float32Array {
	const out = new Float32Array((rest.length / 2) * 3);
	for (let v = 0; v < rest.length / 2; v++) {
		const w = weightAt(s, rest[v * 2], rest[v * 2 + 1]);
		out[v * 3] = w.head;
		out[v * 3 + 1] = w.torso;
		out[v * 3 + 2] = w.keep;
	}
	return out;
}

const move = (s: BodySpec, x: number, y: number, w: W, p: BodyPose, lookShare: number): [number, number] => {
	// look: the face slides
	let px = x + w.keep * lookShare * p.lookX;
	let py = y + w.keep * lookShare * p.lookY;
	// head: turn about the neck, bob
	const a = p.head * w.head;
	if (a) {
		const nx = s.head[0];
		const ny = s.neck;
		const c = Math.cos(a);
		const sn = Math.sin(a);
		const dx = px - nx;
		const dy = py - ny;
		px = nx + dx * c - dy * sn;
		py = ny + dx * sn + dy * c;
	}
	py += p.nod * w.head;
	// torso: breathe up, lean about a point under the card
	py -= p.breath * (SIZE - py) * w.torso;
	const b = p.torso * w.torso;
	if (b) {
		const bx = s.head[0];
		const by = SIZE + 90;
		const c = Math.cos(b);
		const sn = Math.sin(b);
		const dx = px - bx;
		const dy = py - by;
		px = bx + dx * c - dy * sn;
		py = by + dx * sn + dy * c;
	}
	return [px, py];
};

export function deformBody(s: BodySpec, weights: Float32Array, rest: Float32Array, p: BodyPose, out: Float32Array): void {
	for (let v = 0; v < rest.length / 2; v++) {
		const w = { head: weights[v * 3], torso: weights[v * 3 + 1], keep: weights[v * 3 + 2] };
		const [x, y] = move(s, rest[v * 2], rest[v * 2 + 1], w, p, 1);
		out[v * 2] = x;
		out[v * 2 + 1] = y;
	}
}

/**
 * How a part pinned at (x, y) rides the body: offset and extra rotation.
 * lookShare: 1 for the face's own features (the closed-eye layer), ~0.2 for
 * things on the head's outline (headphones, a hat brim, a collar).
 */
export function bodyPointMove(s: BodySpec, x: number, y: number, p: BodyPose, lookShare: number): { dx: number; dy: number; rotation: number } {
	const w = weightAt(s, x, y);
	const [px, py] = move(s, x, y, w, p, lookShare);
	return { dx: px - x, dy: py - y, rotation: p.head * w.head + p.torso * w.torso };
}

export const isRestBody = (p: BodyPose | undefined) =>
	!p || (p.head === 0 && p.torso === 0 && p.lookX === 0 && p.lookY === 0 && p.nod === 0 && p.breath === 0);
