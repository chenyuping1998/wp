/**
 * The cast's drawn moves as ONE continuously moving figure (Tunnel Teller 2026-12-24; Stone Engine's review of v40: "The
 * character animation frame rate is too low"; Stone's pick from the old | new film: every move this way).
 *
 * Until v40 a move was 11-15 full-figure drawings shown one after another: the whole man jumped at every change and stood
 * still in between. Now nothing is a full-figure drawing any more:
 *   - the body (legs, pelvis, torso) is the rig's own layers, posed every frame between the drawings' fitted poses;
 *   - each arm is still the hand-drawn arm of the drawing nearest in time, but as one weighted mesh bent along its
 *     shoulder - elbow - wrist - hand to where the arm is THIS frame, so it arrives at the next drawing's pose at the
 *     instant that drawing takes over (one drawing on screen at a time, never a cross-fade);
 *   - the drawn heads ride one head track;
 *   - after an arrival the forearm and the hand swing on and settle.
 * The rig still runs underneath for the clips' timing, events and queue (castSpine43.ts), and `drawing` still names the
 * drawing on show (the body spring, the tease and QA read it).
 *
 * Data: static/assets/castLive/<who>/ (live.json + atlas pages), built by
 * new-games/tunnel-teller/review-1224/tools/build_live.py. Units: the view's (rig px about the origin between the feet, y down).
 */
import { Mesh, MeshGeometry, Texture, type Container } from 'pixi.js';
import type { DrawnClip } from './castDrawn';

type Side = 'L' | 'R';
type Piece = {
	at: [number, number];
	size: [number, number];
	/** page, x, y, w, h on the atlas */
	f: [number, number, number, number, number];
	v?: number[];
	/** four weights a vertex (0..255): upper arm, forearm, hand, body */
	w?: number[];
	t?: number[];
	hull?: number[];
};
/** behind: the arm (or its upper half) behind the shirt; fore: forearm and hand, a mesh of their own over the upper half
 *  (one shared mesh smeared a hand over the sleeve it lies beside); front: what passes in front of the shirt */
type ArmDraw = { j: number[]; behind?: string; fore?: string; front?: string };
type Drawing = {
	pel: [number, number, number];
	tor: [number, number, number];
	wrist: number;
	head?: string;
	/** the head's own turn and neck point on its drawing */
	ho: [number, number, number];
	arm: Partial<Record<Side, ArmDraw>>;
	stay?: string[];
	stayFront?: string[];
	onhead?: string[];
};
type Joint = 'hip' | 'waist' | 'neckBase' | 'shoulderL' | 'shoulderR' | 'wristR' | 'hipL' | 'hipR' | 'ankleL' | 'ankleR';
export type LiveData = {
	who: string;
	pages: string[];
	joints: Record<Joint, [number, number]>;
	pieces: Record<string, Piece>;
	moves: Record<string, { sides: Side[]; torso: string; drawings: Record<string, Drawing>; turn: [string, string, number][] }>;
};

/** affine, y down: x' = a x + c y + e, y' = b x + d y + f */
export type Mat = [number, number, number, number, number, number];
const mul = (m: Mat, n: Mat): Mat => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
const inv = (m: Mat): Mat => {
	const d = m[0] * m[3] - m[1] * m[2];
	return [m[3] / d, -m[1] / d, -m[2] / d, m[0] / d, (m[2] * m[5] - m[3] * m[4]) / d, (m[1] * m[4] - m[0] * m[5]) / d];
};
const on = (m: Mat, x: number, y: number): [number, number] => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
const RAD = Math.PI / 180;
/** turned `deg` (counter-clockwise on screen) about `piv`, which lands on (x, y) */
const turned = (deg: number, piv: readonly [number, number], x: number, y: number): Mat => {
	const c = Math.cos(deg * RAD), s = Math.sin(deg * RAD);
	return [c, -s, s, c, x - c * piv[0] - s * piv[1], y + s * piv[0] - c * piv[1]];
};
const degOf = (m: Mat) => -Math.atan2(m[1], m[0]) / RAD;
/** seconds the rest pose takes to melt into the rig after a drawn clip */
const LEAVE = 0.24;
/** seconds the rig's own layers take to melt out of a move that starts from them */
const ENTER = 0.12;
const IDENT: Mat = [1, 0, 0, 1, 0, 0];

