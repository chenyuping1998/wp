// The symbols' acts, measured (12-24: "The symbol win animations could be improved"): every symbol has a win act whose parts really move,
// frame after frame, far enough to see, and every act starts and ends exactly on the resting drawing. No browser: game/symbolRig.ts is run.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => fs.readFileSync(path.join(app, p), 'utf8');
let ts; for (const base of [app, path.join(app, '../..')]) { try { ts = createRequire(base + '/package.json')('typescript'); break; } catch { /* next */ } }
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'tt-rig-'));
const load = async (p) => { const f = path.join(tmp, path.basename(p, '.ts') + '.mjs'); fs.writeFileSync(f, ts.transpileModule(read(p), { compilerOptions: { module: 99, target: 9 } }).outputText); return import(pathToFileURL(f)); };
const R = await load('src/game/symbolRig.ts');
const { SYMBOL_RIG } = await load('src/game/symbolRigData.ts');
const { SYMBOL_IDLE, symbolIdleAge } = await load('src/game/symbolIdleMotion.ts');
const acts = new R.RigActs(SYMBOL_RIG);
const problems = [];
const rows = [];
const STEP = 1000 / 60;
const at = (k, kind, t) => new Map(acts.draw(k, kind, t).map((d, i) => [d.f + '#' + i, { ...d }]));
/** how far a part travelled (cells): its centre, and its turn / stretch over half its own size */
const gap = (a, b) => {
	const f = SYMBOL_RIG.frames[a.f];
	const half = f ? Math.hypot(f[2], f[3]) / 2 / SYMBOL_RIG.cell : 0.2;
	return Math.hypot(a.x - b.x, a.y - b.y) + half * (Math.abs(a.r - b.r) + Math.abs(a.sx - b.sx) + Math.abs(a.sy - b.sy));
};
/** a gear that turned by whole teeth looks as it did at rest */
const TEETH = { L2: 8 };
const turned = (k, r) => { const step = (Math.PI * 2) / (TEETH[k] ?? 1); return r - Math.round(r / step) * step; };
// the lows and the plain ore stay behind the premiums (house-rules C7)
const FAR = { L1: 0.08, L2: 0.08, L3: 0.08, C: 0.08 };
const between = (A, B) => { let most = 0; for (const [k, a] of A) most = Math.max(most, B.has(k) ? gap(a, B.get(k)) : 0.05); for (const k of B.keys()) if (!A.has(k)) most = Math.max(most, 0.05); return most; };
for (const k of R.RIG_SYMBOLS) for (const kind of ['win', 'land', 'idle']) {
	const ms = R.RIG_MS[kind];
	const F = []; for (let t = 0; t <= ms + 1e-6; t += STEP) F.push(at(k, kind, t));
	if (!F[0].size) { if (kind === 'win') problems.push(`${k}: no win act`); continue; }
	const rest = at(k, kind, 0);
	// the last instant of the act against its first: the resting sprite takes over there
	const last = at(k, kind, ms - 0.01);
	let end = 0;
	for (const [id, a] of rest) if (last.has(id)) end = Math.max(end, gap({ ...a, r: 0 }, { ...last.get(id), r: turned(k, last.get(id).r - a.r) }));
	let still = 0, worst = 0, moving = 0, far = 0, jump = 0;
	for (let i = 1; i < F.length; i++) {
		const s = between(F[i - 1], F[i]); jump = Math.max(jump, s); far = Math.max(far, between(rest, F[i]));
		if (s > 0.0008) { moving++; still = 0; } else worst = Math.max(worst, ++still);
	}
	const share = moving / (F.length - 1);
	rows.push({ k, kind, share, far, worst: worst * STEP, end });
	if (end > 0.03) problems.push(`${k} ${kind}: ends ${(end * 100).toFixed(1)} % of a cell away from the resting drawing`);
	if (kind !== 'win') continue;
	if (share < 0.75) problems.push(`${k} win: only ${(share * 100).toFixed(0)} % of the frames move (75 %)`);
	if (worst * STEP > 170) problems.push(`${k} win: stands still for ${(worst * STEP).toFixed(0)} ms`);
	if (far < (FAR[k] ?? 0.12)) problems.push(`${k} win: its parts travel ${(far * 100).toFixed(0)} % of a cell at most (${(FAR[k] ?? 0.12) * 100} %)`);
}
let most = 0;
for (const name of Object.keys(SYMBOL_IDLE)) {
	const s = SYMBOL_IDLE[name];
	if (s.period < 4000 || s.period > 8000 || s.duration >= s.period / 2) problems.push(`${name}: idle schedule`);
	for (let t = 0; t < 24000; t += 40) { let n = 0; for (let r = 0; r < 5; r++) for (let row = 0; row < 3; row++) if (symbolIdleAge(name, t, r, row) >= 0) n++; most = Math.max(most, n); }
}
if (most > 6) problems.push(`too many simultaneous idle acts: ${most}/15`);
const sym = read('src/components/Symbol.svelte');
if (!sym.includes('<SymbolRig ') || !sym.includes('!dimmed') || !sym.includes('noteSymbolAct(') || !read('src/game/actor.ts').includes('symbolActsRemainingMs()')) problems.push('runtime / gating disconnected');
fs.rmSync(tmp, { recursive: true, force: true });
if (process.argv.includes('--table')) for (const r of rows) console.log(`${r.k.padEnd(4)}${r.kind.padEnd(6)} moves in ${(r.share * 100).toFixed(0).padStart(3)} %  travels ${(r.far * 100).toFixed(0).padStart(3)} % of a cell  longest still ${r.worst.toFixed(0).padStart(4)} ms  end ${(r.end * 100).toFixed(1)} %`);
if (problems.length) { console.error('check_symbol_idle FAIL\n' + problems.join('\n')); process.exit(1); }
const w = rows.filter((r) => r.kind === 'win');
console.log(`check_symbol_idle OK: ${w.length} win acts, moving in ${(Math.min(...w.map((r) => r.share)) * 100).toFixed(0)}-100 % of 60 fps frames, travel ${(Math.min(...w.map((r) => r.far)) * 100).toFixed(0)}+ % of a cell; max ${most}/15 concurrent idles`);
