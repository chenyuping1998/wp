// The drivers' faces change by moving the features, not by swapping pictures (components/CastFace.svelte).
// LANDMARKS: where each painted expression (design/hotlap_cast_layers.py f_*.png, `base` = the face on the body) has its
// features, in figure pixels from `origin`. warp() turns two sets into a smooth field (thin-plate spline) that carries
// the features of one face onto the other; the edge of the face patch and the ear stay put.
export type FaceId = 'base' | 'half' | 'closed' | 'smile' | 'joy' | 'wow' | 'focus' | 'wink';
type P = readonly [number, number];

// iris | brow: inner, peak, tail | eye: inner, upper lid, lower lid, outer tip | far eye: upper, lower | far brow | nose |
// mouth: left, right, top of the upper lip, bottom of the lower lip | chin | cheek (Jade's smudge)
const face = (...v: number[]): P[] => Array.from({ length: v.length / 2 }, (_, i) => [v[i * 2], v[i * 2 + 1]] as const);
export const FACES: Record<'roxy' | 'jade', { origin: P; ring: readonly [number, number, number, number]; pins: P[]; at: Record<FaceId, P[]> }> = {
	roxy: {
		origin: [400, 54], ring: [76, 82, 82, 92], pins: [[128, 78], [38, 24], [56, 17], [74, 22], [90, 38], [104, 56]], // ear, hairline
		at: {
			base: face(74, 69, 43, 66, 66, 49, 84, 52, 55, 79, 70, 64, 70, 77, 89, 58, 28, 80, 29, 90, 22, 70, 43, 113, 43, 124, 77, 115, 56, 120, 57, 135, 65, 156, 90, 95),
			half: face(74, 72, 43, 66, 66, 49, 84, 52, 55, 79, 70, 70, 70, 77, 89, 58, 30, 84, 29, 90, 22, 70, 43, 113, 43, 124, 77, 115, 56, 120, 57, 135, 65, 156, 90, 95),
			closed: face(72, 78, 43, 66, 66, 49, 84, 52, 55, 79, 70, 77, 70, 81, 90, 61, 30, 90, 30, 94, 22, 70, 43, 113, 43, 124, 77, 115, 56, 120, 57, 135, 65, 156, 90, 95),
			smile: face(74, 69, 43, 66, 66, 49, 84, 52, 55, 79, 70, 64, 70, 77, 89, 58, 28, 80, 29, 90, 22, 70, 43, 113, 40, 121, 78, 111, 56, 116, 58, 136, 65, 156, 90, 95),
			joy: face(73, 66, 45, 65, 66, 45, 83, 48, 56, 76, 70, 61, 70, 74, 89, 55, 30, 80, 30, 89, 24, 72, 42, 107, 42, 118, 86, 99, 60, 108, 66, 147, 73, 162, 92, 91),
			wow: face(72, 69, 41, 47, 62, 33, 80, 42, 55, 79, 69, 57, 70, 78, 89, 57, 29, 75, 30, 91, 22, 56, 41, 113, 42, 120, 76, 115, 57, 117, 62, 147, 67, 159, 90, 95),
			focus: face(73, 79, 43, 79, 66, 63, 84, 60, 55, 86, 70, 75, 70, 84, 88, 65, 30, 86, 32, 93, 28, 83, 44, 119, 43, 128, 75, 122, 57, 125, 55, 138, 64, 156, 90, 98),
			wink: face(72, 76, 43, 66, 66, 49, 84, 53, 55, 79, 70, 75, 70, 78, 85, 66, 28, 80, 30, 90, 24, 73, 43, 113, 43, 127, 76, 115, 60, 122, 58, 133, 64, 156, 90, 95),
		},
	},
	jade: {
		origin: [410, 54], ring: [80, 82, 88, 92], pins: [[142, 80], [66, 13], [112, 58], [115, 84], [48, 44]], // ear, the locks around the face
		at: {
			base: face(86, 64, 57, 56, 82, 41, 103, 50, 67, 71, 85, 58, 85, 70, 104, 55, 31, 77, 31, 89, 30, 63, 46, 104, 47, 123, 85, 111, 62, 113, 62, 130, 65, 156, 101, 85),
			half: face(86, 66, 57, 56, 82, 41, 103, 50, 67, 71, 85, 63, 85, 70, 104, 55, 31, 81, 31, 89, 30, 63, 46, 104, 47, 123, 85, 111, 62, 113, 62, 130, 65, 156, 101, 85),
			closed: face(86, 71, 57, 56, 82, 41, 103, 50, 67, 71, 86, 69, 86, 74, 102, 61, 31, 87, 31, 92, 30, 63, 46, 104, 47, 123, 85, 111, 62, 113, 62, 130, 65, 156, 101, 86),
			smile: face(86, 64, 57, 56, 82, 41, 103, 50, 67, 71, 85, 58, 85, 70, 104, 55, 31, 77, 31, 89, 30, 63, 46, 104, 45, 119, 87, 107, 62, 110, 67, 137, 66, 157, 101, 85),
			joy: face(86, 64, 57, 55, 82, 41, 104, 49, 67, 70, 85, 57, 85, 69, 104, 54, 31, 76, 31, 88, 30, 63, 48, 103, 45, 118, 98, 100, 65, 104, 71, 146, 75, 166, 104, 84),
			wow: face(77, 63, 57, 38, 80, 25, 100, 32, 66, 73, 84, 49, 84, 72, 105, 54, 28, 70, 30, 89, 24, 49, 46, 103, 46, 115, 81, 115, 62, 109, 66, 142, 72, 158, 101, 85),
			focus: face(86, 81, 58, 81, 88, 64, 104, 64, 69, 86, 87, 76, 87, 87, 103, 70, 32, 90, 34, 101, 33, 87, 50, 121, 52, 134, 87, 124, 66, 128, 68, 140, 72, 162, 104, 99),
			wink: face(85, 67, 57, 60, 85, 46, 105, 55, 67, 73, 85, 65, 85, 70, 101, 60, 32, 77, 32, 89, 30, 65, 49, 107, 48, 123, 85, 111, 63, 114, 62, 131, 65, 156, 104, 86),
		},
	},
};

