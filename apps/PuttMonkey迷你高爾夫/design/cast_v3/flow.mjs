// The flow generator of the cast's acting (after the museum's flow_cast_v10.mjs, rebuilt for a man with a putter).
//
// A clip is a few whole-body poses. Three things turn them into a movement:
//   the path   a curve through the poses that only stops where the movement turns or is told to hold
//   the chain  each joint follows its target like a weight on a spring, the near ones quicker than the far ones: hips,
//              waist, chest, shoulder, elbow, wrist, putter. Order, drag, overshoot and settling all come from that
//   the hand   what swings leans against the way it is swung, and swings through when it stops
//
// The arms are angles, not places, so they travel on arcs and an elbow may pass through straight. The putter has three
// masters: `free` (it hangs from the hand), `plant` (its sole stands still on the ground and the hand moves over it) and
// `drive` (the sole's own path leads and the arm follows, for the stroke). The right hand rides on the grip by `grip`.
// Every clip starts and ends standing, at rest.
import { core, parse } from './runtime.mjs';

export const FPS = 30;
export const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const clamp01 = (x) => clamp(x, 0, 1);
export const smooth = (x) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
export const DEG = Math.PI / 180;
export const norm180 = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const round = (v, k = 1e3) => Math.round(v * k) / k || 0;
const rot = (v, deg) => { const c = Math.cos(deg * DEG), s = Math.sin(deg * DEG); return { x: v.x * c - v.y * s, y: v.x * s + v.y * c }; };
const ang = (v) => Math.atan2(v.y, v.x) / DEG;

/** channel -> how late it follows (s) and how much it swings past (damping ratio) */
export const JOINTS = {
	hx: [0.05, 0.9], hy: [0.045, 0.85], hr: [0.055, 0.88], be: [0.065, 0.82], ch: [0.08, 0.76], gi: [0.085, 0.8], sq: [0.05, 0.6],
	sL: [0.07, 0.75], sR: [0.075, 0.75],
	ne: [0.095, 0.8], he: [0.11, 0.7], fx: [0.085, 0.85], fy: [0.085, 0.85], gx: [0.028, 1], gy: [0.028, 1], br: [0.05, 0.8], jw: [0.05, 0.8], ea: [0.1, 0.45],
	La: [0.1, 0.72], Le: [0.118, 0.7], Lh: [0.13, 0.5], sl: [0.05, 1],
	Ra: [0.105, 0.72], Re: [0.122, 0.68], Rh: [0.145, 0.5], Rf: [0.11, 0.6],
	Lx: [0.03, 1], Ly: [0.03, 1], Lr: [0.03, 1], Lt: [0.035, 0.9], Lk: [0.05, 0.9],
	Rx: [0.03, 1], Ry: [0.03, 1], Rr: [0.03, 1], Rt: [0.035, 0.9], Rk: [0.05, 0.9],
	J: [0.02, 1], tl: [0.12, 0.5], gs: [0.06, 1], li: [0.022, 1], w1: [0.08, 0.6], w2: [0.1, 0.55], w3: [0.12, 0.5],
	tx: [0.045, 1], ty: [0.045, 1], ti: [0.05, 0.95], px: [0.03, 1], py: [0.03, 1], pt: [0.05, 1],
	plant: [0.03, 1], drive: [0.035, 1], grip: [0.035, 1],
};
export const CHANNELS = Object.keys(JOINTS);

