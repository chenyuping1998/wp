// The flow generator of the Saucer cast (2026-12-26), after the museum's flow_cast_v10.
//
// A clip is a few whole-body poses. Three things turn them into a movement: the PATH (a curve that is only flat where
// the movement turns), the CHAIN (each joint follows its target like a weight on a spring, hips first, hand last: the
// order, the drag and the settling come from that, none of it is keyed) and what hangs on him (cape, tail, aerials,
// net: physics in the runtime; the kid's pot: a loose weight simulated here).
//
// Angles are in degrees. Arms are measured from hanging straight down, outward: 0 down, 90 out to that side, 180 up,
// past 180 in over the head, below 0 in across the body. Everything else is counter-clockwise.
import { core, parse } from './stage42.mjs';

export const FPS = 30;
const DEG = Math.PI / 180;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
export const smooth = (x) => { const u = clamp(x, 0, 1); return u * u * (3 - 2 * u); };
const round = (v, k = 1e3) => Math.round(v * k) / k;
const norm180 = (a) => ((a % 360) + 540) % 360 - 180;

/** joint -> how late it follows (s), how much it swings past (damping ratio) */
const JOINTS = {
	mx: [0.02, 1], my: [0.02, 1], mr: [0.05, 0.9],
	hipx: [0.05, 0.88], hipy: [0.045, 0.8], hipr: [0.05, 0.88],
	belly: [0.065, 0.84], chest: [0.08, 0.76], gird: [0.085, 0.76],
	head: [0.105, 0.7], lookx: [0.035, 1], looky: [0.035, 1], turnx: [0.09, 0.85], turny: [0.09, 0.85],
	Ru: [0.095, 0.76], Rf: [0.125, 0.68], Rh: [0.15, 0.5],
	Lu: [0.095, 0.76], Lf: [0.125, 0.7], Lh: [0.15, 0.52],
	fLx: [0.03, 1], fLy: [0.03, 1], fLr: [0.03, 1], fRx: [0.03, 1], fRy: [0.03, 1], fRr: [0.03, 1], hL: [0.03, 1], hR: [0.03, 1],
	poty: [0.06, 0.6], potr: [0.11, 0.4], tail: [0.14, 0.6], net: [0.12, 0.5],
};
const CH = Object.keys(JOINTS);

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
	for (let lap = 0; lap < laps; lap++) for (let i = 0; i <= N; i++) {
		if (lap === laps - 1) out[i] = x;
		if (i === N) break;
		const t = i * H + lead, g = target(loop ? t % T : Math.min(T, t));
		v += (w * w * (g - x) - 2 * zeta * w * v) * H;
		x += v * H;
	}
	if (!loop) {
		const miss = target(T) - out[N], tail = Math.min(0.24, T * 0.3);
		for (let i = 0; i <= N; i++) out[i] += miss * smooth((i * H - (T - tail)) / tail);
	} else {
		const miss = out[0] - out[N];
		for (let i = 0; i <= N; i++) out[i] += (miss * i) / N;
	}
	return (t) => { const f = clamp(t / H, 0, N), i = Math.min(N - 1, Math.floor(f)); return out[i] + (out[i + 1] - out[i]) * (f - i); };
}

export class Stage {
	constructor(json, atlasText, cast, meta) {
		this.json = json;
		this.cast = cast;
		this.mg = cast === 'mg';
		this.meta = meta;
		this.data = parse(json, atlasText);
		const sk = (this.sk = new core.Skeleton(this.data));
		sk.setToSetupPose();
		sk.updateWorldTransform(core.Physics.none);
		const at = (n) => { const b = sk.findBone(n); return { x: b.worldX, y: b.worldY, r: Math.atan2(b.c, b.a) / DEG }; };
		this.rest = Object.fromEntries(json.bones.map((b) => [b.name, at(b.name)]));
		const R = this.rest, th = (n, s) => (s === 'R' ? norm180(R[n].r + 90) : norm180(-90 - R[n].r));
		this.home = { ...Object.fromEntries(CH.map((c) => [c, 0])), Ru: th('upperR', 'R'), Rf: th('foreR', 'R'), Lu: th('upperL', 'L'), Lf: th('foreL', 'L') };
		const L = (a, b) => Math.hypot(R[a].x - R[b].x, R[a].y - R[b].y);
		this.leg = Object.fromEntries(['L', 'R'].map((s) => {
			const len = L('thigh' + s, 'shin' + s) + sk.findBone('shin' + s).data.length;
			return [s, { max: Math.max(L('thigh' + s, 'foot' + s), len * 0.99), dx: R['thigh' + s].x - R.hip.x, dy: R['thigh' + s].y - R.hip.y }];
		}));
		// how far the pupils may go from where they are drawn (far over to the board's side)
		this.pupil = this.mg ? { L: [12, 5], R: [9, 4.5] } : { L: [9, 6], R: [20, 7] };
	}