// ── a pose as numbers: pelvis 0-2, torso 3-5, head 6-8 (deg, x, y each), wrist 9, then per arm root x y, three angles, three lengths
const N = 26;
const ARM: Record<Side, number> = { L: 10, R: 18 };
const ANGLES = [0, 3, 6, 9, 12, 13, 14, 20, 21, 22];
const wrap = (d: number) => d - 360 * Math.round(d / 360);

/** monotone cubic (Fritsch-Carlson) through (xs, ys): no overshoot, still at the ends */
const pchip = (xs: number[], ys: Float64Array[]) => {
	const n = xs.length, m = ys.map(() => new Float64Array(N));
	for (let c = 0; c < N; c++)
		for (let i = 1; i < n - 1; i++) {
			const h0 = xs[i] - xs[i - 1], h1 = xs[i + 1] - xs[i];
			const d0 = (ys[i][c] - ys[i - 1][c]) / h0, d1 = (ys[i + 1][c] - ys[i][c]) / h1;
			if (d0 * d1 <= 0) continue;
			const w1 = 2 * h1 + h0, w2 = h1 + 2 * h0;
			m[i][c] = (w1 + w2) / (w1 / d0 + w2 / d1);
		}
	return (x: number, out: Float64Array) => {
		if (x <= xs[0] || n === 1) return void out.set(ys[0]);
		if (x >= xs[n - 1]) return void out.set(ys[n - 1]);
		let i = 0;
		while (x > xs[i + 1]) i++;
		const h = xs[i + 1] - xs[i], u = (x - xs[i]) / h, u2 = u * u, u3 = u2 * u;
		const a = 2 * u3 - 3 * u2 + 1, b = (u3 - 2 * u2 + u) * h, c = -2 * u3 + 3 * u2, d = (u3 - u2) * h;
		for (let k = 0; k < N; k++) out[k] = a * ys[i][k] + b * m[i][k] + c * ys[i + 1][k] + d * m[i + 1][k];
	};
};

type Knot = { t: number; key: string; name: string; hold: 0 | 1 | 2; pose: Float64Array; vel: Float64Array };
type Line = { move: string; knots: Knot[]; at: (t: number, out: Float64Array) => void; total: number; loop: boolean };

/** a hold at least this long gets an arrival and a departure (the arm stands between them); a shorter one is passed through */
const STAND = 0.17;
const RING = { hz: 3, decay: 6.5, gain: 0.011, max: [1.2, 3.2, 6] };
const SETTLE = 0.055;

export class CastLive {
	/** the drawing on show (castDrawn key), null while the rig shows */
	drawing: string | null = null;
	private readonly lines = new Map<DrawnClip, Line | null>();
	private readonly meshes = new Map<string, { mesh: Mesh; pos: Float32Array; piece: Piece; src: Float32Array }>();
	private readonly visible = new Set<string>();
	private readonly pages: Texture[];
	private readonly now = new Float64Array(N);
	private readonly off = new Float64Array(N);
	private offAge = 1;
	private clip: DrawnClip | null = null;
	/** seconds the rest pose still has to melt into the rig after a drawn clip */
	private leaving = 0;
	/** 0..1 while the rest pose melts into the rig: how much of the rig's own layers (its breathing stretches the chest and
	 *  bends the knees, which a pose of angles and points does not carry) is already in. Without it the hand-over moved
	 *  the whole figure ~1 px in a single frame (v41, 12-24) */
	home = 0;
	private entering = 0;
	private chest: Mat = IDENT;
	private lastMove = '';
	private extents = { left: 0, top: 0 };
	private hand: Mat = IDENT;
	private fuseShown = false;