/** monotone cubic through [t, v]: flat only at turning points and at the ends */
export function flowCurve(keys, period = 0) {
	const k = keys.map(([t, v]) => [t, v]).sort((a, b) => a[0] - b[0]);
	if (k.length === 1) return () => k[0][1];
	let pts = k;
	if (period) {
		const wrap = (n) => k.map(([t, v]) => [t + n * period, v]);
		pts = [...wrap(-1), ...k, ...wrap(1)].filter(([t], i, a) => !i || t - a[i - 1][0] > 1e-6);
	}
	const n = pts.length, d = [], m = new Array(n).fill(0);
	for (let i = 0; i < n - 1; i++) d.push((pts[i + 1][1] - pts[i][1]) / Math.max(1e-6, pts[i + 1][0] - pts[i][0]));
	for (let i = 1; i < n - 1; i++) {
		if (d[i - 1] * d[i] <= 0) continue;
		const h0 = pts[i][0] - pts[i - 1][0], h1 = pts[i + 1][0] - pts[i][0];
		m[i] = (3 * (h0 + h1)) / ((2 * h1 + h0) / d[i - 1] + (h1 + 2 * h0) / d[i]);
	}
	return (t) => {
		if (t <= pts[0][0]) return pts[0][1];
		if (t >= pts[n - 1][0]) return pts[n - 1][1];
		let i = 0;
		while (t > pts[i + 1][0]) i++;
		const h = pts[i + 1][0] - pts[i][0], u = (t - pts[i][0]) / h, u2 = u * u, u3 = u2 * u;
		return (2 * u3 - 3 * u2 + 1) * pts[i][1] + (u3 - 2 * u2 + u) * h * m[i] + (-2 * u3 + 3 * u2) * pts[i + 1][1] + (u3 - u2) * h * m[i + 1];
	};
}

/** follow `target` like a weight on a spring, sampled at 240 Hz; the answer is a function of time */
export function follow(target, T, lag, zeta, loop, lead) {
	const H = 1 / 240, w = (2 * zeta) / lag;
	const laps = loop ? 4 : 1, N = Math.round(T / H);
	let x = target(loop ? lead % T : 0), v = 0;
	const out = new Float64Array(N + 1);
	for (let lap = 0; lap < laps; lap++) {
		for (let i = 0; i <= N; i++) {
			if (lap === laps - 1) out[i] = x;
			if (i === N) break;
			const t = i * H + lead;
			const g = target(loop ? t % T : Math.min(T, t));
			v += (w * w * (g - x) - 2 * zeta * w * v) * H;
			x += v * H;
		}
	}
	if (!loop) {
		// on the pose exactly, and still, at the end
		const miss = target(T) - out[N], tail = Math.min(0.24, T * 0.3);
		for (let i = 0; i <= N; i++) out[i] += miss * smooth((i * H - (T - tail)) / tail);
	} else {
		const miss = out[0] - out[N];
		for (let i = 0; i <= N; i++) out[i] += (miss * i) / N;
	}
	return (t) => { const f = clamp(t / H, 0, N), i = Math.min(N - 1, Math.floor(f)); return out[i] + (out[i + 1] - out[i]) * (f - i); };
}

/** shoulder and forearm directions (world degrees) that put the wrist at W; `side` 1 or -1: which way the elbow goes */
export function reach(S, W, a, b, side) {
	const dx = W.x - S.x, dy = W.y - S.y, d = Math.hypot(dx, dy), max = a + b;
	const dd = clamp(d, Math.abs(a - b) * 1.05, max * 0.99995), base = Math.atan2(dy, dx);
	const A = Math.acos(clamp((a * a + dd * dd - b * b) / (2 * a * dd), -1, 1)), B = Math.acos(clamp((b * b + dd * dd - a * a) / (2 * b * dd), -1, 1));
	return { upper: (base + side * A) / DEG, fore: (base - side * B) / DEG, over: Math.max(0, d - max) };
}

