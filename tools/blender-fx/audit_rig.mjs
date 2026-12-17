// Full audit of a game's FINAL mascot skeleton (after amplify / overlap / smoothing / cloth): every animation, every
// frame, real attachments from the atlas, on spine-core 4.2 (the game's runtime).
//
//   node tools/blender-fx/audit_rig.mjs <skeleton.json> [--json out.json]
//
// 破圖 (mesh tearing): every triangle of every visible weighted mesh is compared with the drawn pose; a triangle whose
//   winding has flipped is turned inside out on screen (jaggies / holes). Tiny triangles (< 2 px² in the drawn pose)
//   are ignored. Reported: the most flipped triangles in any frame, and the bone nearest them.
// 人體工學 (anatomy), from the bones as the runtime poses them (IK included):
//   elbow          a FRONT-facing rig is a 3D arm projected flat: the elbow may bend either way on screen (arm over the
//                  head vs hand on the belly). What breaks is depth: past 120 deg either way the weighted mesh folds.
//   knee           seen from the front a knee only bends a little sideways: more than 45 deg either way fails
//   head vs chest  within 40 deg;  wrist vs forearm within 75 deg;  belly / chest twist within 30 deg each
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);
const skPath = process.argv[2], jsonOut = process.argv.includes('--json') ? process.argv[process.argv.indexOf('--json') + 1] : null;
const atlasText = fs.readFileSync(skPath.replace(/\.json$/, '.atlas'), 'utf8');
const atlas = new spine.TextureAtlas(atlasText);
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(skPath, 'utf8')));
const sk = new spine.Skeleton(data);
const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
const FPS = 30;
const norm = (a) => ((a + 540) % 360) - 180;
const ang = (b) => (Math.atan2(b.c, b.a) * 180) / Math.PI;
const rel = (child, parent) => norm(ang(sk.findBone(child)) - ang(sk.findBone(parent)));

// ---- the drawn pose: triangle windings and the joint angles everything is measured from
sk.setToSetupPose(); sk.updateWorldTransform(spine.Physics.none);
const meshes = [];
for (const slot of sk.slots) {
	const att = slot.getAttachment();
	if (!(att instanceof spine.MeshAttachment)) continue;
	const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2);
	const tris = att.triangles, sign = [], area = [];
	for (let i = 0; i < tris.length; i += 3) {
		const a = tris[i] * 2, b = tris[i + 1] * 2, c = tris[i + 2] * 2;
		const ar = ((v[b] - v[a]) * (v[c + 1] - v[a + 1]) - (v[c] - v[a]) * (v[b + 1] - v[a + 1])) / 2;
		sign.push(Math.sign(ar)); area.push(Math.abs(ar));
	}
	meshes.push({ slot: slot.data.name, name: att.name, sign, area });
}
const JOINTS = { elbowL: ['foreArmL', 'upperArmL'], elbowR: ['foreArmR', 'upperArmR'], kneeL: ['shinL', 'thighL'], kneeR: ['shinR', 'thighR'],
	head: ['head', 'chest'], wristL: ['handL', 'foreArmL'], wristR: ['handR', 'foreArmR'], belly: ['belly', 'hip'], chest: ['chest', 'belly'] };
const rest = Object.fromEntries(Object.entries(JOINTS).map(([j, [c, p]]) => [j, sk.findBone(c) && sk.findBone(p) ? rel(c, p) : null]));

// is a point covered by any mesh drawn after `slot` (later in the draw order)?
const covered = [];
function hidden(slot, x, y) {
	const order = sk.drawOrder, from = order.indexOf(slot) + 1;
	for (let i = from; i < order.length; i++) {
		const s = order[i], att = s.getAttachment();
		if (!(att instanceof spine.MeshAttachment) || s.color.a < 0.05) continue;
		const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(s, 0, att.worldVerticesLength, v, 0, 2);
		const t = att.triangles;
		for (let k = 0; k < t.length; k += 3) {
			const ax = v[t[k] * 2], ay = v[t[k] * 2 + 1], bx = v[t[k + 1] * 2], by = v[t[k + 1] * 2 + 1], cx = v[t[k + 2] * 2], cy = v[t[k + 2] * 2 + 1];
			const d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by), d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy), d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay);
			if (!((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0))) return true;
		}
	}
	return false;
}

