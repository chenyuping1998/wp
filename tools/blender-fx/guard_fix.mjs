// Make every animation of a front-facing mascot clean: no visible mesh tearing, joints in range. Run after
// audit_rig.mjs reports problems (it re-measures everything itself).
//
//   node tools/blender-fx/guard_fix.mjs <skeleton.json> [--elbow 110] [--keep backup.json]
//
// For each failing animation the channels that cause the problem are scaled down together, 100 % -> 50 % in 5 %
// steps, re-measuring after each step, and left at the LARGEST scale that passes (the move keeps as much of its
// force as the mesh allows). Culprits, from where the flipped triangles are and which limit is broken:
//   elbow too deep / arm mesh flips    that side's foreArm (and upperArm) rotation; ik-hand target offsets if IK
//   neck flips near a clavicle         both clavicles' rotation
//   neck flips near the head           head rotation and translation
//   knee too deep (crouch)             hip / root vertical translation and the foot IK lift
// Limits: elbow --elbow deg (the rig's own mesh limit: Volt folds near 95), knee 45, head vs chest 40, wrist 75,
// twist 30; a flipped triangle counts only where it can be seen (not under a slot drawn later).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);
const argv = process.argv.slice(2), opt = (n, d) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : d; };
const skPath = argv[0], ELBOW = +opt('--elbow', 115), keep = opt('--keep', null);
if (keep && !fs.existsSync(keep)) { fs.mkdirSync(path.dirname(keep), { recursive: true }); fs.copyFileSync(skPath, keep); }
const atlas = new spine.TextureAtlas(fs.readFileSync(skPath.replace(/\.json$/, '.atlas'), 'utf8'));
const json = JSON.parse(fs.readFileSync(skPath, 'utf8'));
const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
const LIMIT = { elbow: ELBOW, knee: 45, head: 40, wrist: 75, twist: 30 };
const norm = (a) => ((a + 540) % 360) - 180;

function load() {
	const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(json);
	return { data, sk: new spine.Skeleton(data) };
}
const ang = (b) => (Math.atan2(b.c, b.a) * 180) / Math.PI;

// measure one animation: visible flips (with the nearest bone of each) and joint-limit breaks
function measure(name) {
	const { data, sk } = load();
	const rel = (c, p) => norm(ang(sk.findBone(c)) - ang(sk.findBone(p)));
	sk.setToSetupPose(); sk.updateWorldTransform(spine.Physics.none);
	const ref = [];
	for (const slot of sk.slots) {
		const att = slot.getAttachment(); if (!(att instanceof spine.MeshAttachment)) continue;
		const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2);
		const s = [], a = []; for (let k = 0; k < att.triangles.length; k += 3) { const t = att.triangles, A = t[k] * 2, B = t[k + 1] * 2, C = t[k + 2] * 2; const ar = (v[B] - v[A]) * (v[C + 1] - v[A + 1]) - (v[C] - v[A]) * (v[B + 1] - v[A + 1]); s.push(Math.sign(ar)); a.push(Math.abs(ar) / 2); }
		ref.push({ slot: slot.data.name, name: att.name, s, a });
	}
	const J = { elbowL: ['foreArmL', 'upperArmL'], elbowR: ['foreArmR', 'upperArmR'], kneeL: ['shinL', 'thighL'], kneeR: ['shinR', 'thighR'], head: ['head', 'chest'], wristL: ['handL', 'foreArmL'], wristR: ['handR', 'foreArmR'], belly: ['belly', 'hip'], chest: ['chest', 'belly'] };
	const rest = Object.fromEntries(Object.entries(J).map(([j, [c, p]]) => [j, rel(c, p)]));
	const anim = data.findAnimation(name), loop = LOOPS.has(name), n = Math.max(2, Math.round(anim.duration * 30));
	const out = { flips: 0, near: new Set(), broken: new Set() };
	const hidden = (slot, x, y) => {
		const order = sk.drawOrder;
		for (let i = order.indexOf(slot) + 1; i < order.length; i++) {
			const s = order[i], att = s.getAttachment(); if (!(att instanceof spine.MeshAttachment) || s.color.a < 0.05) continue;
			const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(s, 0, att.worldVerticesLength, v, 0, 2); const t = att.triangles;
			for (let k = 0; k < t.length; k += 3) { const ax = v[t[k] * 2], ay = v[t[k] * 2 + 1], bx = v[t[k + 1] * 2], by = v[t[k + 1] * 2 + 1], cx = v[t[k + 2] * 2], cy = v[t[k + 2] * 2 + 1];
				const d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by), d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy), d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay);
				if (!((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0))) return true; }
		}
		return false;
	};
	const nearest = (x, y) => { let best = '', bd = 1e9; for (const b of sk.bones) { const nm = b.data.name; if (!/^(clav|upperArm|foreArm|hand|neck|head|chest)/.test(nm)) continue; const ex = b.worldX + b.a * b.data.length, ey = b.worldY + b.c * b.data.length, dx = ex - b.worldX, dy = ey - b.worldY, L = dx * dx + dy * dy || 1; let u = ((x - b.worldX) * dx + (y - b.worldY) * dy) / L; u = Math.max(0, Math.min(1, u)); const d = Math.hypot(x - b.worldX - u * dx, y - b.worldY - u * dy); if (d < bd) { bd = d; best = nm; } } return best; };
	for (let i = 0; i <= n; i++) {
		const t = (i / n) * anim.duration;
		sk.setToSetupPose(); anim.apply(sk, t, t, loop, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.none);
		let f = 0;
		for (const r of ref) {
			const slot = sk.findSlot(r.slot), att = slot.getAttachment(); if (!att || att.name !== r.name || slot.color.a < 0.05) continue;
			const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2); const T = att.triangles;
			for (let k = 0, q = 0; k < T.length; k += 3, q++) {
				if (r.a[q] < 2) continue;
				const A = T[k] * 2, B = T[k + 1] * 2, C = T[k + 2] * 2, ar = (v[B] - v[A]) * (v[C + 1] - v[A + 1]) - (v[C] - v[A]) * (v[B + 1] - v[A + 1]);
				if (Math.sign(ar) !== r.s[q] && Math.abs(ar) / 2 > 0.5) { const cx = (v[A] + v[B] + v[C]) / 3, cy = (v[A + 1] + v[B + 1] + v[C + 1]) / 3; if (!hidden(slot, cx, cy)) { f++; out.near.add(r.slot + ':' + nearest(cx, cy)); } }
			}
		}
		out.flips = Math.max(out.flips, f);
		const jv = (j) => norm(rel(...J[j]) - rest[j]);
		for (const s of ['L', 'R']) { if (Math.abs(jv('elbow' + s) + rest['elbow' + s] * 0) > LIMIT.elbow) out.broken.add('elbow' + s); if (Math.abs(jv('knee' + s)) > LIMIT.knee) out.broken.add('knee'); if (Math.abs(jv('wrist' + s)) > LIMIT.wrist) out.broken.add('wrist' + s); }
		if (Math.abs(jv('head')) > LIMIT.head) out.broken.add('head');
		if (Math.abs(jv('belly')) > LIMIT.twist || Math.abs(jv('chest')) > LIMIT.twist) out.broken.add('twist');
	}
	return out;
}

