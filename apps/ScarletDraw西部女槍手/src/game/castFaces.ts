// The gunslingers' faces. Each has ONE painted face that never changes; what you see is that face moving:
//   - brows, eyes, cheeks, nose and chin are carried by smooth fields (warp(), a thin-plate spline between two sets of marks)
//   - an upper lid (`lid_near`, `lid_far`) really slides down over the eye from its crease, and the eye stays where it is
//   - the lips (`lips`) are one mouth whose outline is moved: closed, it lies exactly on the painted lips; as they part, teeth
//     and tongue stand still behind them and are uncovered
// Every feature has its own spring, so the brows lead, the mouth follows and a change of mind half way is just a turn.
// (Until 01-02 the painted expressions were blended into each other; the player saw the pictures change.)
// The marks: here for the eyes and brows, castFaceMarks.ts (written by design/scarlet/build_cast.py) for lips and lids.
import type { HostessId } from './hostessPlay.svelte';
import { CAST_MARKS } from './castFaceMarks.ts';

export type FaceId = 'base' | 'half' | 'closed' | 'smile' | 'joy' | 'wow' | 'focus' | 'wink';
type P = readonly [number, number];

// iris | brow: inner, peak, tail | eye: inner, upper lid, lower lid, outer tip | far eye: upper, lower | far brow | nose |
// mouth: left, right, top of the upper lip, bottom of the lower lip | chin | cheek (Delilah's mole)
const face = (...v: number[]): P[] => Array.from({ length: v.length / 2 }, (_, i) => [v[i * 2], v[i * 2 + 1]] as const);
export const FACES: Record<HostessId, { origin: P; ring: readonly [number, number, number, number]; pins: P[]; at: Record<FaceId, P[]> }> = {
	scarlett: {
		origin: [496, 200], ring: [60, 68, 50, 60], pins: [[44, 31], [62, 33], [24, 62], [20, 90], [101, 74]], // hairline, ear
		at: {
			base: face(50, 70, 70, 60, 49, 54, 35, 61, 64, 72, 52, 66, 52, 75, 34, 68, 87, 65, 86, 75, 84, 57, 80, 91, 59, 105, 88, 104, 80, 99, 76, 112, 76, 126, 40, 84),
			half: face(52, 74, 70, 60, 49, 54, 35, 61, 63, 73, 52, 71.5, 52, 77, 34, 68, 86, 70, 86, 75.5, 84, 57, 80, 91, 59, 105, 88, 104, 80, 99, 76, 112, 76, 126, 40, 84),
			closed: face(50, 74.5, 70, 60, 49, 54, 35, 61, 61, 73.5, 50, 73.5, 50, 78, 34, 69, 86, 72, 86, 75.5, 84, 57, 80, 91, 59, 105, 88, 104, 80, 99, 76, 112, 76, 126, 40, 84),
			smile: face(51, 70, 70, 60, 49, 54, 35, 61, 64, 72, 52, 66, 52, 75, 34, 68, 87, 65, 86, 75, 84, 57, 80, 91, 56, 104, 88, 101, 80, 98.5, 76, 115, 76, 126, 40, 83),
			joy: face(52, 69, 67, 59, 48, 52.5, 35, 60, 61, 70, 52, 66.5, 52, 73, 34, 68, 86, 65, 85, 73, 84, 57, 79, 88.5, 52, 104, 87, 98, 80, 95, 74, 121.5, 76, 126.5, 40, 82),
			wow: face(49, 70, 67, 54, 46, 43.5, 34, 52, 63, 72, 50, 62, 50, 76.5, 34, 67, 86, 63, 84, 74.5, 84, 50, 79, 90.5, 60, 108, 88, 100, 80, 99.5, 74, 119, 76, 126.5, 40, 84),
			focus: face(50, 70.5, 70, 66, 50, 59.5, 35.5, 63, 64, 72.5, 52, 68.5, 52, 74, 34, 68, 87, 67, 86, 74.5, 86, 61.5, 80, 91, 59, 105, 88, 104, 80, 99, 76, 112, 76, 126, 40, 84),
			wink: face(51, 71, 69, 60, 49, 55, 35, 61, 63, 72, 52, 67.5, 52, 74, 34, 68, 86, 66, 86, 76, 84, 58, 80, 91, 57, 105, 88, 103, 82, 101, 76, 111, 76, 126, 40, 84),
		},
	},
	delilah: {
		origin: [440, 222], ring: [60, 68, 54, 58], pins: [[64, 13], [48, 19], [32, 26], [80, 14], [97, 33], [100, 52], [107, 74], [24, 32]], // hat brim, the lock by her eye
		at: {
			base: face(79, 42, 57, 35, 68, 29, 80, 28, 67, 47, 80, 37, 80, 48, 92, 36, 37, 54, 38, 62.5, 35, 44, 58, 72, 53, 87, 84, 80, 62, 81.5, 64, 95, 76, 108, 91, 51.5),
			half: face(80, 46, 57, 35, 68, 29, 80, 28, 67, 47.5, 80, 42.5, 80, 48.5, 92, 37, 37, 59, 38, 64.5, 35, 44, 58, 72, 53, 87, 84, 80, 62, 81.5, 64, 95, 76, 108, 91, 51.5),
			closed: face(79, 47, 57, 35, 68, 29, 80, 28, 68, 47.5, 79, 46, 79, 49.5, 92, 36, 37, 61.5, 38, 65, 35, 44, 58, 72, 53, 87, 84, 80, 62, 81.5, 64, 95, 76, 108, 91, 51.5),
			smile: face(79, 42, 57, 35, 68, 29, 80, 28, 67, 46.5, 80, 37.5, 80, 47.5, 92, 36.5, 38, 55.5, 38, 62, 35, 44, 57, 73, 50, 86, 88, 76, 66, 80, 66, 99.5, 76, 110, 91, 51),
			joy: face(78, 41, 58, 34, 68, 28, 78, 24, 67, 46, 80, 37, 80, 44, 91, 36.5, 38, 54.5, 40, 60, 36, 43, 61, 70, 52, 87, 93, 72, 70, 75.5, 72, 101, 77, 112.5, 92, 50),
			wow: face(80, 44, 59, 35, 67, 27, 76, 24, 71, 48, 80, 36, 81, 50, 93, 39, 39, 53.5, 39, 65.5, 36, 42.5, 58, 75, 54, 92, 86, 83, 66, 83.5, 70, 103, 76, 112.5, 94, 53),
			focus: face(79, 42.5, 57.5, 42.5, 69, 35.5, 80, 31, 67, 47.5, 80, 39.5, 80, 47, 92, 36, 37, 56, 38, 61.5, 37, 49.5, 58, 72, 53, 87, 84, 80, 62, 81.5, 64, 95, 76, 108, 91, 51.5),
			wink: face(79, 45, 57, 35.5, 69, 29.5, 80, 28.5, 67, 47, 79, 44.5, 79, 47, 92, 36, 37, 54, 38, 62, 35, 44, 58, 73, 54, 89, 84, 78.5, 64, 82.5, 65, 95, 76, 108, 92, 51),
		},
	},
};
const U = (r2: number) => (r2 > 1e-9 ? r2 * Math.log(r2) : 0);

