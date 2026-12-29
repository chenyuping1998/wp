// Gate: the hand-drawn frame acts (house rule C1b, src/game/symbolFrameAct.ts) are complete and play cleanly.
//
// For each of the seven premium / feature symbols:
//   files      six drawings, each a literal `ppXfN` entry in assets.ts whose file exists in static/ (a missing
//              file is a silent 404 and an invisible frame, not a build error) and is a webp of the frame
//              rectangle's size (FRAME_RECTS = export_game_frames.py's rect_art_px; a wrong size draws the
//              drawing at the wrong scale)
//   timing     six holds, each >= 2 frames, 30-48 frames in all (0.5-0.8 s), the peak hold the longest
//   no step    the act returns null (the resting art) from its last frame on, and the pop is continuous
//              (1 ms samples) and exactly 0 at the end, so the swap back cannot be seen
//   turbo      every drawing still shows, in order 2..7, and the act is shorter than at normal speed
// and that the runtime draws the act instead of the resting art (one visible sprite per cell).
// Usage: node design/check_symbol_frames.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const A = await import(path.join(appRoot, 'src/game/symbolFrameAct.ts'));
const assets = fs.readFileSync(path.join(appRoot, 'src/game/assets.ts'), 'utf8');
const SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'W', 'S', 'P', ...['L1', 'L2', 'L3', 'L4', 'L5'].filter((s) => s in A.FRAME_ACTS)];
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
const reportPath = path.join(appRoot, 'design/圖騰逐格_20261119/work/export/export_report.json');
if (fs.existsSync(reportPath)) report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
// the low symbols' acts (2026-12-06) come from their own folder and report
const lowReport = path.join(appRoot, 'design/圖騰逐格_20261206_小圖/review/report.json');
if (fs.existsSync(lowReport)) report = { ...(report ?? {}), ...JSON.parse(fs.readFileSync(lowReport, 'utf8')) };

let files = 0;
for (const s of SYMBOLS) {
	const spec = A.FRAME_ACTS[s];
	if (!spec) { problems.push(`${s}: no frame act`); continue; }
	if (spec.keys.length !== 6 || spec.holds.length !== 6) { problems.push(`${s}: needs six drawings and six holds`); continue; }
	const rect = A.FRAME_RECTS[s];
	const want = [rect[2] - rect[0], rect[3] - rect[1]];
	if (report?.[s] && JSON.stringify(report[s].rect_art_px) !== JSON.stringify([...rect])) problems.push(`${s}: FRAME_RECTS ${rect} != exported rect ${report[s].rect_art_px}`);
	// a drawing that reached the registration canvas edge was cut before it was exported (H1 / H3 were, 11-19)
	if (report?.[s] && report[s].working_canvas_edge_alpha !== 0) problems.push(`${s}: a drawing touches the working canvas edge (cut before export)`);
	if (report?.[s] && Object.values(report[s].edge_alpha_max ?? {}).some((a) => a > 0)) problems.push(`${s}: a frame file has alpha on its border`);
	for (const key of spec.keys) {
		const m = assets.match(new RegExp(`\\n\\t${key}: \\{[^\\n]*new URL\\('([^']+)'`));
		if (!m) { problems.push(`${s}: ${key} is not a literal entry in assets.ts`); continue; }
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
	}
	if (!(A.frameActMs(s, true) < A.frameActMs(s, false))) problems.push(`${s}: turbo act is not shorter`);
}
const src = (f) => fs.readFileSync(path.join(appRoot, 'src/components', f), 'utf8');
if (!src('Symbol.svelte').includes('frameActAt(')) problems.push('Symbol.svelte does not play the frame acts');
if (!src('ReelSymbol.svelte').includes('cell={props.reelSymbol}')) problems.push('ReelSymbol.svelte must key the act clock to the cell');
if (!src('SymbolSprite.svelte').includes('visible={!props.actKey}')) problems.push('SymbolSprite.svelte must hide the resting art while a drawing shows');
if (!src('LayeredSymbol.svelte').includes('visible={!props.actKey}')) problems.push('LayeredSymbol.svelte (win) must hide the resting art while a drawing shows');
if (problems.length) {
	console.error('check_symbol_frames FAIL\n  ' + problems.join('\n  '));
	process.exit(1);
}
console.log(`check_symbol_frames OK — ${SYMBOLS.length} symbols, ${files} drawings, timing/turbo/end clean`);
