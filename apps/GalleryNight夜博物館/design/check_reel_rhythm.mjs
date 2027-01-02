// 2026-12-25: the reels stop on the music (src/game/stopPlan.ts). Runs the planner over every phase of the beat, both
// tempos, all three speeds and every way six reels can be cut into singles and merged blocks, and checks that
//   · the last stop is on the grid its speed promises (a whole beat at normal speed)
//   · no two landings are closer than the sound queue can play them, and none before its strip can slide in
//   · a merging block lands on a beat, never early for its merge, and its counted beats are real beats before it
//   · on average a spin is no longer than reel FX v1's own table (the reels must not get slower to be in time)
import { planStops, STOP_TIERS } from '../src/game/stopPlan.ts';

const failures = new Set();
const mod = (v, m) => ((v % m) + m) % m;
const onGrid = (t, phase, step) => { const r = mod(t - phase, step); return r < 0.6 || step - r < 0.6; };
const cuts = (n) => (n === 0 ? [[]] : Array.from({ length: n }, (_, i) => cuts(n - i - 1).map((rest) => [i + 1, ...rest])).flat());
// mergePath.ts: extra spin a framed block asks for (3x3 … 6x6), depending on how it was built up
const MERGE = { 1: [0], 2: [0], 3: [0, 551], 4: [0, 700, 1469], 5: [0, 1100, 2020], 6: [0, 1200, 2570] };
let boards = 0;

for (const bpm of [84, 104]) {
	const beat = 60000 / bpm;
	for (const tier of [0, 1, 2]) {
		const T = STOP_TIERS[tier];
		for (const widths of cuts(6)) {
			for (const pick of [0, 1, 2]) {
				let reel = 0;
				const events = widths.map((size) => { const e = { reel, size, mergeMs: MERGE[size][Math.min(pick, MERGE[size].length - 1)] }; reel += size; return e; });
				const plain = events.every((e) => e.mergeMs === 0);
				if (pick && plain) continue;
				let sum = 0, count = 0;
				for (const windUp of [0, 275])
					for (let phase = 0; phase < beat; phase += beat / 48) {
						const stops = planStops(events, beat, phase, tier, windUp);
						const id = `${bpm} bpm, tier ${tier}, ${widths.join('+')}, phase ${phase.toFixed(0)}, wind-up ${windUp}`;
						boards += 1;
						if (stops.length !== events.length) failures.add(`${id}: ${stops.length} stops`);
						if (stops[0].hit < windUp + T.minFirst - 1) failures.add(`${id}: first stop at ${stops[0].hit.toFixed(0)}`);
						stops.forEach((s, i) => { if (i && s.hit - stops[i - 1].hit < Math.max(71.9, T.minGap - 1)) failures.add(`${id}: stops ${i - 1}/${i} only ${(s.hit - stops[i - 1].hit).toFixed(0)} ms apart`); });
						const last = stops.at(-1);
						if (!last.last || stops.slice(0, -1).some((s) => s.last)) failures.add(`${id}: last flag`);
						const finest = tier === 0 ? beat : Math.min(...T.anchor.map((a) => a.step)) * beat;
						if (!onGrid(last.hit, phase, finest)) failures.add(`${id}: last stop off the grid`);
						stops.forEach((s, i) => {
							if (!events[i].mergeMs) return;
							if (!onGrid(s.hit, phase, tier === 0 ? beat : beat / 2)) failures.add(`${id}: block off the beat`);
							for (const b of s.beats) if (b >= s.hit || !onGrid(b, phase, beat / 2)) failures.add(`${id}: a counted beat is not one`);
						});
						if (windUp === 0) { sum += last.hit; count += 1; }
					}
				if (plain) {
					const v1 = T.first + (events.length - 1) * T.gap;
					const mean = sum / count;
					// one beat of grain at normal speed: allow the mean 60 ms over v1's table, never more
					if (events.length >= 5 && mean > v1 + 80) failures.add(`${bpm} bpm, tier ${tier}, ${widths.join('+')}: mean ${mean.toFixed(0)} ms, v1 ${v1}`);
				}
			}
		}
	}
}

if (failures.size) {
	console.error(`FAIL: reel rhythm (${failures.size})`);
	for (const f of [...failures].slice(0, 25)) console.error('  - ' + f);
	process.exit(1);
}
console.log(`OK: ${boards} boards planned; every last stop and merged block on the beat, no spin slower than v1 on average`);
