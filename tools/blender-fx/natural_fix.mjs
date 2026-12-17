// Fixes what audit_natural.mjs measures, in the FINAL skeleton json (run audit_rig.mjs afterwards: it must stay 0).
//   node tools/blender-fx/natural_fix.mjs <skeleton.json> [--keep backup.json] [--only a,b]
// Every channel it touches is re-baked as one key per frame (30 fps), evaluated on spine-core 4.2:
//   snap   a joint can no longer turn faster than a body can: upper arm 24, forearm 28, hand 30, collar 10, head 12
//          deg per frame. Clamped forward from the start and backward from the end, so a move still starts and ends
//          exactly where it did (the drawn pose) — it just takes the frames a real swing needs.
//   twin   when both arms make the same move in the same frame, the right arm follows 2 frames later and 6 % smaller
//          (a person never moves both arms as one piece). Loops wrap the delay.
//   lead   a forearm or hand that turned before its upper arm is pushed back by the frames it led (max 3).
//   stiff  big arm swings with a frozen torso: the chest answers with a small counter-lean (k = 0.04 of the
//          arms' asymmetric swing, capped 4.5 deg, 2 frames late) and the belly half of it, 1 frame late.
//   lift   the pelvis may not rise above standing height while both feet are down (the legs are drawn straight).
// IK-driven arms (an arm IK mix > 0 in that animation) keep their arm channels; only the torso is added.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);
const argv = process.argv.slice(2), opt = (n) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : null; };
const skPath = argv[0], keep = opt('--keep'), only = opt('--only') ? new Set(opt('--only').split(',')) : null;
const json = JSON.parse(fs.readFileSync(skPath, 'utf8'));
if (keep) fs.writeFileSync(keep, JSON.stringify(json));
const atlas = new spine.TextureAtlas(fs.readFileSync(skPath.replace(/\.json$/, '.atlas'), 'utf8'));
const load = () => new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(JSON.stringify(json)));
const data = load(), sk = new spine.Skeleton(data);
const FPS = 30;
const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
const SHAKY = /^(shock|jolt|jazzHands|startle|airGuitar|drumroll|sneeze|nodOff|runInPlace|shimmy|bellyLaugh|fanSelf|fingerWag|rubHands|robot)$/;
const VMAX = { upperArmL: 24, upperArmR: 24, foreArmL: 28, foreArmR: 28, handL: 30, handR: 30, clavL: 10, clavR: 10, head: 12 };
const norm = (a) => ((a + 540) % 360) - 180;
const r2 = (v) => Math.round(v * 100) / 100;
const rest = {}; sk.setToSetupPose(); sk.updateWorldTransform(spine.Physics.none);
for (const b of sk.bones) rest[b.data.name] = { r: b.rotation, x: b.x, y: b.y, ar: b.arotation };

