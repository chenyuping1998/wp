// Loads every bloomWins rig with spine-core 4.2.74 and plays each clip: no throw, rest pose = the still.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const core = await import(pathToFileURL('E:/stake/wp/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js').href);
const dir = path.join(root, 'static/assets/spines/scarletSymbols');
let bad = 0;
for (const n of fs.readdirSync(dir)) {
	const atlas = new core.TextureAtlas(fs.readFileSync(path.join(dir, n, `${n}.atlas`), 'utf8'));
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: p.width, height: p.height }) });
	const json = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas));
	const data = json.readSkeletonData(fs.readFileSync(path.join(dir, n, `${n}.json`), 'utf8'));
	const sk = new core.Skeleton(data);
	const need = ['win', 'land', 'idle', 'win_loop', 'tease'];
	for (const a of need) {
		const anim = data.findAnimation(a);
		if (!anim) { console.log(`FAIL ${n}: no ${a}`); bad++; continue; }
		for (const t of [0, anim.duration]) {
			sk.setToSetupPose();
			anim.apply(sk, 0, t, false, [], 1, core.MixBlend.setup, core.MixDirection.mixIn);
			sk.updateWorldTransform(core.Physics.update);
			const b = sk.findBone('art');
			const off = Math.hypot(b.worldX, b.worldY) + Math.abs(b.getWorldScaleX() - 1) * 100 + Math.abs(b.getWorldRotationX()) ;
			const loops = a === 'idle' || a === 'win_loop';
			if (off > (loops ? 0.5 : 0.05)) { console.log(`FAIL ${n} ${a} t=${t}: art bone off rest by ${off.toFixed(3)}`); bad++; }
		}
	}
	console.log(`${n}: ${data.animations.map((a) => `${a.name} ${a.duration.toFixed(2)}s`).join(', ')}`);
}
if (bad) process.exit(1);
console.log('OK bloom symbol rigs');
