// Gate: the reels land on the music's grid (src/game/reelBeat.ts), at every speed, with and without a tease, from a
// running pre-spin and from rest, whenever the result happens to come in.
//
// The plan is run against a stand-in audio context whose clock is the test's own, and each strip is then played with
// the engine's arithmetic (utils-slots createReelForSpinning: prepareToSpin, scheduledSlide, reelOvershootMotion).
//
// Usage: node design/check_reel_beat.mjs
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const load = (file) => import(pathToFileURL(path.join(app, 'src/game', file)).href);

let clock = 0;
globalThis.performance = { now: () => clock };
const { musicClock } = await load('musicClock.ts');
const { createReelBeat, MS_PER_CELL } = await load('reelBeat.ts');

const CELL = 147;
const REELS = 5;
const FRAME = 1000 / 60;
const failures = [];
const fail = (message) => failures.length < 20 && failures.push(message);
const rows = [];

for (const track of ['base', 'freespin', 'slash']) {
	for (const level of [0, 1, 2]) {
		for (const fromRest of [false, true]) {
			for (const teaseFrom of [Infinity, 2]) {
				const beat = createReelBeat(CELL, REELS);
				const context = { state: 'running', get currentTime() { return clock / 1000; } };
				const stats = { first: [], last: [], speed: [], early: [], late: [] };
				for (let trial = 0; trial < 240; trial++) {
					clock = 100_000 + trial * 977.13;
					musicClock.start(context, 100, track); // beat 1 at t = 100 s
					const pressed = clock;
					const plans = [];
					for (let reel = 0; reel < REELS; reel++) {
						plans.push(beat.plan({ reel, level, teased: reel >= teaseFrom, fromRest }));
					}
					const beatMs = musicClock.beatMs();
					const onGrid = (at, perBeat) => {
						const x = ((at - 100_000) / beatMs) * perBeat;
						return Math.abs(x - Math.round(x)) < 0.002;
					};
					plans.forEach((plan, reel) => {
						const label = `${track} L${level} ${fromRest ? 'rest' : 'running'} tease>=${teaseFrom} reel ${reel}`;
						if (!onGrid(plan.at, [2, 4, 8][level])) fail(`${label}: lands off the grid`);
						if (level === 0 && reel % 2 === 0 && teaseFrom === Infinity && !onGrid(plan.at, 1)) fail(`${label}: reels 1, 3, 5 must land on beats`);
						// ── the engine's side ──
						const options = beat.options(reel, level);
						const perMs = options.reelSpinSpeed / CELL;
						const padding = Math.max(0, Math.round(perMs * options.reelStopSchedule.firstMs - 7));
						if (padding !== plan.cells - 7) fail(`${label}: the engine would build ${padding + 7} cells, not ${plan.cells}`);
						if (reel && plan.cells < plans[reel - 1].cells) fail(`${label}: a shorter strip than the reel before it`);
						const T = options.reelStopSchedule.landAt - pressed;
						const launch = options.reelLaunch;
						const area = launch ? (launch.back + 1) / 4 - launch.back / 3 : 0;
						const cruise = launch ? (plan.cells * CELL) / (T - launch.delayMs - launch.ms * (1 - area)) : (plan.cells * CELL) / T;
						if (launch && T <= (launch.delayMs + launch.ms) * 1.05) fail(`${label}: no room for the launch (${Math.round(T)} ms)`);
						const msPerCell = CELL / cruise;
						stats.speed.push(msPerCell);
						if (msPerCell < [18, 14, 11][level] || msPerCell > MS_PER_CELL[level] * 1.35) fail(`${label}: strip runs at ${msPerCell.toFixed(1)} ms a cell`);
						// touchdown is seen on the first frame after the appointment
						stats.early.push(plan.at - options.reelStopSchedule.landAt);
						stats.late.push(options.reelStopSchedule.landAt + FRAME - plan.at);
						// the landing: past the stop by less than a cell, at rest before the next reel hits
						const { outMs, returnMs, size } = options.reelLandOvershoot;
						const braking = (2 * (cruise * outMs - CELL * size)) / outMs ** 2;
						const peak = ((cruise * cruise) / braking) * 0.5;
						if (peak >= CELL) fail(`${label}: overshoots ${(peak / CELL).toFixed(2)} cells: the row above would show`);
						const next = plans[reel + 1];
						if (next && outMs + returnMs > next.at - plan.at + FRAME) fail(`${label}: still swinging when the next reel lands`);
					});
					stats.first.push(plans[0].at - pressed);
					stats.last.push(plans[4].at - pressed);
				}
				const mean = (list) => list.reduce((a, b) => a + b, 0) / list.length;
				rows.push({
					track, level, start: fromRest ? 'rest' : 'running', tease: teaseFrom === Infinity ? '-' : 'reel 3 on',
					first: `${Math.round(Math.min(...stats.first))}-${Math.round(Math.max(...stats.first))} (${Math.round(mean(stats.first))})`,
					last: Math.round(mean(stats.last)),
					'ms/cell': `${Math.min(...stats.speed).toFixed(0)}-${Math.max(...stats.speed).toFixed(0)}`,
				});
			}
		}
	}
}

// ── without music nothing waits: the same gaps, counted from the result ──
musicClock.stop();
clock = 5000;
const silent = createReelBeat(CELL, REELS);
const plan = Array.from({ length: REELS }, (_, reel) => silent.plan({ reel, level: 0, teased: false, fromRest: false }));
if (plan[0].at - clock > 240) fail(`without music the first reel still waits ${Math.round(plan[0].at - clock)} ms`);
const gaps = plan.slice(1).map((stop, i) => stop.at - plan[i].at);
if (Math.max(...gaps) - Math.min(...gaps) > 0.01) fail('without music the gaps are uneven');

console.table(rows);
if (failures.length) {
	console.error('FAIL: reel rhythm');
	failures.forEach((failure) => console.error(`  - ${failure}`));
	process.exit(1);
}
console.log('OK: every stop is on the grid; reels 1, 3, 5 on beats; strips whole, in one pull, at rest before the next hit');