	pose(p = {}, from = this.home) {
		const q = { ...from };
		const set = (names, v) => names.forEach((n, i) => { if (v[i] !== undefined && v[i] !== null) q[n] = v[i]; });
		for (const [k, v] of Object.entries(p)) {
			if (k === 'full') continue;
			if (k === 'hip') set(['hipx', 'hipy', 'hipr'], v);
			else if (k === 'bend') set(['belly', 'chest'], v);
			else if (k === 'look') { set(['lookx', 'looky'], v); if (!p.turn) set(['turnx', 'turny'], [v[0] * 0.6, v[1] * 0.6]); }
			else if (k === 'turn') set(['turnx', 'turny'], v);
			else if (k === 'R') set(['Ru', 'Rf', 'Rh'], v ?? [this.home.Ru, this.home.Rf, 0]);
			else if (k === 'L') set(['Lu', 'Lf', 'Lh'], v ?? [this.home.Lu, this.home.Lf, 0]);
			else if (k === 'fL') set(['fLx', 'fLy', 'fLr'], v);
			else if (k === 'fR') set(['fRx', 'fRy', 'fRr'], v);
			else if (k === 'heels') set(['hL', 'hR'], v);
			else if (k === 'pot') set(['poty', 'potr'], v);
			else if (k in JOINTS) q[k] = v;
			else throw new Error(`no channel ${k}`);
		}
		return q;
	}

	/** spec: { duration, loop?, poses: [[t, partial | {full}]...], add?: {channel: t => value}, snap?, eyes, mouth, lights, events } */
	clip(spec) {
		const T = spec.duration, loop = !!spec.loop, snap = spec.snap ?? 1;
		const keys = Object.fromEntries(CH.map((c) => [c, []]));
		for (const [t, p] of spec.poses) {
			const named = p.full ?? this.pose(p, {});
			for (const c of CH) if (named[c] !== undefined) keys[c].push([t, named[c]]);
		}
		const target = {}, tracks = {};
		for (const c of CH) {
			const base = flowCurve(keys[c].length ? keys[c] : [[0, this.home[c]]], loop ? T : 0), add = spec.add?.[c];
			target[c] = add ? (t) => base(t) + add(t) : base;
		}
		// the hands trail behind the way they are swung
		const slope = (f, t) => { const a = loop ? (t - 0.02 + T) % T : Math.max(0, t - 0.02), b = loop ? (t + 0.02) % T : Math.min(T, t + 0.02); return (f(b) - f(a)) / 0.04; };
		for (const s of 'RL') {
			const f = target[s + 'f'], h = target[s + 'h'], k = s === 'R' ? 0.055 : 0.04;
			target[s + 'h'] = (t) => h(t) + clamp(-k * slope(f, t), -22, 22);
		}
		for (const c of CH) {
			const [lag, zeta] = JOINTS[c];
			tracks[c] = follow(target[c], T, lag * snap, zeta, loop, spec.lead ?? 0.045);
		}
		// room for the board: the hips give way by what the hand would reach over it
		if (spec.nudge) { const x = tracks.hipx; tracks.hipx = (t) => x(t) + spec.nudge(t); }
		// room for the screen's edge: the free arm swings through closer to him (build_acts.mjs, tuckIn)
		if (spec.tuck) for (const c of ['Ru', 'Rf']) { const x = tracks[c]; tracks[c] = (t) => x(t) + spec.tuck[c](t); }
		const arm = { Ru: tracks.Ru, Rf: tracks.Rf };
		if (!this.mg) this.loosePot(tracks, T, loop);
		return { ...this.bake(tracks, T, loop, spec), arm };
	}

