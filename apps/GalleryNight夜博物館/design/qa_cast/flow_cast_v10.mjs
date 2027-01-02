// The flow generator of the cast's acting, v10 (2026-12-25). Used by act_cast_v10.mjs.
//
// Up to v9 every channel eased to a dead stop at every key, and all of them at the same key: raise, stop, shake, stop.
// That is what read as stiff. Here a clip is a few whole-body poses, and three things turn them into a movement:
//
//   the path   a curve through the poses that only stops where the movement turns or is told to hold; the hands
//              are given as angle and reach round their own shoulder, so they travel on arcs
//   the chain  each joint follows its target like a weight on a spring, the near ones quicker than the far ones:
//              hips, chest, shoulder, elbow, wrist, the thing in the hand. The order, the drag on the way out and
//              the overshoot and settling on arrival all come from that, none of it is keyed
//   the hand   what it holds leans against the way it is swung and swings through when it stops
//
// The shoulders themselves turn with the body (`girdle`) and rise with a raised arm; the head keeps its eyes on what
// it looks at while the chest turns under it. Every clip starts and ends on the pose it is told to, at rest.
import { core, parse } from './rig_cast_v10.mjs';

export const FPS = 30;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const clamp01 = (x) => clamp(x, 0, 1);
const smooth = (x) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
const DEG = Math.PI / 180;
const norm180 = (a) => ((a + 540) % 360) - 180;
const round = (v, k = 1e3) => Math.round(v * k) / k;

/** joint -> how late it follows (s) and how much it swings past (damping ratio) */
const JOINTS = {
	hipx: [0.05, 0.9], hipy: [0.045, 0.85], hipr: [0.05, 0.9],
	chest: [0.075, 0.78], girdle: [0.085, 0.8],
	neck: [0.095, 0.8], head: [0.105, 0.72], lookx: [0.05, 1], looky: [0.05, 1],
	Fa: [0.1, 0.72], Fr: [0.095, 0.8], tilt: [0.13, 0.48],
	Ba: [0.105, 0.74], Br: [0.1, 0.8], palm: [0.14, 0.5],
	fBx: [0.03, 1], fBy: [0.03, 1], fFx: [0.03, 1], fFy: [0.03, 1],
};
const CHANNELS = Object.keys(JOINTS);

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
	for (let i = 0; i < n - 1; i++) d.push((pts[i + 1][1] - pts[i][1]) / (pts[i + 1][0] - pts[i][0]));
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
	let x = target(loop ? lead : 0), v = 0;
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
	const end = target(loop ? lead % T : T);
	if (!loop) {
		// on the pose exactly, and still, at the end
		const miss = end - out[N], tail = Math.min(0.24, T * 0.3);
		for (let i = 0; i <= N; i++) out[i] += miss * smooth((i * H - (T - tail)) / tail);
	} else {
		const miss = out[0] - out[N];
		for (let i = 0; i <= N; i++) out[i] += (miss * i) / N;
	}
	return (t) => { const f = clamp(t / H, 0, N), i = Math.min(N - 1, Math.floor(f)); return out[i] + (out[i + 1] - out[i]) * (f - i); };
}

