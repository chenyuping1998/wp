// Gate: a strip at speed shows the drawings of it falling (game/reelRun.ts), a slow or standing one the symbols themselves,
// whatever the frame rate; every symbol has its two drawings.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { createSprayReelBlur } = await import(pathToFileURL(path.join(app, '../../packages/utils-slots/src/sprayReelFx.ts')).href);
const CELL = 147;
const source = fs.readFileSync(path.join(app, 'src/game/reelRun.ts'), 'utf8');
const [, far, near] = source.match(/SYMBOL_SIZE \* ([\d.]+) \? 2 : sweep > SYMBOL_SIZE \* ([\d.]+) \? 1/).map(Number);
const level = (sweep) => (sweep > CELL * far ? 2 : sweep > CELL * near ? 1 : 0);

for (const fps of [30, 60, 120]) {
	for (const motion of ['fake', 'spinning']) {
		const strip = createSprayReelBlur(CELL), key = {}, speed = CELL / 34;
		let sweep = 0, t = 0;
		for (; t < 500; t += 1000 / fps) sweep = strip.sample({ now: t, offset: t * speed, key, motion, fullSpeed: speed });
		assert.equal(level(sweep), 2, `${motion} at ${fps} fps is not drawn at full speed`);
		let y = 0;
		for (let i = 0; i < 5; i++) sweep = strip.sample({ now: (t += 1000 / fps), offset: (y += 1), key, motion: 'bouncing', fullSpeed: speed });
		assert.equal(level(sweep), 0, `the stop is not sharp at ${fps} fps`);
		assert.equal(level(strip.sample({ now: t + 10, offset: y, key, motion: 'stopped' })), 0);
	}
}
const { frames } = JSON.parse(fs.readFileSync(path.join(app, 'static/assets/sprites/lootKnight/fx/reel/reel_run.json'), 'utf8'));
for (const code of ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'KILL', 'VS', 'W', 'CAR'])
	for (const n of [1, 2]) assert.ok(frames[`run${n}_${code}`], `no drawing run${n}_${code}`);
console.log('OK: reels at speed are drawn falling, stops are sharp, every symbol has its drawings');