export class Stage {
	/** who: what differs between the two, see acts_*.mjs */
	constructor(json, atlas, who) {
		this.json = json;
		this.who = who;
		this.data = parse(json, atlas);
		const sk = (this.sk = new core.Skeleton(this.data));
		sk.setToSetupPose();
		sk.updateWorldTransform(core.Physics.none);
		const at = (n) => { const b = sk.findBone(n); if (!b) throw new Error(`no bone ${n}`); return { x: b.worldX, y: b.worldY, r: Math.atan2(b.c, b.a) / DEG }; };
		this.at = at;
		const R = (this.rest = Object.fromEntries(this.data.bones.map((b) => [b.name, at(b.name)])));
		const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y });
		const len = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
		this.len = { La: len(R.upperArmL, R.foreArmL), Lb: len(R.foreArmL, R.handL), Ra: len(R.upperArmR, R.foreArmR), Rb: len(R.foreArmR, R.handR) };
		// the held thing, from the wrist that holds it, as it is at rest
		this.v0 = R.tip ? sub(R.tip, R.handL) : { x: 0, y: 0 };
		this.u0 = { x: Math.cos(R.club.r * DEG), y: Math.sin(R.club.r * DEG) };
		this.home = { ...Object.fromEntries(CHANNELS.map((c) => [c, 0])), plant: 1, ...(who.home ?? {}) };
	}

	/** a pose: the named channels; `full` poses are the whole man */
	pose(p = {}, from = {}) {
		const q = { ...from };
		for (const [k, v] of Object.entries(p)) {
			if (k === 'hip') { q.hx = v[0]; q.hy = v[1]; if (v[2] !== undefined) q.hr = v[2]; }
			else if (k === 'torso') { q.be = v * 0.45; q.ch = v * 0.55; }
			else if (k === 'face') [q.fx, q.fy] = v;
			else if (k === 'gaze') [q.gx, q.gy] = v;
			else if (k === 'L') { q.La = v[0]; q.Le = v[1]; if (v[2] !== undefined) q.Lh = v[2]; }
			else if (k === 'R') { q.Ra = v[0]; q.Re = v[1]; if (v[2] !== undefined) q.Rh = v[2]; if (v[3] !== undefined) q.Rf = v[3]; }
			else if (k === 'tip') { q.tx = v[0]; q.ty = v[1]; if (v[2] !== undefined) q.ti = v[2]; }
			else if (k === 'footL') { q.Lx = v[0]; q.Ly = v[1]; if (v[2] !== undefined) q.Lr = v[2]; }
			else if (k === 'footR') { q.Rx = v[0]; q.Ry = v[1]; if (v[2] !== undefined) q.Rr = v[2]; }
			else if (k === 'shrug') { q.sL = v; q.sR = v; }
			else if (k in JOINTS) q[k] = v;
			else throw new Error(`no channel ${k}`);
		}
		return q;
	}

	/**
	 * spec: { duration, loop?, poses: [[t, partial pose | {home:true, ...}]...], add?: {channel: t => value}, snap?, lead?,
	 *         face: [[t, eyes, mouth]], ball?: (t) => ({x, y, r, s}) | null, events }
	 * A partial pose keeps the channels it does not name out of that key (they flow on through), so a hand can have more
	 * keys than the hips. `snap` < 1 makes the whole chain tighter.
	 */
	clip(name, spec) {
		const T = spec.duration, loop = !!spec.loop, snap = spec.snap ?? 1;
		const keys = Object.fromEntries(CHANNELS.map((c) => [c, []]));
		const poses = [...spec.poses];
		if (!loop) {
			if (!poses.some(([t]) => t === 0)) poses.unshift([0, { home: true }]);
			if (!poses.some(([t]) => t === T)) poses.push([T, { home: true }]);
		}
		for (const [t, { home, ...p }] of poses) {
			const named = this.pose(p, home ? this.home : {});
			for (const c of CHANNELS) if (named[c] !== undefined) keys[c].push([t, named[c]]);
		}
		const target = {}, tracks = {};
		for (const c of CHANNELS) {
			const base = flowCurve(keys[c].length ? keys[c] : [[0, this.home[c]]], loop ? T : 0);
			const add = spec.add?.[c];
			target[c] = add ? (t) => base(t) + add(t) : base;
		}
		const slope = (f, t) => { const a = loop ? (t - 0.02 + T) % T : Math.max(0, t - 0.02), b = loop ? (t + 0.02) % T : Math.min(T, t + 0.02); return (f(b) - f(a)) / 0.04; };
		const drag = (c, k, cap) => { const g = target[c]; return (t) => clamp(-k * slope(g, t), -cap, cap); };
		const dL = drag('La', 0.05, 18), dR = drag('Ra', 0.06, 16);
		const Lh = target.Lh, Rh = target.Rh;
		target.Lh = (t) => Lh(t) + dL(t);
		target.Rh = (t) => Rh(t) + dR(t);
		for (const c of CHANNELS) {
			const [lag, zeta] = JOINTS[c];
			tracks[c] = follow(target[c], T, lag * snap, zeta, loop, spec.lead ?? 0.045);
		}
		return this.bake(name, tracks, T, loop, spec);
	}

	/** pose the skeleton from channel values; the notes say what it had to give */
	put(c, notes = {}) {
		const sk = this.sk, R = this.rest, w = this.who;
		sk.setToSetupPose();
		const bone = (n) => sk.findBone(n);
		const add = (n, r = 0, x = 0, y = 0) => { const b = bone(n); b.rotation += r; b.x += x; b.y += y; };
		const J = Math.max(0, c.J);
		add('hip', c.hr, c.hx, c.hy + J);
		add('belly', c.be);
		add('chest', c.ch);
		// squash and stretch of the trunk only: head and arms keep their size
		const sy = 1 + c.sq, sx = 1 - 0.55 * c.sq;
		bone('belly').scaleX = sx; bone('belly').scaleY = sy;
		for (const n of ['neck', 'clavL', 'clavR']) { bone(n).scaleX /= sx; bone(n).scaleY /= sy; }
		// the head is held against the trunk's turn
		const turn = c.hr + c.be + c.ch;
		add('neck', c.ne - 0.3 * turn);
		add('head', c.he - 0.32 * turn);
		add('face', 0, c.fx, c.fy);
		const g = w.gaze ?? [-8.5, 6.5, -6.5, 5.5];
		add('gaze', 0, clamp(c.gx, g[0], g[1]), clamp(c.gy, g[2], g[3]));
		add('browL', 0, 0, c.br); add('browR', 0, 0, c.br);
		add('jaw', 0, 0, c.jw);
		add('earL', c.ea); add('earR', -c.ea * 0.8);
		// the shoulders turn with the trunk
		add('clavL', 0, w.girdle.L[0] * c.gi, w.girdle.L[1] * c.gi + c.sL);
		add('clavR', 0, w.girdle.R[0] * c.gi, w.girdle.R[1] * c.gi + c.sR);
		// feet: `Lt` / `Rt` lift the toes round the heel (+) or the heel round the toes (-)
		for (const [s, x, y, r, t] of [['L', c.Lx, c.Ly, c.Lr, c.Lt], ['R', c.Rx, c.Ry, c.Rr, c.Rt]]) {
			const A = R[`foot${s}`], f = w.foot[s];
			const piv = t >= 0 ? f.heel : f.toe, turnBy = t * f.toeUp;
			const d = rot({ x: A.x - piv.x, y: A.y - piv.y }, turnBy);
			add(`foot${s}`, r + turnBy, x + piv.x + d.x - A.x, y + J + piv.y + d.y - A.y);
		}
		const down = Math.max(0, -(c.hy) + 0.5 * (c.Ly + c.Ry));
		add('kneeL', 0, w.knee.L * down + c.Lk, 0);
		add('kneeR', 0, w.knee.R * down + c.Rk, 0);
		add('tail1', c.tl);
		add('tail2', c.tl * 0.8);
		add('blink', 0, 0, -clamp(c.li, 0, 100));
		if (w.towel) { add('towel1', c.w1); add('towel2', c.w2); add('towel3', c.w3); }
		sk.updateWorldTransform(core.Physics.none);

		// ── the left arm and what it holds ──
		const S = bone('upperArmL'), L = this.len;
		const free = { upper: R.upperArmL.r + c.La, fore: R.foreArmL.r + c.La + c.Le, hand: R.handL.r + c.Lh, slide: c.sl };
		let arm = free;
		const wristOf = (a) => ({ x: S.worldX + L.La * Math.cos(a.upper * DEG) + L.Lb * Math.cos(a.fore * DEG), y: S.worldY + L.La * Math.sin(a.upper * DEG) + L.Lb * Math.sin(a.fore * DEG) });
		if (c.plant > 0.001 && w.holds) {
			const W = wristOf(free), P = { x: R.tip.x + c.px, y: R.tip.y + c.py };
			const h = this.aim(W, P);
			// the grip gives a little in the fist; past that the hand stays on it and the elbow bends
			const give = w.give ?? 9, s = give * Math.tanh(h.slide / give), r = h.slide - s;
			let to = free, turn = h.turn;
			if (r < -0.01) {
				const u = rot(this.u0, h.turn), V = { x: W.x + r * u.x, y: W.y + r * u.y };
				const q = reach({ x: S.worldX, y: S.worldY }, V, L.La, L.Lb, Math.sign(norm180(R.foreArmL.r - R.upperArmL.r)) * -1);
				to = { ...free, upper: q.upper, fore: q.fore };
			}
			notes.lift = Math.max(notes.lift ?? 0, r * c.plant);
			const m = (x, y) => x + norm180(y - x) * c.plant;
			arm = { upper: m(free.upper, to.upper), fore: m(free.fore, to.fore), hand: m(free.hand, R.handL.r + turn), slide: free.slide + (s - free.slide) * c.plant };
		}
		if (c.drive > 0.001) {
			const T = { x: R.tip.x + c.tx, y: R.tip.y + c.ty };
			const v = rot({ x: this.v0.x + c.sl * this.u0.x, y: this.v0.y + c.sl * this.u0.y }, c.ti);
			const u = rot(this.u0, c.ti);
			let W = { x: T.x - v.x, y: T.y - v.y }, slide = c.sl;
			// out of reach: the hand goes up the grip
			const far = Math.hypot(W.x - S.worldX, W.y - S.worldY) - (L.La + L.Lb) * 0.998;
			if (far > 0) {
				const q = { x: W.x - S.worldX, y: W.y - S.worldY }, uq = u.x * q.x + u.y * q.y, rr = ((L.La + L.Lb) * 0.998) ** 2;
				const disc = uq * uq - (q.x * q.x + q.y * q.y) + rr;
				const k = disc > 0 ? uq - Math.sqrt(disc) : uq;
				W = { x: W.x - k * u.x, y: W.y - k * u.y }; slide += k;
				if (c.drive > 0.98) notes.over = Math.max(notes.over ?? 0, k);
			}
			const s = reach({ x: S.worldX, y: S.worldY }, W, L.La, L.Lb, w.elbow.L);
			const m = (a, b) => a + norm180(b - a) * c.drive;
			arm = { upper: m(arm.upper, s.upper), fore: m(arm.fore, s.fore), hand: m(arm.hand, R.handL.r + c.ti), slide: arm.slide + (slide - arm.slide) * c.drive };
		}
		const face = (n, world) => { const b = bone(n); b.updateWorldTransform(); b.rotation = b.worldToLocalRotation(world); b.updateWorldTransform(); };
		const straight = (n) => bone(n).updateWorldTransform();
		face('upperArmL', arm.upper); face('foreArmL', arm.fore); face('handL', arm.hand);
		const hand = bone('handL'), club = bone('club');
		const lu = rot(this.u0, -R.handL.r);
		club.x += arm.slide * lu.x; club.y += arm.slide * lu.y;
		straight('club'); if (w.gripR) straight('gripR');
		notes.wristL = Math.max(notes.wristL ?? 0, Math.abs(norm180(arm.hand - arm.fore - (R.handL.r - R.foreArmL.r))));
		notes.elbowL = Math.max(notes.elbowL ?? 0, Math.abs(norm180(arm.fore - arm.upper)));

		// ── the right arm ──
		const Q = bone('upperArmR');
		if (c.grip > 0.001 && w.gripR) {
			// the shoulder goes with a hand that has far to reach
			const g = w.gripR, G = bone('gripR'), o = rot({ x: g.x, y: g.y + (c.gs ?? 0) }, Math.atan2(G.c, G.a) / DEG);
			const dx = G.worldX + o.x - Q.worldX, dy = G.worldY + o.y - Q.worldY, d = Math.hypot(dx, dy), far = d - (L.Ra + L.Rb) * 0.975;
			const k = (c.grip * 26 * smooth((far + 14) / 60)) / d;
			const p = bone('chest'), det = p.a * p.d - p.b * p.c, cl = bone('clavR');
			cl.x += (dx * k * p.d - dy * k * p.b) / det; cl.y += (dy * k * p.a - dx * k * p.c) / det;
			for (const n of ['clavR', 'upperArmR']) bone(n).updateWorldTransform();
		}
		let right = { upper: R.upperArmR.r + c.Ra, fore: R.foreArmR.r + c.Ra + c.Re, hand: R.handR.r + c.Rh };
		if (c.grip > 0.001 && w.gripR) {
			const g = w.gripR, G = bone('gripR'), a = Math.atan2(G.c, G.a) / DEG;
			const o = rot({ x: g.x, y: g.y + (c.gs ?? 0) }, a);
			const W = { x: G.worldX + o.x, y: G.worldY + o.y };
			const s = reach({ x: Q.worldX, y: Q.worldY }, W, L.Ra, L.Rb, w.elbow.R);
			if (c.grip > 0.98) notes.overR = Math.max(notes.overR ?? 0, s.over);
			const m = (x, y) => x + norm180(y - x) * c.grip;
			right = { upper: m(right.upper, s.upper), fore: m(right.fore, s.fore), hand: m(right.hand, R.handR.r + a + g.turn) };
		}
		face('upperArmR', right.upper); face('foreArmR', right.fore); face('handR', right.hand);
		let curl = c.Rf + (w.gripR ? c.grip * w.gripR.curl : 0);
		curl = curl < 0 ? -25 * Math.tanh(-curl / 25) : curl; add('fingersR', curl); add('thumbR', (w.thumb ?? -0.5) * curl + (w.gripR ? c.grip * (w.gripR.thumb ?? 0) : 0));
		notes.wristR = Math.max(notes.wristR ?? 0, Math.abs(norm180(right.hand - right.fore - (R.handR.r - R.foreArmR.r))));
		notes.elbowR = Math.max(notes.elbowR ?? 0, Math.abs(norm180(right.fore - right.upper)));
		void hand;
		// where the sole ended up, how the putter leans, how much the right hand holds it: the player keeps to these
		if (w.holds) {
		const t = bone('tip'), v = rot({ x: this.v0.x + arm.slide * this.u0.x, y: this.v0.y + arm.slide * this.u0.y }, arm.hand - R.handL.r), W = wristOf(arm);
		t.x = W.x + v.x; t.y = W.y + v.y; t.rotation = 0;
		add('hold', 0, 100 * clamp01(c.grip));
		}
		// the shade under him
		const sh = bone('shadow'), lift = 1 - clamp01(J / 150) * 0.45;
		sh.x += c.hx * 0.5; sh.scaleX *= lift; sh.scaleY *= lift;
		return sk;
	}

	/** turn the hand at W, and let the putter slide in it, so that the sole stands on P */
	aim(W, P, cap = 1e9) {
		const { v0, u0 } = this, q = { x: P.x - W.x, y: P.y - W.y };
		const vu = v0.x * u0.x + v0.y * u0.y;
		const s = clamp(-vu + Math.sqrt(Math.max(0, vu * vu - (v0.x ** 2 + v0.y ** 2) + q.x ** 2 + q.y ** 2)), -cap, cap);
		return { slide: s, turn: norm180(ang(q) - ang({ x: v0.x + s * u0.x, y: v0.y + s * u0.y })) };
	}

	bake(name, tracks, T, loop, spec) {
		const N = Math.round(T * FPS), notes = {};
		const setup = this.data.bones, frames = [];
		const value = (t) => Object.fromEntries(CHANNELS.map((k) => [k, tracks[k](t)]));
		// where a bone is at a moment, for what is thrown, dropped or hit
		const places = {};
		const probe = (bone, t) => (places[`${bone}@${t}`] ??= (() => { const b = this.put(value(t)).findBone(bone); return { x: b.worldX, y: b.worldY }; })());
		for (let f = 0; f <= N; f++) {
			const t = (f / N) * T;
			const sk = this.put(value(t), notes);
			const o = setup.map((d, i) => { const b = sk.bones[i]; return [norm180(b.rotation - d.rotation), b.x - d.x, b.y - d.y, b.scaleX / d.scaleX, b.scaleY / d.scaleY]; });
			const seen = {};
			for (const [n, f] of Object.entries(spec.props ?? {})) {
				const v = f(t, probe);
				seen[n] = !!v;
				if (!v) continue;
				const i = this.data.findBone(n).index, d = setup[i], x = v.at ? v.at[0] - d.x : v.x ?? 0, y = v.at ? v.at[1] - d.y : v.y ?? 0;
				o[i] = [v.r ?? 0, x, y, v.sx ?? v.s ?? 1, v.sy ?? v.s ?? 1];
			}
			frames.push({ o, seen });
		}
		if (loop) frames[N] = frames[0];
		const times = frames.map((_, f) => (f / N) * T);
		const anim = { bones: {}, slots: {} };
		setup.forEach((d, i) => {
			const out = {};
			for (const [j, key, tol, rest] of [[0, 'rotate', 0.06, 0], [1, 'translatex', 0.12, 0], [2, 'translatey', 0.12, 0], [3, 'scalex', 0.0012, 1], [4, 'scaley', 0.0012, 1]]) {
				let v = frames.map((fr) => fr.o[i][j]);
				if (j === 0) for (let k = 1; k < v.length; k++) while (Math.abs(v[k] - v[k - 1]) > 180) v[k] += v[k] < v[k - 1] ? 360 : -360;
				if (v.every((x) => Math.abs(x - rest) < (j > 2 ? 0.0006 : 0.02))) continue;
				out[key] = keysOf(times, v, tol, loop, !!spec.props?.[d.name]);
			}
			if (Object.keys(out).length) anim.bones[d.name] = out;
		});
		const face = spec.face ?? [[0, ...(this.who.face ?? ['wide', 'smile'])]];
		const row = (slot, i) => face.map((f) => [f[0], f[i]]).filter((f, k, a) => !k || f[1] !== a[k - 1][1]).map(([t, n]) => ({ ...(t ? { time: round(t) } : {}), name: n ? `${slot}_${n}` : null }));
		anim.slots.eyes = { attachment: row('eyes', 1) };
		anim.slots.mouth = { attachment: row('mouth', 2) };
		for (const n of Object.keys(spec.props ?? {})) for (const slot of { cup: ['cup', 'lip'] }[n] ?? [n]) {
			const keys = [];
			frames.forEach(({ seen }, f) => { if (!f || seen[n] !== frames[f - 1].seen[n]) keys.push({ ...(f ? { time: round(times[f], 1e4) } : {}), name: seen[n] ? slot : null }); });
			anim.slots[slot] = { attachment: keys };
		}
		if (spec.events?.length) anim.events = spec.events.map(([t, n]) => (t ? { time: round(t, 1e4), name: n } : { name: n }));
		const last = (a) => a[a.length - 1].time ?? 0;
		if (!Object.values(anim.bones).some((b) => Object.values(b).some((k) => Math.abs(last(k) - T) < 1e-6))) anim.bones.shadow = { ...(anim.bones.shadow ?? {}), rotate: [{ value: 0 }, { time: T, value: 0 }] };
		return { anim, notes, duration: T };
	}
}

