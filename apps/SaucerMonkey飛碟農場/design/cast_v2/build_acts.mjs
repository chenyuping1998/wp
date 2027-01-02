// rig.json + the acting -> monkey.json, and what is wrong with it.
//   node design/cast_v2/build_acts.mjs [mg|fg] [--ship]     (--ship writes static/assets/spines/ and rig meta for the gates)
import fs from 'fs';
import path from 'path';
import { APP, Player, dirOf, draws, parse } from './stage42.mjs';
import { Stage, keysOf } from './flow.mjs';
import { acts, flutter } from './acts.mjs';

const LAUGH = JSON.parse(fs.readFileSync(path.join(APP, 'src/game/laughTiming.json'), 'utf8'));
const LOOPS = ['idle', 'dance', 'control', 'anticipation'];
/** how far he reaches over the board, frame by frame, as a smooth push the other way (or null) */
function overBoard(json, atlas, name, anim, T, mg) {
	const data = parse({ ...json, animations: { x: anim } }, atlas), p = new Player(data), loop = LOOPS.includes(name), N = Math.round(T * 30), d = new Float64Array(N + 1);
	const held = new Set(mg ? ['foreL', 'aerial', 'handL'] : ['foreL', 'cuffL']);
	p.play('x', loop); p.step(0);
	for (let lap = 0; lap < (loop ? 2 : 1); lap++) for (let i = 0; i <= N; i++) {
		let m = 0;
		for (const g of draws(p.sk)) if (!/light|signal/.test(g.slot)) { const lim = held.has(g.slot) ? -330 : -292; for (let k = 0; k < g.xy.length; k += 2) m = Math.max(m, lim - g.xy[k]); }
		d[i] = Math.max(lap ? d[i] : 0, m);
		p.step(1 / 30);
	}
	if (Math.max(...d) < 0.5) return null;
	const at = (i) => (loop ? d[((i % N) + N) % N] : d[Math.max(0, Math.min(N, i))]);
	const wide = Array.from(d, (_, i) => Math.max(...[-4, -3, -2, -1, 0, 1, 2, 3, 4].map((k) => at(i + k))));
	const wa = (i) => (loop ? wide[((i % N) + N) % N] : i < 0 || i > N ? 0 : wide[i]);
	const out = wide.map((_, i) => { let s = 0, w = 0; for (let k = -5; k <= 5; k++) { const g = Math.exp(-k * k / 14); s += g * wa(i + k); w += g; } return s / w; });
	if (!loop) for (let i = 0; i <= N; i++) out[i] *= Math.min(1, i / 4, (N - i) / 4);
	return (t) => { const f = Math.max(0, Math.min(N, t * 30)), i = Math.min(N - 1, Math.floor(f)); return out[i] + (out[i + 1] - out[i]) * (f - i); };
}
/** the desktop game is 16:9 and he stands beside the board: 342 units right of his feet the screen ends (measured in the
 *  game, 2026-12-26, with Mascot.svelte's placement). How far the free arm passes that, frame by frame (or null). */
const EDGE = 331;
function overEdge(json, atlas, name, anim, T) {
	const p = new Player(parse({ ...json, animations: { x: anim } }, atlas)), loop = LOOPS.includes(name), N = Math.round(T * 30), d = new Float64Array(N + 1);
	p.play('x', loop); p.step(0);
	for (let lap = 0; lap < (loop ? 2 : 1); lap++) for (let i = 0; i <= N; i++) {
		let m = -1e3;
		for (const g of draws(p.sk)) if (/^(upper|fore|hand|cuff)R$/.test(g.slot)) for (let k = 0; k < g.xy.length; k += 2) m = Math.max(m, g.xy[k] - EDGE);
		d[i] = lap ? Math.max(d[i], m) : m;
		p.step(1 / 30);
	}
	return Math.max(...d) > 1 ? d : null;
}
/** the least and smoothest change of the upper arm and the forearm that keeps the hand on the screen: least squares over
 *  the whole clip, so the swing keeps its timing and only passes closer to him */