const U = (r2: number) => (r2 > 1e-9 ? r2 * Math.log(r2) : 0);

/** How far each point (figure pixels, x y x y ...) of face `a` travels to sit where face `b` has it. */
export function warp(who: 'roxy' | 'jade', a: FaceId, b: FaceId, points: ArrayLike<number>): Float32Array {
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
export const changeSeconds = (a: FaceId, b: FaceId) => {
	if (blinking(a,b)) return b === 'closed' || a === 'base' ? .086 : .106;
	if (a === 'focus' || b === 'focus' || a === 'wow' || b === 'wow') return .41;
	if (a === 'joy' || b === 'joy') return .38;
	return .31;
};
const ease = (x: number) => { const t = Math.max(0, Math.min(1, x)); return t * t * (3 - 2 * t); };
/** at 0..1 of a change: how far the features have moved, and how much of the new picture shows (a blink has only 6 frames) */
export const changeAt = (p: number, blink = false) => ({
	move: ease(p),
	// Keep one painted outline dominant while the lips and lids travel.
	show: blink ? ease(p) : .2 * p + .8 * ease((p-.10)/.8),
});

type Slot = { data: { index: number }; attachment: Att | null; deform: number[]; color: { a: number }; setAttachment(a: Att | null): void };
type Att = { name: string; bones: number[] | null; vertices: ArrayLike<number>; worldVerticesLength: number; computeWorldVertices(s: Slot, from: number, n: number, out: Float32Array, o: number, stride: number): void };
type Bone = { a: number; b: number; c: number; d: number };
type Skel = { scaleY: number; bones: Bone[]; findSlot(n: string): Slot | null; getAttachment(slot: number, n: string): Att | null; setToSetupPose(): void; updateWorldTransform(physics: number): void };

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
	private fields = new Map<string, { delta: number[]; lead: number[] }>();
	private attention = 0;
	private closePending = false;
	private setup: Bone[];
	private pixelY: number;
	private points = new Map<FaceId, Float32Array>();

	private sk: Skel;
	private who: 'roxy' | 'jade';

	constructor(sk: Skel, who: 'roxy' | 'jade', originX: number, scale: number) {
		this.sk = sk;
		this.who = who;
		this.under = sk.findSlot('face')!;
		this.top = sk.findSlot('faceTop')!;
		// call before the first animation frame: the setup pose is the approved drawing
		sk.setToSetupPose();
		sk.updateWorldTransform(0);
		// Pixi sets Skeleton.yDown, unlike standalone spine-core. Transform
		// between the two spaces both when measuring and when applying deltas.
		this.pixelY = -scale * sk.scaleY;
		this.setup = sk.bones.map(({ a, b, c, d }) => ({ a, b, c, d }));
		for (const id of Object.keys(FACES[who].at) as FaceId[]) {
			const att = this.face(id), w = new Float32Array(att.worldVerticesLength);
			this.under.setAttachment(att);
			att.computeWorldVertices(this.under, 0, w.length, w, 0, 2);
			for (let i = 0; i < w.length; i += 2) { w[i] = w[i] / scale + originX; w[i + 1] = 1536 + w[i + 1] / this.pixelY; }
			this.points.set(id, w);
		}
		this.under.setAttachment(null);
	}
	private face(id: FaceId) { return this.sk.getAttachment(this.under.data.index, `f_${id}`)!; }

	/** offsets for the mesh of `a` that shape it like `b`, in the space of each vertex's bones */
	private field(a: FaceId, b: FaceId) {
		const key = `${a}>${b}`, known = this.fields.get(key);
		if (known) return known;
		const pts = this.points.get(a)!, att = this.face(a);
		const move = a === b ? new Float32Array(pts.length) : warp(this.who, a, b, pts);
		const delta: number[] = [], lead: number[] = [];
		const { origin, at, ring } = FACES[this.who], marks = at[a];
		const k = FACE_SCALE;
		for (let v = 0, n = 0; v < pts.length; v += 2) {
			const px = pts[v] - origin[0], py = pts[v+1] - origin[1];
			// Both meshes sample the midpoint of the same path. Eyebrows
			// arrive before the jaw, while a blink keeps its own timing.
			const early = blinking(a,b) ? 0 : .085 - .16*ease((py + move[v+1]*.5 - 58)/72);
			if (a === b) {
				const weight = (i: number, w: number, h: number) =>
					Math.exp(-(((px-marks[i][0])/w)**2 + ((py-marks[i][1])/h)**2));
				const rim = ease((1-Math.hypot((px-ring[0])/ring[2], (py-ring[1])/ring[3]))/.23);
				const gaze = (a === 'closed' || a === 'wink' ? 0 : weight(0,11,9)) + .57*weight(8,10,10);
				const corner = (a === 'wow' || a === 'focus' ? .15 : 1)*weight(13,17,13);
				const roxy = this.who === 'roxy';
				move[v] = rim*(-2.6*gaze + (roxy ? 1.8 : 1.1)*corner);
				move[v+1] = rim*(1.1*gaze - (roxy ? 3.4 : 2.3)*corner
					- (roxy ? 2.8 : 1.6)*weight(2,19,11) + (roxy ? .5 : 1.9)*weight(1,13,9));
			}
			const x = move[v] * k, y = move[v + 1] * this.pixelY, count = att.bones![n++];
			for (let i = 0; i < count; i++) {
				const m = this.setup[att.bones![n++]], det = m.a * m.d - m.b * m.c;
				lead.push(early);
				delta.push((x * m.d - y * m.b) / det, (y * m.a - x * m.c) / det);
			}
		}
		const out = { delta, lead };
		this.fields.set(key, out);
		return out;
	}
	private put(slot: Slot, id: FaceId, other: FaceId, k: number, alpha: number) {
		slot.setAttachment(this.face(id));
		const { delta, lead } = this.field(id, other);
		const look = this.field(id,id).delta;
		const phase = (slot === this.under ? 4 : -4)*k*(1-k);
		slot.deform.length = delta.length;
		for (let i = 0; i < delta.length; i++) {
			slot.deform[i] = delta[i]*(k + phase*lead[i >> 1]) + this.attention*look[i];
		}
		slot.color.a = alpha;
	}

	/** after the animations are applied, before the bones are placed */
	update(dt: number, attention = 0) {
		this.attention += (attention-this.attention)*(1-Math.exp(-dt*(attention>this.attention ? 16 : 6)));
		const requested = (this.under.attachment?.name.slice(2) ?? 'base') as FaceId;
		// At 30 fps the short closed-eye cue can end while the half-lid is
		// still moving. Finish that blink even when the next key is already open.
		if (this.to === 'base' && requested === 'closed') this.closePending = true;
		if (this.to === 'closed') this.closePending = false;
		const target = this.closePending ? 'closed' : requested;
		if (this.p < 1) {
			const lids = blinking(this.from, this.to);
			// Reverse on the same pair of meshes. Swapping which layer is on top
			// mid-turn would double the partly transparent edges around the eyes.
			const reverse = !lids && target === this.from;
			const step = Math.min(lids ? .24 : .08, dt / changeSeconds(this.from, this.to));
			this.p = Math.min(1, this.p + (reverse ? -step : step));
			if (this.p <= 0) { this.to = this.from; this.p = 1; }
		}
		const blinkStep = (this.to === 'base' && target === 'closed') ||
			(this.to === 'closed' && target === 'base');
		// Relax the brow before opening the eyes wide. A direct interpolation
		// between the two extremes folds the upper eyelid triangles.
		const browReset = (this.to === 'focus' && target === 'wow') ||
			(this.to === 'wow' && target === 'focus');
		const want = blinkStep ? 'half' : browReset ? 'base' : target;
		if (this.p >= 1 && want !== this.to) { this.from = this.to; this.to = want; this.p = 0; }
		if (this.p >= 1) {
			this.put(this.under, this.to, this.to, 0, 1);
			this.top.setAttachment(null);
			return;
		}
		const { move, show } = changeAt(this.p, blinking(this.from, this.to));
		// Fade the old patch only under the settled new one. This removes
		// the last-frame step at partially transparent hair and cheek edges.
		this.put(this.under, this.from, this.to, move, 1-ease((show-.76)/.24));
		this.put(this.top, this.to, this.from, 1 - move, show);
	}
}
const FACE_SCALE = 0.75; // skeleton units per figure pixel (SCALE in the builder)