/** dense samples -> as few bezier keys as stay within `tol` (never more than 0.2 s apart: the runtime draws a curve in ten straight pieces) */
export function keysOf(times, v, tol, loop, corners = false) {
	const N = v.length - 1;
	const dt = times[1] - times[0];
	const slope = (i) => {
		if (loop) return (v[i + 1 > N ? 1 : i + 1] - v[i - 1 < 0 ? N - 1 : i - 1]) / (2 * dt);
		if (i === 0 || i === N) return 0;
		return (v[i + 1] - v[i - 1]) / (2 * dt);
	};
	const m = v.map((_, i) => slope(i === N && loop ? 0 : i));
	const keep = new Set([0, N]);
	if (corners) for (let i = 0; i <= N; i++) keep.add(i);
	const split = (a, b) => {
		if (b - a < 2) return;
		const h = times[b] - times[a];
		let worst = 0, at = -1;
		for (let i = a + 1; i < b; i++) {
			const u = (times[i] - times[a]) / h, u2 = u * u, u3 = u2 * u;
			const y = (2 * u3 - 3 * u2 + 1) * v[a] + (u3 - 2 * u2 + u) * h * m[a] + (-2 * u3 + 3 * u2) * v[b] + (u3 - u2) * h * m[b];
			const e = Math.abs(y - v[i]);
			if (e > worst) { worst = e; at = i; }
		}
		if (worst > tol || h > 0.2001) { const k = worst > tol ? at : (a + b) >> 1; keep.add(k); split(a, k); split(k, b); }
	};
	if (!corners) split(0, N);
	const idx = [...keep].sort((a, b) => a - b);
	return idx.map((i, k) => {
		const key = i === 0 ? { value: round(v[0]) } : { time: round(times[i], 1e4), value: round(v[i]) };
		if (k < idx.length - 1 && !corners) {
			const j = idx[k + 1], h = times[j] - times[i];
			// nothing moves: no curve to carry
			if (Math.abs(v[i] - v[j]) < tol * 0.2 && Math.abs(m[i] * h) < tol && Math.abs(m[j] * h) < tol) return key;
			key.curve = [round(times[i] + h / 3, 1e4), round(v[i] + (m[i] * h) / 3), round(times[j] - h / 3, 1e4), round(v[j] - (m[j] * h) / 3)];
		}
		return key;
	});
}
