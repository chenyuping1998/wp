// Gate: the hand-drawn frame acts (house rule C1b, src/game/symbolFrameAct.ts) are complete and play cleanly.
// Copied from Pickle Panic's design/check_symbol_frames.mjs (2026-11-19), for Hypno Monkey's six (H1-H5, S).
//
// For each symbol:
//   files      six drawings, each a literal one-line `mgXfN` entry in assets.ts whose file exists in static/ (a missing
//              file is a silent 404 and an invisible frame, not a build error) and is a webp of the frame rectangle's
//              size (FRAME_RECTS = export_game_frames.py's rect_art_px; a wrong size draws the drawing at the wrong
//              scale); no drawing was cut by the registration canvas; no frame file has alpha on its border
//   timing     six holds, each >= 2 frames, 30-48 frames in all (0.5-0.8 s), the peak hold the longest
//   no step    the act returns null (the resting art) from its last frame on, and the pop is continuous (1 ms
//              samples) and exactly 0 at the end, so the swap back cannot be seen
//   turbo      every drawing still shows, in order 2..7, and the act is shorter than at normal speed
//   overflow   an act whose rectangle leaves the 512 art square is listed in OVERFLOW (and nothing else is), and the
//              runtime lifts an acting cell out of the board mask (ReelSymbol liftForAct) and puts it back
// and the wiring: the runtime draws the act instead of the resting art (one visible sprite per cell), the act clock is
// keyed to the board cell, the code-side act is off for these six, and the places that would cut a landing act wait.
// WIN ACT (Stone 2026-11-20): a winning H1-H5 / S plays its drawings instead of the mesh warp (SymbolWinAnim), a win
// carries a running landing act on instead of restarting it, the act fits the normal mark (1.30 s) and a turbo step
// waits at most the act's overrun of the 240 ms turbo mark; the tumble, the plaques and the next spin wait for win acts
// too, while the scatter pay and the feature trigger must NOT wait first (a landing Scatter would then act twice).
// Usage: node design/check_symbol_frames.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const A = await import(path.join(appRoot, 'src/game/symbolFrameAct.ts'));
const T = await import(path.join(appRoot, 'src/game/animationTimeline.ts'));
const I = await import(path.join(appRoot, 'src/game/symbolIdleMotion.ts'));
const assets = fs.readFileSync(path.join(appRoot, 'src/game/assets.ts'), 'utf8');
const SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'H5', 'S'];
// the acts that leave the art square (hat crown ~1.4x tall, banana stretches up; the lollipop's whip stays inside)
const OVERFLOW = ['H1', 'H5'];
const FRAME_MS = 1000 / 60;
const problems = [];

const webpSize = (buf) => {
	if (buf.toString('ascii', 0, 4) !== 'RIFF' || buf.toString('ascii', 8, 12) !== 'WEBP') return null;
	const kind = buf.toString('ascii', 12, 16);
	if (kind === 'VP8X') return [1 + buf.readUIntLE(24, 3), 1 + buf.readUIntLE(27, 3)];
	if (kind === 'VP8L') {
		const b = buf.readUInt32LE(21);
		return [1 + (b & 0x3fff), 1 + ((b >> 14) & 0x3fff)];
	}
	if (kind === 'VP8 ') return [buf.readUInt16LE(26) & 0x3fff, buf.readUInt16LE(28) & 0x3fff];
	return null;
};

let report = null;
const reportPath = path.join(appRoot, 'design/圖騰逐格_20261120/work/export/export_report.json');
if (fs.existsSync(reportPath)) report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
else problems.push('export report missing: design/圖騰逐格_20261120/work/export/export_report.json');

if (JSON.stringify([...I.FRAME_ACT_SYMBOLS].sort()) !== JSON.stringify([...SYMBOLS].sort())) problems.push('symbolIdleMotion FRAME_ACT_SYMBOLS != the six frame-act symbols');
if (JSON.stringify(Object.keys(A.FRAME_ACTS).sort()) !== JSON.stringify([...SYMBOLS].sort())) problems.push('FRAME_ACTS must be exactly H1-H5 and S');
if ([...A.LAND_ACTS].join() !== 'S') problems.push('only S lands with its act (there is no Wild)');