// channels to scale for a given problem
function culprits(res) {
	const set = new Set();
	const side = (s) => { set.add('foreArm' + s); set.add('upperArm' + s); set.add('ik-hand-' + s.toLowerCase()); };
	for (const b of res.broken) {
		if (b.startsWith('elbow')) side(b.slice(-1));
		else if (b === 'knee') { set.add('hip'); set.add('root'); set.add('ik-foot-l'); set.add('ik-foot-r'); }
		else if (b.startsWith('wrist')) set.add('hand' + b.slice(-1));
		else if (b === 'head') set.add('head');
		else if (b === 'twist') { set.add('belly'); set.add('chest'); }
	}
	for (const n of res.near) {
		const [slot, bone] = n.split(':');
		// a collar / neck mesh bound to chest + neck + head tears when the head moves against a squashing chest
		if (slot === 'neck') { set.add('head'); set.add('neck'); set.add('chest'); continue; }
		if (/^hand/.test(bone)) { set.add(bone); continue; }          // a tear at the wrist: the hand's own turn (overlap lag + its keys)
		if (/^arm_l/.test(slot)) side('L'); else if (/^arm_r/.test(slot)) side('R');
		else if (/^clav/.test(bone)) { set.add('clavL'); set.add('clavR'); }
		else if (/^(head|neck)/.test(bone)) { set.add('head'); set.add('neck'); }
		else if (/Arm|hand/.test(bone)) side(bone.endsWith('L') ? 'L' : 'R');
		else { set.add('head'); set.add('clavL'); set.add('clavR'); }
	}
	return set;
}
const scaleKeys = (keys, f, fields, about = 0) => { for (const k of keys) { for (const fl of fields) if (fl in k) k[fl] = about + (k[fl] - about) * f; const c = k.curve; if (Array.isArray(c)) for (let ch = 0; ch < c.length / 4; ch++) { c[ch * 4 + 1] = about + (c[ch * 4 + 1] - about) * f; c[ch * 4 + 3] = about + (c[ch * 4 + 3] - about) * f; } } };

const names = Object.keys(json.animations).filter((n) => n !== 'bandage_flow' && !n.startsWith('flow_') && !n.startsWith('face_'));
const log = [];
for (const name of names) {
	let res = measure(name);
	if (!res.flips && !res.broken.size) continue;
	const bones = culprits(res), orig = JSON.parse(JSON.stringify(json.animations[name].bones ?? {}));
	// a two-handed IK move (clap, drumroll, rub...) is scaled on both sides alike, or the hands would no longer meet
	if (orig['ik-hand-l'] && orig['ik-hand-r'] && (bones.has('ik-hand-l') || bones.has('ik-hand-r'))) for (const s of ['L', 'R']) { bones.add('ik-hand-' + s.toLowerCase()); bones.add('foreArm' + s); bones.add('upperArm' + s); }
	let chosen = 1, ok = false;
	for (let f = 0.95; f >= 0.499; f -= 0.05) {
		const bonesNow = JSON.parse(JSON.stringify(orig));
		for (const b of bones) for (const [kind, keys] of Object.entries(bonesNow[b] ?? {})) {
			if (kind === 'rotate') scaleKeys(keys, f, ['value']);
			// (an IK hand brought only DOWN was tried: the forearm then crosses the body and tears elsewhere)
			else if (kind.startsWith('translate')) scaleKeys(keys, f, ['value', 'x', 'y']);
			else if (kind.startsWith('scale')) scaleKeys(keys, f, ['value', 'x', 'y'], 1);      // squash / stretch toward 1
		}
		json.animations[name].bones = bonesNow;
		const r2 = measure(name);
		chosen = f; res = r2;
		if (!r2.flips && !r2.broken.size) { ok = true; break; }
		for (const c of culprits(r2)) bones.add(c);              // a tear that shows up only once the first culprits are eased
	}
	log.push(`${name.padEnd(13)} ${ok ? 'clean' : 'STILL ' + JSON.stringify({ flips: res.flips, broken: [...res.broken] })} at ${(chosen * 100).toFixed(0)}% of [${[...bones].join(', ')}]`);
}
fs.writeFileSync(skPath, JSON.stringify(json));
console.log(log.length ? log.join('\n') : 'all animations already clean');
