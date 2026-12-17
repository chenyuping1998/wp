// The gate for the two cast figures' weighted meshes and their flowing costume
// (design/generate_monkey_spine.mjs, rig.json `flow`).
//
// Runs the REAL Spine runtime — spine-core, the one spine-pixi-v8 renders with —
// including the physics constraints, which nothing offline can predict: every
// animation on track 0, with its own costume follow-through, as Mascot.svelte
// plays them, stepped at 60fps through the clip and a second of settling. Every
// visible triangle of every mesh (its centre on ink in the atlas) must keep its
// sign, stay >= 50% of its setup area and grow <= 1.6x — GoBananubis's rule
// (check_anubis_rig.mjs), where a physics swing crushed a lapel to 31% with
// every keyed pose looking fine.
//
// It also measures each costume bone's TIP against where its parent alone would
// carry it, so a piece that reads as motionless fails too (>= 2px somewhere).
//
// Usage: node design/check_cast_flow.mjs [toolsDir] [--dump out.json]

import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
import { mascotMix } from '../src/game/mascotMotion.ts';

const args = process.argv.slice(2);
const dumpAt = args.indexOf('--dump');
const dumpFile = dumpAt >= 0 ? args[dumpAt + 1] : null;
const toolsDir = args.find((a, i) => !a.startsWith('--') && i !== dumpAt + 1) ?? 'E:/stake/tools/gen';
if (!fs.existsSync(path.join(toolsDir, 'node_modules', 'pngjs'))) {
	console.warn(`SKIP check_cast_flow: no pngjs under ${toolsDir}`);
	process.exit(0);
}
const { PNG } = createRequire(path.join(toolsDir, 'noop.js'))('pngjs');
const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const fromPixiSvelte = createRequire(path.join(appRoot, '../../packages/pixi-svelte/package.json'));
const spinePixi = fs.realpathSync(path.dirname(fromPixiSvelte.resolve('@esotericsoftware/spine-pixi-v8')));
const core = await import(pathToFileURL(createRequire(path.join(spinePixi, 'x.js')).resolve('@esotericsoftware/spine-core')).href);

let failures = 0;
const dump = {};