/** How far each point (figure pixels, x y x y ...) travels when the features at `from` go to `to`. */
export function warp(who: HostessId, from: P[], to: P[], points: ArrayLike<number>): Float32Array {
	const f = FACES[who];
	from = [...from];
	to = [...to];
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
		const edge = Math.min(1, (1 - r) / 0.2), k = edge * edge * (3 - 2 * edge);
		out[v] = dx * k; out[v + 1] = dy * k;
	}
	return out;
}

const clamp = (x: number) => Math.max(0, Math.min(1, x));
const ease = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t); };
type Line = readonly (readonly [number, number])[];
const along = (line: Line, x: number) => {
	if (x <= line[0][0]) return line[0][1];
	for (let i = 1; i < line.length; i++) if (x <= line[i][0]) {
		const [ax, ay] = line[i - 1], [bx, by] = line[i];
		return ay + ((by - ay) * (x - ax)) / Math.max(1e-6, bx - ax);
	}
	return line[line.length - 1][1];
};

type Att = { name: string; bones: number[] | null; worldVerticesLength: number; computeWorldVertices(s: Slot, from: number, n: number, out: Float32Array, o: number, stride: number): void };
type Slot = { data: { index: number; name: string }; attachment: Att | null; deform: number[]; color: { a: number }; setAttachment(a: Att | null): void };
type Bone = { a: number; b: number; c: number; d: number };
type Skel = { scaleY: number; bones: Bone[]; findSlot(n: string): Slot | null; getAttachment(slot: number, n: string): Att | null; setToSetupPose(): void; updateWorldTransform(physics: number): void };
/** her speech right now: how far her lips are parted, how wide they are spread (0..1 each) */
export type Talk = { open: number; wide: number };