	constructor(
		private readonly data: LiveData,
		private readonly prefix: string,
		/** 'tt43d_miner_': what a drawing's key starts with */
		texture: (name: string) => Texture | undefined,
		private readonly layer: (slot: string) => Container,
	) {
		this.pages = data.pages.map((p) => {
			const t = texture(`ttLive_${data.who}_${p}`);
			if (!t) throw new Error(`Missing live cast page ${p}`);
			return t;
		});
		for (const s of ['torso', 'head', 'hand_l', 'hand_r', 'arm_l_upper', 'arm_r_upper']) layer(s).sortableChildren = true;
	}

	/** does this clip have live data for every drawing? */
	has(clip: DrawnClip | undefined): clip is DrawnClip {
		return !!clip && !!this.line(clip);
	}

	private pose(d: Drawing): Float64Array {
		const p = new Float64Array(N);
		p.set(d.pel, 0); p.set(d.tor, 3); p.set(d.ho, 6);
		p[9] = d.wrist;
		for (const side of ['L', 'R'] as Side[]) this.armPose((d.arm[side] ?? this.restArm(side)).j, p, ARM[side]);
		return p;
	}
	private armPose(j: number[], p: Float64Array, o: number) {
		p[o] = j[0]; p[o + 1] = j[1];
		for (let b = 0; b < 3; b++) {
			const x = j[b * 2 + 2] - j[b * 2], y = j[b * 2 + 3] - j[b * 2 + 1];
			p[o + 2 + b] = Math.atan2(y, x) / RAD;
			p[o + 5 + b] = Math.hypot(x, y);
		}
	}
	private restArm(side: Side): ArmDraw {
		for (const m of Object.values(this.data.moves)) if (m.drawings.rest.arm[side]) return m.drawings.rest.arm[side]!;
		return { j: [0, 0, 1, 1, 2, 2, 3, 3] };
	}

	/** `next` continued from `prev` the way an arm goes round */
	private unwind(prev: Float64Array, next: Float64Array, turn: number) {
		for (const k of [0, 3, 6, 9]) next[k] = prev[k] + wrap(next[k] - prev[k]);
		for (const side of ['L', 'R'] as Side[]) {
			const o = ARM[side] + 2, rel = wrap(next[o + 2] - next[o + 1]);
			next[o] = prev[o] + wrap(next[o] - prev[o]);
			let d = wrap(next[o + 1] - prev[o + 1]);
			if (turn && Math.abs(d) > 1 && Math.sign(d) !== turn) d += 360 * turn;
			next[o + 1] = prev[o + 1] + d;
			next[o + 2] = next[o + 1] + rel;
		}
		return next;
	}