let files = 0;
for (const s of SYMBOLS) {
	const spec = A.FRAME_ACTS[s];
	if (!spec) { problems.push(`${s}: no frame act`); continue; }
	if (spec.keys.length !== 6 || spec.holds.length !== 6) { problems.push(`${s}: needs six drawings and six holds`); continue; }
	const rect = A.FRAME_RECTS[s];
	const want = [rect[2] - rect[0], rect[3] - rect[1]];
	const leaves = rect[0] < 0 || rect[1] < 0 || rect[2] > 512 || rect[3] > 512;
	if (leaves !== OVERFLOW.includes(s)) problems.push(`${s}: rect ${rect} ${leaves ? 'leaves' : 'stays inside'} the art square, OVERFLOW says otherwise`);
	if (report?.[s] && JSON.stringify(report[s].rect_art_px) !== JSON.stringify([...rect])) problems.push(`${s}: FRAME_RECTS ${rect} != exported rect ${report[s].rect_art_px}`);
	if (report && !report[s]) problems.push(`${s}: not in the export report`);
	if (report?.[s] && report[s].working_canvas_edge_alpha !== 0) problems.push(`${s}: a drawing touches the working canvas edge (cut before export)`);
	if (report?.[s] && Object.values(report[s].edge_alpha_max ?? {}).some((a) => a > 0)) problems.push(`${s}: a frame file has alpha on its border`);
	if (report?.[s] && Object.values(report[s].magenta_px ?? {}).some((a) => a > 0)) problems.push(`${s}: a frame file has background-tinted visible pixels`);
	for (const key of spec.keys) {
		const m = assets.match(new RegExp(`\\n\\t${key}: \\{[^\\n]*new URL\\('([^']+)'`));
		if (!m) { problems.push(`${s}: ${key} is not a literal one-line entry in assets.ts`); continue; }
		const file = path.join(appRoot, 'static', m[1].replace(/^(?:\.\.\/)+/, ''));
		if (!fs.existsSync(file)) { problems.push(`${s}: ${key} -> ${m[1]} does not exist`); continue; }
		const size = webpSize(fs.readFileSync(file));
		if (!size) problems.push(`${s}: ${key} is not a readable webp`);
		else if (size[0] !== want[0] || size[1] !== want[1]) problems.push(`${s}: ${key} is ${size.join('x')}, the frame rectangle is ${want.join('x')}`);
		files++;
	}
	const total = spec.holds.reduce((a, b) => a + b, 0);
	if (spec.holds.some((h) => h < 2)) problems.push(`${s}: a drawing held under 2 frames`);
	if (total < 30 || total > 48) problems.push(`${s}: act is ${total} frames (${((total * FRAME_MS) / 1000).toFixed(2)} s), want 30-48`);
	if (!(spec.peak >= 0 && spec.peak < 6) || Math.max(...spec.holds) !== spec.holds[spec.peak]) problems.push(`${s}: the peak drawing is not held longest`);
	for (const turbo of [false, true]) {
		const ms = A.frameActMs(s, turbo);
		const seen = [];
		for (let f = 0; f * FRAME_MS < ms + 3 * FRAME_MS; f++) {
			const k = A.frameActAt(s, f * FRAME_MS + 0.5, turbo);
			if (k && seen[seen.length - 1] !== k) seen.push(k);
		}
		if (seen.join() !== spec.keys.join()) problems.push(`${s}${turbo ? ' (turbo)' : ''}: drawings play as ${seen.join(',')}`);
		if (A.frameActAt(s, ms, turbo) !== null || A.frameActAt(s, ms + 50, turbo) !== null) problems.push(`${s}: act does not end on the resting art`);
		let prev = 0, worst = 0;
		for (let t = 0; t <= ms + 20; t += 1) {
			const p = A.frameActPop(s, t, turbo);
			worst = Math.max(worst, Math.abs(p - prev));
			prev = p;
		}
		if (worst > 0.004) problems.push(`${s}: pop steps by ${worst.toFixed(4)} in 1 ms`);
		if (Math.abs(A.frameActPop(s, ms - 0.5, turbo)) > 1e-4) problems.push(`${s}: pop not back to 0 at the end`);
		if (turbo && A.actHolds(s, true).some((h, i) => h < 2 || h > spec.holds[i])) problems.push(`${s}: turbo holds must be 0.7x, at least 2 frames`);
	}
	if (!(A.frameActMs(s, true) < A.frameActMs(s, false))) problems.push(`${s}: turbo act is not shorter`);
	// the code-side act is off for these six (only the ambient loop is left)
	for (let t = 0; t < 8; t += 0.01) if (I.symbolIdleFrame(s, t, 0, true, true).u >= 0) { problems.push(`${s}: the code-side idle act still runs under ambientOnly`); break; }
}
// the clock: an act started is found again by the same cell and raw symbol, not by another cell or after clearAllActs
{
	const cell = {}, raw = {}, other = {};
	A.startAct(cell, raw, 'S', 'land', false, 1000);
	if (!A.actOf(cell, raw, 1100) || A.actOf(other, raw, 1100) || A.actOf(cell, {}, 1100)) problems.push('act clock is not keyed to the cell and raw symbol');
	if (A.actsRemainingMs(1100) <= 0 || A.actsRemainingMs(1100) > A.frameActMs('S')) problems.push('actsRemainingMs must count a landing act, at most one act long');
	A.clearAllActs();
	if (A.actOf(cell, raw, 1100) || A.actsRemainingMs(1100) !== 0) problems.push('clearAllActs must drop every act');
	A.startAct(cell, raw, 'H1', 'idle', false, 2000);
	if (A.actsRemainingMs(2000) !== 0) problems.push('idle acts must not hold the game back');
	A.clearAllActs();
	// a win holds the game back like a landing, and a win on a cell still landing carries the act on (no restart)
	const c2 = {}, r2 = {};
	A.startAct(c2, r2, 'H3', 'win', false, 5000);
	if (A.actsRemainingMs(5000) <= 0) problems.push('win acts must count in actsRemainingMs');
	A.clearAllActs();
	A.startAct(c2, r2, 'S', 'land', false, 6000);
	const restarted = A.startAct(c2, r2, 'S', 'win', false, 6200);
	const run = A.actOf(c2, r2, 6200);
	if (restarted || !run || Math.round(run.ms) !== 200 || run.run.kind !== 'win') problems.push('a win must carry a running landing act on (same start, kind win), not restart it at drawing 2');
	if (Math.abs(A.actLeftMs(c2, r2, 6200) - (A.frameActMs('S') - 200)) > 1) problems.push('actLeftMs must report the running act\'s remaining time');
	// a centred win: nothing drawn before its start, the game held back until its end, not restarted while pending
	const c3 = {}, r3 = {};
	A.startAct(c3, r3, 'H1', 'win', false, 8000, 333);
	if (A.actOf(c3, r3, 8100) || !A.actPending(c3, r3, 8100) || A.startAct(c3, r3, 'H1', 'win', false, 8200, 333) || !A.actOf(c3, r3, 8340) || A.actsRemainingMs(8000) < 333 + A.frameActMs('H1') - 1) problems.push('a delayed (centred) win act must stay pending, not restart, then play, and hold the game until its end');
	A.clearAllActs();
}
// the win act inside the tumble clock
{
	const n = T.tumbleTiming({ turbo: false }), t = T.tumbleTiming({ turbo: true }), t2 = T.tumbleTiming({ turbo: true, turboLevel: 2 });
	for (const s of SYMBOLS) {
		if (A.frameActMs(s) > n.markMs) problems.push(`${s}: win act ${A.frameActMs(s).toFixed(0)} ms is longer than the normal mark ${n.markMs} ms`);
		for (const tt of [t, t2]) if (A.frameActMs(s, true) - tt.markMs > 250) problems.push(`${s}: turbo win act overruns the turbo mark by ${(A.frameActMs(s, true) - tt.markMs).toFixed(0)} ms (> 250)`);
		// centred at normal speed (Stone 11-20: swell, act, hold a beat, burst), at once in turbo; S's pay is its act
		if (s !== 'S') {
			const d = A.winActDelayMs(s, false, n.markMs), after = n.markMs - d - A.frameActMs(s);
			if (Math.abs(d - after) > 17 || d < 250) problems.push(`${s}: normal win act not centred in the mark (still ${d} ms before, ${after.toFixed(0)} ms after)`);
			if (A.winActDelayMs(s, true, t.markMs) !== 0) problems.push(`${s}: turbo win act must start at once`);
		}
	}
}
const src = (f) => fs.readFileSync(path.join(appRoot, 'src', f), 'utf8');
const sym = src('components/Symbol.svelte'), reel = src('components/ReelSymbol.svelte'), sprite = src('components/SymbolSprite.svelte');
if (!sym.includes('frameActAt(')) problems.push('Symbol.svelte does not play the frame acts');
if (!sym.includes('registerIdleAct(') || !sym.includes('stateXstateDerived.isIdle()')) problems.push('Symbol.svelte: idle acts must go through the one-at-a-time scheduler and only on an idle machine');
const idleSched = src('game/frameActIdle.svelte.ts');
for (const flag of ['reduced', 'focusPaused', 'bannerPaused']) if (!idleSched.includes(`symbolIdleClock.${flag}`)) problems.push(`frameActIdle: idle acts must pause on symbolIdleClock.${flag} like the code-side act`);
if (!sym.includes('idleActsAllowed()') || !idleSched.includes('isIdle() && idleActsAllowed()')) problems.push('idle acts must check idleActsAllowed() in the scheduler and when picked');
if (!reel.includes('reelCell={props.reelSymbol}')) problems.push('ReelSymbol.svelte must key the act clock to the cell');
if (!reel.includes('liftForAct') || !reel.includes('isOverflowState(forState) || liftForAct')) problems.push('ReelSymbol.svelte must lift an acting cell out of the board mask (H1/H5 leave the square)');
if (!sprite.includes('visible={!props.actKey}')) problems.push('SymbolSprite.svelte must hide the resting art while a drawing shows');
if (!sprite.includes('idling&&!props.actKey')) problems.push('SymbolSprite.svelte must hide the idle accents while a drawing shows');
if (!sprite.includes('ambientOnly')) problems.push('SymbolSprite.svelte must turn the code-side act off for the six');
const winAnim = src('components/SymbolWinAnim.svelte');
if (!/\{#if drawn[\s\S]*visible=\{!props\.actKey\}[\s\S]*visible=\{!!props\.actKey\}[\s\S]*\{:else\}\s*<SymbolArtMesh/.test(winAnim)) problems.push('SymbolWinAnim.svelte must draw the act (resting sprite hidden while a drawing shows) INSTEAD of SymbolArtMesh for drawn symbols');
if (!sym.includes('winActDelayMs(') || !sym.includes('actPending(')) problems.push('Symbol.svelte must centre the normal-speed win act (winActDelayMs) and keep its clock running while pending');
if (!sym.includes("if (state === 'win') begin('win')")) problems.push("Symbol.svelte must start (or carry on) the act when the cell wins");
if (/state === 'win'[^\n]*\)\s*\{\s*untrack\(\(\) => clearAct/.test(sym) || /'spin' \|\| state === 'win'/.test(sym)) problems.push('Symbol.svelte must not clear the act when the cell wins');
if (!sym.includes('actLeft={')) problems.push('Symbol.svelte must tell SymbolWinAnim how long the act still runs (a drawn Scatter pay lasts its act)');
const actor = src('game/actor.ts'), book = src('game/bookEventHandlerMap.ts');
if (!/actsRemainingMs\(\)[\s\S]*clearAllActs\(\);\s*liveActCells\.clear\(\)/.test(actor)) problems.push('actor.ts onNewGameStart must wait for landing acts (autoplay / Space-hold) and then clear acts and lifted cells');
const handlerBody = (handler) => { const at = book.indexOf(`\t${handler}: async`); return at < 0 ? null : book.slice(at, book.indexOf('\n\t},', at)); };
for (const handler of ['reveal', 'tumbleBoard', 'freeSpinEnd', 'setWin']) {
	const body = handlerBody(handler);
	if (!body || !/await letLandingActsFinish\(\)/.test(body)) problems.push(`bookEventHandlerMap ${handler} must wait for landing / win acts`);
}
// these must NOT wait first: the win carries a Scatter's running landing act on (waiting would play it twice)
for (const handler of ['scatterWin', 'freeSpinTrigger', 'freeSpinRetrigger']) {
	const body = handlerBody(handler);
	if (!body || /await letLandingActsFinish\(\)/.test(body)) problems.push(`bookEventHandlerMap ${handler} must not wait for the landing act (the win carries it on)`);
}
if (!/letLandingActsFinish\(\);\s*clearAllActs\(\);\s*liveActCells\.clear\(\)/.test(book)) problems.push('bookEventHandlerMap reveal must clear acts and lifted cells before the board falls out');
if (problems.length) {
	console.error('check_symbol_frames FAIL\n  ' + problems.join('\n  '));
	process.exit(1);
}
console.log(`check_symbol_frames OK — ${SYMBOLS.length} symbols, ${files} drawings, timing/turbo/end clean, overflow ${OVERFLOW.join('/')} lifted, waits wired`);
