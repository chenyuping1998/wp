// Gate: the tease for the free games must rise (src/game/teaseFire.ts). An earlier version had the later reels pulse SLOWER,
// so the tension drained away just before the payoff, and nobody noticed: what a comment claims, a script has to hold.
//
// Usage: node design/check_anticipation.mjs
import { readFileSync } from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { FIRE_DRAWINGS, fireDrawing, fireHeight, fireMs } = await import(pathToFileURL(path.join(app, 'src/game/teaseFire.ts')).href);
const { frames } = JSON.parse(readFileSync(path.join(app, 'static/assets/sprites/lootKnight/fx/reel/reel_run.json'), 'utf8'));

const problems = [];
const LOW = 1, FULL = 2;
if (!(fireHeight(FULL) > fireHeight(LOW))) problems.push('the fire is no higher once the free games are won');
for (let reel = 0; reel < 5; reel++) {
	for (const magnitude of [LOW, FULL]) {
		const ms = fireMs(reel, magnitude);
		if (reel > 0 && !(ms < fireMs(reel - 1, magnitude))) problems.push(`reel ${reel} flickers no faster than reel ${reel - 1}`);
		if (ms < 60) problems.push(`reel ${reel}: a drawing every ${ms} ms is a strobe`);
		const seen = new Set();
		for (let t = 0; t < 1000; t += 10) seen.add(fireDrawing(reel, magnitude, t));
		if (seen.size !== FIRE_DRAWINGS) problems.push(`reel ${reel}: ${seen.size} of ${FIRE_DRAWINGS} drawings in a second`);
		for (const key of seen) if (!frames[key]) problems.push(`no drawing ${key}`);
	}
	if (!(fireMs(reel, LOW) > fireMs(reel, FULL))) problems.push(`reel ${reel}: the low fire is no calmer than the high one`);
}
for (const problem of problems) console.log(`  !! ${problem}`);
console.log(problems.length ? `${problems.length} problem(s) with the tease` : 'OK: the tease rises (height, reel by reel) and its drawings are there');
process.exit(problems.length ? 1 : 0);
