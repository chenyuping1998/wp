// Does each move of a front-facing mascot read as a body, not a puppet? (2026-11-15, user: 骨骼都必須自然)
// Complements audit_rig.mjs (tearing / joint ranges). Samples every animation of the FINAL skeleton on spine-core 4.2
// at 30 fps and measures:
//   slide     a planted foot (at its lowest) drifting sideways              > 4 px
//   lift      the pelvis above standing height while both feet are down     > 3 px   (legs drawn straight: feet pop)
//   twin      both arms making the same big move in the same frame          corr > 0.97 at lag 0, both > 20 deg
//   lead      the forearm or hand turning BEFORE the upper arm drives it    peak lag < 0 frames, upper arm > 20 deg
//   stiff     arms swing big while the chest and belly do not answer        arms > 50 deg, torso < 1.2 deg
//   snap      a bone turning faster than 28 deg in one frame (shock / jolt / jazzHands-type shakes are allowed)
//   dead      every bone frozen for more than 0.6 s inside a one-shot (a pro hold keeps a breath going)
//   node tools/blender-fx/audit_natural.mjs <skeleton.json> [--json out.json]
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);
const skPath = process.argv[2], jsonOut = process.argv.includes('--json') ? process.argv[process.argv.indexOf('--json') + 1] : null;
const atlas = new spine.TextureAtlas(fs.readFileSync(skPath.replace(/\.json$/, '.atlas'), 'utf8'));
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(skPath, 'utf8')));
const sk = new spine.Skeleton(data);
const FPS = 30;
const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
const SHAKY = /^(shock|jolt|jazzHands|startle|airGuitar|drumroll|sneeze|nodOff|runInPlace|shimmy|bellyLaugh|fanSelf|fingerWag|rubHands|robot)$/;
const norm = (a) => ((a + 540) % 360) - 180;
const ang = (b) => (Math.atan2(b.c, b.a) * 180) / Math.PI;
const BONES = ['hip', 'belly', 'chest', 'neck', 'head', 'clavL', 'clavR', 'upperArmL', 'upperArmR', 'foreArmL', 'foreArmR', 'handL', 'handR', 'thighL', 'thighR', 'footL', 'footR'].filter((n) => sk.findBone(n));

sk.setToSetupPose(); sk.updateWorldTransform(spine.Physics.none);
const rest = {}; for (const n of BONES) { const b = sk.findBone(n); rest[n] = { x: b.worldX, y: b.worldY, r: ang(b) }; }
const relRest = (c, p) => norm(rest[c].r - rest[p].r);

function sample(anim) {
	const n = Math.max(2, Math.round(anim.duration * FPS)), rows = [];
	for (let i = 0; i <= n; i++) {
		const t = (i / n) * anim.duration;
		sk.setToSetupPose(); anim.apply(sk, t, t, LOOPS.has(anim.name), [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.none);
		const r = {}; for (const b of BONES) { const o = sk.findBone(b); r[b] = { x: o.worldX, y: o.worldY, r: ang(o) }; }
		rows.push(r);
	}
	return rows;
}
const local = (rows, c, p) => rows.map((r) => norm(norm(r[c].r - r[p].r) - relRest(c, p)));
const range = (a) => Math.max(...a) - Math.min(...a);
function corr(a, b, lag) {
	const xs = [], ys = [];
	for (let i = 0; i < a.length; i++) { const j = i + lag; if (j >= 0 && j < b.length) { xs.push(a[i]); ys.push(b[j]); } }
	const mx = xs.reduce((s, v) => s + v, 0) / xs.length, my = ys.reduce((s, v) => s + v, 0) / ys.length;
	let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < xs.length; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; }
	return sxx && syy ? sxy / Math.sqrt(sxx * syy) : 0;
}
const bestLag = (a, b, max = 6) => { let best = 0, bc = -2; for (let l = -max; l <= max; l++) { const c = corr(a, b, l); if (c > bc + 1e-6) { bc = c; best = l; } } return { lag: best, c: bc }; };
const vel = (a) => a.map((v, i) => (i ? a[i] - a[i - 1] : 0));

