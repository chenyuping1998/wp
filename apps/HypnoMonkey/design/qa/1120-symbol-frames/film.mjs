// Hypno Monkey 11-20: film the hand-drawn symbol frame acts (src/game/symbolFrameAct.ts) in the REAL renderer, on the
// dev server (launch `hypno-dev`, :3047) with the app's own dev mock RGS (src/dev/mockRgs.ts: ?mock=1, real published
// books from devBooks.json, &book=<key>), in an isolated headless Chrome over CDP (the in-app pane throttles rAF when
// hidden). Adapted from Pickle Panic's design/qa/1119-symbol-frames/film.mjs. Real rAF (NOT the mock's ?headless clock).
//
//   BB_BASE=http://127.0.0.1:3047 node film.mjs <WxH> idle|win|land|bonus|hold [--book=baseThrow] [--tag=x]
//        [--passive=1] [--secs=20] [--turbo=1] [--allsix=1] [--rounds=10]
// auto : autoplay for --rounds rounds (this game's bet bar v3 has no Space-hold: holding Space is one press, so
//        autoplay is the only path that starts the next round on its own). Default book baseDeadLateScatter: real
//        published base books that pay nothing with a Scatter on reel 5 or 6 (pick_books.py), the tightest case.
// Every passive report lists the Scatter landings the served books require (visible rows 1-5 of each reveal, plus
// incoming tumble symbols) next to the logged S acts, so an act that never started is counted too.
//
// A ticker listener logs, every rendered frame, which Hypno symbol texture every visible display object shows (resting
// art hypnoSymbols/h1.png, drawings hypnoSymbols/frames/h1_f2.webp; the win mesh and the spin ghost use the resting
// texture too). GHOST = a frame in which a drawing is visible and any other art object of the same symbol is visible on
// the same cell. Strips are pixi extracts (GPU copy, read back after the act) of the stage around the filmed cell,
// one per CHANGE of texture. --passive=1: log only, nothing armed, no strip, no screenshot.
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { writeFileSync, mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const [size, mode] = args;
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const i = a.indexOf('='); return [a.slice(2, i), a.slice(i + 1)]; }));
const [VW, VH] = size.split('x').map(Number);
const mobile = VW < 700 && VH > VW;
const out = path.join('/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/1120-symbol-frames/out', `${size}_${mode}${flags.tag ? '_' + flags.tag : ''}`);
mkdirSync(out, { recursive: true });
const book = flags.book ?? { ambient: 'baseThrowWasted', idle: 'baseThrowWasted', win: 'baseWinH1', land: 'baseThrow', bonus: 'baseTrigger', hold: 'baseDeadLateScatter', auto: 'baseDeadLateScatter' }[mode];
const preload = `try { localStorage.setItem('pixiPreference', 'webgl'); } catch (e) {}`;
const p = await open({ size, out, preload, query: `mock=1&skipLoading=1&sessionID=dev&rgs_url=mock.local&currency=USD&lang=en&device=${mobile ? 'mobile' : 'desktop'}&book=${book}` });
const rawEvaluate = p.evaluate;
p.evaluate = (expr, ms = 20000) => Promise.race([rawEvaluate(expr), sleep(ms).then(() => { throw new Error('evaluate timed out: ' + String(expr).slice(0, 60)); })]);
const save = (name, dataUrl) => writeFileSync(path.join(out, name), Buffer.from(dataUrl.split(',')[1], 'base64'));
const big = async (expr) => {
	const n = await p.evaluate(`(() => { const v = (${expr}); window.__big = typeof v === 'string' ? v : JSON.stringify(v); return window.__big.length; })()`, 60000);
	let s = '';
	for (let i = 0; i < n; i += 262144) s += await p.evaluate(`window.__big.slice(${i}, ${i + 262144})`);
	await p.evaluate('(window.__big = null, true)');
	return s;
};
const shot = async (name) => save(name, await big(`(() => { const app = window.__PIXI_APP__; return app.renderer.extract.canvas({ target: app.stage, frame: app.screen, resolution: 1 }).toDataURL('image/png'); })()`));
const idleNow = () => p.evaluate('!!(window.__ef && window.__ef.stateXstateDerived.isIdle())', 5000).catch(() => false);