	/** the pot only sits on his head: thrown up when he drops, it comes down again and tips after his turns */
	loosePot(tracks, T, loop) {
		const H = 1 / 240, N = Math.round(T / H), y0 = (t) => tracks.hipy(t) + tracks.my(t), at = (t) => (loop ? ((t % T) + T) % T : clamp(t, 0, T));
		const acc = (t) => (y0(at(t + 0.012)) - 2 * y0(at(t)) + y0(at(t - 0.012))) / 0.012 ** 2;
		const spin = (t) => (tracks.head(at(t + 0.012)) - tracks.head(at(t - 0.012))) / 0.024;
		let y = 0, v = 0, r = 0, w = 0;
		const Y = new Float64Array(N + 1), R = new Float64Array(N + 1);
		for (let lap = loop ? 0 : 1; lap < 2; lap++) for (let i = 0; i <= N; i++) {
			if (lap) { Y[i] = y; R[i] = r; }
			const t = i * H, a = clamp(-acc(t) - 900, -4000, 4000);
			v += (a - 260 * y - 14 * v) * H; y += v * H;
			if (y < 0) { y = 0; v = Math.abs(v) > 60 ? -0.32 * v : 0; }
			y = Math.min(y, 24);
			w += (-420 * r - 16 * w - 1.6 * (spin(t) - (i ? spin(t - H) : spin(t))) / H - y * 6) * H; r += w * H;
			r = clamp(r, -9, 9);
		}
		const end = (A) => { for (let i = 0; i <= N; i++) { const u = i / N; A[i] = loop ? A[i] + (A[0] - A[N]) * u ** 6 : A[i] * smooth((1 - u) * T / 0.25); } return (t) => { const f = clamp(t / H, 0, N), i = Math.min(N - 1, Math.floor(f)); return A[i] + (A[i + 1] - A[i]) * (f - i); }; };
		const fy = end(Y), fr = end(R), py = tracks.poty, pr = tracks.potr;
		tracks.poty = (t) => py(t) + fy(t);
		tracks.potr = (t) => pr(t) + fr(t);
	}

	bake(tracks, T, loop, spec) {
		const N = Math.round(T * FPS), frames = [], R0 = this.rest, mg = this.mg;
		const has = (n) => R0[n] !== undefined;
		let drop = 0;
		for (let f = 0; f <= N; f++) {
			const t = (f / N) * T, c = Object.fromEntries(CH.map((k) => [k, tracks[k](t)]));
			const o = {};
			const put = (n, r = 0, x = 0, y = 0) => { if (!has(n)) return; const q = (o[n] ??= { r: 0, x: 0, y: 0 }); q.r += r; q.x += x; q.y += y; };
			put('move', c.mr, c.mx, c.my);
			// feet: moved, turned at the ankle, or rolled up over the toe (the heel's angle)
			const foot = {};
			for (const s of 'LR') {
				const toe = this.meta.toe[s], heel = this.meta.heel[s], A = R0['foot' + s];
				const roll = Math.max(0, c['h' + s]), tip = Math.max(0, -c['h' + s]);
				const sign = s === 'L' ? -1 : 1; // which way the toe points
				const a = (sign * (tip - roll)) * DEG, piv = roll ? toe : heel;
				const dx = A.x - piv[0], dy = A.y - piv[1];
				const x = c[`f${s}x`] + piv[0] + dx * Math.cos(a) - dy * Math.sin(a) - A.x, y = c[`f${s}y`] + piv[1] + dx * Math.sin(a) + dy * Math.cos(a) - A.y;
				foot[s] = { x: A.x + x, y: A.y + y };
				put('foot' + s, a / DEG + c[`f${s}r`], x, y);
			}
			// the hips come down as far as the legs need
			let hy = c.hipy;
			for (const s of 'LR') {
				const g = this.leg[s], a = c.hipr * DEG;
				const jx = R0.hip.x + c.hipx + g.dx * Math.cos(a) - g.dy * Math.sin(a), jy0 = R0.hip.y + g.dx * Math.sin(a) + g.dy * Math.cos(a);
				const dx = jx - foot[s].x, lim = Math.sqrt(Math.max(1, g.max ** 2 - dx * dx)) + foot[s].y;
				// soft ceiling
				const over = jy0 + hy - lim;
				hy -= over > -6 ? (over > 6 ? over : (over + 6) ** 2 / 24) - (over > -6 ? 0 : 0) : 0;
			}
			drop = Math.max(drop, c.hipy - hy);
			put('hip', c.hipr, c.hipx, hy);
			put('belly', c.belly);
			put('chest', c.chest);
			const turn = c.hipr + c.belly + c.chest, hd = c.head - 0.55 * turn;
			put(mg ? 'helmet' : 'neck', 0.45 * hd);
			put('head', 0.55 * hd, (mg ? 5 : 2.5) * c.turnx, (mg ? 3 : 1.5) * c.turny);
			put('face', 0, (mg ? 10 : 9) * c.turnx, (mg ? 8 : 8) * c.turny);
			for (const s of 'LR') put('pup' + s, 0, this.pupil[s][0] * clamp(c.lookx, -0.12, 1), this.pupil[s][1] * clamp(c.looky, -1, 1));
			for (const s of 'RL') {
				const sg = s === 'R' ? 1 : -1, u = c[s + 'u'], fo = c[s + 'f'], hu = this.home[s + 'u'], hf = this.home[s + 'f'];
				const up = smooth((u - 45) / 95), ins = smooth((10 - u) / 60);
				put('sh' + s, 0, sg * (-6 * up - 7 * ins) + 5 * c.gird * 0.6, 11 * up + sg * 5 * c.gird);
				// an arm hangs: half of the body's lean does not reach it
				put('upper' + s, sg * (u - hu) - 0.45 * turn);
				const flex = fo - u - (hf - hu);
				put('fore' + s, sg * flex);
				if (!mg) put('cuff' + s, sg * flex * 0.55);
				const h = c[s + 'h'], lim = 58;
				put('hand' + s, sg * (Math.abs(h) <= 46 ? h : Math.sign(h) * (46 + 12 * Math.tanh((Math.abs(h) - 46) / 12))));
			}
			put('pot', c.potr, 0, c.poty);
			for (let i = 1; i <= 3; i++) put('tail' + i, c.tail * [0.5, 0.3, 0.2][i - 1]);
			put('pole', c.net);
			frames.push(o);
		}
		if (loop) frames[N] = frames[0];
		const anim = { slots: {}, bones: {} }, times = frames.map((_, f) => (f / N) * T);
		for (const n of new Set(frames.flatMap((o) => Object.keys(o)))) {
			const out = {};
			for (const [ch, key, tol] of [['r', 'rotate', 0.06], ['x', 'translatex', 0.12], ['y', 'translatey', 0.12]]) {
				const v = frames.map((o) => o[n]?.[ch] ?? 0);
				if (v.every((x) => Math.abs(x) < 0.03)) continue;
				out[key] = keysOf(times, v, tol, loop);
			}
			if (Object.keys(out).length) anim.bones[n] = out;
		}
		for (const slot of ['eyes', 'mouth']) anim.slots[slot] = { attachment: (spec[slot] ?? [[0, null]]).map(([t, n]) => ({ ...(t ? { time: round(t) } : {}), name: n ? `${slot}_${n}` : null })) };
		for (const l of mg ? ['lightL', 'signalL'] : ['lightL', 'lightA', 'signalA']) {
			const f = spec.lights?.[l];
			anim.slots[l] = { alpha: f ? keysOf(times, times.map((t) => clamp(f(t), 0, 1)), 0.02, loop) : [{ value: 0 }] };
		}
		if (!mg && spec.lights?.scale) { const v = times.map(spec.lights.scale); anim.bones.signalA = { scalex: keysOf(times, v, 0.01, loop), scaley: keysOf(times, v, 0.01, loop) }; }
		if (spec.events) anim.events = spec.events.map(([t, name]) => ({ time: round(t), name }));
		// the clip is as long as it says
		const long = anim.bones.hip ??= {};
		long.rotate ??= [{ value: 0 }, { time: round(T, 1e4), value: 0 }];
		return { anim, drop, duration: T };
	}
}