	private line(clip: DrawnClip): Line | null {
		let line = this.lines.get(clip);
		if (line !== undefined) return line;
		line = this.build(clip);
		this.lines.set(clip, line);
		return line;
	}
	private build(clip: DrawnClip): Line | null {
		const names = clip.frames.map((f) => f.key.slice(this.prefix.length));
		const move = names.find((n) => n !== 'rest')?.split('_')[0];
		const m = move ? this.data.moves[move] : undefined;
		if (!move || !m) return null;
		const short = names.map((n) => (n === 'rest' ? n : n.slice(move.length + 1)));
		if (short.some((n) => !m.drawings[n])) return null;
		const total = clip.holds.reduce((a, b) => a + b, 0);
		const laps = clip.loop ? 3 : 1;
		type W = { key: string; name: string; lo: number; hi: number; t: number; hold: 0 | 1 | 2; pose: Float64Array };
		const w: W[] = [];
		let t = clip.loop ? -total : 0;
		const count = short.length * laps;
		let prev: Float64Array | null = null, prevName = '';
		for (let i = 0; i < count; i++) {
			const k = i % short.length, h = clip.holds[k], name = short[k], key = clip.frames[k].key;
			const turn = m.turn.find(([a, b]) => a === prevName && b === name)?.[2] ?? 0;
			const pose: Float64Array = prev ? this.unwind(prev, this.pose(m.drawings[name]), turn) : this.pose(m.drawings[name]);
			const first = !clip.loop && i === 0, last = !clip.loop && i === count - 1;
			if (first) w.push({ key, name, lo: 0, hi: h * 0.6, t: h * 0.3, hold: 0, pose });
			else if (last) w.push({ key, name, lo: t + h * 0.15, hi: t + Math.max(h * 0.5, h - 0.06), t: t + h * 0.5, hold: 0, pose });
			else if (h >= STAND) {
				w.push({ key, name, lo: t, hi: t + h * 0.4, t: t + h * 0.2, hold: 1, pose });
				// a moving hold: the pose goes on a little the way it came
				const drift = Float64Array.from(pose);
				if (prev) for (const c of ANGLES) drift[c] += Math.max(-2.2, Math.min(2.2, (pose[c] - prev[c]) * 0.06));
				w.push({ key, name, lo: t + h * 0.72, hi: t + h, t: t + h * 0.85, hold: 2, pose: drift });
			} else w.push({ key, name, lo: t + h * 0.1, hi: t + h * 0.9, t: t + h * 0.5, hold: 0, pose });
			t += h;
			prev = w[w.length - 1].pose;
			prevName = name;
		}
		// spread the time by how far the arm has to go: a big swing takes what its neighbours can spare
		const far = (a: W, b: W) => {
			let d = 6;
			for (const c of [12, 13, 20, 21]) d += Math.abs(b.pose[c] - a.pose[c]);
			return a.hold === 1 && b.hold === 2 ? 25 : d;
		};
		for (let pass = 0; pass < 40; pass++)
			for (let i = 0; i < w.length; i++) {
				if (!i || i === w.length - 1) {
					if (!clip.loop) w[i].t = i ? w[i].hi : w[i].lo;
					continue;
				}
				const a = w[i - 1], b = w[i + 1], d0 = far(a, w[i]), d1 = far(w[i], b);
				w[i].t = Math.max(w[i].lo, Math.min(w[i].hi, a.t + ((b.t - a.t) * d0) / (d0 + d1)));
			}
		// a drawn head is itself only on its own drawing; the in-betweens borrow a neighbour's, so they do not steer the track
		const keyed = w.map((k, i) => ({ i, ok: !k.name.startsWith('m_') || m.drawings[k.name].head?.endsWith(k.name) })).filter((k) => k.ok).map((k) => k.i);
		for (let i = 0; i < w.length; i++) {
			if (keyed.includes(i) || keyed.length < 2) continue;
			const a = Math.max(...keyed.filter((k) => k < i), -1), b = Math.min(...keyed.filter((k) => k > i), w.length);
			w[i].pose = Float64Array.from(w[i].pose);
			for (let c = 6; c < 9; c++) {
				if (a < 0 || b >= w.length) w[i].pose[c] = w[a < 0 ? b : a].pose[c];
				else w[i].pose[c] = w[a].pose[c] + ((w[b].pose[c] - w[a].pose[c]) * (w[i].t - w[a].t)) / (w[b].t - w[a].t);
			}
		}
		const knots: Knot[] = w.map((k, i) => {
			const vel = new Float64Array(N);
			if (k.hold === 1 && i) for (const c of ANGLES) vel[c] = (k.pose[c] - w[i - 1].pose[c]) / Math.max(0.04, k.t - w[i - 1].t);
			return { t: k.t, key: k.key, name: k.name, hold: k.hold, pose: k.pose, vel };
		});
		return { move, knots, at: pchip(knots.map((k) => k.t), knots.map((k) => k.pose)), total, loop: clip.loop };
	}