// ---- sample everything
const anims = data.animations.filter((a) => a.name !== 'bandage_flow' && !a.name.startsWith('flow_') && !a.name.startsWith('face_') && a.duration > 0);
const samples = {};
for (const anim of anims) {
	const loop = LOOPS.has(anim.name), n = Math.max(2, Math.round(anim.duration * FPS)), rows = [];
	for (let i = 0; i <= n; i++) {
		const t = (i / n) * anim.duration;
		sk.setToSetupPose(); anim.apply(sk, t, t, loop, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.none);
		const joints = Object.fromEntries(Object.keys(JOINTS).map((j) => [j, rest[j] === null ? 0 : norm(rel(...JOINTS[j]) - rest[j])]));
		let flips = 0, worstSlot = '';
		for (const m of meshes) {
			const slot = sk.findSlot(m.slot), att = slot.getAttachment();
			if (!att || att.name !== m.name || slot.color.a < 0.05) continue;
			const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2);
			const tris = att.triangles; let f = 0;
			for (let k = 0, q = 0; k < tris.length; k += 3, q++) {
				if (m.area[q] < 2) continue;
				const a = tris[k] * 2, b = tris[k + 1] * 2, c = tris[k + 2] * 2;
				const ar = (v[b] - v[a]) * (v[c + 1] - v[a + 1]) - (v[c] - v[a]) * (v[b + 1] - v[a + 1]);
				if (Math.sign(ar) !== m.sign[q] && Math.abs(ar) / 2 > 0.5 && !hidden(slot, (v[a] + v[b] + v[c]) / 3, (v[a + 1] + v[b + 1] + v[c + 1]) / 3)) f++;
			}
			if (f > flips) { flips = f; worstSlot = m.slot; }
		}
		rows.push({ t, joints, flips, worstSlot });
	}
	samples[anim.name] = rows;
}
// ---- which way each elbow / knee bends: the sign its moves mostly use
const bendSign = {};
for (const j of ['elbowL', 'elbowR', 'kneeL', 'kneeR']) {
	let pos = 0, neg = 0;
	for (const rows of Object.values(samples)) for (const r of rows) { if (r.joints[j] > 6) pos += r.joints[j]; else if (r.joints[j] < -6) neg -= r.joints[j]; }
	bendSign[j] = pos >= neg ? 1 : -1;
}
const LIMIT = { elbow: 120, knee: 45, head: 40, wrist: 75, twist: 30 };
const report = [];
for (const [name, rows] of Object.entries(samples)) {
	const issues = {};
	const note = (kind, val, t) => { if (!issues[kind] || Math.abs(val) > Math.abs(issues[kind].val)) issues[kind] = { val: +val.toFixed(1), t: +t.toFixed(2) }; };
	let worstFlip = { n: 0, t: 0, slot: '' };
	for (const r of rows) {
		if (r.flips > worstFlip.n) worstFlip = { n: r.flips, t: r.t, slot: r.worstSlot };
		for (const j of ['elbowL', 'elbowR', 'kneeL', 'kneeR']) {
			const b = r.joints[j] * bendSign[j], max = j.startsWith('elbow') ? LIMIT.elbow : LIMIT.knee;
			if (Math.abs(b) > max) note(j + ' 彎曲過深', b, r.t);
		}
		if (Math.abs(r.joints.head) > LIMIT.head) note('頭部轉過頭', r.joints.head, r.t);
		for (const w of ['wristL', 'wristR']) if (Math.abs(r.joints[w]) > LIMIT.wrist) note(w + ' 手腕過折', r.joints[w], r.t);
		for (const s of ['belly', 'chest']) if (Math.abs(r.joints[s]) > LIMIT.twist) note(s + ' 扭過頭', r.joints[s], r.t);
	}
	if (worstFlip.n > 0) issues['破圖（翻面三角形）'] = { val: worstFlip.n, t: +worstFlip.t.toFixed(2), slot: worstFlip.slot };
	report.push({ name, issues });
}
const bad = report.filter((r) => Object.keys(r.issues).length);
console.log(`bend directions ${JSON.stringify(bendSign)} | ${report.length} animations, ${bad.length} with issues`);
for (const r of bad) console.log(`  ${r.name.padEnd(13)} ${Object.entries(r.issues).map(([k, v]) => `${k} ${v.val}${v.slot ? '@' + v.slot : ''} (t=${v.t})`).join('; ')}`);
if (jsonOut) fs.writeFileSync(jsonOut, JSON.stringify({ bendSign, report }, null, 1));