const report = [];
for (const anim of data.animations) {
	if (anim.name.startsWith('flow_') || anim.name.startsWith('face_') || anim.name === 'bandage_flow' || !anim.duration) continue;
	const rows = sample(anim), issues = {};
	// slide + lift
	for (const s of ['L', 'R']) {
		const f = 'foot' + s; if (!rest[f]) continue;
		// drift within each unbroken stretch on the floor (a step to a new spot is not a slide)
		let worst = 0, run = [];
		for (const r of [...rows, null]) {
			if (r && r[f].y <= rest[f].y + 1.5) { run.push(r[f].x); continue; }
			if (run.length > 2) worst = Math.max(worst, range(run));
			run = [];
		}
		if (worst > 4) issues['slide' + s] = +worst.toFixed(1);
	}
	if (rest.footL && rest.footR) {
		let lift = 0;
		for (const r of rows) if (r.footL.y <= rest.footL.y + 1.5 && r.footR.y <= rest.footR.y + 1.5) lift = Math.max(lift, r.hip.y - rest.hip.y);
		if (lift > 3) issues.lift = +lift.toFixed(1);
	}
	// arms
	const uL = local(rows, 'upperArmL', 'clavL'), uR = local(rows, 'upperArmR', 'clavR');
	if (range(uL) > 20 && range(uR) > 20) {
		const mir = uR.map((v) => -v), c = Math.max(corr(uL, mir, 0), corr(uL, uR, 0));
		const lagM = bestLag(uL, mir).lag, lagS = bestLag(uL, uR).lag;
		if (c > 0.97 && (lagM === 0 || lagS === 0)) issues.twin = +c.toFixed(3);
	}
	for (const s of ['L', 'R']) {
		const u = local(rows, 'upperArm' + s, 'clav' + s); if (range(u) < 20) continue;
		const f = local(rows, 'foreArm' + s, 'upperArm' + s), h = local(rows, 'hand' + s, 'foreArm' + s);
		for (const [nm, x] of [['fore', f], ['hand', h]]) {
			if (range(x) < 10) continue;
			const { lag, c } = bestLag(vel(u), vel(x));
			if (Math.abs(c) > 0.5 && lag < 0) issues[`lead${s}_${nm}`] = lag;
		}
	}
	// only an ASYMMETRIC swing needs the torso to answer (both arms up together keep an upright body)
	const armSwing = range(uL.map((v, i) => v + uR[i]));
	const torso = Math.max(range(local(rows, 'chest', 'belly')), range(local(rows, 'belly', 'hip')));
	if (armSwing > 50 && torso < 1.2) issues.stiff = { arms: +armSwing.toFixed(0), torso: +torso.toFixed(1) };
	// snaps
	if (!SHAKY.test(anim.name)) {
		let worst = 0, at = '';
		// world turn per frame a body can make: upper arm 28, forearm 40, hand 46, anything else 28
		const LIM = (b) => (b.startsWith('foreArm') ? 40 : b.startsWith('hand') ? 46 : 28);
		for (const b of BONES) { const v = vel(rows.map((r) => r[b].r)).map((x) => Math.abs(norm(x))); const m = Math.max(...v) - LIM(b); if (m > worst) { worst = m; at = `${b} ${Math.max(...v).toFixed(0)}`; } }
		if (worst > 0) issues.snap = `${at}°/f`;
	}
	// dead holds (one-shots only, not the first/last 0.2 s)
	if (!LOOPS.has(anim.name)) {
		let run = 0, longest = 0;
		for (let i = 1; i < rows.length; i++) {
			const still = BONES.every((b) => Math.abs(norm(rows[i][b].r - rows[i - 1][b].r)) < 0.04 && Math.abs(rows[i][b].y - rows[i - 1][b].y) < 0.05);
			const inner = i / FPS > 0.2 && i / FPS < anim.duration - 0.2;
			run = still && inner ? run + 1 : 0; longest = Math.max(longest, run);
		}
		if (longest / FPS > 0.6) issues.dead = +(longest / FPS).toFixed(2);
	}
	report.push({ name: anim.name, issues });
}
const bad = report.filter((r) => Object.keys(r.issues).length);
const tally = {}; for (const r of bad) for (const k of Object.keys(r.issues)) { const kk = k.replace(/[LR](_\w+)?$/, ''); tally[kk] = (tally[kk] || 0) + 1; }
console.log(`${report.length} animations, ${bad.length} with notes  ${JSON.stringify(tally)}`);
for (const r of bad) console.log(`  ${r.name.padEnd(13)} ${Object.entries(r.issues).map(([k, v]) => `${k}=${typeof v === 'object' ? JSON.stringify(v) : v}`).join('  ')}`);
if (jsonOut) fs.writeFileSync(jsonOut, JSON.stringify(report, null, 1));
