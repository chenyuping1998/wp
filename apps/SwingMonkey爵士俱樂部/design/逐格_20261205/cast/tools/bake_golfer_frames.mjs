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

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const fromPixiSvelte = createRequire(path.join(appRoot, '../../packages/pixi-svelte/package.json'));
const spinePixi = fs.realpathSync(path.dirname(fromPixiSvelte.resolve('@esotericsoftware/spine-pixi-v8')));
const core = await import(pathToFileURL(createRequire(path.join(spinePixi, 'x.js')).resolve('@esotericsoftware/spine-core')).href);

// CAST=fg poses the caddie instead of the golfer
const DIR = path.join(appRoot, 'static/assets/spines', 'sushiMaster');
const atlasText = fs.readFileSync(path.join(DIR, 'monkey.atlas'), 'utf8');
const size = atlasText.match(/size:(\d+),(\d+)/).slice(1).map(Number);
const atlas = new core.TextureAtlas(atlasText);
for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: size[0], height: size[1] }) });
const data = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(path.join(DIR, 'monkey.json'), 'utf8')));

// bake_golfer_frames.mjs <outDir> [fps]
// Poses the golfer (MG cast) with the game's own runtime, track 0 only as
// Mascot.svelte plays him, at a fixed frame rate, and writes every visible
// triangle of every frame (one JSON per clip) for render_golfer_frames.py.
// Also records how far each frame is from the rest pose (idle's first frame),
// which the player uses to decide where a move may be cut.
const [outDir, fpsArg] = process.argv.slice(2);
const FPS = Number(fpsArg ?? 12);
const LOOPS = new Set(['idle', 'anticipation', 'dance']);
// everything the golfer's state machine plays (throwit: Putt never sends mascotThrow)
const CLIPS = (process.env.CLIPS ?? 'idle,cheer,chestbeat,nod,flinch,alert,glance,lookout,peek,weightShift,headBob,dance,stretch,nodOff,hopHop,wiggle,taDa,bow,sigh,shakeHead,anticipation').split(',');
fs.mkdirSync(outDir, { recursive: true });
const verts = (sk) => {
	const draws = [];
	for (const slot of sk.drawOrder) {
		const att = slot.getAttachment();
		if (!att || !slot.bone.active) continue;
		const a = slot.color.a;
		if (a <= 0.001) continue;
		if (att instanceof core.RegionAttachment) { const v = new Float32Array(8); att.computeWorldVertices(slot, v, 0, 2); draws.push({ slot: slot.data.name, a, xy: Array.from(v, (n) => Math.round(n * 100) / 100), uv: Array.from(att.uvs), tri: [0, 1, 2, 2, 3, 0] }); }
		else if (att instanceof core.MeshAttachment) { const v = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2); draws.push({ slot: slot.data.name, a, xy: Array.from(v, (n) => Math.round(n * 100) / 100), uv: Array.from(att.uvs), tri: Array.from(att.triangles) }); }
	}
	return draws;
};
const poseAt = (clip, t) => {
	const sk = new core.Skeleton(data);
	const st = new core.AnimationState(new core.AnimationStateData(data));
	const e = st.setAnimation(0, clip, LOOPS.has(clip));
	sk.setToSetupPose();
	e.trackTime = t;
	st.apply(sk);
	sk.updateWorldTransform(core.Physics.update);
	return sk;
};
const restDraws = verts(poseAt('idle', 0));
const restOf = Object.fromEntries(restDraws.map((d) => [d.slot, d.xy]));
const restDist = (draws) => {
	let worst = 0;
	for (const d of draws) { const r = restOf[d.slot]; if (!r || r.length !== d.xy.length) continue; for (let i = 0; i < r.length; i += 2) worst = Math.max(worst, Math.hypot(r[i] - d.xy[i], r[i + 1] - d.xy[i + 1])); }
	return Math.round(worst * 10) / 10;
};
const index = { page: path.join(DIR, 'monkey.png'), size, fps: FPS, clips: {} };
for (const clip of CLIPS) {
	const anim = data.findAnimation(clip);
	if (!anim) throw new Error(`no clip ${clip}`);
	const loop = LOOPS.has(clip);
	const n = loop ? Math.max(1, Math.round(anim.duration * FPS)) : Math.floor(anim.duration * FPS + 1e-6) + 1;
	const frames = [];
	for (let i = 0; i < n; i++) {
		const t = Math.min(i / FPS, anim.duration);
		const draws = verts(poseAt(clip, t));
		frames.push({ t, rest: restDist(draws), draws });
	}
	fs.writeFileSync(path.join(outDir, `${clip}.json`), JSON.stringify({ clip, loop, duration: anim.duration, frames }));
	index.clips[clip] = { loop, duration: anim.duration, n, rest: frames.map((f) => f.rest) };
	console.log(clip.padEnd(13), String(n).padStart(3), 'frames  rest first/last', frames[0].rest, frames[n - 1].rest);
}

// The two loops that stand away from the rest pose (the lean-in, the groove)
// cannot be cut into or out of: their bridges are baked here as Spine itself
// would mix them (Mascot's old mixes), from rest into the loop, and from
// every PHASE-th loop frame back to rest. The player waits for the next phase.
const PHASE = 4;
const MIX_IN = { anticipation: 0.33, dance: 0.25 };
const MIX_OUT = 0.42;
const bridge = (from, fromT, fromLoop, to, mix, name) => {
	const sk = new core.Skeleton(data);
	const st = new core.AnimationState(new core.AnimationStateData(data));
	const e0 = st.setAnimation(0, from, fromLoop);
	sk.setToSetupPose();
	e0.trackTime = fromT;
	st.apply(sk);
	sk.updateWorldTransform(core.Physics.update);
	// update BEFORE the first apply, or spine 4.2 discards a mix out of an
	// entry that never mixed in itself
	st.setAnimation(0, to, LOOPS.has(to)).mixDuration = mix;
	const n = Math.ceil(mix * FPS - 1e-6);
	const frames = [];
	for (let i = 1; i <= n; i++) {
		st.update(1 / FPS);
		st.apply(sk);
		sk.updateWorldTransform(core.Physics.update);
		const draws = verts(sk);
		frames.push({ t: i / FPS, rest: restDist(draws), draws });
	}
	fs.writeFileSync(path.join(outDir, `${name}.json`), JSON.stringify({ clip: name, loop: false, duration: n / FPS, frames }));
	index.clips[name] = { loop: false, duration: n / FPS, n, rest: frames.map((f) => f.rest), bridge: true };
	return n;
};
index.bridges = {};
for (const loop of Object.keys(MIX_IN)) {
	if (!index.clips[loop]) continue;
	const join = bridge('idle', 0, true, loop, MIX_IN[loop], `${loop}_in`);
	const out = {};
	for (let k = 0; k < index.clips[loop].n; k += PHASE) out[k] = (bridge(loop, k / FPS, true, 'idle', MIX_OUT, `${loop}_out${k}`), `${loop}_out${k}`);
	index.bridges[loop] = { in: `${loop}_in`, join, out };
	console.log(loop, 'bridges: in', join, 'frames, out from', Object.keys(out).join(','), 'rest after out', Object.keys(out).map((k) => index.clips[out[k]].rest.at(-1)).join(','));
}
fs.writeFileSync(path.join(outDir, 'index.json'), JSON.stringify(index, null, 1));