// ---- boot ----
await p.waitFor('!!window.__PIXI_APP__ && !!window.__ef', 240);
const countSymbols = `(() => { const app = window.__PIXI_APP__; let n = 0; const walk = (o) => { if (!o.visible) return; const s = o.texture?.source?.resource?.src || o.texture?.source?.label || ''; if (/hypnoSymbols\\/(h[1-5]|l[1-4]|s)\\.png/.test(s)) n++; for (const c of o.children || []) walk(c); }; walk(app.stage); return n; })()`;
let up = false;
for (let i = 0; i < 120 && !up; i++) {
	await sleep(1000);
	const n = await p.evaluate(countSymbols).catch(() => 0);
	up = n >= 25 && i > 4 && (await idleNow());
	if (!up && i > 4 && i % 4 === 0) await p.click(Math.round(VW / 2), Math.round(VH / 2));
	if (i % 10 === 0) console.log('boot', i, n);
}
// the loading screen ("press anywhere to continue") may still be up even with &skipLoading (a race): dismiss it with
// the page's own Space (PressToContinue listens to it), until stateLayout says it is gone
for (let i = 0; i < 20 && (await p.evaluate('!!window.__ef.stateLayout?.showLoadingScreen').catch(() => false)); i++) {
	await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', code: 'Space', bubbles: true })); true`); await sleep(80);
	await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keyup', { key: ' ', code: 'Space', bubbles: true })); true`); await sleep(1500);
}
console.log('loading screen up:', await p.evaluate('!!window.__ef.stateLayout?.showLoadingScreen').catch(() => 'unknown'));
await sleep(2000);
await shot('boot.png').catch((e) => console.log('shot failed', String(e).slice(0, 100)));
if (!up) { console.log('board never came up'); await shot('boot_fail.png').catch(() => {}); p.cleanup(); process.exit(2); }
await sleep(3000);

