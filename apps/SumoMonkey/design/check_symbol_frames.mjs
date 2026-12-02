// Gate: the hand-drawn frame acts (house rule C1b, src/game/symbolFrameAct.ts) are complete, play cleanly and are
// wired so that nothing cuts them. Ported from Pickle Panic's design/check_symbol_frames.mjs (2026-11-19) and Hypno
// Monkey's (2026-11-20) for Sumo Monkey's seven (H1-H4, W, S, P).
//
// For each symbol:
//   files      six drawings, each a literal one-line `smXfN` entry in assets.ts whose file exists in static/ (a missing
//              file is a silent 404 and an invisible frame, not a build error) and is a webp of the frame rectangle's
//              size (FRAME_RECTS = export_game_frames.py's rect_sprite_px); no drawing was cut by the registration
//              canvas; no frame file has alpha on its border or background-tinted (magenta) visible pixels
//   tiles      H1-H4: the card recipe reproduces the shipped h{n}_tile.png exactly (max difference 0), and the export of
//              the resting art onto the card matches the shipped tile (p99 <= 15 levels)
//   timing     six holds, each >= 2 frames, 30-48 frames in all (0.5-0.8 s), the peak hold the longest
//   no step    the act returns null (the resting art) from its last frame on; the pop is continuous and 0 at the end
//   turbo      every drawing still shows, in order 2..7, held 0.7x (min 2 frames), shorter than at normal speed
//   overflow   OVERFLOW (acts leaving the sprite square) agrees with the rectangles; ReelSymbol lifts those cells
//   P badge    P_BADGE = work/badge_P.json, one pose per drawing, no corner further off the plate than at rest
// and the wiring: the drawing replaces the resting art (and the win flash), the act clock is keyed to the board cell,
// the code-side act is off for the seven, the idle act starts only on an idle machine and before the win-line
// replay's next pass (utils.ts winReplay), and every place that would cut a landing / win act waits for it.
// Usage: node design/check_symbol_frames.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const A = await import(path.join(appRoot, 'src/game/symbolFrameAct.ts'));
const I = await import(path.join(appRoot, 'src/game/symbolIdleMotion.ts'));
const assets = fs.readFileSync(path.join(appRoot, 'src/game/assets.ts'), 'utf8');
const SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'W', 'S', 'P', 'L1', 'L2', 'L3', 'L4', 'L5'];
// 2026-11-26: the royals' twirl (design/圖騰逐格_20261126_小圖/process_royals.py, its own report; files at FILE_SCALE)
const ROYALS = ['L1', 'L2', 'L3', 'L4', 'L5'];
const TILES = ['H1', 'H2', 'H3', 'H4'];
// the acts that leave the sprite square: the trophy's lid pops 0.32 of a cell above its tile
const OVERFLOW = ['H1'];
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
const readJson = (rel) => {
	const p = path.join(appRoot, rel);
	if (!fs.existsSync(p)) { problems.push(`missing: ${rel}`); return null; }
	return JSON.parse(fs.readFileSync(p, 'utf8'));
};
const report = { ...(readJson('design/圖騰逐格_20261120/work/export/export_report.json') ?? {}), ...(readJson('design/圖騰逐格_20261126_小圖/work/export_report.json') ?? {}) };
const badgeTable = readJson('design/圖騰逐格_20261120/work/badge_P.json');

if (JSON.stringify([...I.FRAME_ACT_SYMBOLS].sort()) !== JSON.stringify([...SYMBOLS].sort())) problems.push('symbolIdleMotion FRAME_ACT_SYMBOLS != the twelve frame-act symbols');
if (JSON.stringify(Object.keys(A.FRAME_ACTS).sort()) !== JSON.stringify([...SYMBOLS].sort())) problems.push('FRAME_ACTS must be exactly H1-H4, W, S, P, L1-L5');
if ([...A.LAND_ACTS].sort().join() !== 'P,S,W') problems.push('S, W and P land with their act');
if ([...A.OVERFLOW_ACTS].sort().join() !== [...OVERFLOW].sort().join()) problems.push(`OVERFLOW_ACTS ${[...A.OVERFLOW_ACTS]} != ${OVERFLOW}`);

