// Frames of the PLAYER itself (clips + hand-over + live layers).  node play.mjs <rig> <out> <fps> <from> <to> "0:idle 0.8:cheer 2.6:chestbeat" [look "1.0:-1,0.4 ..."]
import fs from 'fs';
import path from 'path';
import { core, parse, draws, writeFrames } from './runtime.mjs';
import { createCastActor } from '../../src/game/castActor.ts';
import { GOLFER, CADDIE } from '../../src/game/castFigures.ts';
const [dir, out, fps, from, to, script, look = ''] = process.argv.slice(2);
const data = parse(fs.readFileSync(path.join(dir, 'monkey.json'), 'utf8'), fs.readFileSync(path.join(dir, 'monkey.atlas'), 'utf8'));
let seed = 11; const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const sk = new core.Skeleton(data), actor = createCastActor(sk, sk.findBone('bag') ? CADDIE : GOLFER, { random, complete: () => actor.play('idle') });
const cues = [...script.split(' ').map((s) => { const [t, n] = s.split(':'); return [+t, () => actor.play(n)]; }), ...look.split(' ').filter(Boolean).map((s) => { const [t, v] = s.split(':'); return [+t, () => actor.look(...v.split(',').map(Number))]; })].sort((a, b) => a[0] - b[0]);
const frames = [], sub = Math.round(120 / +fps);
for (let i = 0; i / 120 <= +to; i++) {
	const t = i / 120;
	while (cues.length && cues[0][0] <= t) cues.shift()[1]();
	actor.step(1 / 120);
	if (t >= +from && i % sub === 0) { sk.updateWorldTransform(core.Physics.none); frames.push({ label: `${actor.move} ${t.toFixed(2)}`, draws: draws(sk) }); }
}
writeFrames(out, frames, path.join(dir, 'monkey.png'), data);