function sample(anim) {
	const n = Math.max(2, Math.round(anim.duration * FPS)), rows = [];
	for (let i = 0; i <= n; i++) {
		const t = (i / n) * anim.duration;
		sk.setToSetupPose(); anim.apply(sk, t, t, LOOPS.has(anim.name), [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn);
		const loc = {}; for (const b of sk.bones) loc[b.data.name] = { r: norm(b.rotation - rest[b.data.name].r), x: b.x - rest[b.data.name].x, y: b.y - rest[b.data.name].y };
		sk.updateWorldTransform(spine.Physics.none);
		const app = {}; for (const b of sk.bones) app[b.data.name] = norm(b.arotation - rest[b.data.name].ar);
		const world = {}; for (const b of sk.bones) world[b.data.name] = (Math.atan2(b.c, b.a) * 180) / Math.PI;
		const foot = {}; for (const s of ['L', 'R']) { const f = sk.findBone('foot' + s); if (f) foot[s] = f.worldY; }
		rows.push({ t, loc, app, foot, world });
	}
	return { n, rows };
}
const range = (a) => Math.max(...a) - Math.min(...a);
function corr(a, b, lag = 0) {
	const xs = [], ys = [];
	for (let i = 0; i < a.length; i++) { const j = i + lag; if (j >= 0 && j < b.length) { xs.push(a[i]); ys.push(b[j]); } }
	const mx = xs.reduce((s, v) => s + v, 0) / xs.length, my = ys.reduce((s, v) => s + v, 0) / ys.length;
	let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < xs.length; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; }
	return sxx && syy ? sxy / Math.sqrt(sxx * syy) : 0;
}
const vel = (a) => a.map((v, i) => (i ? a[i] - a[i - 1] : 0));
const bestLag = (a, b) => { let best = 0, bc = -2; for (let l = -6; l <= 6; l++) { const c = corr(a, b, l); if (c > bc + 1e-6) { bc = c; best = l; } } return { lag: best, c: bc }; };
const delay = (vals, k, loop, scale = 1) => vals.map((_, i) => { let j = i - k; if (loop) j = ((j % (vals.length - 1)) + (vals.length - 1)) % (vals.length - 1); else j = Math.max(0, j); return vals[j] * scale; });
function clampVel(vals, vmax) {
	const f = vals.slice();
	for (let i = 1; i < f.length; i++) f[i] = f[i - 1] + Math.max(-vmax, Math.min(vmax, vals[i] - f[i - 1]));
	const b = f.slice(); b[b.length - 1] = vals[vals.length - 1];
	for (let i = b.length - 2; i >= 0; i--) b[i] = b[i + 1] + Math.max(-vmax, Math.min(vmax, f[i] - b[i + 1]));
	b[0] = vals[0];
	return b;
}
const writeRotate = (an, bone, vals, n, D) => { const bones = (json.animations[an].bones ??= {}); (bones[bone] ??= {}).rotate = vals.map((v, i) => ({ time: Math.round((i / n) * D * 1e5) / 1e5, value: r2(v) })); };
const writeY = (an, bone, vals, n, D) => {
	const bt = (json.animations[an].bones ??= {})[bone] ??= {};
	const xs = bt.translate ? null : true; delete bt.translatey;
	if (bt.translate) { bt.translate = vals.map((v, i) => ({ time: Math.round((i / n) * D * 1e5) / 1e5, x: r2(v.x), y: r2(v.y) })); }
	else bt.translatey = vals.map((v, i) => ({ time: Math.round((i / n) * D * 1e5) / 1e5, value: r2(v.y) }));
	return xs;
};