await p.evaluate(`(() => {
	const app = window.__PIXI_APP__;
	window.__PIXI_RECT__ = app.screen.constructor;
	const ids = new WeakMap(); let nid = 0; const id = (o) => { if (!ids.has(o)) ids.set(o, ++nid); return ids.get(o); };
	const file = (tex) => { const s = [tex?.source?.resource?.src, tex?.source?.label, tex?.label].find((v) => typeof v === 'string' && v.includes('/hypnoSymbols/')); return s ? s.split('/hypnoSymbols/')[1].split('?')[0] : null; };
	const RX = /^(?:frames\\/)?(h[1-5]|s)(?:\\.png|_f(\\d)\\.webp)$/;
	const visibleNow = (o) => { if (!o.parent) return false; for (let n = o; n; n = n.parent) if (!n.visible || n.alpha <= 0.01 || n.renderable === false) return false; return true; };
	const symbols = () => { const r = [], masks = new Set(); const walk = (o) => { if (o.mask) masks.add(o.mask); if (o.texture && !o.destroyed) { const f = file(o.texture); if (f && RX.test(f)) r.push(o); } for (const c of o.children || []) walk(c); }; walk(app.stage); return r.filter((o) => !masks.has(o)); };
	const state = (o) => { const f = file(o.texture); const m = f.match(RX); const b = o.getBounds(); const wt = o.worldTransform;
		return { oid: id(o), f, n: m[1].toUpperCase(), d: m[2] ? +m[2] : 0, kind: m[2] ? 'drawing' : (o.constructor?.name === 'Mesh' || o.geometry ? 'mesh' : 'rest'), vis: visibleNow(o), x: Math.round(wt.tx), y: Math.round(wt.ty), cx: Math.round(b.x + b.width / 2), cy: Math.round(b.y + b.height / 2), w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.y) }; };
	const Q = window.__pp = { tick: 0, log: [], cap: null, finished: [], t0: performance.now(), symbols, state, file, id, ghost: [], frameMs: [], cellW: 0, meshFrames: 0, meshNames: {} };
	const rests = symbols().map(state).filter((s) => s.vis && s.kind === 'rest' && s.w > 40);
	Q.cellW = rests.map((s) => s.w).sort((a, b) => a - b)[Math.floor(rests.length / 2)] || 100;
	// the board window's top edge in screen px: row centres of the resting sprites, half a row pitch above the first
	{ const ys = [...new Set(rests.map((s) => Math.round(s.cy / 4) * 4))].sort((a, b) => a - b); const pitch = ys.length > 1 ? Math.min(...ys.slice(1).map((y, i) => y - ys[i]).filter((d) => d > 20)) : Q.cellW; Q.windowTop = Math.round(ys[0] - pitch / 2); Q.pitch = pitch; }
	const prev = new Map(); let last = performance.now();
	app.ticker.add(() => { try { tickBody(); } catch (e) { (Q.hookErrors ??= []).push(String(e).slice(0, 200)); } }, null, -50);
	const tickBody = () => {
		Q.tick++; const nowAbs = performance.now(), now = nowAbs - Q.t0; Q.frameMs.push(+(nowAbs - last).toFixed(1)); if (Q.frameMs.length > 20000) Q.frameMs.shift(); last = nowAbs;
		const all = symbols().map(state).filter((s) => s.vis);
		// a mesh-warp copy of a frame-act symbol (H1-H5 / S) must never be drawn any more (win act, 11-20)
		const meshes = all.filter((s) => s.kind === 'mesh'); if (meshes.length) { Q.meshFrames++; for (const m of meshes) Q.meshNames[m.n] = (Q.meshNames[m.n] || 0) + 1; }
		for (const s of all) if (s.kind === 'drawing') {
			const others = all.filter((o) => o.oid !== s.oid && Math.abs(o.cx - s.x) < Q.cellW * 0.45 && Math.abs(o.cy - s.y) < Q.cellW * 0.45 && o.n === s.n);
			if (others.length) Q.ghost.push({ t: +now.toFixed(0), at: [s.x, s.y], files: [s.f, ...others.map((o) => o.f + '(' + o.kind + ')')] });
		}
		for (const s of all) { const k = s.f; if (prev.get(s.oid) !== k) { prev.set(s.oid, k); Q.log.push({ t: +now.toFixed(1), tick: Q.tick, oid: s.oid, f: s.f, n: s.n, d: s.d, kind: s.kind, x: s.x, y: s.y }); } }
		const seenNow = new Set(all.map((s) => s.oid));
		for (const [oid, f] of prev) if (f !== 'gone' && !seenNow.has(oid)) { prev.set(oid, 'gone'); Q.log.push({ t: +now.toFixed(1), tick: Q.tick, oid, f: 'gone', n: '', d: 0, kind: 'gone' }); }
		const c = Q.cap;
		if (!c) return;
		if (c.arm && !c.cell) {
			for (const s of all) if (s.kind === 'drawing' && c.arm.includes(s.n) && now >= c.armFrom && (!c.topOnly || s.y < Q.windowTop + Q.pitch)) { c.cell = { x: s.x, y: s.y }; c.name = s.n; c.startedAt = s.d; break; }
			if (!c.cell) return;
		}
		const here = all.filter((s) => s.n === c.name && Math.abs((s.kind === 'drawing' ? s.x : s.cx) - c.cell.x) < Q.cellW * 0.45 && Math.abs((s.kind === 'drawing' ? s.y : s.cy) - c.cell.y) < Q.cellW * 0.45);
		const dr = here.find((s) => s.kind === 'drawing');
		const key = dr ? 'f' + dr.d : here.length ? here.map((s) => s.kind).sort().join('+') : 'none';
		if (dr) { c.seen = true; c.top = Math.min(c.top ?? 1e9, dr.top); }
		c.seq.push({ t: +now.toFixed(1), key, n: here.length });
		if (key !== c.lastKey && (c.seen || c.always)) {
			const W = Math.round(Q.cellW * 3.3), H = Math.round(Q.cellW * 3.6);
			const x = c.cell.x - W / 2, y = c.cell.y - H * 0.58;
			const tex = app.renderer.generateTexture({ target: app.stage, frame: new window.__PIXI_RECT__(x, y, W, H), resolution: c.res });
			c.frames.push({ tex, tick: Q.tick, t: +now.toFixed(1), key });
		}
		c.lastKey = key;
		if (c.seen && !dr) { c.after = (c.after || 0) + 1; if (c.after >= (c.tail ?? 4)) { c.done = true; Q.finished.push(c); Q.cap = null; } } else c.after = 0;
	};
	Q.strip = (frames) => { for (const f of frames) if (!f.cv) { f.cv = app.renderer.extract.canvas(f.tex); f.tex.destroy(true); } const w = frames[0].cv.width, h = frames[0].cv.height, pad = 6, top = 24; const cv = document.createElement('canvas'); cv.width = frames.length * (w + pad) + pad; cv.height = h + top + pad;
		const g = cv.getContext('2d'); g.fillStyle = '#20222e'; g.fillRect(0, 0, cv.width, cv.height); g.fillStyle = '#e5e2d6'; g.font = '13px monospace';
		frames.forEach((f, i) => { g.drawImage(f.cv, pad + i * (w + pad), top); g.fillText((f.key.startsWith('f') ? 'drawing ' + f.key.slice(1) : f.key) + ' ' + f.t.toFixed(0), pad + i * (w + pad), 17); });
		return cv.toDataURL('image/png'); };
	return true;
})()`);
const cellW = await p.evaluate('window.__pp.cellW');
console.log('cell px', cellW);
const report = { size, mode, book, cellPx: cellW, strips: {} };
// turbo through the game's own setter (persistent), as the bar's turbo button does; setting isTurbo alone was undone by
// the autoplay start (filmed 11-20)
if (flags.turbo) report.turbo = await p.evaluate(`(window.__ef.stateBetDerived.updateIsTurbo(true, { persistent: true }), window.__ef.stateBet.isTurbo)`);
// --allsix: put all six acting symbols on the settled board (H1 / H2 / H5 in the TOP row, so the lift out of the mask
// is filmed) — the dev panel's 全圖騰測試 does the same; only for the idle film, between rounds
if (flags.allsix) report.allsix = await p.evaluate(`(() => { const b = window.__ef.stateGame.board; const put = [[0,1,'H1'],[1,1,'H2'],[2,1,'H5'],[3,3,'H3'],[4,3,'H4'],[5,2,'S'],[2,4,'S'],[4,1,'H1']]; for (const [c, r, n] of put) { const s = b[c].reelState.symbols[r]; s.rawSymbol = { name: n }; s.symbolState = 'static'; }
	// --onlyTop: every other H1 / H5 on the board becomes a low symbol, so the top-row H1 (reels 1 and 5) and H5 (reel 3) are the only ones that can act
	if (${!!flags.onlyTop}) b.forEach((reel, c) => reel.reelState.symbols.forEach((s, r) => { if (r >= 2 && r <= 5 && ['H1', 'H5'].includes(s.rawSymbol?.name)) s.rawSymbol = { name: 'L1' }; }));
	return put; })()`);

