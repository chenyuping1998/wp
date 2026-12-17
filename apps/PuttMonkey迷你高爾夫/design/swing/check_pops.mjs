// Poses the golfer with the game's own runtime (spine-core 4.2, as
// spine-pixi-v8 does: the clip on track 0, `flutter` on track 1) and writes
// every visible triangle of every frame asked for, for render_frames.py to
// paint into a contact sheet. Nothing here is shipped.
//
//   node design/swing/dump_frames.mjs out.json clip:t1,t2,... [clip:...]

import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const fromPixiSvelte = createRequire(path.join(appRoot, '../../packages/pixi-svelte/package.json'));
const spinePixi = fs.realpathSync(path.dirname(fromPixiSvelte.resolve('@esotericsoftware/spine-pixi-v8')));
const core = await import(pathToFileURL(createRequire(path.join(spinePixi, 'x.js')).resolve('@esotericsoftware/spine-core')).href);

// CAST=fg poses the caddie instead of the golfer
const DIR = path.join(appRoot, 'static/assets/spines', process.env.CAST === 'fg' ? 'sushiApprentice' : 'sushiMaster');
const atlasText = fs.readFileSync(path.join(DIR, 'monkey.atlas'), 'utf8');
const size = atlasText.match(/size:(\d+),(\d+)/).slice(1).map(Number);
const atlas = new core.TextureAtlas(atlasText);
for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: size[0], height: size[1] }) });
const data = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(path.join(DIR, 'monkey.json'), 'utf8')));