	/** what the rig is doing, as a pose: how each bone has moved since the setup pose */
	private rigPose(bone: (name: string) => Mat, out: Float64Array) {
		const J = this.data.joints;
		const at = (o: number, m: Mat, piv: [number, number]) => { const p = on(m, piv[0], piv[1]); out[o] = degOf(m); out[o + 1] = p[0]; out[o + 2] = p[1]; };
		const pel = bone('hip'), tor = bone('chest'), back = inv(tor);
		at(0, pel, J.hip); at(3, tor, J.waist); at(6, mul(back, bone('head')), J.neckBase);
		out[9] = 0;
		for (const side of ['L', 'R'] as Side[]) {
			const s = side === 'L' ? 'B' : 'F', j = this.restArm(side).j;
			const up = mul(back, bone('upperArm' + s)), hand = mul(back, bone('hand' + s));
			this.armPose([...on(up, j[0], j[1]), ...on(up, j[2], j[3]), ...on(hand, j[4], j[5]), ...on(hand, j[6], j[7])], out, ARM[side]);
		}
		return out;
	}

	private readonly tmp = new Float64Array(N);
	/** jump to another pose source: what was on show melts into it instead of popping */
	private carry(from: Float64Array, to: Float64Array) {
		for (let k = 0; k < N; k++) this.off[k] = from[k] - to[k];
		for (const k of ANGLES) this.off[k] = wrap(this.off[k]);
		this.offAge = 0;
		this.held = Math.max(...[12, 13, 14, 20, 21, 22].map((k) => Math.abs(this.off[k]))) > 24 ? this.last : null;
	}

	/**
	 * One frame. `clip` + `t`: the hand-drawn clip on the base track, or null when the rig's own clip plays. `bone`: a rig
	 * bone's move since the setup pose. `body`: places a rig layer by a matrix, or hides it (null). False: show the rig.
	 */
	step(clip: DrawnClip | null, t: number, dt: number, bone: (name: string) => Mat, body: (slot: string, m: Mat | null) => void): boolean {
		const line = clip ? this.line(clip) : null;
		if (!line) {
			if (!this.clip && this.leaving <= 0) return this.hide();
			if (this.clip) { this.carry(Float64Array.from(this.now), this.rigPose(bone, this.tmp)); this.clip = null; this.leaving = LEAVE; }
			this.leaving -= dt;
			this.offAge += dt;
			if (this.leaving <= 0) return this.hide();
			this.rigPose(bone, this.now);
			const w = 1 - this.leaving / LEAVE;
			this.home = w * w * (3 - 2 * w);
			this.chest = bone('chest');
			this.melt();
			const m = this.data.moves[this.lastMove];
			this.show(m, m.drawings.rest, 'rest', body);
			return true;
		}
		// (and the other way round: a move that starts from the rig takes its breathing along for the first moment)
		if (clip !== this.clip) this.entering = this.clip ? this.entering : this.leaving > 0 ? ENTER * this.home : ENTER;
		else this.entering = Math.max(0, this.entering - dt);
		const e = this.entering / ENTER;
		this.home = e * e * (3 - 2 * e);
		if (e) this.chest = bone('chest');
		let u = t;
		if (line.loop) u = ((t % line.total) + line.total) % line.total;
		else u = Math.max(0, t);
		line.at(u, this.now);
		// the arm swings on past an arrival and settles
		let k = 0;
		while (k < line.knots.length - 1 && line.knots[k + 1].t <= u) k++;
		const arrived = line.knots[k];
		if (arrived.hold === 1) {
			const leave = line.knots[k + 1]?.t ?? u + 1, age = u - arrived.t, fade = Math.min(1, Math.max(0, (leave - u) / 0.08)) * (1 - Math.exp(-age / 0.025));
			for (const o of [ARM.L + 2, ARM.R + 2])
				for (let b = 0; b < 3; b++) {
					const a = Math.max(0, age - b * 0.012), amp = Math.max(-RING.max[b], Math.min(RING.max[b], arrived.vel[o + b] * RING.gain));
					this.now[o + b] += fade * amp * Math.exp(-RING.decay * a) * Math.sin(2 * Math.PI * RING.hz * a);
				}
		}
		if (clip !== this.clip) {
			const target = Float64Array.from(this.now);
			this.carry(this.clip || this.leaving > 0 ? this.shown : this.rigPose(bone, this.tmp), target);
			this.clip = clip;
			this.leaving = 0;
		} else this.offAge += dt;
		this.melt();
		// the drawing nearest in time
		const n = line.knots;
		const at = k + 1 < n.length && u - n[k].t > n[k + 1].t - u ? n[k + 1] : n[k];
		this.lastMove = line.move;
		const m = this.data.moves[line.move];
		this.show(m, m.drawings[at.name], at.key, body);
		return true;
	}
	private readonly shown = new Float64Array(N);
	/** the drawing a cut-short move was on: it bends toward the new pose until half way there */
	private held: { m: LiveData['moves'][string]; d: Drawing; key: string } | null = null;
	private last: { m: LiveData['moves'][string]; d: Drawing; key: string } | null = null;
	private melt() {
		const a = this.offAge / SETTLE, k = (1 + a) * Math.exp(-a);
		if (k < 0.5) this.held = null;
		if (k > 0.002) for (let i = 0; i < N; i++) this.now[i] += this.off[i] * k * (this.clip ? 1 : 1 - this.home);
		this.shown.set(this.now);
	}