let roundStarted = false;
// CDP key events do not reach this page in headless Chrome (filmed 11-20: Space via Input.dispatchKeyEvent never
// started a round); the page's own window keydown / keyup listeners (EnableHotkey) are driven directly instead
const key = (type, repeat = false) => p.evaluate(`window.dispatchEvent(new KeyboardEvent('${type}', { key: ' ', code: 'Space', repeat: ${repeat}, bubbles: true })); true`);
const spin = async () => {
	await p.evaluate(`window.__pp.spinAt = performance.now() - window.__pp.t0; true`);
	// the first press after boot is sometimes swallowed (filmed 11-20): up to three presses, 2 s apart
	for (let attempt = 0; attempt < 3 && (await idleNow()); attempt++) {
		if (attempt) { console.log('press', attempt + 1); await p.evaluate(`window.__pp.spinAt = performance.now() - window.__pp.t0; true`); }
		await key('keydown'); await sleep(60); await key('keyup');
		for (let i = 0; i < 20 && (await idleNow()); i++) await sleep(100);
	}
	if (await idleNow()) { console.log('space did not start a round'); await shot('nospin.png').catch(() => {}); }
};
// the feature plaques wait for a press (PressToContinue): track them from the game's own events, and press ONLY while
// one is up (a Space mid-spin would be the bar's stop button and slam the reels)
await p.evaluate(`(() => { const e = window.__ef.eventEmitter; const b = e.broadcast.bind(e); window.__plaques = { up: 0, seen: [] };
	window.__evlog = []; const ba = e.broadcastAsync?.bind(e);
	const note = (t, ev) => { if (/^(tumbleRun|freeSpinCounterUpdate|scatterWinsShow|scatterBurst|boardWithAnimateSymbols|freeSpinIntroShow|freeSpinOutroShow|hypnoThrow|winShow)$/.test(t)) window.__evlog.push([+(performance.now() - window.__pp.t0 - (window.__pp.spinAt ?? 0)).toFixed(0), t, t === 'freeSpinCounterUpdate' ? ev.current : t === 'tumbleRun' ? JSON.stringify(ev.newSymbols.map((c) => c.map((x) => x.name))) : t === 'scatterWinsShow' ? [...new Set(ev.wins.map((w) => w.symbol))].join('+') : '']); };
	// --watchS: from each tumble that drops a Scatter in, sample every Scatter cell of the board for 2.5 s
	window.__sWatch = [];
	const watchS = () => { const t0 = performance.now(); const b = window.__ef.stateGame.board; const iv = setInterval(() => { const t = performance.now() - t0; if (t > 2500) return clearInterval(iv);
		b.forEach((reel, r) => reel.reelState.symbols.forEach((c, row) => { if (c.rawSymbol?.name === 'S') window.__sWatch.push([Math.round(t), r, row, c.symbolState, Math.round(c.symbolY.current), reel.reelState.motion, c.rawSymbol.watchValue ?? '']); })); }, 40); };
	if (ba) e.broadcastAsync = (ev) => { note(ev?.type, ev); if (${!!flags.watchS} && ev?.type === 'tumbleRun' && ev.newSymbols.flat().some((x) => x.name === 'S')) { window.__sWatch.push(['tumble', performance.now() - window.__pp.t0 - (window.__pp.spinAt ?? 0)]); watchS(); } return ba(ev); };
	e.broadcast = (ev) => { const t = ev?.type; note(t, ev); if (t === 'freeSpinIntroShow' || t === 'freeSpinOutroShow') { window.__plaques.up++; window.__plaques.seen.push(t); } if (t === 'freeSpinIntroHide' || t === 'freeSpinOutroHide') window.__plaques.up = Math.max(0, window.__plaques.up - 1); return b(ev); }; return true; })()`);
