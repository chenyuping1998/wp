// Frames of one clip straight off the skeleton file (no live layers).   node sheet.mjs <rig folder> <clip> <out> <fps> [from] [to]
import fs from 'fs';
import path from 'path';
import { core, parse, draws, writeFrames } from './runtime.mjs';

const [dir, name, out, fps = '12', from = '0', to = '99'] = process.argv.slice(2);
const data = parse(fs.readFileSync(path.join(dir, 'monkey.json'), 'utf8'), fs.readFileSync(path.join(dir, 'monkey.atlas'), 'utf8'));
const sk = new core.Skeleton(data), a = data.findAnimation(name), frames = [];
for (let t = +from; t <= Math.min(+to, a.duration) + 1e-6; t += 1 / fps) {
	sk.setToSetupPose();
	a.apply(sk, -1, t, false, [], 1, core.MixBlend.setup, core.MixDirection.mixIn);
	sk.updateWorldTransform(core.Physics.none);
	frames.push({ label: `${name} ${t.toFixed(2)}`, draws: draws(sk) });
}
writeFrames(out, frames, path.join(dir, 'monkey.png'), data);