/** a mesh whose points are pushed about in figure pixels */
class Skin {
	readonly points: Float32Array;
	/** where each point is pushed this frame (x y x y ...) */
	readonly move: Float32Array;
	private readonly turn: number[] = [];
	private readonly owner: number[] = [];
	readonly slot: Slot;
	private readonly att: Att;
	constructor(sk: Skel, name: string, slot: string, scale: number, originX: number, pixelY: number) {
		this.slot = sk.findSlot(slot)!;
		this.att = sk.getAttachment(this.slot.data.index, name)!;
		const p = (this.points = new Float32Array(this.att.worldVerticesLength)), was = this.slot.attachment;
		this.slot.setAttachment(this.att);
		this.att.computeWorldVertices(this.slot, 0, p.length, p, 0, 2);
		this.slot.setAttachment(was);
		this.move = new Float32Array(p.length);
		for (let v = 0, n = 0; v < p.length; v += 2) {
			p[v] = p[v] / scale + originX;
			p[v + 1] = 1536 + p[v + 1] / pixelY;
			const count = this.att.bones![n++];
			for (let i = 0; i < count; i++) {
				const m = sk.bones[this.att.bones![n++]], det = m.a * m.d - m.b * m.c;
				this.owner.push(v);
				this.turn.push((m.d * scale) / det, (-m.b * pixelY) / det, (-m.c * scale) / det, (m.a * pixelY) / det);
			}
		}
	}
	show(alpha: number) {
		const { slot, move, turn, owner } = this;
		if (slot.attachment !== this.att) slot.setAttachment(this.att);
		slot.color.a = alpha;
		slot.deform.length = owner.length * 2;
		for (let i = 0; i < owner.length; i++) {
			const x = move[owner[i]], y = move[owner[i] + 1];
			slot.deform[i * 2] = x * turn[i * 4] + y * turn[i * 4 + 1];
			slot.deform[i * 2 + 1] = x * turn[i * 4 + 2] + y * turn[i * 4 + 3];
		}
	}
}

/** a feature on its own spring, critically damped: exact for any frame length, never past its mark */
type Feature = { x: number; v: number };
const follow = (f: Feature, to: number, rate: number, dt: number) => {
	const d = f.x - to, k = f.v + rate * d, e = Math.exp(-rate * dt);
	f.x = to + (d + k * dt) * e;
	f.v = (f.v - rate * k * dt) * e;
};

const BROWS = ['smile', 'joy', 'focus', 'wink'] as const;
const MOUTHS = ['smile', 'joy', 'wow', 'smirk'] as const;
type Mouth = (typeof MOUTHS)[number];
const AT = 9; // the lips' outline is compared at this many places
const EDGES = ['uo', 'ui', 'li', 'lo'] as const;
/** a mouth: its corners, then the four edges of the lips sampled from corner to corner */
type Lips = Float64Array;

export type FaceState = { brow: Feature[]; mouth: Feature[]; talk: Feature; lid: number[]; gaze: Feature; mood: FaceId };

