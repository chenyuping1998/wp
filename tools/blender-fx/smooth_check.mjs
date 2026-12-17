// Smoothness check (and fix) for a mascot's Spine animations, with spine-core 4.2.
//
//   node tools/blender-fx/smooth_check.mjs <skeleton.json>                 report only
//   node tools/blender-fx/smooth_check.mjs <skeleton.json> --fix [keep]    smooth the offending channels in place
//
// Sampled at 120 fps in world space (what the eye sees), per animation and bone:
//   jolt   the largest change of angular speed between two frames (deg/s per frame): a hitch, a corner in the curve
//   seam   for loops, how far the last frame's pose and speed are from the first's (a pop at the wrap)
// --fix rewrites only the rotate channels of bones over the jolt limit: the channel is resampled at 30 fps from the
// current motion and passed through a light Gaussian (sigma 1.2 frames; loops wrap, one-shots keep their first
// and last frame) so corners round off but the poses and timing stay. Run after overlap_pass.mjs.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);
const [, , skPath, flag, keepArg, onlyFlag, onlyArg] = process.argv;
// --fix <keep> --only a,b: smooth just these animations (moves added after the last full pass)
const ONLY = onlyFlag === '--only' ? new Set((onlyArg ?? '').split(',').filter(Boolean)) : null;
const FIX = flag === '--fix';
const json = JSON.parse(fs.readFileSync(skPath, 'utf8'));
const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
const BONES = ['hip', 'belly', 'chest', 'neck', 'head', 'upperArmL', 'foreArmL', 'handL', 'upperArmR', 'foreArmR', 'handR', 'thighL', 'shinL', 'thighR', 'shinR'];
const JOLT_LIMIT = 260;           // deg/s change within one 1/120 s frame
const JITTER = new Set(['shock', 'jolt']);   // deliberately shaking (an electric buzz): reported, never smoothed
const nothing = () => null;
const loader = { newRegionAttachment: nothing, newMeshAttachment: nothing, newBoundingBoxAttachment: nothing, newPathAttachment: nothing, newPointAttachment: nothing, newClippingAttachment: nothing };
const data = new spine.SkeletonJson(loader).readSkeletonData(json);
const sk = new spine.Skeleton(data);
const FPS = 120;

function sample(anim, loop) {
	const n = Math.max(2, Math.round(anim.duration * FPS)), out = BONES.map(() => []), local = BONES.map(() => []);
	for (let i = 0; i <= n; i++) {
		const t = (i / n) * anim.duration;
		sk.setToSetupPose(); anim.apply(sk, t, t, loop, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.none);
		BONES.forEach((b, k) => { const bone = sk.findBone(b); if (!bone) return; out[k].push((Math.atan2(bone.c, bone.a) * 180) / Math.PI); local[k].push(bone.rotation); });
	}
	return { n, world: out, local };
}
const unwrap = (a) => { const o = [a[0]]; for (let i = 1; i < a.length; i++) { let d = a[i] - a[i - 1]; d = ((d + 540) % 360) - 180; o.push(o[i - 1] + d); } return o; };

const report = [], fixes = {};
for (const anim of data.animations) {
	const name = anim.name;
	if (name === 'bandage_flow' || name.startsWith('flow_') || name.startsWith('face_') || anim.duration <= 0) continue;
	const loop = LOOPS.has(name), s = sample(anim, loop);
	let worst = { jolt: 0, bone: '' }, seam = 0;
	BONES.forEach((b, k) => {
		const a = unwrap(s.world[k]); if (a.length < 4) return;
		const v = a.slice(1).map((x, i) => (x - a[i]) * FPS);
		let jolt = 0; for (let i = 1; i < v.length; i++) jolt = Math.max(jolt, Math.abs(v[i] - v[i - 1]));
		if (jolt > worst.jolt) worst = { jolt, bone: b };
		if (jolt > JOLT_LIMIT && !JITTER.has(name) && (!ONLY || ONLY.has(name))) (fixes[name] ??= []).push(b);
		if (loop) seam = Math.max(seam, Math.abs(a[a.length - 1] - a[0]) * 0 + Math.abs(((a[a.length - 1] - a[0] + 540) % 360) - 180), Math.abs(v[v.length - 1] - v[0]) / 40);
	});
	report.push({ name, jolt: Math.round(worst.jolt), bone: worst.bone, seam: loop ? +seam.toFixed(1) : null });
}
report.sort((a, b) => b.jolt - a.jolt);
console.log('worst hitches (deg/s change per 1/120 s; limit ' + JOLT_LIMIT + '):');
for (const r of report) console.log(`  ${r.name.padEnd(13)} ${String(r.jolt).padStart(5)}  ${r.bone}${r.seam !== null ? `   loop seam ${r.seam}` : ''}`);

if (FIX) {
	if (keepArg && !fs.existsSync(keepArg)) { fs.mkdirSync(path.dirname(keepArg), { recursive: true }); fs.copyFileSync(skPath, keepArg); }
	const setup = Object.fromEntries(json.bones.map((b) => [b.name, b.rotation ?? 0]));
	let changed = 0;
	for (const [name, bones] of Object.entries(fixes)) {
		const anim = data.findAnimation(name), loop = LOOPS.has(name), d = anim.duration, n = Math.max(2, Math.round(d * 30));
		const jb = (json.animations[name].bones ??= {});
		for (const b of new Set(bones)) {
			if (!jb[b]?.rotate) continue;                                    // only channels the animation drives
			const vals = [];
			for (let i = 0; i <= n; i++) {
				const t = (i / n) * d;
				sk.setToSetupPose(); anim.apply(sk, t, t, loop, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn);
				vals.push(sk.findBone(b).rotation - setup[b]);
			}
			const sig = 1.2, R = 3, w = Array.from({ length: 2 * R + 1 }, (_, j) => Math.exp(-((j - R) ** 2) / (2 * sig * sig))), ws = w.reduce((x, y) => x + y);
			const sm = vals.map((_, i) => {
				if (!loop && (i === 0 || i === n)) return vals[i];
				let acc = 0;
				for (let j = -R; j <= R; j++) { let k = i + j; if (loop) k = ((k % n) + n) % n; else k = Math.max(0, Math.min(n, k)); acc += vals[k] * w[j + R]; }
				return acc / ws;
			});
			jb[b].rotate = sm.map((v, i) => (i === 0 ? { value: +v.toFixed(2) } : { time: +((i / n) * d).toFixed(4), value: +v.toFixed(2) }));
			changed++;
		}
	}
	fs.writeFileSync(skPath, JSON.stringify(json));
	console.log(`smoothed ${changed} channels in ${Object.keys(fixes).length} animations`);
}
