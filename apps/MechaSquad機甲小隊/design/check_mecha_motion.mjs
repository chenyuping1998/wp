// Every drawn act a symbol can play has all its drawings, in order, smooth, ending at rest, the idle
// schedule stays sparse and seamless, and every crew table names drawings its sheet has. node design/check_mecha_motion.mjs [--final: missing drawings fail]
import { readFileSync, readdirSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const need = createRequire(realpathSync(path.resolve('node_modules/vite/package.json')));
const { buildSync } = need('esbuild');
const out = buildSync({
	stdin: { contents: "export * from './src/game/symbolFrameAct'; export * from './src/game/symbolIdleMotion'; export * from './src/game/crewSheets'; export * from './src/game/mechFx';", resolveDir: process.cwd(), loader: 'ts' },
	bundle: true, format: 'esm', write: false, logLevel: 'error',
});
const m = await import(`data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`);
const ROOT = 'static/assets/sprites/mechaSquad';
const frames = (f) => Object.keys(JSON.parse(readFileSync(`${ROOT}/${f}`, 'utf8')).frames);
const drawn = new Set(['symbols/motion.json', 'scene/fx.json'].flatMap(frames));
const bad = [];
for (const [name, act] of Object.entries(m.FRAME_ACTS)) {
	for (const [key, w, h, ax, ay, dx, dy] of act.rows) {
		if (!drawn.has(`ms${key}`)) bad.push(`${name}: ${key} is not in the sheet`);
		if (![w, h, ax, ay, dx, dy].every(Number.isFinite)) bad.push(`${name}: ${key} has a broken row`);
	}
	// an act ends where the reel's own picture sits
	const [, , , , , dx, dy] = act.rows.at(-1);
	if (dx || dy) bad.push(`${name}: ends ${dx}, ${dy} off its cell`);
	// smooth: no drawing-to-drawing jump over 11 art px
	if (!name.endsWith('_fast')) act.rows.forEach((r, i) => i && Math.hypot(r[5] - act.rows[i - 1][5], r[6] - act.rows[i - 1][6]) > 11 && bad.push(`${name}: jumps at drawing ${i}`));
}
const all = [...new Set([...m.OBJECTS, 'W'])];
const waiting = [];
const different = (name) => new Set((m.FRAME_ACTS[name]?.rows ?? []).map((r) => r[0])).size;
for (const n of all) {
	// the order sheet's counts: 14 for a win, 8 for a stop, 12 at rest. Short ones still wait for their drawings.
	if (n !== 'CORE' && different(n) < 14) waiting.push(`${n} win ${different(n)}/14`);
	if (n !== 'W' && different(`${n}_land`) < 8) waiting.push(`${n} stop ${different(`${n}_land`)}/8`);
	if (different(`${n}_idle`) < 12) waiting.push(`${n} idle ${different(`${n}_idle`)}/12`);
	// fluid: 30 drawings a second, hardly one held (a stop, a win)
	for (const [act, least] of [[`${n}_land`, n === 'W' ? 0 : 30], [n, n === 'CORE' ? 0 : n === 'W' ? 14 : 34]])
		if (different(act) < least) bad.push(`${act}: only ${different(act)} different drawings`);
	// at most a quarter of the time moving, still at the shared clock's wrap (520 s)
	let moving = 0;
	for (let t = 0; t < 520000; t += 50) if (m.symbolIdleFrame(n, t, 0).actT >= 0) moving++;
	if (!moving || moving / 10400 > 0.25) bad.push(`${n}: idles ${((moving / 10400) * 100).toFixed(0)} % of the time`);
	if (Math.abs(m.symbolIdleFrame(n, 0, 1).actT - m.symbolIdleFrame(n, 520000, 1).actT) > 1) bad.push(`${n}: idle jumps at the clock's wrap`);
}
for (const f of readdirSync(`${ROOT}/cast`).filter((f) => f.endsWith('.json'))) {
	const n = frames(`cast/${f}`).length;
	const clip = f.slice(3, -5);
	if (n < 12 && !/_low|blink/.test(f)) bad.push(`${f}: ${n} drawings`);
	const tables = { ...m.CREW_ONCE, idle_blink: m.CREW_IDLE };
	const table = tables[clip];
	if (!table) continue;
	if (table.sequence.length !== table.holds.length) bad.push(`${clip}: ${table.sequence.length} steps, ${table.holds.length} holds`);
	if (Math.max(...table.sequence) >= n) bad.push(`${f}: the table asks for drawing ${Math.max(...table.sequence)} of ${n}`);
}
// the robots (design/cels/build_mecha_game.py, src/game/mechSheets.ts): every drawing named is in its sheet
for (const [name, f] of Object.entries(m.MECH_FX)) for (let i = 0; i < f.frames; i++) if (!drawn.has(`msFx_${name}${i}`)) bad.push(`msFx_${name}${i} is not in the sheet`);
for (let i = 0; i < 8; i++) if (!drawn.has(`msWstep${i}`)) bad.push(`msWstep${i} is not in the sheet`);
for (let i = 0; i < 14; i++) if (!drawn.has(`msCOREact${i}`)) bad.push(`msCOREact${i} is not in the sheet`);
if (waiting.length) {
	console.log(`WAITING FOR ART (${waiting.length}): ${waiting.join(', ')}`);
	if (process.argv.includes('--final')) bad.push('drawings are still missing');
}
if (bad.length) {
	console.error('FAIL:\n  - ' + bad.join('\n  - '));
	process.exit(1);
}
console.log(`OK: ${Object.keys(m.FRAME_ACTS).length} symbol acts complete, idles sparse and seamless, crew sheets full`);
