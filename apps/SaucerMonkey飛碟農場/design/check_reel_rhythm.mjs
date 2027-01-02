// The stops against the music: every phase of the beat, every tier, base (112) and free game (140).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';
const here = path.dirname(fileURLToPath(import.meta.url));
const ts = createRequire(import.meta.url)('typescript');
const js = ts.transpileModule(fs.readFileSync(path.join(here, '../src/game/stopPlan.ts'), 'utf8'), { compilerOptions: { module: 'ESNext', target: 'ES2022' } }).outputText;
const { planStops } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'));
let bad = 0;
const V1 = [[260, 235], [130, 117.5], [83, 75]]; // reel FX v1, the pace the player had
for (const bpm of [112, 140]) for (const tier of [0, 1, 2]) for (const cold of [0]) {
	if (cold && bpm === 112) continue;
	const beat = 60000 / bpm, windUp = cold ? [0, 0, 0][tier] : 0;
	let sum = 0, max = 0, off = 0, uneven = 0, close = 1e9; const N = 200;
	for (let i = 0; i < N; i++) {
		const phase = (i / N) * beat, stops = planStops(Array.from({ length: 5 }, (_, r) => ({ reel: r, size: 1, mergeMs: 0 })), beat, phase, tier, windUp);
		const h = stops.map((s) => s.hit), g = h.slice(1).map((x, k) => x - h[k]), last = h[4];
		sum += last; max = Math.max(max, last); close = Math.min(close, ...g);
		const step = beat / [1, 4, 8][tier], into = (((last - phase) % step) + step) % step;
		if (Math.min(into, step - into) > 1) off++;
		if (Math.max(...g) - Math.min(...g) > 1) uneven++;
	}
	const v1 = V1[tier][0] + 4 * V1[tier][1], mean = sum / N, ok = !off && !uneven && mean <= v1 * 1.02 + 5;
	if (!ok) bad++;
	console.log(`${ok ? 'ok ' : 'BAD'} ${bpm} bpm turbo ${tier}${cold ? ' from rest' : ''}: last stop ${mean.toFixed(0)} ms on average (was ${v1.toFixed(0)}), at most ${max.toFixed(0)}, closest pair ${close.toFixed(0)}${off ? `, ${off} off the beat` : ''}${uneven ? `, ${uneven} uneven` : ''}`);
}
if (bad) { console.error('reel rhythm: the stops miss the beat or keep the player waiting'); process.exit(1); }