export class Stage {
	constructor(json) {
		this.json = json;
		this.data = parse(json);
		const sk = (this.sk = new core.Skeleton(this.data));
		sk.setupPose();
		sk.updateWorldTransform(core.Physics.none);
		const at = (n) => { const p = sk.findBone(n).appliedPose; return { x: p.worldX, y: p.worldY, r: Math.atan2(p.c, p.a) / DEG }; };
		this.rest = Object.fromEntries(['upperArmF', 'foreArmF', 'handF', 'upperArmB', 'foreArmB', 'handB', 'chest', 'head', 'neck'].map((b) => [b, at(b)]));
		const L = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);
		this.reach = {
			F: L(this.rest.upperArmF, this.rest.foreArmF) + L(this.rest.foreArmF, this.rest.handF),
			B: L(this.rest.upperArmB, this.rest.foreArmB) + L(this.rest.foreArmB, this.rest.handB),
		};
		const polar = (s, h, R) => [Math.atan2(h.y - s.y, h.x - s.x) / DEG, L(s, h) / R];
		const [Fa, Fr] = polar(this.rest.upperArmF, this.rest.handF, this.reach.F);
		const [Ba, Br] = polar(this.rest.upperArmB, this.rest.handB, this.reach.B);
		/** the standing pose, every channel */
		this.home = { ...Object.fromEntries(CHANNELS.map((c) => [c, 0])), Fa, Fr, Ba, Br };
		this.headFrame = this.rest.head.r * DEG;
	}

	/** a pose: the named channels on top of `from` (default: standing) */
	pose(p = {}, from = this.home) {
		const q = { ...from };
		for (const [k, v] of Object.entries(p)) {
			if (k === 'F') [q.Fa, q.Fr] = v ?? [this.home.Fa, this.home.Fr];
			else if (k === 'B') [q.Ba, q.Br] = v ?? [this.home.Ba, this.home.Br];
			else if (k === 'hip') [q.hipx, q.hipy, q.hipr] = [v[0], v[1], v[2] ?? 0];
			else if (k === 'look') [q.lookx, q.looky] = v;
			else if (k === 'footB') [q.fBx, q.fBy] = v;
			else if (k === 'footF') [q.fFx, q.fFy] = v;
			else if (k in JOINTS) q[k] = v;
			else throw new Error(`no channel ${k}`);
		}
		return q;
	}

	/**
	 * spec: { duration, loop?, poses: [[t, pose-or-partial]...], add?: {channel: t => value}, snap?, face, events }
	 * A partial pose keeps the channels it does not name out of that key (they flow on through), so a hand can have
	 * more keys than the hips. `snap` < 1 makes the whole chain tighter.
	 */
	clip(spec) {
		const T = spec.duration, loop = !!spec.loop, snap = spec.snap ?? 1;
		const keys = Object.fromEntries(CHANNELS.map((c) => [c, []]));
		for (const [t, p] of spec.poses) {
			const full = p.full ? p.full : null;
			const named = full ?? this.pose(p, {});
			for (const c of CHANNELS) if (named[c] !== undefined) keys[c].push([t, named[c]]);
		}
		const tracks = {};
		const target = {};
		for (const c of CHANNELS) {
			const k = keys[c].length ? keys[c] : [[0, this.home[c]]];
			const base = flowCurve(k, loop ? T : 0);
			const add = spec.add?.[c];
			target[c] = add ? (t) => base(t) + add(t) : base;
		}
		// the thing in the hand, and the free hand, lean against the way they are swung
		const slope = (f, t) => { const a = loop ? (t - 0.02 + T) % T : Math.max(0, t - 0.02), b = loop ? (t + 0.02) % T : Math.min(T, t + 0.02); return (f(b) - f(a)) / 0.04; };
		const drag = (c, k, cap) => { const g = target[c]; return (t) => clamp(-k * slope(g, t), -cap, cap); };
		const dF = drag('Fa', 0.05, 20), dB = drag('Ba', 0.07, 16);
		const tilt = target.tilt, palm = target.palm;
		target.tilt = (t) => tilt(t) + dF(t);
		target.palm = (t) => palm(t) + dB(t);
		for (const c of CHANNELS) {
			const [lag, zeta] = JOINTS[c];
			// `lead`: the whole chain is moved up by the hips' own lag, so a key's time is when the hips are there
			tracks[c] = follow(target[c], T, lag * snap, zeta, loop, spec.lead ?? 0.045);
		}
		return this.bake(tracks, T, loop, spec);
	}

	/** pose the rig at every frame from the tracks, solve the hands, and read the bone values off */
	bake(tracks, T, loop, spec) {
		const N = Math.round(T * FPS), sk = this.sk;
		const bone = (n) => sk.findBone(n);
		const frames = [];
		const hf = this.headFrame;
		const toLook = (dx, dy) => [dx * Math.cos(hf) + dy * Math.sin(hf), -dx * Math.sin(hf) + dy * Math.cos(hf)];
		const has = (n) => this.json.bones.some((b) => b.name === n);
		let maxWrist = 0;
		for (let f = 0; f <= N; f++) {
			const t = (f / N) * T;
			const c = Object.fromEntries(CHANNELS.map((k) => [k, tracks[k](t)]));
			sk.setupPose();
			const o = {}; // bone -> {r, x, y}
			const put = (n, r = 0, x = 0, y = 0) => { const p = bone(n).pose; p.rotation += r; p.x += x; p.y += y; const q = (o[n] ??= { r: 0, x: 0, y: 0 }); q.r += r; q.x += x; q.y += y; };
			put('hip', c.hipr, c.hipx, c.hipy);
			put('chest', c.chest);
			// the head is held against the chest's turn: the eyes stay on what they look at
			const turn = c.chest + c.hipr;
			put('neck', c.neck - 0.3 * turn);
			put('head', c.head - 0.3 * turn);
			const [lx, ly] = toLook(c.lookx, c.looky);
			put('look', 0, lx, ly);
			put('ik-foot-back', 0, c.fBx, c.fBy);
			put('ik-foot-front', 0, c.fFx, c.fFy);
			sk.updateWorldTransform(core.Physics.none);
			// the shoulder girdle: turned by the body, and lifted by an arm that goes up
			const chest = bone('chest').appliedPose, det = chest.a * chest.d - chest.b * chest.c;
			const inChest = (dx, dy) => [(dx * chest.d - dy * chest.b) / det, (dy * chest.a - dx * chest.c) / det];
			const up = smooth((c.Fa - 20) / 70) * smooth((c.Fr - 0.45) / 0.35);
			const open = smooth((-c.Ba - 88) / 70);
			const sF = inChest(-13 * c.girdle - 5 * up, 5 * Math.max(0, c.girdle) + 13 * up);
			const sB = inChest(9 * c.girdle + 4 * open, -4 * c.girdle + 9 * open);
			put('upperArmF', 0, sF[0], sF[1]);
			put('upperArmB', 0, sB[0], sB[1]);
			sk.updateWorldTransform(core.Physics.none);
			const S = bone('upperArmF').appliedPose, Q = bone('upperArmB').appliedPose;
			const rF = clamp(c.Fr, 0.2, 0.965) * this.reach.F, rB = clamp(c.Br, 0.3, 0.965) * this.reach.B;
			put('ik-fist-front', 0, S.worldX + rF * Math.cos(c.Fa * DEG) - this.rest.handF.x, S.worldY + rF * Math.sin(c.Fa * DEG) - this.rest.handF.y);
			put('ik-fist-back', 0, Q.worldX + rB * Math.cos(c.Ba * DEG) - this.rest.handB.x, Q.worldY + rB * Math.sin(c.Ba * DEG) - this.rest.handB.y);
			sk.updateWorldTransform(core.Physics.none);
			const ang = (n) => { const p = bone(n).appliedPose; return Math.atan2(p.c, p.a) / DEG; };
			const wF = norm180(c.tilt - norm180(ang('foreArmF') - this.rest.foreArmF.r));
			const wB = norm180(c.palm - norm180(ang('foreArmB') - this.rest.foreArmB.r));
			const soft = (a, lim) => (Math.abs(a) <= lim * 0.8 ? a : Math.sign(a) * (lim * 0.8 + lim * 0.2 * Math.tanh((Math.abs(a) - lim * 0.8) / (lim * 0.2))));
			maxWrist = Math.max(maxWrist, Math.abs(wF), Math.abs(wB));
			put('handF', soft(wF, 66));
			put('handB', soft(wB, 60));
			frames.push(o);
		}
		if (loop) frames[N] = frames[0];
		const anim = { bones: {}, slots: {} };
		const times = frames.map((_, f) => (f / N) * T);
		const names = new Set(frames.flatMap((o) => Object.keys(o)));
		for (const n of names) {
			if (!has(n)) continue;
			const out = {};
			for (const [ch, key, tol] of [['r', 'rotate', 0.06], ['x', 'translatex', 0.12], ['y', 'translatey', 0.12]]) {
				const v = frames.map((o) => o[n]?.[ch] ?? 0);
				if (v.every((x) => Math.abs(x) < 0.02)) continue;
				out[key] = keysOf(times, v, tol, loop);
			}
			if (Object.keys(out).length) anim.bones[n] = out;
		}
		const face = spec.face ?? [[0, 'idle']];
		anim.slots.head = { attachment: face.map(([t, n]) => (t ? { time: round(t), name: `head_${n}` } : { name: `head_${n}` })) };
		if (this.json.slots.some((s) => s.name === 'rim_head')) anim.slots.rim_head = { attachment: face.map(([t, n]) => (t ? { time: round(t), name: `rim_head_${n}` } : { name: `rim_head_${n}` })) };
		if (spec.events?.length) anim.events = spec.events.map(([t, name]) => (t ? { time: round(t, 1e4), name } : { name }));
		// a clip is as long as its last key: the face keeps the length
		const last = (a) => a[a.length - 1].time ?? 0;
		if (!Object.values(anim.bones).some((b) => Object.values(b).some((k) => Math.abs(last(k) - T) < 1e-6))) {
			anim.bones.hip = { ...(anim.bones.hip ?? {}), rotate: [{ value: 0 }, { time: T, value: 0 }] };
		}
		return { anim, maxWrist, duration: T };
	}

	/** where the thrown thing is fastest (s) and how fast (units/s), between two times */
	fastest(anim, name, from, to) {
		const j = { ...this.json, animations: { ...this.json.animations, [name]: anim } };
		const data = parse(j), sk = new core.Skeleton(data), st = new core.AnimationState(new core.AnimationStateData(data));
		sk.setupPose(); st.setAnimation(0, name, false);
		let prev = null, best = 0, at = 0;
		for (let t = 0; t <= to + 1e-6; t += 1 / 120) {
			st.update(t ? 1 / 120 : 0); st.apply(sk); sk.updateWorldTransform(core.Physics.none);
			const b = sk.findBone('prop').appliedPose, p = [b.a * 150 + b.worldX, b.c * 150 + b.worldY];
			if (prev && t >= from) { const v = Math.hypot(p[0] - prev[0], p[1] - prev[1]) * 120; if (v > best) { best = v; at = t; } }
			prev = p;
		}
		return { at, speed: best };
	}
}

/** dense samples -> as few bezier keys as stay within `tol` (never more than 0.2 s apart: the runtime draws a curve in ten straight pieces) */
export function keysOf(times, v, tol, loop) {
	const N = v.length - 1;
	const slope = (i) => (loop ? (v[(i + 1) % N === 0 && i + 1 === N ? N : (i + 1) % N] - v[(i - 1 + N) % N]) / (2 * (times[1] - times[0])) : i === 0 || i === N ? 0 : (v[i + 1] - v[i - 1]) / (times[i + 1] - times[i - 1]));
	const m = v.map((_, i) => slope(i === N && loop ? 0 : i));
	const keep = new Set([0, N]);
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
	split(0, N);
	const idx = [...keep].sort((a, b) => a - b);
	return idx.map((i, k) => {
		const key = i === 0 ? { value: round(v[0]) } : { time: round(times[i], 1e4), value: round(v[i]) };
		if (k < idx.length - 1) {
			const j = idx[k + 1], h = times[j] - times[i];
			key.curve = [round(times[i] + h / 3, 1e4), round(v[i] + (m[i] * h) / 3), round(times[j] - h / 3, 1e4), round(v[j] - (m[j] * h) / 3)];
		}
		return key;
	});
}