function tuckIn(stage, r, d, was, loop) {
	const n = d.length, R = stage.rest, L = (a, b) => Math.hypot(R[a].x - R[b].x, R[a].y - R[b].y), DEG = Math.PI / 180;
	const U = L('upperR', 'foreR') * DEG, F = (L('foreR', 'handR') + 60) * DEG, J = [[], []], prev = was ?? new Float64Array(2 * n), b = new Float64Array(n), on = new Float64Array(n);
	for (let i = 0; i < n; i++) {
		const t = i / 30;
		J[0].push(U * Math.cos(r.arm.Ru(t) * DEG)); J[1].push(F * Math.cos(r.arm.Rf(t) * DEG));
		// keep pulling where an earlier pass had to, or the arm would spring back out
		b[i] = J[0][i] * prev[i] + J[1][i] * prev[n + i] - d[i];
		on[i] = d[i] > -6 && (d[i] > 0 || prev[i] || prev[n + i]) ? 1 : 0;
	}
	const STAY = 1, EVEN = 260, HARD = 60, at = (x, o, i) => (loop ? x[o + (((i % (n - 1)) + (n - 1)) % (n - 1))] : i < 0 || i >= n ? 0 : x[o + i]);
	const mul = (x) => {
		const y = new Float64Array(2 * n);
		for (let i = 0; i < n; i++) { const g = on[i] * HARD * (J[0][i] * x[i] + J[1][i] * x[n + i]); y[i] += g * J[0][i]; y[n + i] += g * J[1][i]; }
		for (const o of [0, n]) for (let i = 0; i < n; i++) y[o + i] += STAY * x[o + i] + EVEN * (at(x, o, i - 2) - 4 * at(x, o, i - 1) + 6 * x[o + i] - 4 * at(x, o, i + 1) + at(x, o, i + 2));
		return y;
	};
	const g = new Float64Array(2 * n);
	for (let i = 0; i < n; i++) { g[i] = on[i] * HARD * b[i] * J[0][i]; g[n + i] = on[i] * HARD * b[i] * J[1][i]; }
	const x = Float64Array.from(prev), dot = (a, c) => a.reduce((s, v, i) => s + v * c[i], 0);
	let q = mul(x), e = g.map((v, i) => v - q[i]), p = Float64Array.from(e), ee = dot(e, e);
	for (let k = 0; k < 900 && ee > 1e-3; k++) {
		q = mul(p); const a = ee / dot(p, q);
		for (let i = 0; i < x.length; i++) { x[i] += a * p[i]; e[i] -= a * q[i]; }
		const e2 = dot(e, e), beta = e2 / ee; ee = e2;
		for (let i = 0; i < p.length; i++) p[i] = e[i] + beta * p[i];
	}
	if (!loop) for (const o of [0, n]) for (let i = 0; i < n; i++) x[o + i] *= Math.min(1, i / 4, (n - 1 - i) / 4);
	else { x[n - 1] = x[0]; x[2 * n - 1] = x[n]; }
	return x;
}
const sampled = (x, o, n) => (t) => { const f = Math.max(0, Math.min(n - 1, t * 30)), i = Math.min(n - 2, Math.floor(f)); return x[o + i] + (x[o + i + 1] - x[o + i]) * (f - i); };
const ship = process.argv.includes('--ship'), casts = process.argv.slice(2).filter((a) => a === 'mg' || a === 'fg');
for (const cast of casts.length ? casts : ['mg', 'fg']) {
	const D = dirOf(cast), json = JSON.parse(fs.readFileSync(path.join(D, 'rig.json'), 'utf8')), atlas = fs.readFileSync(path.join(D, 'monkey.atlas'), 'utf8');
	const s = new Stage(json, atlas, cast, JSON.parse(fs.readFileSync(path.join(D, 'rig_meta.json'), 'utf8')));
	const A = {}, notes = [];
	for (const [name, spec] of Object.entries(acts(s, cast, LAUGH))) {
		if (spec.flutter) {
			const { ts, b } = flutter(s.rest, cast === 'mg');
			A[name] = { bones: Object.fromEntries(Object.entries(b).map(([n, tl]) => [n, Object.fromEntries(Object.entries(tl).map(([k, v]) => [k, keysOf(ts, v, k.startsWith('scale') ? 0.0008 : 0.05, true)]))])) };
			continue;
		}
		let r = s.clip(spec), sum = null, arm = null;
		for (let k = 0; k < 7; k++) {
			const n = k < 4 && overBoard(json, atlas, name, r.anim, r.duration, cast === 'mg'), d = overEdge(json, atlas, name, r.anim, r.duration);
			if (!n && !d) break;
			if (n) { const was = sum; sum = was ? (t) => was(t) + n(t) : n; }
			if (d) arm = tuckIn(s, r, d, arm, LOOPS.includes(name));
			const m = arm && arm.length / 2;
			r = s.clip({ ...spec, nudge: sum, tuck: arm && { Ru: sampled(arm, 0, m), Rf: sampled(arm, m, m) } });
		}
		if (arm) notes.push(`${name} arm in ${Math.max(...arm.map(Math.abs)).toFixed(0)}°`);
		A[name] = r.anim;
		if (r.drop > 9) notes.push(`${name} hips held down ${r.drop.toFixed(0)}`);
	}
	json.animations = A;
	const text = JSON.stringify(json);
	fs.writeFileSync(path.join(D, 'monkey.json'), text);
	if (ship) {
		const to = path.join(APP, 'static/assets/spines', cast === 'mg' ? 'sushiMaster' : 'sushiApprentice');
		for (const f of ['monkey.json', 'monkey.atlas', 'monkey.png']) fs.copyFileSync(path.join(D, f), path.join(to, f));
	}
	console.log(cast, Object.keys(A).length, 'clips', (text.length / 1024).toFixed(0), 'KB', ship ? '(shipped)' : '', notes.length ? '| ' + notes.join(', ') : '');
}
