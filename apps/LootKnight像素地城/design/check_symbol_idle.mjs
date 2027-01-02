// Gate: every symbol has its own idle act, and the cells of a settled board take turns at it.
//
//   node design/check_symbol_idle.mjs [--report]
//
// Review 2026-10-27 (5.3): "could benefit from individual symbol animations, as it currently feels too static."
// Checks src/game/symbolIdleMotion.ts, symbolFrameAct.ts (`idle`) and idlePhase.ts:
//   coverage    every board symbol has an act: its own drawings, all in the atlas, or (W, CAR) a motion that can be seen
//   distinct    no two symbols share a drawing; the two motions differ
//   rest        an act begins and ends on the resting pose; most of a cycle is rest
//   wrap-safe   every cycle divides the shared idle clock's 520 s
//   turns       neighbours (diagonals too) are out of step, the phases cover the circle, and at most 30 % of the board
//               is at it at any moment, whatever is on it
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url'; // file URL: a bare E:\ path is not a valid ESM specifier on Windows

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const load = (file) => import(pathToFileURL(path.join(appRoot, 'src/game', file)).href);
const read = (file) => fs.readFileSync(path.join(appRoot, file), 'utf8');
const { IDLE_SPECS, symbolIdleFrame } = await load('symbolIdleMotion.ts');
const { ACTS, frameActMs } = await load('symbolFrameAct.ts');
const { IDLE_WRAP_MS } = await load('idleSway.ts');
const { idlePhase, VISIBLE_ROWS, VISIBLE_REELS } = await load('idlePhase.ts');
const { numReels, numRows } = (await load('config.ts')).default;
const REPORT = process.argv.includes('--report');

const problems = [];
const atlas = (name) => JSON.parse(read(`static/assets/sprites/lootKnight/symbolFrames/${name}.json`)).frames;
const stops = atlas('stop_frames');
const frames = { ...atlas('sym_frames'), ...stops };
const infoMap = read('src/game/constants.ts').match(/SYMBOL_INFO_MAP\s*=\s*\{([\s\S]*?)\n\}/)[1];
const symbols = [...infoMap.matchAll(/^\s*([A-Z][A-Z0-9]*)\s*:/gm)].map((m) => m[1]);