	private hide() {
		this.home = this.entering = 0;
		if (this.drawing === null && !this.visible.size) return false;
		for (const name of this.visible) this.meshes.get(name)!.mesh.visible = false;
		this.visible.clear();
		this.drawing = null;
		this.last = this.held = null;
		return false;
	}

	private mesh(name: string) {
		let e = this.meshes.get(name);
		if (e) return e;
		const piece = this.data.pieces[name];
		const [pg, fx, fy, fw, fh] = piece.f;
		const page = this.pages[pg], W = page.source.pixelWidth, H = page.source.pixelHeight;
		const [x0, y0] = piece.at, [sw, sh] = piece.size;
		const src = piece.v ? new Float32Array(piece.v) : new Float32Array([x0, y0, x0 + sw, y0, x0 + sw, y0 + sh, x0, y0 + sh]);
		const uvs = new Float32Array(src.length);
		for (let i = 0; i < src.length; i += 2) {
			// (the mesh reaches a few px past the picture: held to the transparent margin round it)
			uvs[i] = (fx + Math.max(-1, Math.min(fw + 1, ((src[i] - x0) / sw) * fw))) / W;
			uvs[i + 1] = (fy + Math.max(-1, Math.min(fh + 1, ((src[i + 1] - y0) / sh) * fh))) / H;
		}
		const pos = new Float32Array(src.length);
		const geometry = new MeshGeometry({ positions: pos, uvs, indices: new Uint32Array(piece.t ?? [0, 1, 2, 2, 3, 0]) });
		geometry.batchMode = 'batch';
		const mesh = new Mesh({ geometry, texture: page });
		mesh.label = name;
		e = { mesh, pos, piece, src };
		this.meshes.set(name, e);
		return e;
	}
	private put(name: string, slot: string, z: number) {
		const e = this.mesh(name);
		if (!e.mesh.parent) { e.mesh.zIndex = z; this.layer(slot).addChild(e.mesh); }
		e.mesh.visible = true;
		this.next.add(name);
		return e;
	}
	private next = new Set<string>();
	private rigid(name: string, slot: string, z: number, m: Mat) {
		const e = this.put(name, slot, z);
		for (let i = 0; i < e.src.length; i += 2) [e.pos[i], e.pos[i + 1]] = on(m, e.src[i], e.src[i + 1]);
		e.mesh.geometry.getBuffer('aPosition').update();
		this.reach(e.pos);
	}
	private reach(p: Float32Array | number[]) {
		for (let i = 0; i < p.length; i += 2) {
			if (p[i] < this.extents.left) this.extents.left = p[i];
			if (p[i + 1] < this.extents.top) this.extents.top = p[i + 1];
		}
	}
	/** a drawn arm bent from its own joints to the pose's (review-1224/tools/arm_mesh.py `skin`) */
	private limb(name: string, slot: string, z: number, j: number[], dst: number[], tor: Mat) {
		const e = this.put(name, slot, z), w = e.piece.w!;
		const bones = [0, 1, 2].map((b) => {
			const px = j[b * 2], py = j[b * 2 + 1], qx = dst[b * 2], qy = dst[b * 2 + 1];
			const sx = j[b * 2 + 2] - px, sy = j[b * 2 + 3] - py, dx = dst[b * 2 + 2] - qx, dy = dst[b * 2 + 3] - qy;
			const ls = Math.hypot(sx, sy) || 1, ln = Math.hypot(dx, dy) || 1;
			return { px, py, qx, qy, ux: sx / ls, uy: sy / ls, vx: dx / ln, vy: dy / ln, ls, k: b === 2 ? 1 : ln / ls };
		});
		const mx = dst[0] - j[0], my = dst[1] - j[1];
		for (let i = 0, n = e.src.length / 2; i < n; i++) {
			const x = e.src[i * 2], y = e.src[i * 2 + 1];
			let X = 0, Y = 0;
			for (let b = 0; b < 3; b++) {
				const g = w[i * 4 + b];
				if (!g) continue;
				const o = bones[b], rx = x - o.px, ry = y - o.py;
				let al = rx * o.ux + ry * o.uy;
				const pe = -rx * o.uy + ry * o.ux;
				al = al < 0 ? al : al > o.ls ? o.ls * o.k + (al - o.ls) : al * o.k;
				X += g * (o.qx + al * o.vx - pe * o.vy);
				Y += g * (o.qy + al * o.vy + pe * o.vx);
			}
			const g = w[i * 4 + 3];
			X = (X + g * (x + mx)) / 255;
			Y = (Y + g * (y + my)) / 255;
			e.pos[i * 2] = tor[0] * X + tor[2] * Y + tor[4];
			e.pos[i * 2 + 1] = tor[1] * X + tor[3] * Y + tor[5];
		}
		e.mesh.geometry.getBuffer('aPosition').update();
		for (const i of e.piece.hull ?? []) this.reach([e.pos[i * 2], e.pos[i * 2 + 1]]);
	}