const log = [];
for (const anim of data.animations) {
	const name = anim.name;
	if (name.startsWith('flow_') || name.startsWith('face_') || name === 'bandage_flow' || !anim.duration) continue;
	if (only && !only.has(name)) continue;
	const loop = LOOPS.has(name), { n, rows } = sample(anim), D = anim.duration, done = [];
	const ikMix = (s) => { const t = json.animations[name].ik?.[`arm-${s.toLowerCase()}`]; return t ? Math.max(...t.map((k) => k.mix ?? 1)) : 0; };
	const fk = { L: ikMix('L') < 0.01, R: ikMix('R') < 0.01 };
	const has = (b) => !!sk.findBone(b);
	const series = {}; const get = (b) => (series[b] ??= rows.map((r) => r.loc[b].r));
	const touched = new Set();
	// twin
	const uL = rows.map((r) => r.app.upperArmL), uR = rows.map((r) => r.app.upperArmR);
	const lag0 = bestLag(uL, uR.map((v) => -v)).lag === 0 || bestLag(uL, uR).lag === 0;
	if (fk.R && lag0 && range(uL) > 20 && range(uR) > 20 && Math.max(corr(uL, uR.map((v) => -v)), corr(uL, uR)) > 0.97) {
		for (const b of ['clavR', 'upperArmR', 'foreArmR', 'handR']) if (has(b)) { series[b] = delay(get(b), 2, loop, b === 'clavR' ? 1 : 0.94); touched.add(b); }
		done.push('twin');
	}
	// lead
	for (const s of ['L', 'R']) {
		if (!fk[s]) continue;
		const u = rows.map((r) => r.app['upperArm' + s]); if (range(u) < 20) continue;
		for (const part of ['foreArm', 'hand']) {
			const b = part + s, x = rows.map((r) => r.app[b]); if (range(x) < 10) continue;
			const { lag, c } = bestLag(vel(u), vel(x));
			if (Math.abs(c) > 0.5 && lag < 0) { series[b] = delay(get(b), Math.min(3, -lag), loop); touched.add(b); done.push(`lead${s}_${part}`); }
		}
	}
	// snap: clamp each arm bone's WORLD turn per frame, top-down (a child inherits its parent's turn, so local
	// clamps alone still add up to a whip at the hand). The change in world angle goes back into the bone's local key.
	if (!SHAKY.test(name)) {
		for (const s of ['L', 'R']) {
			if (!fk[s]) continue;
			let carry = rows.map(() => 0);
			for (const [part, vmax] of [['upperArm', 26], ['foreArm', 38], ['hand', 44]]) {
				const b = part + s; if (!has(b)) continue;
				const w = rows.map((r, i) => r.world[b] + carry[i]);
				const unwrapped = [w[0]]; for (let i = 1; i < w.length; i++) unwrapped.push(unwrapped[i - 1] + norm(w[i] - w[i - 1]));
				if (Math.max(...vel(unwrapped).map(Math.abs)) <= vmax) continue;
				const cl = clampVel(unwrapped, vmax), d = cl.map((v, i) => v - unwrapped[i]);
				series[b] = (series[b] ?? get(b)).map((v, i) => v + d[i]); touched.add(b); done.push(`snap:${b}`);
				carry = carry.map((c, i) => c + d[i]);
			}
		}
		for (const b of ['head', 'clavL', 'clavR']) {
			if (!has(b) || (b !== 'head' && !fk[b.slice(-1)])) continue;
			const v = get(b); if (Math.max(...vel(v).map(Math.abs)) > VMAX[b]) { series[b] = clampVel(v, VMAX[b]); touched.add(b); done.push(`snap:${b}`); }
		}
	}
	// stiff torso
	const torso = Math.max(range(rows.map((r) => r.app.chest)), range(rows.map((r) => r.app.belly)));
	if (range(uL.map((v, i) => v + uR[i])) > 50 && torso < 1.2 && has('chest') && has('belly')) {
		const asym = rows.map((r) => r.app.upperArmL + r.app.upperArmR);
		const base = asym[0];
		const lean = asym.map((v) => Math.max(-4.5, Math.min(4.5, 0.04 * (v - base))));
		const c = delay(lean, 2, loop), bl = delay(lean, 1, loop, 0.5);
		series.chest = get('chest').map((v, i) => v + c[i]); series.belly = get('belly').map((v, i) => v + bl[i]);
		touched.add('chest'); touched.add('belly'); done.push('stiff');
	}
	for (const b of touched) writeRotate(name, b, series[b], n, D);
	// lift
	if (has('hip') && rows[0].foot.L !== undefined) {
		const restFoot = { L: Math.min(...rows.map((r) => r.foot.L)), R: Math.min(...rows.map((r) => r.foot.R)) };
		const hy = rows.map((r) => ({ x: r.loc.hip.x, y: r.loc.hip.y }));
		const down = rows.map((r) => r.foot.L <= restFoot.L + 1.5 && r.foot.R <= restFoot.R + 1.5);
		if (hy.some((v, i) => down[i] && v.y > 3)) {
			const fixed = hy.map((v, i) => ({ x: v.x, y: down[i] ? Math.min(v.y, 1) : v.y }));
			// smooth the clamp edge over 2 frames
			const sm = fixed.map((v, i) => ({ x: v.x, y: (fixed[Math.max(0, i - 1)].y + 2 * v.y + fixed[Math.min(fixed.length - 1, i + 1)].y) / 4 }));
			sm[0] = fixed[0]; sm[sm.length - 1] = fixed[fixed.length - 1];
			writeY(name, 'hip', sm, n, D); done.push('lift');
		}
	}
	if (done.length) log.push(`${name.padEnd(13)} ${done.join(' ')}`);
}
fs.writeFileSync(skPath, JSON.stringify(json));
console.log(log.join('\n'));
console.log(`fixed ${log.length} animations`);