/** dense samples -> as few bezier keys as stay within `tol` (never more than 0.2 s apart: the runtime draws a curve in ten straight pieces) */
export function keysOf(times, v, tol, loop) {
	const N = v.length - 1;
	const slope = (i) => (loop ? (v[(i + 1) % N] - v[(i - 1 + N) % N]) / (2 * (times[1] - times[0])) : i === 0 || i === N ? 0 : (v[i + 1] - v[i - 1]) / (times[i + 1] - times[i - 1]));
	const m = v.map((_, i) => slope(i === N && loop ? 0 : i)), keep = new Set([0, N]);
	const split = (a, b) => {
		if (b - a < 2) return;
		const h = times[b] - times[a];
		let worst = 0, at = -1;
		for (let i = a + 1; i < b; i++) {
			const u = (times[i] - times[a]) / h, u2 = u * u, u3 = u2 * u;
			const e = Math.abs((2 * u3 - 3 * u2 + 1) * v[a] + (u3 - 2 * u2 + u) * h * m[a] + (-2 * u3 + 3 * u2) * v[b] + (u3 - u2) * h * m[b] - v[i]);
			if (e > worst) { worst = e; at = i; }
		}
		if (worst > tol || (h > 0.2001 && worst > tol * 0.2)) { const k = worst > tol ? at : (a + b) >> 1; keep.add(k); split(a, k); split(k, b); }
	};
	split(0, N);
	const idx = [...keep].sort((a, b) => a - b);
	return idx.map((i, k) => {
		const key = i === 0 ? { value: round(v[0]) } : { time: round(times[i], 1e4), value: round(v[i]) };
		if (k < idx.length - 1) {
			const j = idx[k + 1], h = times[j] - times[i];
			if (Math.abs(v[i] - v[j]) > 1e-3 || Math.abs(m[i]) + Math.abs(m[j]) > 1e-3) key.curve = [round(times[i] + h / 3, 1e4), round(v[i] + (m[i] * h) / 3), round(times[j] - h / 3, 1e4), round(v[j] - (m[j] * h) / 3)];
		}
		return key;
	});
}
