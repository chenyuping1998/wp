// All eleven symbols act individually; all eight premiums/features have six real drawings.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// INHERITED GATE (Yacht Party scaffold, 2026-12-04). Everything below models
// the eleven source-app symbols (H1-H4, L1-L3, C, POT, S, W) and their 6-drawing frame acts; this game has H1-H4, F, L1-L5, S1, S2, W.
// It passed green on the copied files, which says nothing about this game. Rewrite it
// for this game (design/INHERITED.md), then delete these lines.
console.error("check_symbol_idle: INHERITED gate - still models the source app (the eleven source-app symbols (H1-H4, L1-L3, C, POT, S, W) and their 6-drawing frame acts); rewrite it for this game, see design/INHERITED.md");
process.exit(1);
const { SYMBOL_IDLE, symbolIdleAge } = await import('../src/game/symbolIdleMotion.ts');
const { FRAME_SYMBOLS, FRAME_HOLDS, FRAME_ACT_MS, frameActKey } = await import('../src/game/symbolFrameAct.ts');
const assets = fs.readFileSync(path.join(app, 'src/game/assets.ts'), 'utf8');
const component = fs.readFileSync(path.join(app, 'src/components/Symbol.svelte'), 'utf8');
const low = fs.readFileSync(path.join(app, 'src/components/SymbolIdle.svelte'), 'utf8');
const actor = fs.readFileSync(path.join(app, 'src/game/actor.ts'), 'utf8');
const problems = [];
for (const name of ['H1','H2','H3','H4','C','W','POT','S','L1','L2','L3']) {
	const spec = SYMBOL_IDLE[name];
	if (!spec || spec.period < 4000 || spec.period > 8000 || spec.duration >= spec.period / 2) { problems.push(`${name}: invalid/missing individual schedule`); continue; }
	if (spec.frames) {
		if (!FRAME_SYMBOLS.includes(name) || FRAME_ACT_MS > spec.duration) problems.push(`${name}: incomplete frame action`);
		const hashes = new Set();
		for (let f = 2; f <= 7; f++) {
			const key = `tt${name}f${f}`;
			const file = path.join(app, 'static/assets/symbolFrames', `${key}.webp`);
			if (!assets.includes(`\t${key}: {`) || !fs.existsSync(file)) { problems.push(`${name}: missing drawing ${f}`); continue; }
			hashes.add((await import('node:crypto')).createHash('sha256').update(fs.readFileSync(file)).digest('hex'));
		}
		if (hashes.size !== 6) problems.push(`${name}: six drawings must be distinct`);
		const seen = new Set();
		for (let ms = 0; ms < FRAME_ACT_MS; ms++) seen.add(frameActKey(name, ms));
		if (seen.size !== 7 || frameActKey(name, -1) !== null || frameActKey(name, FRAME_ACT_MS) !== null) problems.push(`${name}: sequence/terminal timing`);
	} else if (!low.includes(`props.name === '${name}'`)) problems.push(`${name}: no visible local overlay`);
}
let worst = 0;
for (const name of Object.keys(SYMBOL_IDLE)) for (let t = 0; t < 24000; t += 40) {
	let n = 0;
	for (let r = 0; r < 5; r++) for (let row = 0; row < 3; row++) if (symbolIdleAge(name, t, r, row) >= 0) n++;
	worst = Math.max(worst, n);
}
if (worst > 6) problems.push(`too many simultaneous idle acts: ${worst}/15`);
if (!component.includes('frameActKey(') || !component.includes('!dimmed') || !component.includes('noteSymbolAct(') || !actor.includes('symbolActsRemainingMs()')) problems.push('runtime/gating disconnected');
if (FRAME_HOLDS.length !== 8 || Math.min(...FRAME_HOLDS) < 50) problems.push('drawings too brief or incomplete');
if (problems.length) { console.error('check_symbol_idle FAIL\n'+problems.join('\n')); process.exit(1); }
console.log(`check_symbol_idle OK: 11 individual acts, 48 distinct drawings, ${FRAME_ACT_MS}ms complete action, max ${worst}/15 concurrent idles`);