const plaqueUp = () => p.evaluate('window.__plaques.up > 0', 5000).catch(() => false);
const waitRound = async (maxS, clickThrough = false) => {
	// started = the machine left idle; ended = idle again
	for (let i = 0; i < 40 && !roundStarted; i++) { if (!(await idleNow())) roundStarted = true; else await sleep(50); }
	for (let i = 0; i < maxS * 2; i++) {
		if (roundStarted && (await idleNow())) { report.endAtMs = await p.evaluate('performance.now() - window.__pp.t0 - (window.__pp.spinAt ?? 0)'); return true; }
		if (clickThrough && i % 3 === 2 && (await plaqueUp())) {
			await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', code: 'Space', bubbles: true })); true`); await sleep(60);
			await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keyup', { key: ' ', code: 'Space', bubbles: true })); true`);
			(report.plaquePresses ??= []).push(+((await p.evaluate('performance.now() - window.__pp.t0 - (window.__pp.spinAt ?? 0)')) / 1000).toFixed(1));
		}
		await sleep(500);
	}
	return false;
};
const finishStrip = async (tag) => {
	const r = JSON.parse(await big(`(() => { const Q = window.__pp; const c = Q.finished.at(-1); if (!c || c.reported) return null; c.reported = true;
		return { name: c.name, done: c.done, cell: c.cell, windowTop: Q.windowTop, overFramePx: c.top != null ? Q.windowTop - c.top : null, startedAt: c.startedAt, topPx: c.top, nFrames: c.frames.length, seq: c.seq, png: c.frames.length ? Q.strip(c.frames) : null }; })()`));
	if (!r) return null;
	if (r.png) save(`strip_${tag}_${r.name}.png`, r.png); delete r.png;
	const runs = [];
	for (const x of r.seq) { if (runs.length && runs.at(-1).key === x.key) { runs.at(-1).frames++; runs.at(-1).end = x.t; runs.at(-1).maxObjs = Math.max(runs.at(-1).maxObjs, x.n); } else { if (runs.length) runs.at(-1).end = x.t; runs.push({ key: x.key, frames: 1, start: x.t, end: x.t, maxObjs: x.n }); } }
	r.runs = runs.map((x) => `${x.key} x${x.frames}${x.maxObjs > 1 ? ' [' + x.maxObjs + ' objs]' : ''}`).join(' | ');
	const drawn = runs.filter((x) => x.key.startsWith('f'));
	r.drawingOrder = drawn.map((x) => x.key.slice(1)).join('');
	r.holdsRendered = drawn.map((x) => x.frames).join(',');
	r.actMs = drawn.length ? +(drawn.at(-1).end - drawn[0].start).toFixed(0) : 0;
	r.framesWithTwoObjectsOnCellDuringDrawing = r.seq.filter((x) => x.key.startsWith('f') && x.n > 1).length;
	delete r.seq;
	report.strips[`${tag}_${r.name}`] = r; console.log(tag, JSON.stringify(r)); return r;
};
const capture = async (setup, tag, maxMs = 20000) => {
	await p.evaluate(setup);
	for (let i = 0; i < maxMs / 50 && (await p.evaluate('!!window.__pp.cap', 5000).catch(() => true)); i++) await sleep(50);
	if (await p.evaluate('!!window.__pp.cap')) await p.evaluate(`(() => { const c = window.__pp.cap; c.done = 'timeout'; window.__pp.finished.push(c); window.__pp.cap = null; return true; })()`);
	return finishStrip(tag);
};
const res = mobile ? 1 : 1.5;
const armSet = (names, extra = '') => `(() => { const Q = window.__pp; Q.cap = { arm: ${JSON.stringify(names)}, res: ${res}, frames: [], seq: [], armFrom: performance.now() - Q.t0 ${extra}, tail: 3 }; return true; })()`;

