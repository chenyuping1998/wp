// The timetables of the reels, the volleys, the tally, the win lines and the big win (src/game/beatPlan.ts) at the three
// tempi of the music, from sixty starting moments inside a bar each: what the player waits for is on a beat, the run to
// it is even, nothing runs backwards, and nothing is so far off that the game feels slower than before the music led it.
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const P = await import(pathToFileURL(path.join(root, 'src/game/beatPlan.ts')).href);

const errors = new Set();
const must = (ok, what) => { if (!ok) errors.add(what); };
const range = (n) => Array.from({ length: n }, (_, i) => i);
const mean = (v) => v.reduce((a, b) => a + b, 0) / v.length;
const report = [];

for (const [name, bpm, k] of [['base', 100, 1], ['fs_scarlett', 126, 0.85], ['fs_delilah', 108, 0.85]]) {
	const beat = 60000 / bpm;
	const grid = (beats, from) => Math.ceil(from / (beats * beat) - 0.02 / beats) * beats * beat;
	const on = (t, beats) => Math.abs(t / (beats * beat) - Math.round(t / (beats * beat))) < 1e-6;
	const rising = (list) => list.every((t, i) => !i || t > list[i - 1]);
	const took = { spin: [], collect: [], line: [] };
	for (const from of range(60)) {
		const now = 10_000 + (from / 60) * 4 * beat;
		const plain = P.reelStops({ now, teased: range(5).map(() => false), beat, grid, table: { firstMs: 260, gapMs: 235 } });
		must(on(plain[4], 1) && plain.every((t) => on(t, 0.25)) && rising(plain), `${name}: five reels are not a run of sixteenths up to the beat`);
		must(plain[0] - now >= P.FIRST_STOP_MS - 0.02 * beat, `${name}: the first reel stands before it has turned`);
		took.spin.push(plain[4] - now);
		const tease = P.reelStops({ now, teased: [false, false, false, true, true], beat, grid, table: { firstMs: 260, gapMs: 235 } });
		must(rising(tease) && on(tease[3], 1) && on(tease[4], 1) && tease[3] - tease[2] >= 2.4 * beat && tease[4] - tease[3] >= 3.4 * beat, `${name}: a teased reel is off the beat or too quick`);
		for (const count of [1, 3, 6, 9, 15]) for (const factors of [0, 1, 2, 3]) {
			const c = P.collectPlan({ now, factors, beat, grid, moves: { windMs: 267, staggerMs: 150, flightMs: 510, stepMs: 430, holdMs: 560, count, k } });
			must(on(c.hits[0], 0.5) && on(c.sealAt, 0.5) && (factors === 0 || on(c.steps[0], 1)), `${name}: a collect's shot or stamp is off the beat`);
			must(rising(c.hits) && rising(c.lands) && rising(c.steps) && c.lands.every((t, i) => t > c.hits[i]) && (c.steps[0] ?? c.sealAt) > c.lands[count - 1] && c.endAt > c.sealAt, `${name}: a collect runs out of order`);
			must(c.hits[count - 1] - c.hits[0] <= 1100, `${name}: a volley of ${count} takes ${Math.round(c.hits[count - 1] - c.hits[0])} ms`);
			if (count === 3 && factors === 1) took.collect.push(c.endAt - now);
			if (count <= 6 && factors) { const plain = grid(1, c.hits[0] + (count - 1) * beat / 4 + (c.lands[0] - c.hits[0]) + 0.3 * beat); must(c.steps[0] <= plain + 1, `${name}: the gallop of ${count} costs a beat`); }
		}
		const n = P.nailPlan({ now, arriveMs: 320, beat, grid, moves: { windMs: 460, staggerMs: 170, flightMs: 260, stepMs: 0, holdMs: 360, count: 4, k: 1 } });
		must(on(n.arriveAt, 1) && n.lands.every((t) => on(t, 0.25)) && n.arriveAt - 320 > n.lands[3] - 1, `${name}: the heroine lands off the beat or before her posters`);
		const line = P.linePlan({ now, last: 4, quick: name !== 'base', beat, grid });
		must(on(line.hits[4], 0.5) && rising(line.hits) && line.hits[0] >= now - 0.03 * beat, `${name}: a win line ends off the beat`);
		took.line.push(line.hits[4] - now);
		// she draws while the last reel settles: never before it stands, never rushed, and sooner than the handler could
		const last = plain[4], lead = P.leadInPlan({ lastStopAt: last, settleMs: 575, drawMs: 460, beat, grid });
		must(on(lead.shotAt, 0.5) && lead.shotAt - last >= 560 && lead.shotAt - last <= 1.6 * beat && lead.drawAt >= last - 1 && lead.shotAt - lead.drawAt >= 0.8 * 460 - 1, `${name}: the draw while the reels settle is off the beat or rushed`);
		const ready = P.collectPlan({ now: last + 540, factors: 1, beat, grid, first: lead.shotAt, moves: { windMs: 267, staggerMs: 150, flightMs: 510, stepMs: 430, holdMs: 560, count: 3, k } });
		must(ready.hits[0] === lead.shotAt && rising(ready.hits) && rising(ready.lands), `${name}: a collect she drew for early runs out of order`);
		// a plaque follows the lines: on the beat with the lines, one bar on, and the lines let go before its pick-up
		const big = P.linePlan({ now, last: 4, quick: name !== 'base', beat, grid, big: true }), build = P.buildPlan(big.hits[4], beat);
		must(on(big.hits[4], 1) && on(build.plaqueAt, 1) && build.holdMs > 1200 && big.hits[4] + build.holdMs + Math.max(300, 0.75 * beat + 90) <= build.plaqueAt + 41, `${name}: the bar up to the plaque does not fit`);
		const load = P.loadPlan({ now, count: 8, fillsAfter: (i) => i === 4, beat, grid, k });
		must(rising(load.loads) && on(load.levels[4], 0.5) && load.loads[5] > load.levels[4], `${name}: the cylinder loads out of order`);
		must(load.levels[4] - load.loads[4] >= P.LEVEL_WIND_MS - 0.03 * beat && load.loads[0] - now >= P.ROUND_FLIGHT_MS - 0.03 * beat, `${name}: no time for a round to fly in or the cylinder to spin`);
		for (const count of [1, 3, 5]) {
			const pay = P.payPlan({ now, count, beat, grid, k });
			must(rising([...pay.lands, Infinity]) && on(pay.lands[count - 1], 0.5) && pay.lands[0] - pay.flight >= now - 0.03 * beat, `${name}: amounts reach the WIN off the beat`);
		}
	}
	for (const [alias, x] of [['big', 21], ['superwin', 30], ['mega', 77], ['epic', 640], ['max', 10000]]) {
		const hit = 4 * beat, stages = P.winClimb({ x, alias, hit, beat });
		must(stages.every((s) => on(s.at, 1)) && stages[stages.length - 1].tier === alias, `${name}: ${alias} plaques off the beat`);
		for (const s of stages) if (P.TIER_FLOOR[s.tier] && s.at > hit) must(Math.abs(P.climbValue(stages, s.at) - P.TIER_FLOOR[s.tier]) < 1e-6, `${name}: ${alias} the count is not at ${s.tier}'s floor when it lands`);
		const end = stages[stages.length - 1].until;
		must(P.climbValue(stages, end) === x, `${name}: ${alias} does not end on the win`);
		let last = -1;
		for (let t = hit - 200; t < end + 400; t += 7) { const v = P.climbValue(stages, t); must(v >= last && v <= x, `${name}: ${alias} the count runs back`); last = v; }
		must(end - hit < 16_500, `${name}: ${alias} takes ${Math.round((end - hit) / 1000)} s`);
	}
	must(mean(took.spin) < 1200, `${name}: a spin takes ${Math.round(mean(took.spin))} ms to stand (1200 with the old table)`);
	report.push(`${name} spin ${Math.round(mean(took.spin))} / collect ${Math.round(mean(took.collect))} / line ${Math.round(mean(took.line))} ms`);
}
for (const beat of [null]) {
	const grid = (_b, from) => from, t = P.reelStops({ now: 0, teased: [false, false, false, false, false], beat, grid, table: { firstMs: 260, gapMs: 235 } });
	must(t[0] === 260 && t[4] === 1200, 'without music the reels must keep their own table');
}
if (errors.size) { console.error([...errors].join('\n')); process.exit(1); }
console.log(`check_beat_plan: ${report.join('; ')}; all on the beat`);
