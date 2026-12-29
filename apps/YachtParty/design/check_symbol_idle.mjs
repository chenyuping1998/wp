// Starboard Sweetheart's thirteen symbols each act on their own clock (house rule C1), and every premium /
// feature symbol has an eight-drawing frame act wired into the cell (C1b: six new drawings between the
// resting art at both ends; landing at double speed, win at full length, the next hand waits for it).
// 12-06: rewritten for this game (the source app's version modelled its eleven symbols and tt* drawings).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const { SYMBOL_IDLE, symbolIdleAge } = await import('../src/game/symbolIdleMotion.ts');
const { FRAME_SYMBOLS, FRAME_HOLDS, FRAME_ACT_MS, frameActKey } = await import('../src/game/symbolFrameAct.ts');
const read = (f) => fs.readFileSync(path.join(app, f), 'utf8');
const assets = read('src/game/assets.ts');
const cell = read('src/components/Symbol.svelte');
const low = read('src/components/SymbolIdle.svelte');
const actor = read('src/game/actor.ts');

const ALL = ['H1', 'H2', 'H3', 'H4', 'F', 'W', 'S1', 'S2', 'L1', 'L2', 'L3', 'L4', 'L5'];
/** premiums and feature symbols: drawn acts (C1b); the royals keep a small painted idle */
const DRAWN = ['H1', 'H2', 'H3', 'H4', 'F', 'W', 'S1', 'S2'];
const problems = [];
for (const name of ALL) {
	const spec = SYMBOL_IDLE[name];
	if (!spec || spec.period < 4000 || spec.period > 8000 || spec.duration >= spec.period / 2) problems.push(`${name}: invalid/missing individual schedule`);
}
/** a guest acts in her tier's drawings (F0..F4, constants.ts guestKey); every other symbol in its own */
const CODES = { F: ['F0', 'F1', 'F2', 'F3', 'F4'] };
let drawings = 0;
for (const name of DRAWN) {
	if (!FRAME_SYMBOLS.includes(name)) { problems.push(`${name}: no drawn frame act yet (C1b)`); continue; }
	for (const code of CODES[name] ?? [name]) {
		const hashes = new Set();
		for (let f = 2; f <= 7; f++) {
			const key = `yp${code}f${f}`;
			const file = path.join(app, 'static/assets/symbolFrames', `${key}.webp`);
			if (!assets.includes(`\t${key}: {`) || !fs.existsSync(file)) { problems.push(`${code}: missing drawing ${f}`); continue; }
			hashes.add(crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex'));
		}
		if (hashes.size !== 6) problems.push(`${code}: six drawings must be distinct`);
		drawings += hashes.size;
		const seen = new Set();
		for (let ms = 0; ms < FRAME_ACT_MS; ms++) seen.add(frameActKey(code, ms));
		if (seen.size !== 7 || frameActKey(code, -1) !== null || frameActKey(code, FRAME_ACT_MS) !== null) problems.push(`${code}: sequence/terminal timing`);
	}
	if (SYMBOL_IDLE[name] && (!SYMBOL_IDLE[name].frames || FRAME_ACT_MS > SYMBOL_IDLE[name].duration)) problems.push(`${name}: idle schedule does not play its drawn act`);
}
for (const name of ALL.filter((n) => !DRAWN.includes(n))) if (!new RegExp(`\\b${name}: \\[`).test(low)) problems.push(`${name}: no painted idle overlay (SymbolIdle.svelte PATHS)`);
if (!cell.includes('<SymbolIdle')) problems.push('Symbol.svelte does not render SymbolIdle');
let worst = 0;
for (const name of ALL) for (let t = 0; t < 24000; t += 40) {
	let n = 0;
	for (let r = 0; r < 5; r++) for (let row = 0; row < 3; row++) if (symbolIdleAge(name, t, r, row) >= 0) n++;
	worst = Math.max(worst, n);
}
if (worst > 6) problems.push(`too many simultaneous idle acts: ${worst}/15`);
if (!cell.includes('frameActKey(') || !cell.includes('noteSymbolAct(') || !actor.includes('symbolActsRemainingMs()')) problems.push('drawn acts not wired into Symbol.svelte / actor.ts');
if (FRAME_HOLDS.length !== 8 || Math.min(...FRAME_HOLDS) < 50) problems.push('drawings too brief or incomplete');
if (problems.length) {
	const msg = 'check_symbol_idle FAIL\n' + problems.join('\n');
	if (process.env.ALLOW_WIP_STAGE) {
		// the logged greybox stage (design/ship.sh): reported, not blocking, and never for submission
		console.warn(`${msg}\n(not blocking under ALLOW_WIP_STAGE: ${process.env.ALLOW_WIP_STAGE})`);
		process.exit(0);
	}
	console.error(msg);
	process.exit(1);
}
console.log(`check_symbol_idle OK: ${ALL.length} individual acts, ${drawings} distinct drawings, ${FRAME_ACT_MS}ms complete action, max ${worst}/15 concurrent idles`);