	private show(m: LiveData['moves'][string], d: Drawing, key: string, body: (slot: string, m: Mat | null) => void) {
		if (this.held) ({ m, d, key } = this.held);
		else this.last = { m, d, key };
		const p = this.now, J = this.data.joints;
		const pel = turned(p[0], J.hip, p[1], p[2]), tor = turned(p[3], J.waist, p[4], p[5]);
		const h = this.home, frame = h ? (tor.map((v, i) => v + (this.chest[i] - v) * h) as Mat) : tor;
		this.extents = { left: Infinity, top: Infinity };
		this.next = new Set();
		const leg = (hip: [number, number], ankle: [number, number]): Mat => {
			const h = on(pel, hip[0], hip[1]);
			const x0 = hip[0] - ankle[0], y0 = hip[1] - ankle[1], x1 = h[0] - ankle[0], y1 = h[1] - ankle[1], k = 1 / (x0 * x0 + y0 * y0);
			const c = (x0 * x1 + y0 * y1) * k, s = (x0 * y1 - y0 * x1) * k;
			return [c, s, -s, c, ankle[0] - c * ankle[0] + s * ankle[1], ankle[1] - s * ankle[0] - c * ankle[1]];
		};
		const l = leg(J.hipL, J.ankleL), r = leg(J.hipR, J.ankleR);
		body('neck', tor); body('leg_l_upper', l); body('leg_l_lower', l); body('foot_l', IDENT); body('leg_r_upper', r); body('leg_r_lower', r); body('foot_r', IDENT); body('pelvis', pel);
		for (const s of ['arm_l_upper', 'arm_l_lower', 'hand_l', 'arm_r_upper', 'arm_r_lower', 'hand_r']) body(s, null);
		const rest = key.endsWith('rest') && d === m.drawings.rest;
		body('torso', rest ? tor : null);
		if (!rest) this.rigid(m.torso, 'torso', 1, frame);
		for (const n of d.stay ?? []) this.rigid(n, 'torso', -30, frame);
		for (const n of d.stayFront ?? []) this.rigid(n, 'torso', 5, frame);
		const head = mul(tor, mul(turned(p[6], J.neckBase, p[7], p[8]), inv(turned(d.ho[0], J.neckBase, d.ho[1], d.ho[2]))));
		body('head', d.head ? null : head);
		if (d.head) this.rigid(d.head, 'head', 1, head);
		for (const n of d.onhead ?? []) this.rigid(n, 'head', 2, head);
		for (const side of ['R', 'L'] as Side[]) {
			const a = d.arm[side] ?? this.restArm(side), o = ARM[side];
			const dst = [p[o], p[o + 1]];
			for (let b = 0; b < 3; b++) {
				const ang = (p[o + 2 + b] - (b === 2 && side === 'R' ? p[9] : 0)) * RAD;
				dst.push(dst[b * 2] + p[o + 5 + b] * Math.cos(ang), dst[b * 2 + 1] + p[o + 5 + b] * Math.sin(ang));
			}
			const z = side === 'R' ? -40 : -20;
			if (!rest && m.sides.includes(side)) this.rigid(`cap${side}`, 'torso', z - 1, frame);
			// (at rest the arm lies where the rig has it: the upper arm's own slot, under the legs on the left)
			if (a.behind) this.limb(a.behind, a.behind.startsWith('rest_') ? `arm_${side.toLowerCase()}_upper` : 'torso', z, a.j, dst, frame);
			if (a.fore) this.limb(a.fore, 'torso', z + 1, a.j, dst, frame);
			if (a.front) this.limb(a.front, side === 'L' ? 'hand_l' : 'hand_r', 1, a.j, dst, frame);
			if (side === 'R') {
				const j = this.restArm('R').j, turn = Math.atan2(dst[7] - dst[5], dst[6] - dst[4]) - Math.atan2(j[7] - j[5], j[6] - j[4]);
				this.hand = mul(frame, turned(-turn / RAD, [j[4], j[5]], dst[4], dst[5]));
				this.fuseShown = !d.arm.R || rest;
			}
		}
		for (const name of this.visible) if (!this.next.has(name)) this.meshes.get(name)!.mesh.visible = false;
		for (const name of this.next) this.visible.add(name);
		for (const name of [...this.visible]) if (!this.next.has(name)) this.visible.delete(name);
		this.drawing = key === 'rest' ? `${this.prefix}rest` : key;
	}

	/** the leftmost / topmost ink of the live figure */
	left = () => this.extents.left;
	top = () => this.extents.top;
	/** a point of the resting right hand (view units), where that hand has it now; null while the arm is another drawing */
	onHand(x: number, y: number) {
		if (!this.drawing || !this.fuseShown) return null;
		const [X, Y] = on(this.hand, x, y);
		return { x: X, y: Y };
	}

	/** QA: every piece on show */
	parts = () => [...this.visible];

	destroy() {
		for (const { mesh } of this.meshes.values()) mesh.geometry.destroy();
		this.meshes.clear();
		this.visible.clear();
	}
}
