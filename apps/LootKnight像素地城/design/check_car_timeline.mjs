import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const app = fileURLToPath(new URL('../', import.meta.url));
const dir = path.join(app, 'static/assets/sprites/lootKnight/car');
const vite = await createServer({
	root: app,
	configFile: false,
	optimizeDeps: { noDiscovery: true, include: [] },
	server: { middlewareMode: true, watch: null, ws: false },
});
let timeline;
try {
	timeline = await vite.ssrLoadModule('/src/game/carTimeline.ts');
} finally {
	await vite.close();
}

const { CAR_SHEET, CAR_FPS, launchHolds, carLaunchStepAt, carDriveDrawingAt } = timeline;
const validIndex = (index, length) => Number.isInteger(index) && index >= 0 && index < length;
const positiveInt = (n) => Number.isInteger(n) && n > 0;

function checkAtlas(name) {
	const { frames } = JSON.parse(readFileSync(path.join(dir, name + '.json'), 'utf8'));
	const entries = Object.entries(frames);
	assert(entries.length > 0, name + ' has no frames');
	for (const [i, [key, frame]] of entries.entries()) {
		assert.equal(key, name + '_' + String(i).padStart(2, '0'), name + ' frame order');
		assert.equal(frame.sourceSize.h, CAR_SHEET.restHeight, key + ' source height');
	}
	return entries.length;
}

const launch = checkAtlas('car_launch');
const drive = checkAtlas('car_drive');
const rivalLaunch = checkAtlas('rival_launch');
const rivalDrive = checkAtlas('rival_drive');
const { sequence, rivalSequence, moveStep, smokeStep, driveTicks } = CAR_SHEET;

assert(sequence.length > 0 && sequence[0] === 0, 'Launch must start at its rest drawing');
assert(sequence.every((drawing) => validIndex(drawing, launch)), 'Launch sequence references a missing drawing');
assert(rivalSequence.length === sequence.length && rivalSequence[0] === 0, 'Rival launch sequence must match the steps');
assert(rivalSequence.every((drawing) => validIndex(drawing, rivalLaunch)), 'Rival launch sequence references a missing drawing');
assert(validIndex(moveStep, sequence.length) && validIndex(smokeStep, sequence.length),
	'Move or smoke step is outside the launch sequence');
assert(positiveInt(CAR_FPS) && positiveInt(driveTicks), 'Invalid drive loop timing');

function checkLaunch(holds, speed) {
	assert.equal(holds.length, sequence.length, speed + ' hold count');
	assert(holds.every(positiveInt), speed + ' contains an invalid hold');
	let elapsed = 0;
	for (const [step, hold] of holds.entries()) {
		assert.deepEqual(carLaunchStepAt((elapsed + hold / 2) / CAR_FPS, holds),
			{ step, drawing: sequence[step] }, speed + ' launch step ' + step);
		elapsed += hold;
	}
	return elapsed;
}

const normal = checkLaunch(launchHolds(false), 'Normal');
const turbo = checkLaunch(launchHolds(true), 'Turbo');
assert(turbo < normal, 'Turbo launch must be shorter than normal');
for (const count of [drive, rivalDrive]) {
	for (let i = 0; i <= count; i++) {
		assert.equal(carDriveDrawingAt((i + 0.5) * driveTicks / CAR_FPS, count), i % count,
			'Drive drawing order or wrap');
	}
}
console.log(`check_car_timeline OK — knight ${launch} launch / ${drive} drive, boss ${rivalLaunch} launch / ${rivalDrive} drive, ${normal} normal / ${turbo} turbo ticks`);
