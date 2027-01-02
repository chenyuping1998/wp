// Every drawn act a symbol can play has all its drawings, in order, smooth, ending at rest, the idle
// schedule stays sparse and seamless, and every crew table names drawings its sheet has. node design/check_zombie_motion.mjs
import { readFileSync, readdirSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const need = createRequire(realpathSync(path.resolve('node_modules/vite/package.json')));
const { buildSync } = need('esbuild');
const out = buildSync({
	stdin: { contents: "export * from './src/game/symbolFrameAct'; export * from './src/game/symbolIdleMotion'; export * from './src/game/crewSheets';", resolveDir: process.cwd(), loader: 'ts' },
	bundle: true, format: 'esm', write: false, logLevel: 'error',
});
const m = await import(`data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`);
const ROOT = 'static/assets/sprites/zombieSiege';
const frames = (f) => Object.keys(JSON.parse(readFileSync(`${ROOT}/${f}`, 'utf8')).frames);
const drawn = new Set(['symbols/acts.json', 'symbols/motion.json', 'fx/parts.json'].flatMap(frames));
const bad = [];
for (const [name, act] of Object.entries(m.FRAME_ACTS)) {
	for (const [key, w, h, ax, ay, dx, dy] of act.rows) {
		if (!drawn.has(`zs${key}`)) bad.push(`${name}: ${key} is not in the sheet`);
		if (![w, h, ax, ay, dx, dy].every(Number.isFinite)) bad.push(`${name}: ${key} has a broken row`);
	}
	// an act ends where the reel's own picture sits
	const [, , , , , dx, dy] = act.rows.at(-1);
	if (dx || dy) bad.push(`${name}: ends ${dx}, ${dy} off its cell`);
	// smooth: no drawing-to-drawing jump over 11 art px
	if (!name.endsWith('_fast')) act.rows.forEach((r, i) => i && Math.hypot(r[5] - act.rows[i - 1][5], r[6] - (r[7] ?? 0) - act.rows[i - 1][6] + (act.rows[i - 1][7] ?? 0)) > 11 && bad.push(`${name}: jumps at drawing ${i}`));
}
const all = [...m.OBJECTS, ...m.SURVIVORS, ...m.ZOMBIES, 'W'];
const different = (name) => new Set((m.FRAME_ACTS[name]?.rows ?? []).map((r) => r[0])).size;
for (const n of all) {
	if (!m.ZOMBIES.includes(n) && different(n) < 24) bad.push(`${n}: win has ${different(n)} drawings`);
	// a stop is a whole act, not a settle: long enough to go on after the reel has sprung back, up off the card, and down in time
	if (n !== 'W') {
		const rows = m.FRAME_ACTS[`${n}_land`]?.rows ?? [];
		const ms = m.frameActMs(`${n}_land`);
		if (ms < 1200 || ms > 1400) bad.push(`${n}: a stop takes ${ms.toFixed(0)} ms`);
		const top = (r) => r[4] - r[6];
		const rest = top(rows.at(-1));
		const high = Math.max(...rows.slice(12, 22).map(top)) - rest;
		if (high < (m.OBJECTS.includes(n) ? 15 : 7)) bad.push(`${n}: a stop only goes ${high.toFixed(0)} dots up after the reel is still`);
		if (rows.slice(Math.ceil(m.LAND_DOWN_MS / (1000 / 30))).some((r) => Math.abs(r[5]) > 6 || r[6] < -6)) bad.push(`${n}: still off its card after ${m.LAND_DOWN_MS} ms`);
	}
	if (n !== 'W' && different(`${n}_land`) < 28) bad.push(`${n}: landing has ${different(`${n}_land`)} drawings`);
	if (different(`${n}_idle`) < 20) bad.push(`${n}: idle has ${different(`${n}_idle`)} drawings`);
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
// a zombie shot off its card (design/cels/zombie_ko.py): every drawing ZombieStage asks for
const ko = new Set(frames('symbols/ko.json'));
for (const z of m.ZOMBIES) for (const [tag, n] of [['f', 16], ['c', 4], ['s', 5], ['p', 8]]) for (let i = 1; i <= n; i++) if (!ko.has(`zsKo${z}${tag}${i}`)) bad.push(`zsKo${z}${tag}${i} is not in the sheet`);
// a volley: one shot a gap, no drawing under two frames at full speed, ends standing
for (const hero of ['sheriff', 'cheer', 'courier']) for (const clip of ['shoot', 'reshoot']) for (const gap of [28, 30.5, 32]) {
	const one = m.volley(hero, clip, 1, gap, 0);
	const four = m.volley(hero, clip, 4, gap, 9);
	const more = m.tableFrames(four.table) - m.tableFrames(one.table);
	if (Math.abs(more - 3 * gap - 9) > 0.01) bad.push(`${hero} ${clip}: four shots are ${more.toFixed(1)} frames longer, want ${3 * gap + 9}`);
	if (four.release - one.release !== 9) bad.push(`${hero} ${clip}: the first shot does not wait for the beat`);
	for (let n = 0; n < 4; n++) if (m.drawingAt(four.table, four.release + n * gap + 0.01, false) !== 6) bad.push(`${hero} ${clip}: shot ${n + 1} is not on the firing drawing`);
	if (Math.min(...four.table.holds) < 1.9) bad.push(`${hero} ${clip}: a drawing is held ${Math.min(...four.table.holds).toFixed(1)} frames`);
	if (four.table.sequence.at(-1) !== m.CREW_ONCE[clip].sequence.at(-1)) bad.push(`${hero} ${clip}: does not end standing`);
}
if (bad.length) {
	console.error('FAIL:\n  - ' + bad.join('\n  - '));
	process.exit(1);
}
console.log(`OK: ${Object.keys(m.FRAME_ACTS).length} symbol acts complete, idles sparse and seamless, crew sheets full`);
