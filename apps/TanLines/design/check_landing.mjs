// Node 24. Guard contact speed, the timing of the rebound, and both cast mappings.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { LAND_T, drawnPose, landingWarpAt, crouchDepth, POSE_REST } from '../src/game/castDrawnMotion.ts';
import { landingGrids } from '../src/game/castLandingGrids.ts';
import { warpPair } from '../src/game/flowWarp.ts';

const source = readFileSync(new URL('../src/game/castDrawnData.ts', import.meta.url), 'utf8');
const clips = JSON.parse(source.slice(source.indexOf('= {') + 2, source.lastIndexOf(';')));
for (const { trans_back: clip } of Object.values(clips)) {
	assert.equal(clip.frames.length, 7);
	assert.ok(Math.abs(clip.holds.reduce((a, b) => a + b) - 1.2) < 1e-5);
	for (let i = 0; i < 2; i++) {
		const key = clip.frames[i].key + '>' + clip.frames[i + 1].key;
		assert.ok(landingGrids[key], key);
		const pair = warpPair(landingGrids[key], [1, 1], [1, 1]);
		for (const grid of Object.values(pair)) assert.ok(grid.d.every(Number.isFinite));
	}
}
for (const exitRise of [1450, 2600, 3500]) {
	const pose = t => drawnPose('trans_back', t, { exitRise, length: 1.2 });
	const height = t => pose(t).dy - pose(t).sy * 1000 + crouchDepth(t);
	const h = 1e-6;
	const down = (height(LAND_T) - height(LAND_T - h)) / h;
	const squash = (height(LAND_T + h) - height(LAND_T)) / h;
	assert.ok(Math.abs(down - squash) < 1);
	assert.equal(pose(0.3).sy, 0.925);
	assert.equal(pose(0.46).sy, 1.022);
	assert.deepEqual(pose(1.2), POSE_REST);
	assert.equal(crouchDepth(1.2), 0);
	for (const fps of [20, 30, 60, 120]) {
		const seen = new Set();
		let last = 0;
		for (let i = 0; i <= 1.2 * fps; i++) {
			const t = i / fps;
			const b = landingWarpAt(t);
			assert.ok(b.amount >= 0 && b.amount <= 0.5);
			const progress = b.index + (b.side === 'fwd' ? b.amount : -b.amount);
			assert.ok(progress >= last && progress - last < 0.6);
			last = progress;
			seen.add(b.index);
			if (t >= LAND_T) assert.equal(pose(t).dy, 0);
		}
		assert.equal(seen.size, 7);
		assert.equal(last, 6);
	}
}
console.log('OK: both landings, contact, rebound, all seven drawings at 20/30/60/120 fps');