// check_pops.mjs : how hard each part changes speed in ONE 60fps frame (px/frame²), inside every clip and across
// the switches Mascot.svelte makes (mix times from src/game/mascotMotion.ts). A sudden change of
// speed reads as the figure "breaking" mid-animation. SOFT=n tries another IK softness.
//   node design/swing/check_pops.mjs [limitPx]
const LIMIT = Number(process.argv[2] ?? 20);
// clips nothing in the game plays for this cast (Putt never broadcasts mascotThrow)
const SKIP = new Set(['flutter', ...(process.env.SKIP ?? 'throwit').split(',')]);
const mixSrc = fs.readFileSync(path.join(appRoot, 'src/game/mascotMotion.ts'), 'utf8');
const table = (name) => Object.fromEntries([...mixSrc.slice(mixSrc.indexOf(`const ${name}`)).split('};')[0].matchAll(/(\w+): ([\d.]+)/g)].map((m) => [m[1], Number(m[2])]));
const MIX = table('MIX_INTO'), OUT = table('MIX_OUT_OF');
const mixFor = (n, from) => Math.max(MIX[n] ?? 0.24, (from && from !== n && OUT[from]) || 0);
const SLOTS = ['figure', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR', 'club'];
const dt = 1 / 60;
const pose = (sk) => {
	const out = {};
	for (const slot of sk.slots) {
		if (!SLOTS.includes(slot.data.name)) continue;
		const att = slot.getAttachment(); if (!att) continue;
		if (att instanceof core.MeshAttachment) { const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2); out[slot.data.name] = v; }
		else if (att instanceof core.RegionAttachment) { const v = new Float32Array(8); att.computeWorldVertices(slot, v, 0, 2); out[slot.data.name] = v; }
	}
	return out;
};
// a pop is a change of VELOCITY in one frame (a strike already moving fast is not a pop)
const accel = (a, b, c) => { let worst = 0, at = ''; for (const k in c) { if (!a[k] || !b[k]) continue; const A = a[k], B = b[k], C = c[k]; for (let i = 0; i < C.length; i += 2) { const d = Math.hypot(C[i] - 2 * B[i] + A[i], C[i + 1] - 2 * B[i + 1] + A[i + 1]); if (d > worst) { worst = d; at = k; } } } return [worst, at]; };
const jump = (a, b) => { let worst = 0, at = ''; for (const k in a) { if (!b[k]) continue; const A = a[k], B = b[k]; for (let i = 0; i < A.length; i += 2) { const d = Math.hypot(A[i] - B[i], A[i + 1] - B[i + 1]); if (d > worst) { worst = d; at = k; } } } return [worst, at]; };
const tick = (st, sk) => { st.update(dt); sk.update(dt); st.apply(sk); sk.updateWorldTransform(core.Physics.update); };
if (process.env.SOFT) for (const c of data.ikConstraints) c.softness = Number(process.env.SOFT);
const clips = data.animations.map((a) => a.name).filter((n) => !SKIP.has(n));
const dur = Object.fromEntries(data.animations.map((a) => [a.name, a.duration]));
const run = (from, tf, to) => {
	const sk = new core.Skeleton(data); const st = new core.AnimationState(new core.AnimationStateData(data));
	st.setAnimation(0, 'idle', true); sk.setToSetupPose(); st.apply(sk); sk.updateWorldTransform(core.Physics.update);
	for (let i = 0; i < 30; i++) tick(st, sk);
	if (from !== 'idle') st.setAnimation(0, from, from === 'idle' || from === 'dance' || from === 'anticipation').mixDuration = mixFor(from);
	let prev = null, prev2 = null, worst = [0, ''], when = 0;
	const n1 = Math.round(tf / dt);
	for (let i = 0; i < n1; i++) { tick(st, sk); prev2 = prev; prev = pose(sk); }
	if (to) {
		st.setAnimation(0, to, false).mixDuration = mixFor(to, from);
		const n2 = Math.round((Math.max(mixFor(to, from), 0.1) + 0.3) / dt);
		for (let i = 0; i < n2; i++) { tick(st, sk); const p = pose(sk); const j = accel(prev2, prev, p); if (j[0] > worst[0]) { worst = j; when = i * dt; } prev2 = prev; prev = p; }
	}
	return { worst, when };
};
const within = {};
for (const c of clips) {
	const sk = new core.Skeleton(data); const st = new core.AnimationState(new core.AnimationStateData(data));
	st.setAnimation(0, 'idle', true); sk.setToSetupPose(); st.apply(sk); sk.updateWorldTransform(core.Physics.update);
	for (let i = 0; i < 30; i++) tick(st, sk);
	st.setAnimation(0, c, false).mixDuration = mixFor(c);
	let prev2 = pose(sk); tick(st, sk); let prev = pose(sk), worst = 0, at = '', t = 0, speed = 0;
	for (let i = 0; i < Math.round((dur[c] + 0.4) / dt); i++) { tick(st, sk); const p = pose(sk); speed = Math.max(speed, jump(prev, p)[0]); const [d, k] = accel(prev2, prev, p); if (d > worst) { worst = d; at = k; t = i * dt; } prev2 = prev; prev = p; }
	within[c] = worst;
	console.log(`clip ${c.padEnd(13)} speed ${speed.toFixed(1).padStart(6)}px/f  accel ${worst.toFixed(1).padStart(6)}px/f² (${at} @${t.toFixed(2)}s)${worst > LIMIT ? '  <-- POP' : ''}`);
}
// every interruption Mascot.svelte can make, sampled through the clip
const SWITCH_TO = process.env.TO ? process.env.TO.split(',') : clips;
let bad = 0;
const rows = [];
for (const from of clips) for (const to of SWITCH_TO) {
	if (from === to) continue;
	let w = [0, ''], wt = 0, ww = 0;
	for (let tf = 0.1; tf < dur[from]; tf += 0.1) { const r = run(from, tf, to); if (r.worst[0] > w[0]) { w = r.worst; wt = tf; ww = r.when; } }
	rows.push([w[0], `${from}@${wt.toFixed(1)} -> ${to} (mix ${mixFor(to, from)}): ${w[0].toFixed(1)}px (${w[1]} +${ww.toFixed(2)}s)`]);
	if (w[0] > LIMIT) bad++;
}
rows.sort((a, b) => b[0] - a[0]);
for (const [v, line] of rows.slice(0, Number(process.env.TOP ?? 25))) console.log((v > LIMIT ? 'POP ' : '    ') + line);
console.log(`${bad} switches over ${LIMIT}px/frame²`);
process.exitCode = bad || Object.values(within).some((v) => v > LIMIT) ? 1 : 0;