let files = 0;
for (const s of SYMBOLS) {
	const spec = A.FRAME_ACTS[s];
	if (!spec) { problems.push(`${s}: no frame act`); continue; }
	if (spec.keys.length !== 6 || spec.holds.length !== 6) { problems.push(`${s}: needs six drawings and six holds`); continue; }
	const rect = A.FRAME_RECTS[s];
	const fileScale = ROYALS.includes(s) ? report?.[s]?.file_scale ?? 0 : 1;
	const want = [Math.round((rect[2] - rect[0]) * fileScale), Math.round((rect[3] - rect[1]) * fileScale)];
	const leaves = rect[0] < 0 || rect[1] < 0 || rect[2] > 512 || rect[3] > 512;
	if (leaves !== OVERFLOW.includes(s)) problems.push(`${s}: rect ${rect} ${leaves ? 'leaves' : 'stays inside'} the sprite square, OVERFLOW says otherwise`);
	const r = report?.[s];
	if (report && !r) problems.push(`${s}: not in the export report`);
	if (r) {
		if (JSON.stringify(r.rect_sprite_px) !== JSON.stringify([...rect])) problems.push(`${s}: FRAME_RECTS ${rect} != exported rect ${r.rect_sprite_px}`);
		if (ROYALS.includes(s)) {
			// drawn from scratch (drawing 1 / 8 = the shipped art): the registered rest drawings must sit on the shipped one
			if (r.drawing_cut_by_canvas) problems.push(`${s}: a drawing reaches past the 512 sprite square`);
			const ious = Object.entries(r).filter(([k]) => k.startsWith('rest_iou_')).map(([, v]) => v);
			if (ious.length !== 2 || ious.some((v) => !(v >= 0.85))) problems.push(`${s}: rest drawings off the shipped art (alpha IoU ${ious})`);
		} else if (r.working_canvas_edge_alpha !== 0) problems.push(`${s}: a drawing touches the working canvas edge (cut before export)`);
		if (Object.values(r.edge_alpha_max ?? {}).some((a) => a > 0)) problems.push(`${s}: a frame file has alpha on its border`);
		if (Object.values(r.magenta_px ?? {}).some((a) => a > 0)) problems.push(`${s}: a frame file has magenta-tinted visible pixels`);
		if ((r.webp ?? []).some((w) => w.back_magenta > 0 || w.back_edge_alpha > 0)) problems.push(`${s}: a decoded webp has magenta pixels or border alpha`);
		if (!ROYALS.includes(s) && !(r.export_of_rest_vs_shipped?.p99 <= 15)) problems.push(`${s}: the export of the resting art is off the shipped sprite (p99 ${r.export_of_rest_vs_shipped?.p99})`);
		if (TILES.includes(s) && r.tile_map?.recipe_vs_shipped_tile_max !== 0) problems.push(`${s}: the card recipe no longer reproduces ${s.toLowerCase()}_tile.png`);
	}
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
		if (turbo && A.actHolds(s, true).some((h, i) => h < 2 || h > spec.holds[i] || h !== Math.max(2, Math.round(spec.holds[i] * 0.7)))) problems.push(`${s}: turbo holds must be 0.7x, at least 2 frames`);
	}
	if (!(A.frameActMs(s, true) < A.frameActMs(s, false))) problems.push(`${s}: turbo act is not shorter`);
	if (A.frameActMs(s, false) >= I.SLOT_MS) problems.push(`${s}: the act is longer than one idle slot (${I.SLOT_MS} ms)`);
	// the code-side act is off for the seven: their slot frame is the source pose
	for (let t = 0; t < I.IDLE_CYCLE_MS; t += 50) if (I.symbolIdleFrame(s, t, 2, 2).actU >= 0) { problems.push(`${s}: the code-side idle act still runs`); break; }
}
// P's badge table
{
	const keys = A.FRAME_ACTS.P?.keys ?? [];
	if (JSON.stringify(Object.keys(A.P_BADGE).sort()) !== JSON.stringify([...keys].sort())) problems.push('P_BADGE must have one pose per P drawing');
	if (badgeTable) {
		const lim = badgeTable.rest_corner_in_plate + 0.03;
		keys.forEach((key, i) => {
			const t = badgeTable.drawings[String(i + 2)], p = A.P_BADGE[key];
			if (!t || !p) return;
			for (const q of ['dx', 'dy', 'rot', 'sx', 'sy']) if (Math.abs(t[q] - p[q]) > 1e-4) problems.push(`P_BADGE ${key}.${q} ${p[q]} != badge_P.json ${t[q]}`);
			if (t.corner_in_plate > lim) problems.push(`P badge on ${key} reaches ${t.corner_in_plate} of the plate (rest ${badgeTable.rest_corner_in_plate})`);
		});
	}
	const rest = A.badgePose(null);
	if (rest.dx || rest.dy || rest.rot || rest.sx !== 1 || rest.sy !== 1) problems.push('the badge pose at rest must be the identity');
}
// the clock: an act started is found again by the same cell and raw symbol only; landing / win acts hold the game back,
// idle acts never do
{
	const cell = {}, raw = {}, other = {};
	A.startAct(cell, raw, 'S', 'land', false, 1000);
	if (!A.actOf(cell, raw, 1100) || A.actOf(other, raw, 1100) || A.actOf(cell, {}, 1100)) problems.push('act clock is not keyed to the cell and raw symbol');
	if (A.actsRemainingMs(1100) <= 0 || A.actsRemainingMs(1100) > A.frameActMs('S')) problems.push('actsRemainingMs must count a landing act, at most one act long');
	if (A.startAct(cell, raw, 'S', 'win', false, 1200)) problems.push('a running act must not be restarted by a win');
	const c2 = {}, r2 = {};
	A.startAct(c2, r2, 'H1', 'idle', false, 50000);
	if (A.actsRemainingMs(50000) !== 0) problems.push('idle acts must not hold the game back');
}
const src = (f) => fs.readFileSync(path.join(appRoot, 'src', f), 'utf8');
const sym = src('components/Symbol.svelte'), reel = src('components/ReelSymbol.svelte'), sprite = src('components/SymbolSprite.svelte'), win = src('components/SymbolWinAnim.svelte');
if (!sym.includes('frameActAt(')) problems.push('Symbol.svelte does not play the frame acts');
if (!/if \(!stateXstateDerived\.isIdle\(\)\) return;/.test(sym)) problems.push('Symbol.svelte: an idle act may only start on an idle machine');
if (!/now \+ ms \+ 34 > winReplay\.nextShowAt/.test(sym)) problems.push('Symbol.svelte: an idle act must end before the win-line replay next lights the board (winReplay.nextShowAt)');
if (!sym.includes('idleSlotElapsed(') || !sym.includes('idleSlotTaken')) problems.push('Symbol.svelte: idle acts go on the slot clock, one per slot per cell');
if (!/state === 'win' && !untrack\(\(\) => stateXstateDerived\.isIdle\(\)\)/.test(sym)) problems.push('Symbol.svelte: a win act only on a fresh win (not the idle replay)');
if (!sym.includes('badgePose(') || !/<Container[\s\S]{0,400}badge\.rot[\s\S]{0,200}<SackBadge/.test(sym)) problems.push('Symbol.svelte: P\'s SackBadge must follow the plate (badgePose)');
if (!/banditCollect: \(\) => \{\s*if \(props\.rawSymbol\.name === 'P'\) clearAct\(cell\)/.test(sym)) problems.push('Symbol.svelte: banditCollect must end a P act under the collection copy');
if (!reel.includes('reelCell={props.reelSymbol}')) problems.push('ReelSymbol.svelte must key the act clock to the cell');
if (!reel.includes("symbolState === 'win' || liftForAct") || !reel.includes('OVERFLOW_ACTS.has(')) problems.push('ReelSymbol.svelte must lift an overflowing act out of the board mask');
if (!sprite.includes('visible={!props.actKey}')) problems.push('SymbolSprite.svelte must hide the resting art while a drawing shows');
if (!win.includes('visible={!props.actKey}') || !win.includes('visible={flash > 0 && !props.actKey}') || !win.includes('visible={flash > 0 && !!props.actKey}')) problems.push('SymbolWinAnim.svelte must hide the resting art and its flash while a drawing shows');
const utils = src('game/utils.ts');
if (!/winReplay\.nextShowAt = performance\.now\(\) \+ REPLAY_GAP_MS;\s*await waitForTimeout\(REPLAY_GAP_MS\)/.test(utils)) problems.push('utils.ts: runWinLineReplay must publish its next pass (winReplay.nextShowAt) before waiting');
if (!/stopWinLineReplay = \(\) => \{[^}]*winReplay\.nextShowAt = Infinity/.test(utils)) problems.push('utils.ts: stopWinLineReplay must reset winReplay.nextShowAt');
const actor = src('game/actor.ts'), book = src('game/bookEventHandlerMap.ts');
if (!/isAutoBetting\(\) \|\| stateBet\.isSpaceHold\) \{\s*const landing = actsRemainingMs\(\);\s*if \(landing > 0\) await waitForTimeout\(landing \+ 17\);\s*\}[\s\S]*boardWinAnimCancel/.test(actor)) problems.push('actor.ts onNewGameStart must wait for landing acts under autoplay / Space-hold, before the cancel');
const handler = (name) => {
	const at = book.indexOf(`\t${name}: async`);
	const next = book.indexOf('\n\t},', at);
	return at < 0 ? '' : book.slice(at, next);
};
if (!/if \(bookEvent\.gameType === 'freegame'\) await letLandingActsFinish\(\);[\s\S]*banditCollectClear/.test(handler('reveal'))) problems.push('bookEventHandlerMap reveal must wait for landing acts (free game) before it clears the board');
if (!/if \(stateGame\.gameType !== 'freegame'\) await letLandingActsFinish\(\);[\s\S]*banditCollect'/.test(handler('collect'))) problems.push('bookEventHandlerMap collect must wait for landing acts before the base-game collection (and only there)');
if (!/LAND_ACTS\.has\(props\.rawSymbol\.name\) && !\(props\.rawSymbol\.name === 'P' && stateGame\.gameType === 'freegame'\)/.test(sym) || !sym.includes("state === 'land' && landsWithAct")) problems.push('Symbol.svelte: P must not play its landing act in the free game (its collect does not wait)');
if (!/const expandBoard = async[^]*?if \(bookEvent\.rows <= stateGame\.rows\) return;\s*(\/\/[^\n]*\n\s*)*await letLandingActsFinish\(\);/.test(book)) problems.push('bookEventHandlerMap expandBoard must wait for landing acts before the rows slide');
if (!handler('banditMeter').includes('await letLandingActsFinish()')) problems.push('bookEventHandlerMap banditMeter must wait for landing acts before a rung / the dohyo rising');
if (!/await letLandingActsFinish\(\);[\s\S]*freeSpinOutroShow/.test(handler('freeSpinEnd'))) problems.push('bookEventHandlerMap freeSpinEnd must wait for landing acts before the outro');
if (!/type === 'big'\) await letLandingActsFinish\(\);[\s\S]*winShow/.test(handler('setWin'))) problems.push('bookEventHandlerMap setWin must wait for landing acts before a big-win scrim');
if (!/const letLandingActsFinish = async \(\) => \{\s*const ms = actsRemainingMs\(\);\s*if \(ms > 0\) await waitForTimeout\(ms \+ 17\);/.test(book)) problems.push('bookEventHandlerMap letLandingActsFinish must wait actsRemainingMs() + 17');
if (problems.length) {
	console.error('check_symbol_frames FAIL\n  ' + [...new Set(problems)].join('\n  '));
	process.exit(1);
}
console.log(`check_symbol_frames OK — ${SYMBOLS.length} symbols, ${files} drawings, timing/turbo/end clean, overflow ${OVERFLOW.join('/')} lifted, P badge follows, waits + replay clock wired`);
