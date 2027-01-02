// Gate: the reels land on the music's grid (src/game/reelBeat.ts) in every track, normal and Turbo, teased or not, from
// the running pre-spin and from rest, whenever the result comes in; and the start pulls a strip up by half a cell or
// more but never past the one hidden row under the board.
//
// The plan runs on a stand-in music clock, and each strip is measured with the engine's own arithmetic
// (utils-slots createReelForSpinning: rampStart, scheduledSlide).
//
// Usage: node design/check_reel_beat.mjs
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const load = (file) => import(pathToFileURL(path.join(app, 'src/game', file)).href);

let clock = 0;
globalThis.performance = { now: () => clock };
const { musicClock } = await load('musicClock.ts');
const { TEASE_BEATS, createReelBeat, turnMs } = await load('reelBeat.ts');
const { REEL_FX_V1_MS_PER_CELL: MS, reelFxV1SpinOptions } = await load('reelFxV1.ts');

const CELL = 168;
const REELS = 5;
const ROWS = 6;
const failures = [];
const fail = (message) => failures.length < 20 && failures.push(message);
const rows = [];
/** back.in(s) as a speed: what it covers over its time, and how far it goes the other way first (both x speed x ms) */
const area = (s) => (s + 1) / 4 - s / 3;
const pull = (s) => s ** 4 / (12 * (s + 1) ** 3);
const checkPull = (cells, label) => {
	if (cells < 0.35) fail(`${label}: the strip is pulled up only ${cells.toFixed(2)} cells`);
	if (cells > 0.95) fail(`${label}: pulled up ${cells.toFixed(2)} cells, the strip's end would show`);
};

for (const level of [0, 1]) {
	const { durationMs, back } = reelFxV1SpinOptions(CELL, level).reelStartRamp;
	const cells = (pull(back) * durationMs) / MS[level];
	checkPull(cells, `pre-spin L${level}`);
	// past this the engine drops the ramp for its old slide
	if ((area(back) * durationMs) / MS[level] > ROWS) fail(`pre-spin L${level}: the ramp needs more strip than there is`);
	if (Math.abs(turnMs(level, false) - (durationMs * back) / (back + 1)) > 1) fail(`pre-spin L${level}: the jolt is not where the strip turns`);
}

for (const track of ['base', 'freespin', 'super', 'dawn']) {
	for (const level of [0, 1]) {
		for (const fromRest of [false, true]) {
			for (const teaseFrom of [Infinity, 2]) {
				const beat = createReelBeat(CELL, REELS, ROWS);
				const stats = { first: [], last: [], speed: [], pull: [] };
				for (let trial = 0; trial < 240; trial++) {
					clock = 100_000 + trial * 977.13;
					musicClock.set({ paused: false, get currentTime() { return (clock - 100_000) / 1000; } }, track);
					// the strips turn on a sixteenth (Turbo: a thirty-second), soon after the press
					const turnAt = beat.start(level, fromRest);
					const turnGrid = ((turnAt - 100_000) / musicClock.beatMs()) * [4, 8][level];
					if (Math.abs(turnGrid - Math.round(turnGrid)) > 0.002) fail(`${track} L${level} ${fromRest ? 'rest' : 'running'}: turns off the grid`);
					if (turnAt - clock > [400, 220][level]) fail(`${track} L${level}: turns ${Math.round(turnAt - clock)} ms after the press`);
					if (!fromRest) {
						const ramp = beat.options(0, level).reelStartRamp;
						checkPull((pull(ramp.back) * ramp.durationMs) / MS[level], `${track} pre-spin L${level}`);
					}
					const plans = Array.from({ length: REELS }, (_, reel) => beat.plan({ reel, level, teased: reel >= teaseFrom, fromRest }));
					const beatMs = musicClock.beatMs();
					plans.forEach((plan, reel) => {
						const label = `${track} L${level} ${fromRest ? 'rest' : 'running'} tease>=${teaseFrom} reel ${reel}`;
						const x = ((plan.at - 100_000) / beatMs) * [2, 8][level];
						if (Math.abs(x - Math.round(x)) > 0.002) fail(`${label}: lands off the grid`);
						if (level === 0 && reel % 2 === 0 && teaseFrom === Infinity && Math.round(x) % 2) fail(`${label}: reels 1, 3, 5 must land on beats`);
						const gap = reel ? (plan.at - plans[reel - 1].at) / beatMs : 0;
						if (reel && Math.abs(gap - (reel >= teaseFrom ? TEASE_BEATS[level] : 1 / [2, 8][level])) > 0.001) fail(`${label}: ${gap.toFixed(3)} beats after the one before`);
						const options = beat.options(reel, level);
						if (Math.round(options.reelStopSchedule.firstMs / MS[level]) !== plan.cells) fail(`${label}: the engine would not build ${plan.cells} cells`);
						if (plan.cells < ROWS || (reel && plan.cells < plans[reel - 1].cells)) fail(`${label}: strip too short (${plan.cells})`);
						const T = plan.landAt - clock;
						const launch = options.reelLaunch;
						if (launch && T <= (launch.delayMs + launch.ms) * 1.05) fail(`${label}: no room for the launch (${Math.round(T)} ms)`);
						const cruise = plan.cells / (launch ? T - launch.delayMs - launch.ms * (1 - area(launch.back)) : T);
						stats.speed.push(1 / cruise);
						if (1 / cruise < [20, 13][level] || 1 / cruise > MS[level] * 1.35) fail(`${label}: strip runs at ${(1 / cruise).toFixed(1)} ms a cell`);
						if (launch) {
							const cells = pull(launch.back) * launch.ms * cruise;
							stats.pull.push(cells);
							checkPull(cells, label);
						}
					});
					stats.first.push(plans[0].at - clock);
					stats.last.push(plans[4].at - clock);
				}
				const mean = (list) => Math.round(list.reduce((a, b) => a + b, 0) / list.length);
				const range = (list, d) => (list.length ? `${Math.min(...list).toFixed(d)}-${Math.max(...list).toFixed(d)}` : '-');
				rows.push({ track, level, start: fromRest ? 'rest' : 'running', tease: teaseFrom === Infinity ? '-' : 'reel 3 on', first: `${range(stats.first, 0)} (${mean(stats.first)})`, last: mean(stats.last), 'ms/cell': range(stats.speed, 0), 'pull, cells': range(stats.pull, 2) });
			}
		}
	}
}

// without music nothing waits: the same gaps, counted from the result
musicClock.set(null, 'base');
clock = 5000;
const silent = createReelBeat(CELL, REELS, ROWS);
const plan = Array.from({ length: REELS }, (_, reel) => silent.plan({ reel, level: 0, teased: false, fromRest: false }));
if (plan[0].at - clock > 240) fail(`without music the first reel still waits ${Math.round(plan[0].at - clock)} ms`);

if (process.argv.includes('--table') || failures.length) console.table(rows);
if (failures.length) {
	console.error('FAIL: reel rhythm');
	failures.forEach((failure) => console.error(`  - ${failure}`));
	process.exit(1);
}
console.log('OK: every stop on the grid (reels 1, 3, 5 on beats), strips long enough, the start pulls up half a cell');
