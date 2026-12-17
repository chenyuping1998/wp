// Follow-through and overlapping action for a front-facing mascot (the review note "keyframe transitions ...
// require secondary motion"). The head lags the chest, the hands lag the forearms: when the body turns they trail,
// when it stops they overshoot and settle. Baked into each animation's keys (a damped spring driven by how the
// parent actually moves in that animation, sampled with spine-core 4.2), so the game runs no physics.
//
//   node tools/blender-fx/overlap_pass.mjs <skeleton.json> <keep.json> [--fresh]
//
// keep.json: the untouched copy, made on the first run (or refreshed with --fresh after the body motion changed,
// e.g. after amplify_acting.py). Every run starts from it, so re-running does not compound.
// Order after a rebuild: install -> amplify_acting.py -> overlap_pass.mjs --fresh -> grade_character.py -> (cloth).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);
const [, , skPath, keepPath, flag, onlyArg] = process.argv;
// --only a,b,c: process just these animations, on the CURRENT skeleton (moves added after the last full pass)
const ONLY = flag === '--only' ? new Set((onlyArg ?? '').split(',').filter(Boolean)) : null;
if (!ONLY && (flag === '--fresh' || !fs.existsSync(keepPath))) { fs.mkdirSync(path.dirname(keepPath), { recursive: true }); fs.copyFileSync(skPath, keepPath); }
const json = JSON.parse(fs.readFileSync(ONLY ? skPath : keepPath, 'utf8'));
const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
// child, parent it trails, gain (deg of lag per deg/s of parent turn), sway gain (deg per px/s of hip travel), limit, spring Hz, damping
const DRIVERS = [
	{ child: 'head', parent: 'chest', gain: 0.045, sway: 0.01, limit: 7, hz: 3.6, zeta: 0.42 },
	{ child: 'handL', parent: 'foreArmL', gain: 0.03, sway: 0, limit: 10, hz: 4.5, zeta: 0.4 },
	{ child: 'handR', parent: 'foreArmR', gain: 0.03, sway: 0, limit: 10, hz: 4.5, zeta: 0.4 },
];
const nothing = () => null;
const loader = { newRegionAttachment: nothing, newMeshAttachment: nothing, newBoundingBoxAttachment: nothing, newPathAttachment: nothing, newPointAttachment: nothing, newClippingAttachment: nothing };
const data = new spine.SkeletonJson(loader).readSkeletonData(json);
const sk = new spine.Skeleton(data);
const setupRot = Object.fromEntries(json.bones.map((b) => [b.name, b.rotation ?? 0]));
const DT = 1 / 60, KEY = 2;                                   // simulate at 60 fps, key every 2nd step (30 fps)
const report = {};
for (const anim of data.animations) {
	const name = anim.name;
	if (name === 'bandage_flow' || name.startsWith('flow_') || name.startsWith('face_')) continue;
	if (ONLY && !ONLY.has(name)) continue;
	const loop = LOOPS.has(name), d = anim.duration;
	if (d <= 0) continue;
	const cycles = loop ? 3 : 1, steps = Math.round((d * cycles) / DT);
	const st = DRIVERS.map(() => ({ off: 0, vel: 0, prevAng: null, prevHip: null, out: [] }));
	const peak = {};
	for (let i = 0; i <= steps; i++) {
		const t = i * DT, local = loop ? t % d : Math.min(t, d);
		sk.setToSetupPose();
		anim.apply(sk, local, local, loop, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn);
		sk.updateWorldTransform(spine.Physics.none);
		const hip = sk.findBone('hip').worldX;
		DRIVERS.forEach((dr, k) => {
			const s = st[k], p = sk.findBone(dr.parent), c = sk.findBone(dr.child);
			if (!p || !c) return;
			const ang = (Math.atan2(p.c, p.a) * 180) / Math.PI;
			let w = 0, hv = 0;
			if (s.prevAng !== null) { let da = ang - s.prevAng; da = ((da + 540) % 360) - 180; w = da / DT; hv = (hip - s.prevHip) / DT; }
			s.prevAng = ang; s.prevHip = hip;
			const target = Math.max(-dr.limit, Math.min(dr.limit, -dr.gain * w - dr.sway * hv));
			const om = 2 * Math.PI * dr.hz;
			s.vel += (om * om * (target - s.off) - 2 * dr.zeta * om * s.vel) * DT; s.off += s.vel * DT;
			s.off = Math.max(-dr.limit * 1.3, Math.min(dr.limit * 1.3, s.off));
			if (i % KEY === 0) s.out.push({ t, value: c.rotation - setupRot[dr.child] + s.off });
			if (!loop || t >= d * (cycles - 1)) peak[dr.child] = Math.max(peak[dr.child] ?? 0, Math.abs(s.off));
		});
	}
	const jAnim = json.animations[name]; jAnim.bones ??= {};
	DRIVERS.forEach((dr, k) => {
		let keys = st[k].out;
		if (!keys.length) return;
		if (loop) {                                                      // the last cycle, its tail eased into its head
			keys = keys.filter((x) => x.t >= d * (cycles - 1) - 1e-6).map((x) => ({ t: x.t - d * (cycles - 1), value: x.value }));
			const n = keys.length, SEAM = Math.min(6, n - 1);
			for (let j = 0; j < SEAM; j++) { const a = (j + 1) / (SEAM + 1), idx = n - SEAM - 1 + j; keys[idx].value = keys[idx].value * (1 - a) + keys[0].value * a; }
			keys[n - 1].value = keys[0].value;
		}
		jAnim.bones[dr.child] ??= {};
		jAnim.bones[dr.child].rotate = keys.map((x, j) => (j === 0 && x.t < 1e-6 ? { value: +x.value.toFixed(2) } : { time: +x.t.toFixed(4), value: +x.value.toFixed(2) }));
	});
	report[name] = `${(peak.head ?? 0).toFixed(1)}/${Math.max(peak.handL ?? 0, peak.handR ?? 0).toFixed(1)}`;
}
fs.writeFileSync(skPath, JSON.stringify(json));
console.log('overlap baked (peak lag deg, head/hand):', JSON.stringify(report));
