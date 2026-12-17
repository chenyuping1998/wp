// Samples where each bandage's ANCHOR bone is, frame by frame, in every body animation of a Spine skeleton
// (spine-core 4.2, no rendering). bake_flow.py (Blender) hangs a cloth strip off each anchor and lets it be
// thrown about by that motion; write_flow.mjs turns the result back into `flow_<animation>` timelines.
//
//   node tools/blender-fx/cloth/sample_anchors.mjs <skeleton.json> <out.json> [fps=30]
//
// Loops are sampled for three cycles (the cloth needs two to settle into the loop); a one-shot is preceded by
// 0.5 s of the idle pose, the way it is entered in the game.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const CORE = path.resolve(import.meta.dirname, '../../../node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js');
const spine = await import(pathToFileURL(CORE).href);

const [, , skeletonPath, outPath, fpsArg] = process.argv;
const FPS = Number(fpsArg ?? 30);
export const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
const LEAD = 0.5;

// no textures: attachments are not needed to pose bones
const nothing = () => null;
const loader = { newRegionAttachment: nothing, newMeshAttachment: nothing, newBoundingBoxAttachment: nothing, newPathAttachment: nothing, newPointAttachment: nothing, newClippingAttachment: nothing };
const data = new spine.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(skeletonPath, 'utf8')));
const skeleton = new spine.Skeleton(data);
const anchors = data.bones.filter((b) => /^flow_.*_anchor$/.test(b.name)).map((b) => b.name);
const chains = anchors.map((a) => a.replace(/^flow_/, '').replace(/_anchor$/, ''));

function pose(animation, time, loop) {
	skeleton.setToSetupPose();
	if (animation) animation.apply(skeleton, time, time, loop, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn);
	skeleton.updateWorldTransform(spine.Physics.none);
	const out = {};
	for (const name of anchors) { const b = skeleton.findBone(name); out[name] = [b.a, b.b, b.c, b.d, b.worldX, b.worldY]; }
	return out;
}

const idle = data.findAnimation('idle');
const result = { fps: FPS, lead: LEAD, anchors, chains, animations: {} };
for (const animation of data.animations) {
	const name = animation.name;
	if (name === 'bandage_flow' || name.startsWith('face_') || name.startsWith('flow_')) continue;
	const loop = LOOPS.has(name), d = animation.duration;
	const frames = [];
	if (loop) for (let i = 0; i <= Math.round(d * 3 * FPS); i++) frames.push(pose(animation, i / FPS, true));
	else {
		for (let i = 0; i < Math.round(LEAD * FPS); i++) frames.push(pose(idle, 0, true));
		for (let i = 0; i <= Math.round(d * FPS); i++) frames.push(pose(animation, i / FPS, false));
	}
	result.animations[name] = { loop, duration: d, frames };
}
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(result));
console.log('anchors', anchors.join(' '), '| animations', Object.keys(result.animations).length);
