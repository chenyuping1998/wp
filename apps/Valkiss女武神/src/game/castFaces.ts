// The valkyries' faces change by moving the features, not by swapping pictures (components/CastFace.svelte).
// LANDMARKS: where each painted expression (design/valkiss_cast_layers.py f_*.png, `base` = the face on the body) has its
// features, in figure pixels from `origin`. warp() turns two sets into a smooth field (thin-plate spline) that carries
// the features of one face onto the other; the edge of the face patch and the ear stay put.
export type FaceId = 'base' | 'half' | 'closed' | 'smile' | 'joy' | 'wow' | 'focus' | 'wink';
type P = readonly [number, number];

// iris | brow: inner, peak, tail | eye: inner, upper lid, lower lid, outer tip | far eye: upper, lower | far brow | nose |
// mouth: left, right, top of the upper lip, bottom of the lower lip | chin | cheek
const face = (...v: number[]): P[] => Array.from({ length: v.length / 2 }, (_, i) => [v[i * 2], v[i * 2 + 1]] as const);
export const FACES: Record<'sigrun' | 'freya', { origin: P; ring: readonly [number, number, number, number]; pins: P[]; at: Record<FaceId, P[]> }> = {
	sigrun: {
		origin: [445, 100], ring: [75, 78, 64, 77], pins: [[130, 75], [55, 24], [78, 22], [45, 45], [98, 38]], // ear, hairline
		at: {
			base: face(92, 65, 68, 58, 88, 47, 100, 49, 80, 67, 91, 60, 90, 70, 103, 60, 54, 74, 54, 81, 48, 65, 66, 98, 62, 117, 92, 109, 74, 109, 70, 123, 78, 142, 105, 90),
			half: face(91, 71, 68, 60, 88, 50, 100, 51, 79, 73, 91, 70, 90, 74, 102, 62, 54, 79, 54, 84, 48, 67, 67, 100, 63, 119, 90, 113, 74, 111, 72, 125, 78, 143, 105, 90),
			closed: face(90, 73, 68, 58, 88, 47, 100, 49, 79, 73, 91, 73, 90, 76, 102, 62, 54, 82, 54, 86, 48, 66, 66, 98, 63, 117, 91, 109, 74, 109, 71, 123, 78, 143, 105, 90),
			smile: face(92, 65, 68, 60, 88, 48, 100, 50, 80, 68, 91, 61, 90, 70, 103, 60, 54, 75, 54, 82, 48, 66, 66, 98, 63, 112, 96, 106, 76, 109, 72, 124, 78, 142, 105, 90),
			joy: face(88, 67, 68, 60, 88, 49, 101, 51, 80, 69, 90, 64, 90, 70, 102, 62, 54, 77, 54, 83, 48, 67, 66, 98, 62, 109, 101, 103, 80, 105, 78, 136, 82, 149, 107, 88),
			wow: face(92, 63, 65, 47, 85, 37, 99, 43, 79, 68, 90, 56, 91, 72, 103, 59, 54, 68, 54, 81, 46, 54, 66, 98, 62, 113, 86, 114, 70, 109, 74, 130, 79, 145, 105, 90),
			focus: face(92, 74, 70, 69, 88, 60, 102, 58, 80, 79, 91, 70, 90, 80, 103, 69, 55, 78, 55, 86, 50, 71, 67, 107, 64, 123, 94, 116, 76, 118, 72, 130, 78, 146, 105, 95),
			wink: face(92, 69, 68, 61, 89, 50, 102, 52, 79, 71, 91, 69, 90, 71, 103, 63, 54, 74, 54, 83, 48, 65, 67, 98, 63, 115, 94, 108, 76, 110, 70, 124, 78, 143, 105, 90),
		},
	},
	freya: {
		origin: [415, 48], ring: [77, 80, 68, 79], pins: [[128, 60], [122, 100], [45, 45], [80, 28], [36, 110]], // the locks around the face
		at: {
			base: face(64, 71, 86, 60, 70, 52, 55, 51, 80, 75, 65, 65, 65, 77, 42, 66, 112, 77, 112, 87, 112, 64, 92, 100, 68, 115, 103, 121, 88, 115, 90, 127, 95, 147, 55, 95),
			half: face(64, 75, 86, 61, 70, 53, 55, 52, 80, 78, 65, 71, 65, 78, 42, 68, 112, 82, 112, 88, 113, 64, 93, 102, 69, 117, 104, 123, 88, 117, 90, 129, 95, 147, 55, 95),
			closed: face(65, 83, 86, 62, 70, 55, 56, 54, 78, 79, 65, 83, 65, 86, 47, 77, 112, 88, 112, 91, 113, 64, 93, 104, 67, 119, 103, 122, 88, 119, 92, 130, 95, 147, 55, 97),
			smile: face(66, 73, 87, 61, 70, 53, 56, 52, 80, 77, 65, 67, 65, 77, 42, 67, 112, 79, 112, 87, 113, 65, 92, 101, 61, 112, 104, 121, 86, 114, 88, 132, 95, 148, 54, 94),
			joy: face(66, 73, 88, 61, 72, 53, 57, 52, 82, 77, 65, 69, 65, 76, 46, 68, 112, 81, 112, 87, 113, 65, 93, 100, 61, 110, 106, 117, 88, 112, 86, 142, 93, 150, 50, 92),
			wow: face(64, 72, 85, 54, 69, 48, 55, 50, 80, 79, 64, 63, 64, 80, 42, 67, 110, 73, 110, 88, 113, 57, 92, 102, 75, 121, 99, 121, 90, 114, 90, 138, 95, 148, 55, 95),
			focus: face(64, 85, 86, 81, 70, 71, 57, 68, 80, 92, 65, 80, 65, 90, 42, 76, 109, 87, 109, 98, 113, 80, 93, 118, 67, 129, 101, 133, 86, 131, 86, 141, 92, 150, 55, 101),
			wink: face(65, 78, 84, 62, 68, 54, 54, 54, 80, 79, 65, 77, 65, 80, 48, 73, 112, 77, 112, 88, 112, 64, 93, 104, 69, 117, 104, 123, 88, 118, 90, 129, 95, 147, 55, 96),
		},
	},
};

