// Replays the exported hostess skeletons on the game's own spine-core 4.2.74 and compares mesh vertices with the
// builder's own skinning (D:/AI-work/temp/valkiss/build/<who>_verify.json, written by build_valkiss_cast.py).
// usage: node design/verify_hostess_rig.mjs [freya sigrun]
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const core = await import(pathToFileURL('E:/stake/wp/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js').href);
const { TextureAtlas, AtlasAttachmentLoader, SkeletonJson, Skeleton, Physics, MixBlend, MixDirection } = core;
const who = process.argv.slice(2).length ? process.argv.slice(2) : ['freya', 'sigrun'];
let failed = false;
for (const w of who) {
		const ref = JSON.parse(fs.readFileSync(`D:/AI-work/temp/valkiss/build/${w}_verify.json`, 'utf8'));
	const dir = fileURLToPath(new URL(`../static/assets/spines/hostess/${ref.name}`, import.meta.url));
	const atlas = new TextureAtlas(fs.readFileSync(`${dir}/${ref.name}.atlas`, 'utf8'));
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, getImage: () => ({ width: p.width, height: p.height }) });
	const data = new SkeletonJson(new AtlasAttachmentLoader(atlas)).readSkeletonData(fs.readFileSync(`${dir}/${ref.name}.json`, 'utf8'));
	const sk = new Skeleton(data);
	let worst = 0, n = 0;
	for (const s of ref.samples) {
		sk.setToSetupPose();
		data.findAnimation(s.anim).apply(sk, 0, s.time, false, [], 1, MixBlend.setup, MixDirection.mixIn);
		sk.updateWorldTransform(Physics.update);
		const slot = sk.findSlot(s.slot), att = slot.getAttachment();
		if (!att) { failed = true; console.log(`${w}: ${s.slot} is not shown in ${s.anim} at ${s.time}`); continue; }
		const out = new Float32Array(att.worldVerticesLength);
		att.computeWorldVertices(slot, 0, att.worldVerticesLength, out, 0, 2);
		for (let i = 0; i < out.length; i++) worst = Math.max(worst, Math.abs(out[i] - s.v[i]));
		n++;
	}
	const anims = data.animations.map((a) => `${a.name} ${a.duration.toFixed(2)}s`).join(', ');
	const ok = worst < 0.05;
	failed ||= !ok;
	console.log(`${w}: ${n} samples, max vertex diff ${worst.toFixed(4)} px ${ok ? 'OK' : 'FAIL'} | ${data.bones.length} bones, ${data.slots.length} slots | ${anims}`);
}
process.exit(failed ? 1 : 0);
