// Run with Node 24 from the app folder.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CastFollow, centres, torsoGrid } from '../src/game/castFollow.ts';

const drawings = readFileSync('src/game/castDrawnData.ts', 'utf8');
const keys = new Set([...drawings.matchAll(/"key":\s*"(tld_\w+)"/g)].map(m => m[1]));
assert.ok(keys.size > 0);
for (const key of keys) assert.ok(centres[key], key);

for (const fps of [20, 30, 60, 120]) {
	const follow = new CastFollow();
	let peak = 0;
	let rebound = 0;
	for (let i = 0; i <= 2 * fps; i++) {
		const y = -Math.min(100, 500 * i / fps);
		const dy = follow.step(y, 1 / fps);
		assert.ok(Math.abs(dy) <= 19);
		peak = Math.max(peak, dy);
		rebound = Math.min(rebound, dy);
		if (i === 2 * fps) assert.ok(Math.abs(dy) < 0.001);
	}
	assert.ok(peak > 10 && rebound < -1);
}
const unit = new Float32Array([0, 1, 0, 0, 1, 0, 1, 1]);
for (const captain of [true, false]) {
	const g = torsoGrid(unit, unit, captain);
	const q = new Float32Array([0, 560, 0, 0, 430, 0, 430, 560]);
	for (let i = 0; i < 120; i++) {
		const y = Math.sin(i * 0.2) * 30;
		for (let j = 1; j < 8; j += 2) q[j] = y + (j === 1 || j === 7 ? 560 : 0);
		g.update(q, 1 / 60);
		for (let j = 0; j < g.uvs.length; j += 2) {
			const v = g.uvs[j + 1];
			if (v === 0 || v === 1) assert.ok(Math.abs(g.positions[j + 1] - y - 560 * v) < 0.001);
			if (v > 0) assert.ok(g.positions[j + 1] > g.positions[j + 1 - 42]);
		}
	}
}
console.log('OK', keys.size, 'drawings, settling, torso bounds and orientation');