const U = (r2: number) => (r2 > 1e-9 ? r2 * Math.log(r2) : 0);

/** How far each point (figure pixels, x y x y ...) of face `a` travels to sit where face `b` has it. */
export function warp(who: 'sigrun' | 'freya', a: FaceId, b: FaceId, points: ArrayLike<number>): Float32Array {
	const f = FACES[who], from = [...f.at[a]], to = [...f.at[b]];
	const pins: P[] = [...f.pins, ...Array.from({ length: 16 }, (_, i) => {
		const t = (i / 16) * Math.PI * 2;
		return [f.ring[0] + f.ring[2] * Math.cos(t), f.ring[1] + f.ring[3] * Math.sin(t)] as const;
	})];
	for (const p of pins) { from.push(p); to.push(p); }
	const n = from.length, m = n + 3, M = Array.from({ length: m }, () => new Float64Array(m + 2));
	for (let i = 0; i < n; i++) {
		for (let j = 0; j < n; j++) M[i][j] = U((from[i][0] - from[j][0]) ** 2 + (from[i][1] - from[j][1]) ** 2);
		M[i][i] += 60; // a little slack keeps the skin smooth between close points
		M[i][n] = M[n][i] = 1; M[i][n + 1] = M[n + 1][i] = from[i][0]; M[i][n + 2] = M[n + 2][i] = from[i][1];
		M[i][m] = to[i][0] - from[i][0]; M[i][m + 1] = to[i][1] - from[i][1];
	}
	for (let c = 0; c < m; c++) {
		let p = c;
		for (let r = c + 1; r < m; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
		[M[c], M[p]] = [M[p], M[c]];
		for (let r = 0; r < m; r++) if (r !== c) {
			const k = M[r][c] / M[c][c];
			if (k) for (let q = c; q < m + 2; q++) M[r][q] -= k * M[c][q];
		}
	}
	const w = M.map((row, i) => [row[m] / row[i], row[m + 1] / row[i]]), out = new Float32Array(points.length);
	for (let v = 0; v < points.length; v += 2) {
		const x = points[v] - f.origin[0], y = points[v + 1] - f.origin[1];
		const r = Math.hypot((x - f.ring[0]) / f.ring[2], (y - f.ring[1]) / f.ring[3]);
		if (r >= 1) continue;
		let dx = w[n][0] + w[n + 1][0] * x + w[n + 2][0] * y, dy = w[n][1] + w[n + 1][1] * x + w[n + 2][1] * y;
		for (let j = 0; j < n; j++) { const u = U((x - from[j][0]) ** 2 + (y - from[j][1]) ** 2); dx += w[j][0] * u; dy += w[j][1] * u; }
		const edge = Math.min(1, (1 - r) / 0.12), k = edge * edge * (3 - 2 * edge);
		out[v] = dx * k; out[v + 1] = dy * k;
	}
	return out;
}

/** How long a change takes (s): a blink is quick, a change of mood is not. */
const LIDS = new Set<FaceId>(['base', 'half', 'closed']);
const blinking = (a: FaceId, b: FaceId) => LIDS.has(a) && LIDS.has(b);
export const changeSeconds = (a: FaceId, b: FaceId) => (blinking(a, b) ? 0.1 : a === 'wow' || b === 'wow' || a === 'half' || b === 'half' || a === 'closed' || b === 'closed' ? 0.19 : 0.24);
const ease = (x: number) => { const t = Math.max(0, Math.min(1, x)); return t * t * (3 - 2 * t); };
/** at 0..1 of a change: how far the features have moved, and how much of the new picture shows (a blink has only 6 frames) */
export const changeAt = (p: number, blink = false) => ({ move: ease(p), show: blink ? ease((p - 0.08) / 0.84) : ease((p - 0.3) / 0.4) });

type Slot = { data: { index: number }; attachment: Att | null; deform: number[]; color: { a: number }; setAttachment(a: Att | null): void };
type Att = { name: string; bones: number[] | null; vertices: ArrayLike<number>; worldVerticesLength: number; computeWorldVertices(s: Slot, from: number, n: number, out: Float32Array, o: number, stride: number): void };
type Bone = { a: number; b: number; c: number; d: number };
type Skel = { bones: Bone[]; findSlot(n: string): Slot | null; getAttachment(slot: number, n: string): Att | null; setToSetupPose(): void; updateWorldTransform(physics: number): void };

/**
 * Drives the two face slots of a driver. The animations still say which expression she wants (slot `face`); this moves
 * the features there. `face` holds the expression she leaves, `faceTop` the one coming in, both bent to the same shape
 * all the way, so one is never seen beside the other. A new wish during a change lets the running one finish quickly.
 */
export class FaceMotion {
	from: FaceId = 'base';
	to: FaceId = 'base';
	p = 1;
	private under: Slot;
	private top: Slot;
	private fields = new Map<string, number[]>();
	private setup: Bone[];
	private points = new Map<FaceId, Float32Array>();

	private sk: Skel;
	private who: 'sigrun' | 'freya';

	constructor(sk: Skel, who: 'sigrun' | 'freya', originX: number, scale: number) {
		this.sk = sk;
		this.who = who;
		this.under = sk.findSlot('face')!;
		this.top = sk.findSlot('faceTop')!;
		// call before the first animation frame: the setup pose is the approved drawing
		sk.setToSetupPose();
		sk.updateWorldTransform(0);
		this.setup = sk.bones.map(({ a, b, c, d }) => ({ a, b, c, d }));
		for (const id of Object.keys(FACES[who].at) as FaceId[]) {
			const att = this.face(id), w = new Float32Array(att.worldVerticesLength);
			this.under.setAttachment(att);
			att.computeWorldVertices(this.under, 0, w.length, w, 0, 2);
			for (let i = 0; i < w.length; i += 2) { w[i] = w[i] / scale + originX; w[i + 1] = 1536 - w[i + 1] / scale; }
			this.points.set(id, w);
		}
		this.under.setAttachment(null);
	}
	private face(id: FaceId) { return this.sk.getAttachment(this.under.data.index, `f_${id}`)!; }

	/** offsets for the mesh of `a` that shape it like `b`, in the space of each vertex's bones */
	private field(a: FaceId, b: FaceId) {
		const key = `${a}>${b}`, known = this.fields.get(key);
		if (known) return known;
		const move = warp(this.who, a, b, this.points.get(a)!), att = this.face(a), out: number[] = [], pts = this.points.get(a)!;
		const k = FACE_SCALE;
		for (let v = 0, n = 0; v < pts.length; v += 2) {
			const x = move[v] * k, y = -move[v + 1] * k, count = att.bones![n++];
			for (let i = 0; i < count; i++) {
				const m = this.setup[att.bones![n++]], det = m.a * m.d - m.b * m.c;
				out.push((x * m.d - y * m.b) / det, (y * m.a - x * m.c) / det);
			}
		}
		this.fields.set(key, out);
		return out;
	}
	private put(slot: Slot, id: FaceId, other: FaceId, k: number, alpha: number) {
		slot.setAttachment(this.face(id));
		const f = this.field(id, other);
		slot.deform.length = f.length;
		for (let i = 0; i < f.length; i++) slot.deform[i] = f[i] * k;
		slot.color.a = alpha;
	}

	/** after the animations are applied, before the bones are placed */
	update(dt: number) {
		const want = (this.under.attachment?.name.slice(2) ?? 'base') as FaceId;
		if (this.p < 1) {
			if (want === this.from && this.p < 0.5) { [this.from, this.to] = [this.to, this.from]; this.p = 1 - this.p; }
			this.p = Math.min(1, this.p + (dt / changeSeconds(this.from, this.to)) * (want === this.to ? 1 : 1.2));
		}
		if (this.p >= 1 && want !== this.to) { this.from = this.to; this.to = want; this.p = 0; }
		if (this.p >= 1) {
			this.under.setAttachment(this.to === 'base' ? null : this.face(this.to));
			this.under.deform.length = 0;
			this.top.setAttachment(null);
			return;
		}
		const { move, show } = changeAt(this.p, blinking(this.from, this.to));
		this.put(this.under, this.from, this.to, move, 1);
		this.put(this.top, this.to, this.from, 1 - move, show);
	}
}
const FACE_SCALE = 0.75; // skeleton units per figure pixel (SCALE in the builder)
