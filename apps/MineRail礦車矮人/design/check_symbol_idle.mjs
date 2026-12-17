// Gate: every symbol has its OWN visible idle animation on a settled board.
//
// Review 2026-10-27 (5.3): "could benefit from individual symbol animations, as
// it currently feels too static." The 1% breath was the only idle motion.
// Checks, against the sampled output of game/symbolIdleMotion.ts:
//   coverage    every symbol in SYMBOL list has a spec
//   visible     each act moves ≥ 4% scale, ≥ 3° rotation, ≥ 3% offset or flickers
//   distinct    no two symbols trace the same act (normalised curve distance)
//   in its cell scale ≤ 1.12, offset ≤ 0.10 cell
//   wrap-safe   every loop/cycle divides IDLE_WRAP_MS
//   spread      at most 30% of the board's cells are mid-act at any instant (6 of a 5×4 board's 20;
//               Hairpin Heat 2026-11-25: the board size is read from config.ts, it is 5×5 here)
// Usage: node design/check_symbol_idle.mjs [--report]
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url'; // file URL: a bare E:\ path is not a valid ESM specifier on Windows
const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { IDLE_SPECS, symbolIdleFrame } = await import(pathToFileURL(path.join(appRoot, 'src/game/symbolIdleMotion.ts')).href);
const { IDLE_WRAP_MS } = await import(pathToFileURL(path.join(appRoot, 'src/game/idleSway.ts')).href);
const { idlePhase } = await import(pathToFileURL(path.join(appRoot, 'src/game/idleBreathe.ts')).href);
const REPORT = process.argv.includes('--report');
const SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'W', 'CAR', 'VS', 'KILL', 'S']; // Hairpin Heat: FIRE -> CAR (1123A)
const problems = [];
const curves = {};
const runtime = (await import('node:fs')).readFileSync(path.join(appRoot, 'src/components/SymbolSprite.svelte'), 'utf8');
if (!runtime.includes('symbolIdleFrame(') || !runtime.includes('!props.dim') || !runtime.includes('!props.focus')) problems.push('idle acts must be wired and gated on dim/tease');
const { FRAME_ACTS, frameActMs } = await import(pathToFileURL(path.join(appRoot, 'src/game/symbolFrameAct.ts')).href);
const assetsSrc = (await import('node:fs')).readFileSync(path.join(appRoot, 'src/game/assetsBounty.ts'), 'utf8');
const symFrames = JSON.parse((await import('node:fs')).readFileSync(path.join(appRoot, 'static/assets/sprites/lootKnight/symbolFrames/sym_frames.json'), 'utf8')).frames;
for (const s of SYMBOLS) {
	const spec = IDLE_SPECS[s];
	if (!spec) { problems.push(`${s}: no idle spec`); continue; }
	if (spec.frames) {
		// a frame act must really have its drawings: six of them, each a loaded sprite, and fit inside the act
		const fa = FRAME_ACTS[s];
		if (!fa || fa.keys.length < 6 || fa.keys.length !== fa.holds.length) problems.push(`${s}: frames act without six drawings`);
		else {
			// 12-12: the drawings are frames of one atlas (symbolFrames/sym_frames.json, pack_symbol_frames.py)
			for (const k of [...fa.keys, ...(fa.base ? [fa.base] : [])]) if (!assetsSrc.includes(`\t${k}: {`) && !(k in symFrames)) problems.push(`${s}: frame ${k} is in neither assetsBounty.ts nor sym_frames.json`);
			if (frameActMs(s) > spec.actMs + 1) problems.push(`${s}: frame act ${frameActMs(s).toFixed(0)}ms is longer than its ${spec.actMs}ms idle act`);
		}
	}
	for (const k of ['loopMs', 'cycleMs']) if (IDLE_WRAP_MS % spec[k]) problems.push(`${s}: ${k} ${spec[k]} does not divide IDLE_WRAP_MS ${IDLE_WRAP_MS}`);
	if (spec.actMs >= spec.cycleMs * 0.5) problems.push(`${s}: act ${spec.actMs}ms is over half its ${spec.cycleMs}ms cycle`);
	let sc = 0, rot = 0, off = 0, flick = 0, maxS = 1, maxOff = 0;
	const curve = [];
	for (let i = 0; i <= 60; i++) {
		const f = { scaleX: 1, scaleY: 1, rotation: 0, dx: 0, dy: 0, alpha: 1, ...spec.frame(i / 60, 0) };
		sc = Math.max(sc, Math.abs(f.scaleX - 1), Math.abs(f.scaleY - 1));
		rot = Math.max(rot, Math.abs(f.rotation));
		off = Math.max(off, Math.hypot(f.dx, f.dy));
		flick = Math.max(flick, 1 - f.alpha);
		maxS = Math.max(maxS, f.scaleX, f.scaleY);
		curve.push([f.scaleX - 1, f.scaleY - 1, f.rotation, f.dx, f.dy, 1 - f.alpha]);
	}
	maxOff = off;
	const visible = spec.overlay || spec.frames || sc >= 0.04 || rot >= (3 * Math.PI) / 180 || off >= 0.03 || flick >= 0.3;
	if (!visible) problems.push(`${s}: act not visible (scale ${sc.toFixed(3)}, rot ${((rot * 180) / Math.PI).toFixed(1)}°, off ${off.toFixed(3)})`);
	if (maxS > 1.12) problems.push(`${s}: scale ${maxS.toFixed(3)} leaves its cell`);
	if (maxOff > 0.1) problems.push(`${s}: offset ${maxOff.toFixed(3)} leaves its cell`);
	curves[s] = curve;
	if (REPORT) console.log(`${s.padEnd(3)} act ${spec.actMs}/${spec.cycleMs}ms  scale ${sc.toFixed(3)} rot ${((rot * 180) / Math.PI).toFixed(1)}° off ${off.toFixed(3)} flick ${flick.toFixed(2)}`);
}
const names = Object.keys(curves);
for (let a = 0; a < names.length; a++)
	for (let b = a + 1; b < names.length; b++) {
		const A = curves[names[a]], B = curves[names[b]];
		let d = 0, n = 0;
		for (let i = 0; i < A.length; i++) for (let k = 0; k < 6; k++) { d += Math.abs(A[i][k] - B[i][k]); n++; }
		const mag = A.flat().reduce((x, y) => x + Math.abs(y), 0) / n + B.flat().reduce((x, y) => x + Math.abs(y), 0) / n;
		// two hand-drawn frame acts differ in their drawings, not in the small pop this table adds
		if (IDLE_SPECS[names[a]].frames && IDLE_SPECS[names[b]].frames) continue;
		if (d / n < 0.35 * mag) problems.push(`${names[a]} and ${names[b]}: idle acts too alike`);
	}
