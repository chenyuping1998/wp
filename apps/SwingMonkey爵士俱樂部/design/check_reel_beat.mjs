// Every phase of the beat, every tempo, tier and tease: the row must keep its lead, its order and its close on the beat.
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import ts from 'typescript';
const src = readFileSync(new URL('../src/game/reelBeat.ts', import.meta.url), 'utf8');
const dir = mkdtempSync(join(process.env.TEMP ?? tmpdir(), 'reelbeat-'));
writeFileSync(join(dir, 'reelBeat.mjs'), ts.transpileModule(src, { compilerOptions: { target: 'ES2022', module: 'ES2022' } }).outputText);
const R = await import(pathToFileURL(join(dir, 'reelBeat.mjs')));
rmSync(dir, { recursive: true });
let bad = 0, n = 0; const worst = {};
const fail = (why, c, row) => { if (bad++ < 8) console.error(why, JSON.stringify(c), row.map((v) => v.toFixed(0)).join(' ')); };
for (const [bpm, swing] of [[128, 0.64], [160, 0.6]]) {
	const beat = 60000 / bpm;
	for (const level of [0, 1, 2]) for (const feature of [false, true]) for (const rest of [false, true]) for (const tease of [[0, 0, 0, 0, 0], [0, 0, 0, 0, 1], [0, 0, 0, 1, 2], [0, 0, 1, 2, 3], [0, 0, 0, 1, 0]])
		for (let p = 0; p < 1; p += 0.01) {
			const lead = (rest ? R.LEAD_REST : R.LEAD_RUNNING)[level] + R.AIM_MS, toBeat = p * beat, teased = tease.map(Boolean);
			const row = R.planRow({ teased, level, feature, beat, swing, toBeat, lead });
			const c = { bpm, level, feature, rest, tease, p }; n++;
			if (row[0] < lead - 0.5) fail('first reel too soon', c, row);
			if (row.some((v, i) => i && v - row[i - 1] < 45)) fail('two reels on top of each other', c, row);
			const last = teased.includes(true) ? teased.indexOf(true) - 1 : 4;
			const phase = ((((row[last] - toBeat) / beat) % 1) + 1) % 1;
			const near = (x) => Math.abs(phase - x) < 0.01 || Math.abs(phase - x - 1) < 0.01 || Math.abs(phase - x + 1) < 0.01;
			if (!near(0) && !(level > 0 && near(swing))) fail('the row does not close on the beat', c, row);
			if (!teased.includes(true)) { const k = `${bpm} level ${level}${feature ? ' free game' : ''}${rest ? ' from rest' : ''}`; const w = (worst[k] ??= { max: 0, sum: 0, n: 0 }); w.max = Math.max(w.max, row[4]); w.sum += row[4]; w.n++; }
		}
}
for (const [k, w] of Object.entries(worst)) console.log(`${k}: closes ${(w.sum / w.n).toFixed(0)} ms after the result on average, ${w.max.toFixed(0)} at most`);
if (bad) { console.error(`reel beat: ${bad} of ${n} plans wrong`); process.exit(1); }
console.log(`reel beat: ${n} plans on the beat`);