export class FaceMotion {
	state: FaceState = { brow: BROWS.map(() => ({ x: 0, v: 0 })), mouth: MOUTHS.map(() => ({ x: 0, v: 0 })), talk: { x: 0, v: 0 }, lid: [0, 0], gaze: { x: 0, v: 0 }, mood: 'base' };
	private readonly mood: Slot;
	private readonly face: Skin;
	private readonly mouth: Skin;
	private readonly lids: { skin: Skin; frac: Float32Array; drop: Float32Array; iris: P; shutFace: Float32Array; brow: Float32Array[] }[];
	private readonly brow: Float32Array[];
	private readonly skinUnderLips: Float32Array[];
	private readonly look: Float32Array;
	private readonly lips: Record<'base' | Mouth, Lips>;
	private readonly lipAt: { u: number; off: number; row: number; k: number }[] = [];
	private clock = 0;
	private blinkAt = 2.2;
	private lookAt = 1.4;
	private glance = 0;
	private blink = 0;
	private spoke = 9;
	/** her lips have weight: they follow the sound a few hundredths behind */
	private readonly parted: Feature = { x: 0, v: 0 };

	/** call before the first animation frame: the setup pose is the approved drawing */
	constructor(sk: Skel, who: HostessId, originX = 500, scale = 0.6) {
		sk.setToSetupPose();
		sk.updateWorldTransform(0);
		// Pixi sets Skeleton.yDown, unlike standalone spine-core: this carries figure pixels into either
		const pixelY = -scale * sk.scaleY, skin = (name: string, slot: string) => new Skin(sk, name, slot, scale, originX, pixelY);
		this.mood = sk.findSlot('mood')!;
		this.face = skin('f_base', 'face');
		this.mouth = skin('lips', 'lips');
		const marks = CAST_MARKS[who], f = FACES[who], rest = f.at.base;
		const own = (p: readonly [number, number]): P => [p[0] - f.origin[0], p[1] - f.origin[1]];
		// --- the outline of every mouth
		const sample = (id: 'base' | 'smile' | 'joy' | 'wow'): Lips => {
			const m = marks.lips[id], out = new Float64Array(4 + EDGES.length * AT);
			out.set([m.l[0], m.l[1], m.r[0], m.r[1]]);
			EDGES.forEach((e, k) => { for (let i = 0; i < AT; i++) out[4 + k * AT + i] = along(m[e] as Line, m.l[0] + ((m.r[0] - m.l[0]) * i) / (AT - 1)); });
			return out;
		};
		this.lips = { base: sample('base'), smile: sample('smile'), joy: sample('joy'), wow: sample('wow'), smirk: sample('base') };
		// shut, one corner up: that end of every edge goes with it
		const sm = this.lips.smirk, up = who === 'scarlett' ? 0 : AT - 1;
		sm[up ? 2 : 0] += up ? 3 : -3;
		sm[up ? 3 : 1] -= 3;
		for (let k = 0; k < 4; k++) for (let i = 0; i < AT; i++) sm[4 + k * AT + i] -= 3 * (1 - Math.abs(i - up) / (AT - 1)) ** 2;
		const J = this.lips[marks.mouth as Mouth], pts = this.mouth.points, share = (a: number, b: number, y: number) => clamp((y - a) / Math.max(1e-3, b - a));
		for (let v = 0; v < pts.length; v += 2) {
			const w = (pts[v] - J[0]) / (J[2] - J[0]), u = clamp(w), [a, b, c, d] = EDGES.map((_, k) => this.edge(J, k, u)), y = pts[v + 1];
			const row = y < a ? 0 : y < b ? 1 : y < c ? 2 : y < d ? 3 : 4;
			const k = row === 0 ? y - a : row === 1 ? share(a, b, y) : row === 2 ? y - b : row === 3 ? share(c, d, y) : y - d;
			this.lipAt.push({ u, off: pts[v] - (J[0] + (J[2] - J[0]) * u), row, k });
		}
		// --- what each expression does to the painted face: brows and eyes, and the skin that goes with the lips
		const eyes = (id: FaceId, keep: (i: number) => boolean) => rest.map((p, i) => (keep(i) ? f.at[id][i] : p)).slice(0, 12);
		const still = [rest[16]];
		const upper = (to: P[], at: Float32Array) => warp(who, [...rest.slice(0, 12), ...still, ...ring('base')], [...to, ...still, ...ring('base')], at);
		const ring = (id: 'base' | Mouth): P[] => {
			const L = this.lips[id], out: P[] = [own([L[0], L[1]]), own([L[2], L[3]])];
			for (const k of [0, 3]) for (const i of [2, 4, 6]) out.push(own([L[0] + ((L[2] - L[0]) * i) / (AT - 1), L[4 + k * AT + i]]));
			return out;
		};
		const P0 = this.face.points;
		this.brow = BROWS.map((id) => upper(eyes(id, () => true), P0));
		this.skinUnderLips = MOUTHS.map((id) => {
			const like = id === 'smirk' ? 'base' : id;
			return warp(who, [...rest.slice(0, 12), rest[16], rest[17], ...ring('base')], [...rest.slice(0, 11), f.at[like][11], f.at[like][16], f.at[like][17], ...ring(id)], P0);
		});
		// --- lids
		this.lids = (['near', 'far'] as const).map((side) => {
			const m = marks.lids[side], s = skin(`lid_${side}`, `lid_${side}`), n = s.points.length / 2, frac = new Float32Array(n), drop = new Float32Array(n);
			for (let v = 0; v < n; v++) {
				const x = s.points[v * 2], top = along(m.top as Line, x), open = along(m.open as Line, x), shut = along(m.shut as Line, x);
				frac[v] = (s.points[v * 2 + 1] - top) / Math.max(1, shut - top);
				drop[v] = shut - open;
			}
			const mine = side === 'near' ? [0, 4, 5, 6, 7] : [8, 9];
			return { skin: s, frac, drop, iris: m.iris as P, shutFace: upper(eyes('closed', (i) => mine.includes(i)), P0), brow: BROWS.map((id) => upper(eyes(id, () => true), s.points)) };
		});
		this.look = new Float32Array(P0.length / 2);
		for (let v = 0; v < this.look.length; v++) for (const { iris } of this.lids) this.look[v] += Math.exp(-((P0[v * 2] - iris[0]) ** 2 + ((P0[v * 2 + 1] - iris[1]) * 1.15) ** 2) / 26);
	}

