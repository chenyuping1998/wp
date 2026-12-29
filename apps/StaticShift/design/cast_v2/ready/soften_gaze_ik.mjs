// The point at the board (clip 'gaze', both figures): the back arm snapped as it came home. 2026-12-15, Claude API
// review (B18b) confirmed on the DJ "upperArmB #81->#82 moves 24.1 px, 2.6 around it"; the same scan found the host's
// at the same time (elbow step 19.1, 4.5 around it). Front v31 plays gaze on every win under 1x.
//
//   node design/cast_v2/ready/soften_gaze_ik.mjs            # in place, static/assets/castSpine43/<who>/cast.json
//   node design/cast_v2/ready/soften_gaze_ik.mjs --check    # exit 1 unless both rigs carry exactly this
//
// Cause: the 'arm-back' IK is hard (no softness). The point throws its target far past the arm's reach (straight arm);
// coming home the target re-enters the reach at ~1.35 s and the elbow, straight until then, bends all at once: the
// upper arm turned 5 degrees in 1/120 s (elbow step 15.8 against 4-8 around it).
// Fix: soften that IK only while the arm comes home: softness 0 until 1.25 s (the point itself stays straight and as
// long as drawn), rising to 30 at 1.35 s, held to the clip's end (inside the reach it changes nothing; mixing back to
// idle returns the constraint's own 0). Measured with the kit's 4.3 runtime every 1/120 s: the elbow decelerates
// 14 -> 0.4 and restarts at <= 2.9 per step (host 10.7 -> 0.5, restarts <= 5.9), the clip's largest step stays the
// throw at 0.575 s (DJ 17.35, host 19.06, unchanged).
// Every key carries bendPositive (true, the constraint's) because a 4.x IK key without a field reads it as its
// default, not the constraint's (tooling-pitfalls, Spine 4.x IK keys).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const WANT = [
	{ mix: 1, softness: 0, bendPositive: true },
	{ time: 1.25, mix: 1, softness: 0, bendPositive: true },
	{ time: 1.35, mix: 1, softness: 30, bendPositive: true },
];
const check = process.argv.includes('--check');
let bad = 0;
for (const who of ['dj', 'host']) {
	const file = path.join(APP, 'static/assets/castSpine43', who, 'cast.json');
	const json = JSON.parse(fs.readFileSync(file, 'utf8'));
	const ik = json.constraints.find((c) => c.name === 'arm-back');
	if (!ik || ik.type !== 'ik' || ik.bendPositive !== true) throw new Error(`${who} arm-back IK not as measured (bendPositive true)`);
	const gaze = json.animations.gaze;
	if (check) {
		const ok = JSON.stringify(gaze.ik?.['arm-back'] ?? null) === JSON.stringify(WANT);
		console.log(`${who}: ${ok ? 'OK' : 'MISSING or STALE'} gaze arm-back softness`);
		if (!ok) bad++;
		continue;
	}
	gaze.ik = { ...(gaze.ik ?? {}), 'arm-back': WANT };
	fs.writeFileSync(file, JSON.stringify(json));
	console.log(`${who}: gaze arm-back softness 0 -> 30 over 1.25-1.35 s`);
}
process.exit(bad ? 1 : 0);