// ── each its own act ─────────────────────────────────────────────────────────────────────────────────────────────
const sprite = read('src/components/SymbolSprite.svelte');
for (const part of ['symbolIdleFrame(', '!props.dim', 'blur <= 0.01']) if (!sprite.includes(part)) problems.push(`SymbolSprite.svelte: no \`${part}\` (the idle must be drawn, and not on a dimmed or moving cell)`);
const seen = new Map();
const traces = {};
for (const name of symbols) {
	const spec = IDLE_SPECS[name];
	if (!spec) { problems.push(`${name}: no idle act`); continue; }
	if (IDLE_WRAP_MS % spec.cycleMs) problems.push(`${name}: its cycle of ${spec.cycleMs} ms does not divide the idle clock's ${IDLE_WRAP_MS} ms`);
	if (spec.actMs > spec.cycleMs * 0.5) problems.push(`${name}: ${spec.actMs} ms of every ${spec.cycleMs} ms is no rest`);
	const act = ACTS.idle[name];
	if (act) {
		if (new Set(act.keys).size < 10) problems.push(`${name}: ${new Set(act.keys).size} idle drawings, 10 are asked for`);
		if (Math.abs(frameActMs(name, 'idle') - spec.actMs) > 1) problems.push(`${name}: the drawings take ${frameActMs(name, 'idle').toFixed(0)} ms, the act ${spec.actMs}`);
		for (const key of act.keys) {
			const f = frames[key];
			if (!f) { problems.push(`${name}: ${key} is in neither atlas`); continue; }
			const place = (key in stops ? 'stop' : 'sym') + JSON.stringify(f.frame);
			if (seen.has(place)) problems.push(`${key} is the same drawing as ${seen.get(place)}`);
			seen.set(place, key);
		}
	} else {
		let [offset, turn, scale] = [0, 0, 0];
		traces[name] = [];
		for (let t = 0; t <= spec.actMs; t += 10) {
			const f = spec.frame(t);
			offset = Math.max(offset, Math.hypot(f.dx, f.dy));
			turn = Math.max(turn, Math.abs(f.rotation));
			scale = Math.max(scale, Math.abs(f.scaleX - 1), Math.abs(f.scaleY - 1));
			traces[name].push([f.dx, f.dy, f.rotation, f.scaleX - 1, f.scaleY - 1]);
		}
		if (offset < 0.03 && turn < 0.052 && scale < 0.05) problems.push(`${name}: too small to see (${offset.toFixed(3)} cells, ${turn.toFixed(3)} rad, ${(scale * 100).toFixed(0)} %)`);
		if (offset > 0.1 || scale > 0.12) problems.push(`${name}: leaves its cell (${offset.toFixed(3)} cells, ${(scale * 100).toFixed(0)} %)`);
		for (const row of [traces[name][0], Object.values(spec.frame(spec.actMs)).map((v, i) => (i > 2 ? v - 1 : v))]) if (row.some((v) => Math.abs(v) > 0.004)) problems.push(`${name}: does not start and end at rest`);
	}
	if (REPORT) console.log(`  ${name.padEnd(4)} ${spec.actMs.toFixed(0).padStart(5)} of ${spec.cycleMs} ms  ${act ? `${act.keys.length} drawings` : 'a motion'}`);
}
const flat = Object.entries(traces).map(([name, rows]) => [name, rows.flat()]);
for (const [i, [a, A]] of flat.entries()) for (const [b, B] of flat.slice(i + 1)) {
	const size = A.reduce((s, v) => s + Math.abs(v), 0) + B.reduce((s, v) => s + Math.abs(v), 0);
	if (A.reduce((s, v, k) => s + Math.abs(v - (B[k] ?? 0)), 0) < 0.35 * size) problems.push(`${a} and ${b} idle too much alike`);
}

// ── taking turns ─────────────────────────────────────────────────────────────────────────────────────────────────
const rows = Math.max(...numRows);
if (VISIBLE_REELS !== numReels || VISIBLE_ROWS !== rows) problems.push(`idlePhase.ts is a ${VISIBLE_REELS} x ${VISIBLE_ROWS} table, the board is ${numReels} x ${rows}`);
const cells = Array.from({ length: numReels }, (_, reel) => Array.from({ length: rows }, (_, row) => ({ reel, row, phase: idlePhase(reel, row + 1) }))).flat();
const TURN = Math.PI * 2;
for (const [i, a] of cells.entries()) for (const b of cells.slice(i + 1)) {
	if (Math.abs(a.reel - b.reel) > 1 || Math.abs(a.row - b.row) > 1) continue;
	const raw = Math.abs(a.phase - b.phase) % TURN;
	const gap = Math.min(raw, TURN - raw);
	if (gap < 1.2) problems.push(`cells ${a.reel},${a.row} and ${b.reel},${b.row} are neighbours only ${gap.toFixed(2)} rad apart`);
}
const sorted = cells.map((c) => c.phase).sort((a, b) => a - b);
const widest = Math.max(TURN - sorted.at(-1) + sorted[0], ...sorted.slice(1).map((v, i) => v - sorted[i]));
if (widest > Math.PI / 2) problems.push(`the phases leave ${widest.toFixed(2)} rad of the circle empty: the cells act in groups`);
// (the worst board: one symbol in every cell)
let most = 0;
for (const name of symbols) for (let t = 0; t < 16000; t += 40) most = Math.max(most, cells.filter((c) => symbolIdleFrame(name, t, c.phase).actT >= 0).length);
if (most > cells.length * 0.3) problems.push(`up to ${most} of ${cells.length} cells act at once`);

if (problems.length) {
	console.error(`check_symbol_idle FAIL\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`check_symbol_idle OK: ${symbols.length} symbols, each its own idle; neighbours out of step, at most ${most} of ${cells.length} cells at it`);