if (mode === 'ambient') {
	// after a round with a wasted watch left on the board (baseThrowWasted): do the symbols move again, and do drawn
	// idle acts play? Sample every resting symbol sprite's world transform 10x a second for 8 s (obsidian-sun
	// qa-1119-symbol-frames/diag/ambient.mjs), before the spin and after the round; count idle drawings meanwhile.
	const sample = async (secs) => JSON.parse(await p.evaluate(`(async () => {
		const app = window.__PIXI_APP__, RX = /hypnoSymbols\\/(h[1-5]|l[1-4]|s)\\.png/;
		const src = (t) => [t?.source?.resource?.src, t?.source?.label, t?.label].find((v) => typeof v === 'string' && RX.test(v));
		const vis = (o) => { for (let n = o; n; n = n.parent) if (!n.visible || n.alpha <= 0.01) return false; return true; };
		const rec = new Map();
		for (let i = 0; i < ${secs} * 10; i++) {
			const walk = (o) => { if (o.texture && !o.destroyed && src(o.texture) && vis(o) && !o.geometry) { const w = o.worldTransform, k = src(o.texture).split('/').pop().split('?')[0] + '@' + Math.round(w.tx / 20) + ',' + Math.round(w.ty / 20); const r = rec.get(k) || rec.set(k, []).get(k); r.push([w.a, w.d, w.tx, w.ty, w.b]); } for (const c of o.children || []) walk(c); };
			walk(app.stage); await new Promise((r) => setTimeout(r, 100));
		}
		const out = {}; for (const [k, v] of rec) { const rng = (i) => Math.max(...v.map((x) => x[i])) - Math.min(...v.map((x) => x[i])); out[k] = [v.length, +rng(0).toFixed(4), +rng(1).toFixed(4), +rng(2).toFixed(2), +rng(3).toFixed(2), +rng(4).toFixed(4)]; }
		return JSON.stringify(out);
	})()`, 30000));
	const moving = (o) => { const rows = Object.entries(o).filter(([, v]) => v[0] > 40); return { sprites: rows.length, moving: rows.filter(([, v]) => v[1] > 0.001 || v[2] > 0.001 || v[3] > 0.3 || v[4] > 0.3 || v[5] > 0.001).length }; };
	report.ambientBefore = moving(await sample(8));
	await spin(); report.roundCompleted = await waitRound(60);
	await sleep(500);
	report.watchesLeft = await p.evaluate('window.__ef.stateGame.board.flatMap((r) => r.reelState.symbols.slice(1, -1)).filter((c) => c.rawSymbol.watchValue !== undefined).length');
	const idleFrom = await p.evaluate('performance.now() - window.__pp.t0');
	report.ambientAfter = moving(await sample(8));
	await sleep(4000);
	report.idleDrawingsAfterRound = await p.evaluate(`(() => { const Q = window.__pp; const objs = new Set(Q.log.filter((e) => e.d && e.t >= ${idleFrom}).map((e) => e.oid)); return { objects: objs.size, entries: Q.log.filter((e) => e.d && e.t >= ${idleFrom}).length }; })()`);
	console.log('ambient before', JSON.stringify(report.ambientBefore), 'after', JSON.stringify(report.ambientAfter), 'watches left', report.watchesLeft, 'idle drawings after', JSON.stringify(report.idleDrawingsAfterRound));
} else if (mode === 'idle' && flags.reduced) {
	// prefers-reduced-motion: reduce. The code-side act and the ambient loop stop (symbolIdleClock.reduced); the drawn
	// idle acts must stop too. Watch a settled board for --secs seconds: expect no drawing at all.
	await p.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }, p.sessionId);
	await sleep(1000);
	report.reducedFlag = await p.evaluate('matchMedia("(prefers-reduced-motion: reduce)").matches');
	await p.evaluate(`window.__pp.spinAt = performance.now() - window.__pp.t0; true`);
	await sleep(Number(flags.secs ?? 30) * 1000);
	report.drawingsWhileReduced = await p.evaluate('window.__pp.log.filter((e) => e.d && e.t >= window.__pp.spinAt).length');
	console.log('reduced motion', report.reducedFlag, 'drawings shown', report.drawingsWhileReduced);
} else if (mode === 'idle') {
	// a settled board after a round, then each symbol's idle act as the scheduler picks it
	if (!flags.allsix) { await spin(); report.roundCompleted = await waitRound(60); await sleep(1500); }
	await shot('board_settled.png');
	const want = new Set(flags.arm ? flags.arm.split(',') : ['H1', 'H2', 'H3', 'H4', 'H5', 'S']);
	const t0 = Date.now();
	while (want.size && Date.now() - t0 < Number(flags.idleSecs ?? 300) * 1000) {
		const r = await capture(armSet([...want]), 'idle', 60000);
		if (r && r.name) want.delete(r.name);
		else break;
	}
	report.notFilmed = [...want];
} else if (mode === 'auto') {
	await p.evaluate(`window.__pp.spinAt = performance.now() - window.__pp.t0; true`);
	const rounds = Number(flags.rounds ?? 10);
	report.autoplay = await p.evaluate(`(() => { const e = window.__ef; e.stateBet.autoSpinsCounter = ${rounds}; e.stateBet.autoSpinsLossLimitAmount = Infinity; e.stateBet.autoSpinsSingleWinLimitAmount = Infinity; e.eventEmitter.broadcast({ type: 'autoBet' }); return e.stateBet.autoSpinsCounter; })()`);
	for (let i = 0; i < 20 && (await idleNow()); i++) await sleep(100);
	roundStarted = !(await idleNow());
	// autoplay is over when the machine is idle and stays idle for 2 s
	let still = 0;
	for (let i = 0; i < 600 && still < 4; i++) { await sleep(500); still = (await idleNow()) ? still + 1 : 0; }
	report.roundCompleted = still >= 4;
	report.turboAtEnd = await p.evaluate('window.__ef.stateBet.isTurbo');
	report.endAtMs = (await p.evaluate('performance.now() - window.__pp.t0 - (window.__pp.spinAt ?? 0)')) - 2000;
} else if (mode === 'win') {
	// the win act: arm on the first drawing of the winning symbol (--arm, default the book's symbol), film the cell with
	// a long tail (the hold after the act and the burst), at --res (1 = reel size); --passive=1 never gets here
	const arm = flags.arm ? flags.arm.split(',') : [book.match(/H\d/)?.[0] ?? 'H1'];
	await p.evaluate(armSet(arm, '+ 200').replace('tail: 3', `tail: ${Number(flags.tail ?? 50)}`).replace(`res: ${res}`, `res: ${Number(flags.res ?? res)}, always: false, topOnly: ${!!flags.topOnly}`));
	await spin();
	await capture('true', 'win', 15000);
	report.roundCompleted = await waitRound(60);
} else if (flags.passive || mode === 'hold' || mode === 'bonus') {
	await p.evaluate(`window.__pp.spinAt = performance.now() - window.__pp.t0; true`);
	if (mode === 'hold') {
		const secs = Number(flags.secs ?? 20);
		await key('keydown');
		for (let i = 0; i < secs * 10; i++) { await sleep(100); await key('keydown', true); }
		await key('keyup');
		report.roundCompleted = await waitRound(60);
	} else {
		await spin();
		report.roundCompleted = await waitRound(mode === 'bonus' ? 300 : 60, mode === 'bonus');
	}
	await sleep(1500);
} else {
	// win / land: arm the first drawing of an act in the round, film it; then let the round finish
	const arm = mode === 'land' ? ['S'] : ['H1', 'H2', 'H3', 'H4', 'H5', 'S'];
	await p.evaluate(armSet(arm, '+ 200'));
	await spin();
	await capture('true', mode, 15000);
	report.roundCompleted = await waitRound(60);
	await shot(`board_${mode}_after.png`);
}
report.actsAfterSpin = await p.evaluate(`(() => { const Q = window.__pp; const t0 = Q.spinAt ?? 0; const out = {}; const last = new Map(); for (const e of Q.log) { const prev = last.get(e.oid); last.set(e.oid, e); if (e.t < t0 || !e.d) continue; const k = e.n + '#' + e.oid; (out[k] ??= { first: +(e.t - t0).toFixed(0), seq: '', startedFrom: prev ? prev.f : 'new object' }); out[k].last = +(e.t - t0).toFixed(0); out[k].seq += e.d; } return out; })()`);
report.drawLog = await p.evaluate(`(() => { const Q = window.__pp; const t0 = Q.spinAt ?? 0; const ids = new Set(Q.log.filter((e) => e.d && e.t >= t0).map((e) => e.oid)); return Q.log.filter((e) => ids.has(e.oid) && e.t >= t0).map((e) => [+(e.t - t0).toFixed(0), e.tick, e.oid, e.n, e.f, e.x, e.y]); })()`);
const extra = await p.evaluate(`(() => { const Q = window.__pp; const f = Q.frameMs.slice(50).sort((a, b) => a - b); return { hookErrors: Q.hookErrors || [], ghosts: Q.ghost.slice(0, 20), ghostCount: Q.ghost.length, frameMsMedian: f[Math.floor(f.length / 2)], frameMsP95: f[Math.floor(f.length * 0.95)], frameMsMax: f.at(-1), framesOver70: f.filter((x) => x > 70).length }; })()`);
Object.assign(report, extra);
{
	// expected Scatter landing acts from the books actually served, against the logged S acts
	const books = JSON.parse(readFileSync('/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/src/dev/devBooks.json', 'utf8'));
	const byId = new Map((books[book] ?? []).map((b) => [b.id, b]));
	const served = p.consoleLog.map((l) => l.match(/\[mockRgs\] serving book id=(\d+)/)).filter(Boolean).map((m) => +m[1]);
	let reveals = 0, tumbles = 0;
	for (const id of served) for (const e of byId.get(id)?.state ?? []) {
		if (e.type === 'reveal') reveals += e.board.reduce((n, col) => n + col.slice(1, 6).filter((x) => x.name === 'S').length, 0);
		// newSymbols[reel][i] falls into row i: index 0 is the padding row ABOVE the window (sampled 11-20: book 19's
		// free-spin tumble S landed at y = -49 and never entered view), so only i >= 1 is a visible landing
		if (e.type === 'tumbleBoard') tumbles += e.newSymbols.reduce((n, col) => n + col.filter((x, i) => i >= 1 && x.name === 'S').length, 0);
	}
	// S acts that start once the round is over are settled-board idle acts, not landings
	const sActs = Object.entries(report.actsAfterSpin).filter(([k, v]) => k.startsWith('S#') && (report.endAtMs == null || v.first < report.endAtMs));
	report.scatterLandings = { booksServed: served, expectedFromBooks: reveals + tumbles, inReveals: reveals, incomingInTumbles: tumbles,
		loggedSActs: sActs.length, loggedSActsComplete: sActs.filter(([, v]) => v.seq === '234567').length, notComplete: sActs.filter(([, v]) => v.seq !== '234567').map(([k, v]) => k + ':' + v.seq + '@' + v.first) };
	console.log('scatter landings', JSON.stringify(report.scatterLandings));
}
report.problems = [...new Set(p.problems)];
report.console = p.consoleLog.filter((l) => !/\[mockRgs\]/.test(l)).slice(0, 40);
report.plaques = await p.evaluate('window.__plaques').catch(() => null);
report.events = await p.evaluate('window.__evlog').catch(() => null);
report.sWatch = await p.evaluate('window.__sWatch').catch(() => null);
report.meshFrames = await p.evaluate('window.__pp.meshFrames'); report.meshNames = await p.evaluate('window.__pp.meshNames');
report.windowTop = await p.evaluate('window.__pp.windowTop'); report.pitch = await p.evaluate('window.__pp.pitch');
// tumble step timing: each mark (scatterWinsShow) to its tumble (tumbleRun), by what won
if (report.events) {
	const ev = report.events; report.steps = [];
	for (let i = 0; i < ev.length; i++) if (ev[i][1] === 'scatterWinsShow') { const j = ev.findIndex((e, k) => k > i && e[1] === 'tumbleRun'); if (j > 0) report.steps.push({ at: ev[i][0], won: ev[i][2], markToTumbleMs: ev[j][0] - ev[i][0] }); }
}
report.mockLog = p.consoleLog.filter((l) => /\[mockRgs\] serving/.test(l)).length;
writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 1));
console.log('acts', JSON.stringify(report.actsAfterSpin).slice(0, 1500));
console.log('ghosts', extra.ghostCount, 'frame ms median/p95/max', extra.frameMsMedian, extra.frameMsP95, extra.frameMsMax, '>70ms', extra.framesOver70, 'round completed', report.roundCompleted, 'books served', report.mockLog);
console.log('problems', JSON.stringify(report.problems.map((x) => x.slice(0, 200))));
p.cleanup(); process.exit(0);