	private edge(L: Lips, k: number, u: number) {
		const t = u * (AT - 1), i = Math.min(AT - 2, Math.floor(t)), o = 4 + k * AT + i;
		return L[o] + (L[o + 1] - L[o]) * (t - i);
	}

	/** after the animations are applied, before the bones are placed */
	update(dt: number, talk: Talk = { open: 0, wide: 0 }) {
		const s = this.state, asked = (this.mood.attachment?.name.slice(2) ?? 'base') as FaceId;
		this.clock += dt;
		// lids are not a mood: she blinks with whatever face she has on
		if (asked !== 'closed' && asked !== 'half') s.mood = asked;
		follow(this.parted, clamp(talk.open), 52, dt);
		const open = this.parted.x < 0.004 ? 0 : clamp(this.parted.x), wide = ease((talk.wide - 0.3) / 0.4);
		this.spoke = open > 0.04 ? 0 : this.spoke + dt;

		// --- where every feature wants to be
		BROWS.forEach((id, i) => follow(s.brow[i], s.mood === id ? 1 : 0, 17, dt));
		follow(s.talk, this.spoke < 0.28 ? 1 : 0, 12, dt);
		const T = clamp(s.talk.x), want: Record<Mouth, number> = { smile: s.mood === 'smile' ? 1 : 0, joy: s.mood === 'joy' ? 1 : 0, wow: 0, smirk: s.mood === 'wink' ? 1 : 0 };
		MOUTHS.forEach((id, i) => follow(s.mouth[i], want[id], 12.5, dt));

		// --- blinking and looking about, on her own clock; never while she aims
		const still = s.mood === 'focus' || s.mood === 'wink' || asked === 'closed' || asked === 'half';
		if (still) this.blinkAt = this.clock + 1.6 + 2.2 * Math.random();
		else if (this.clock > this.blinkAt) { this.blink = 1; this.blinkAt = this.clock + 2.4 + 3.2 * Math.random(); }
		if (this.blink > 0 && s.lid[0] >= 1) this.blink = Math.max(0, this.blink - dt / 0.035);
		const shut = asked === 'closed' || this.blink > 0 ? 1 : asked === 'half' ? 0.55 : 0;
		[Math.max(shut, s.mood === 'wink' ? 1 : 0), shut].forEach((to, i) => { s.lid[i] = to > s.lid[i] ? Math.min(to, s.lid[i] + dt / 0.085) : Math.max(to, s.lid[i] - dt / 0.15); });
		if (this.clock > this.lookAt) {
			this.glance = s.mood === 'focus' || Math.random() < 0.45 ? -1 : Math.random() < 0.75 ? 0 : 0.7; // the reels are on her right, our left
			this.lookAt = this.clock + 1.1 + 2.6 * Math.random();
		}
		follow(s.gaze, this.glance, 34, dt);

		// --- the lips: every outline between the ones she has, then pulled toward the sound she is making
		const B = this.lips.base, L = new Float64Array(B.length), calm = 1 - 0.55 * T;
		const w = [s.mouth[0].x * calm + s.mouth[1].x * 0.5 * T, s.mouth[1].x * (1 - 0.8 * T), 0, s.mouth[3].x];
		for (let i = 0; i < 4; i++) w[i] *= 1 - open;
		w[0] += open * wide;
		w[2] += open * (1 - wide);
		MOUTHS.forEach((id, i) => { const to = this.lips[id]; for (let q = 0; q < L.length; q++) L[q] += (to[q] - B[q]) * w[i]; });
		for (let q = 0; q < L.length; q++) L[q] += B[q];
		const gap = this.edge(L, 2, 0.45) - this.edge(L, 1, 0.45), M = this.mouth.move, pts = this.mouth.points;
		if (gap > 0.05) {
			this.lipAt.forEach(({ u, off, row, k }, v) => {
				const a = this.edge(L, 0, u), b = this.edge(L, 1, u), c = Math.max(b, this.edge(L, 2, u)), d = Math.max(c, this.edge(L, 3, u));
				const y = row === 0 ? a + k : row === 1 ? a + (b - a) * k : row === 2 ? Math.min(c, b + k) : row === 3 ? c + (d - c) * k : d + k;
				M[v * 2] = L[0] + (L[2] - L[0]) * u + off - pts[v * 2];
				M[v * 2 + 1] = y - pts[v * 2 + 1];
			});
		}
		this.mouth.show(gap > 0.05 ? ease((gap - 0.05) / 2) : 0);

		// --- the face under it
		const F = this.face.move, lidAt = s.lid.map(ease);
		F.fill(0);
		const add = (to: Float32Array, field: Float32Array, k: number) => { if (Math.abs(k) > 1e-4) for (let i = 0; i < to.length; i++) to[i] += field[i] * k; };
		this.brow.forEach((field, i) => add(F, field, s.brow[i].x));
		this.skinUnderLips.forEach((field, i) => add(F, field, w[i]));
		this.lids.forEach(({ shutFace }, i) => add(F, shutFace, ease((lidAt[i] - 0.6) / 0.4)));
		if (Math.abs(s.gaze.x) > 0.01) for (let v = 0; v < this.look.length; v++) F[v * 2] += this.look[v] * s.gaze.x * 2.1 * (1 - lidAt[0]);
		this.face.show(1);

		// --- lids: the crease stays, the lashes come down, the skin between unrolls
		this.lids.forEach(({ skin, frac, drop, brow }, i) => {
			const c = lidAt[i];
			if (c < 0.004) { skin.slot.color.a = 0; return; }
			skin.move.fill(0);
			brow.forEach((field, q) => add(skin.move, field, s.brow[q].x));
			for (let v = 0; v < frac.length; v++) skin.move[v * 2 + 1] -= drop[v] * (1 - c) * clamp(frac[v]);
			skin.show(ease(c / 0.16));
		});
	}
}
