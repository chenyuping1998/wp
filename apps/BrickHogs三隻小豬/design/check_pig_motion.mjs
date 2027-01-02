// Every drawn act a symbol can play has all its drawings, in order, smooth, ending at rest, the idle
// schedule stays sparse and seamless, and every crew table names drawings its sheet has. node design/check_pig_motion.mjs [--final: missing drawings fail]
import { readFileSync, readdirSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const need = createRequire(realpathSync(path.resolve('node_modules/vite/package.json')));
const { buildSync } = need('esbuild');
const out = buildSync({
	stdin: { contents: "export * from './src/game/symbolFrameAct'; export * from './src/game/symbolIdleMotion'; export * from './src/game/crewSheets'; export * from './src/game/pigFx'; export * from './src/game/actSheets';", resolveDir: process.cwd(), loader: 'ts' },
	bundle: true, format: 'esm', write: false, logLevel: 'error',
});
const m = await import(`data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`);
const ROOT = 'static/assets/sprites/brickHogs';
const frames = (f) => Object.keys(JSON.parse(readFileSync(`${ROOT}/${f}`, 'utf8')).frames);
const drawn = new Set(['symbols/motion.json', 'scene/fx.json'].flatMap(frames));
const bad = [];
for (const [name, act] of Object.entries(m.FRAME_ACTS)) {
	for (const [key, w, h, ax, ay, dx, dy] of act.rows) {
		if (!drawn.has(`bh${key}`)) bad.push(`${name}: ${key} is not in the sheet`);
		if (![w, h, ax, ay, dx, dy].every(Number.isFinite)) bad.push(`${name}: ${key} has a broken row`);
	}
	// an act ends where the reel's own picture sits
	const [, , , , , dx, dy] = act.rows.at(-1);
	if (dx || dy) bad.push(`${name}: ends ${dx}, ${dy} off its cell`);
	// smooth: no drawing-to-drawing jump over 11 art px
	if (!name.endsWith('_fast')) act.rows.forEach((r, i) => i && Math.hypot(r[5] - act.rows[i - 1][5], r[6] - act.rows[i - 1][6]) > 11 && bad.push(`${name}: jumps at drawing ${i}`));
}
const all = [...m.OBJECTS];
const waiting = [];
const different = (name) => new Set((m.FRAME_ACTS[name]?.rows ?? []).map((r) => r[0])).size;
for (const n of all) {
	// the order sheet's counts: 14 for a win, 8 for a stop, 12 at rest. Short ones still wait for their drawings.
	if (different(n) < 14) waiting.push(`${n} win ${different(n)}/14`);
	if (different(`${n}_land`) < 8) waiting.push(`${n} stop ${different(`${n}_land`)}/8`);
	if (different(`${n}_idle`) < 12) waiting.push(`${n} idle ${different(`${n}_idle`)}/12`);
	// fluid: 30 drawings a second, hardly one held (a stop, a win)
	for (const [act, least] of [[`${n}_land`, 30], [n, 34]])
		if (different(act) < least) bad.push(`${act}: only ${different(act)} different drawings`);
	// at most a quarter of the time moving, still at the shared clock's wrap (520 s)
	let moving = 0;
	for (let t = 0; t < 520000; t += 50) if (m.symbolIdleFrame(n, t, 0).actT >= 0) moving++;
	if (!moving || moving / 10400 > 0.25) bad.push(`${n}: idles ${((moving / 10400) * 100).toFixed(0)} % of the time`);
	if (Math.abs(m.symbolIdleFrame(n, 0, 1).actT - m.symbolIdleFrame(n, 520000, 1).actT) > 1) bad.push(`${n}: idle jumps at the clock's wrap`);
}
for (const f of readdirSync(`${ROOT}/cast`).filter((f) => f.endsWith('.json') && f !== 'wolf.json')) {
	const n = frames(`cast/${f}`).length;
	const clip = f.slice(3, -5);
	if (n < 12 && !/_low|blink/.test(f)) bad.push(`${f}: ${n} drawings`);
	const tables = { ...m.CREW_ONCE, idle_blink: m.CREW_IDLE };
	const table = tables[clip];
	if (!table) continue;
	if (table.sequence.length !== table.holds.length) bad.push(`${clip}: ${table.sequence.length} steps, ${table.holds.length} holds`);
	if (Math.max(...table.sequence) >= n) bad.push(`${f}: the table asks for drawing ${Math.max(...table.sequence)} of ${n}`);
}
// effects, houses and the wolf: every drawing the tables name is in its sheet
for (const [name, f] of Object.entries(m.PIG_FX)) for (let i = 0; i < f.frames; i++) if (!drawn.has(`bhFx_${name}${i}`)) bad.push(`bhFx_${name}${i} is not in the sheet`);
const sheets = new Set(['houses/houses.json', 'cast/wolf.json', 'scene/sails.json'].flatMap(frames));
const want = (key) => sheets.has(key) || bad.push(`${key} is not in the sheet`);
for (const tier of [1, 2, 3]) for (const [act, n] of Object.entries(m.HOUSE_FRAMES)) for (let i = 0; i < n; i++) want(`bhHouse${tier}_${act}${i}`);
for (const key of ['bhHouse1_still0', 'bhHouse2_still0', 'bhHouse3_still0', 'bhHouse3_chimney1', 'bhHouse3_chimney2']) want(key);
for (const [clip, n] of Object.entries(m.WOLF_FRAMES)) for (let i = 0; i < n; i++) want(`bhWolf_${clip}${i}`);
for (let i = 0; i < 6; i++) want(`bhSails${i}`);
if (waiting.length) {
	console.log(`WAITING FOR ART (${waiting.length}): ${waiting.join(', ')}`);
	if (process.argv.includes('--final')) bad.push('drawings are still missing');
}
if (bad.length) {
	console.error('FAIL:\n  - ' + bad.join('\n  - '));
	process.exit(1);
}
console.log(`OK: ${Object.keys(m.FRAME_ACTS).length} symbol acts complete, idles sparse and seamless, crew sheets full`);