// spread: board of the worst case — every cell the symbol with the shortest cycle
const BOARD = (await import(pathToFileURL(path.join(appRoot, 'src/game/config.ts')).href)).default;
const BOARD_REELS = BOARD.numReels, BOARD_ROWS = Math.max(...BOARD.numRows), CELLS = BOARD_REELS * BOARD_ROWS;
const MAX_ACTING = Math.floor(CELLS * 0.3);
let worst = 0;
for (const s of SYMBOLS) for (let t = 0; t < 20000; t += 40) {
	let n = 0;
	// visible rows are 1..BOARD_ROWS (0 and BOARD_ROWS + 1 are the hidden padding rows)
	for (let r = 0; r < BOARD_REELS; r++) for (let row = 1; row <= BOARD_ROWS; row++) if (symbolIdleFrame(s, t, idlePhase(r, row)).actU >= 0) n++;
	worst = Math.max(worst, n);
}
if (worst > MAX_ACTING) problems.push(`up to ${worst}/${CELLS} cells act at once (limit ${MAX_ACTING}) — reads as a block pulse`);
if (REPORT) console.log(`max simultaneous acts on a single-symbol board: ${worst}/${CELLS}`);
if (problems.length) { console.error('check_symbol_idle FAIL\n  ' + problems.join('\n  ')); process.exit(1); }
console.log(`check_symbol_idle OK — ${SYMBOLS.length} symbols, each its own idle act`);