for (const [cast, dir] of [['mg', 'sushiMaster'], ['fg', 'sushiApprentice']]) {
	const DIR = path.join(appRoot, 'static/assets/spines', dir);
	const rig = JSON.parse(fs.readFileSync(path.join(appRoot, 'design/source', cast, 'rig.json'), 'utf8'));
	const atlasText = fs.readFileSync(path.join(DIR, 'monkey.atlas'), 'utf8');
	const page = PNG.sync.read(fs.readFileSync(path.join(DIR, 'monkey.png')));
	const atlas = new core.TextureAtlas(atlasText);
	for (const p of atlas.pages)
		p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: page.width, height: page.height }) });
	const raw = JSON.parse(fs.readFileSync(path.join(DIR, 'monkey.json'), 'utf8'));
	const data = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(raw);
	const flowBones = (rig.flow ?? []).flatMap((f) => (f.links === 2 ? [`${f.name}1`, `${f.name}2`] : [f.name])).filter((n) => raw.bones.some((b) => b.name === n));

	const bounds = {};
	{
		let name = null;
		for (const line of atlasText.split(/\r?\n/)) {
			if (line && !line.includes(':')) name = line.trim();
			else if (name && line.startsWith('bounds:')) {
				const [x, y, w, h] = line.slice(7).split(',').map(Number);
				bounds[name] = { x, y, w, h };
			}
		}
	}
	const inked = (region, u, v) => {
		const b = bounds[region];
		const x = Math.min(b.x + b.w - 1, Math.floor(b.x + u * b.w));
		const y = Math.min(b.y + b.h - 1, Math.floor(b.y + v * b.h));
		return page.data[(y * page.width + x) * 4 + 3] > 128;
	};

	const MESHES = Object.entries(raw.skins[0].attachments)
		.filter(([slot, a]) => a[slot]?.type === 'mesh')
		.map(([slot]) => slot);
	const skeleton = new core.Skeleton(data);
	const meshInfo = MESHES.map((slotName) => {
		const slot = skeleton.findSlot(slotName);
		const att = slot.getAttachment();
		const tris = att.triangles;
		const uv = raw.skins[0].attachments[slotName][slotName].uvs;
		const keep = [];
		for (let t = 0; t < tris.length; t += 3) {
			const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
			const u = (uv[a * 2] + uv[b * 2] + uv[c * 2]) / 3, v = (uv[a * 2 + 1] + uv[b * 2 + 1] + uv[c * 2 + 1]) / 3;
			if (inked(slotName, u, v)) keep.push(t);
		}
		return { slotName, att, tris, keep, uv };
	});
	const worldOf = (info, s) => {
		const slot = s.findSlot(info.slotName);
		const out = new Float32Array(info.att.worldVerticesLength);
		// the slot's CURRENT attachment shares the mesh (expressions swap regions only)
		info.att.computeWorldVertices(slot, 0, out.length, out, 0, 2);
		return out;
	};
	const area = (w, tris, t) => {
		const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
		return (w[b * 2] - w[a * 2]) * (w[c * 2 + 1] - w[a * 2 + 1]) - (w[b * 2 + 1] - w[a * 2 + 1]) * (w[c * 2] - w[a * 2]);
	};
	skeleton.setToSetupPose();
	skeleton.updateWorldTransform(core.Physics.pose);
	const restArea = meshInfo.map((info) => {
		const w = worldOf(info, skeleton);
		return Float64Array.from({ length: info.tris.length / 3 }, (_, i) => area(w, info.tris, i * 3));
	});

	// a costume bone's tip, against where its parent alone would carry it
	const tipLocal = Object.fromEntries(
		flowBones.map((name) => {
			const bd = data.findBone(name);
			const parent = skeleton.findBone(bd.parent.name);
			const tip = skeleton.findBone(name).localToWorld({ x: bd.length, y: 0 });
			return [name, parent.worldToLocal({ x: tip.x, y: tip.y })];
		}),
	);
	const travel = Object.fromEntries(flowBones.map((n) => [n, 0]));

	console.log(cast);
	const anims = data.animations.map((a) => a.name).filter((n) => n !== 'flutter' && !n.startsWith('sweep'));
	for (const name of anims) {
		const s = new core.Skeleton(data);
		const state = new core.AnimationState(new core.AnimationStateData(data));
		state.setAnimation(0, name, name === 'idle');
		s.setToSetupPose();
		s.updateWorldTransform(core.Physics.reset);
		const dur = data.findAnimation(name).duration + 1;
		const dt = 1 / 60;
		let lo = Infinity, hi = -Infinity, flips = 0, worst = '';
		const frames = [];
		for (let t = 0; t <= dur; t += dt) {
			state.update(dt);
			state.apply(s);
			s.update(dt);
			s.updateWorldTransform(core.Physics.update);
			meshInfo.forEach((info, m) => {
				const w = worldOf(info, s);
				for (const tri of info.keep) {
					const r = area(w, info.tris, tri) / restArea[m][tri / 3];
					if (r <= 0) flips++;
					if (r < lo || r > hi) {
						const a = info.tris[tri];
						worst = `${info.slotName} uv(${info.uv[a * 2].toFixed(2)},${info.uv[a * 2 + 1].toFixed(2)}) ${(r * 100).toFixed(0)}% at ${t.toFixed(2)}s`;
					}
					lo = Math.min(lo, r);
					hi = Math.max(hi, r);
				}
			});
			for (const n of flowBones) {
				const b = s.findBone(n);
				const tip = b.localToWorld({ x: data.findBone(n).length, y: 0 });
				const carried = b.parent.localToWorld({ x: tipLocal[n].x, y: tipLocal[n].y });
				travel[n] = Math.max(travel[n], Math.hypot(tip.x - carried.x, tip.y - carried.y));
			}
			if (dumpFile && (name === 'idle' || name === 'cheer') && Math.round(t * 60) % 12 === 0)
				frames.push({ t: +t.toFixed(2), meshes: meshInfo.map((info) => Array.from(worldOf(info, s), (v) => +v.toFixed(1))) });
		}
		if (frames.length) dump[`${cast}:${name}`] = frames;
		const line = `${name.padEnd(10)} area ${(lo * 100).toFixed(1)}%..${(hi * 100).toFixed(1)}%, ${flips} inversions (worst ${worst})`;
		if (flips || lo < 0.5 || hi > 1.6) {
			console.log(`  !! ${line}`);
			failures++;
		} else console.log(`  ok ${line}`);
	}
	for (const n of flowBones) {
		const line = `costume ${n} tip travels up to ${travel[n].toFixed(1)}px off its parent`;
		if (travel[n] < 2) {
			console.log(`  !! ${line} — does not visibly move`);
			failures++;
		} else console.log(`  ok ${line}`);
	}
	// Exercise actual blended transitions, including an interrupted celebration.
	// Safe individual clips do not guarantee safe outgoing + incoming poses.
	for (const sequence of [
		[['idle', 0.9], ['anticipation', 1.25], ['cheer', data.findAnimation('cheer').duration], ['idle', 0.8]],
		[['idle', 0.7], ['cheer', 0.7], ['idle', 0.8], ['anticipation', 0.5], ['nod', 0.8], ['idle', 0.8]],
	]) {
		const s = new core.Skeleton(data);
		const state = new core.AnimationState(new core.AnimationStateData(data));
		let low = Infinity, high = 0, flips = 0, maxStep = 0;
		let previous = null;
		for (const [name, seconds] of sequence) {
			const entry = state.setAnimation(0, name, name === 'idle' || name === 'anticipation');
			entry.mixDuration = mascotMix(name);
			for (let frame = 0; frame < Math.ceil(seconds * 60); frame++) {
				state.update(1 / 60); state.apply(s); s.update(1 / 60); s.updateWorldTransform(core.Physics.update);
				const current = meshInfo.map((info, m) => {
					const world = worldOf(info, s);
					for (const tri of info.keep) {
						const ratio = area(world, info.tris, tri) / restArea[m][tri / 3];
						low = Math.min(low, ratio); high = Math.max(high, ratio); if (ratio <= 0) flips++;
					}
					if (previous) for (let v = 0; v < world.length; v += 2) maxStep = Math.max(maxStep, Math.hypot(world[v] - previous[m][v], world[v + 1] - previous[m][v + 1]));
					return world;
				});
				previous = current;
			}
		}
		const bad = flips || low < 0.5 || high > 1.6 || maxStep > 30;
		if (bad) failures++;
		console.log(`  ${bad ? '!!' : 'ok'} mixed ${sequence.map(s => s[0]).join(' → ')}: area ${(low * 100).toFixed(1)}%..${(high * 100).toFixed(1)}%, ${flips} flips, max step ${maxStep.toFixed(2)}px/60fps`);
	}
}

if (dumpFile) fs.writeFileSync(dumpFile, JSON.stringify(dump));
if (failures) {
	console.log(`check_cast_flow: ${failures} FAILED`);
	process.exit(1);
}
console.log('check_cast_flow: all animations pass');
