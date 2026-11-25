// Static Shift 11-19: film the hand-drawn symbol frame acts (src/game/symbolFrameAct.ts) in the REAL renderer,
// on the dev server, in an isolated headless Chrome over CDP (the in-app pane throttles rAF when hidden).
// The local stub RGS (design/playtest_stub.js + the latest staged stub-data.js) is preloaded so the dev build
// plays real published books. Adapted from new-games/bounty-blade/qa/1119-symbol-frames/symfilm.mjs.
//
// Evidence goes to qa/1119-symbol-frames/out/ (the script lives under design/ so the app's type gate skips it).
//   BB_BASE=http://localhost:3038 node film.mjs <WxH> idle|win|land [--book=12] [--syms=H1,H2]
//
// A ticker listener (after pixi's render) logs, every frame, which texture each card's subject mesh shows;
// a "drawing" is any texture other than that symbol's resting subject. Strips are pixi extracts of the card's
// whole radioSymbol root (ground + subject + window mask + frame overlay), one per rendered frame.
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const [size, mode] = args;
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const i = a.indexOf('='); return [a.slice(2, i), a.slice(i + 1)]; }));
const [VW, VH] = size.split('x').map(Number);
const mobile = VW < 700 && VH > VW;
const out = path.join('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/qa/1119-symbol-frames/out', `${size}_${mode}`);
mkdirSync(out, { recursive: true });
const book = flags.book ?? { idle: '12', win: '701', land: '12' }[mode];
const preload =
	readFileSync('/Users/stone/stake-engine/dist/staticshift-reelstart1119/stub-data.js', 'utf8') + ';\n' +
	readFileSync('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/playtest_stub.js', 'utf8');
const p = await open({ size, out, preload, query: `rgs_url=stub.local&sessionID=playtest&currency=USD&device=${mobile ? 'mobile' : 'desktop'}&forceBook=${book}` });
const save = (name, dataUrl) => writeFileSync(path.join(out, name), Buffer.from(dataUrl.split(',')[1], 'base64'));
const shot = async (name) => { const { data } = await p.send('Page.captureScreenshot', { format: 'png' }, p.sessionId); writeFileSync(path.join(out, name), Buffer.from(data, 'base64')); };

// ---- get to the board: the intro says PRESS ANYWHERE TO CONTINUE ----
await p.waitFor('!!window.__PIXI_APP__', 240);
await sleep(9000);
await p.click(VW / 2, VH / 2);
await sleep(4000);

await p.evaluate(`(() => {
	const app = window.__PIXI_APP__;
	const ids = new WeakMap(); let nid = 0; const id = (o) => { if (!ids.has(o)) ids.set(o, ++nid); return ids.get(o); };
	const roots = () => { const r = []; const walk = (o) => { if ((o.label || '').startsWith('radioSymbol ')) r.push(o); else for (const c of o.children || []) walk(c); }; walk(app.stage); return r; };
	const subj = (root) => root.children.find((c) => c.label === 'subject');
	const visibleNow = (o) => { for (let n = o; n; n = n.parent) if (!n.visible || n.alpha <= 0.01) return false; return true; };
	const Q = window.__ss = { tick: 0, log: [], rest: {}, cap: null, finished: [], t0: performance.now(), firstSeen: new Map(), roots, id, subj };
	// rest texture per symbol = the texture most instances show at once
	Q.learnRest = () => { const count = {}; for (const r of roots()) { const n = r.label.slice(12); const t = subj(r)?.children[0]?.texture; if (!t) continue; const k = id(t); (count[n] ??= {})[k] = (count[n][k] || 0) + 1; }
		for (const n in count) { const best = Object.entries(count[n]).sort((a, b) => b[1] - a[1])[0]; if (!(n in Q.rest)) Q.rest[n] = +best[0]; } return Q.rest; };
	Q.state = (r) => { const s = subj(r); const m = s?.children[0]; const lab = (m?.texture?.label || '') + ''; const fm = lab.match(/_f([2-7])_sub/); return { n: r.label.slice(12), rid: id(r), tex: m ? id(m.texture) : 0, dr: !!fm, f: fm ? +fm[1] : 0, discs: (s?.children.slice(1) || []).map((c) => c.visible), vis: visibleNow(r) }; };
	const prev = new Map();
	app.ticker.add(() => {
		Q.tick++; const now = performance.now() - Q.t0;
		for (const r of roots()) {
			const st = Q.state(r);
			if (!Q.firstSeen.has(st.rid)) Q.firstSeen.set(st.rid, now);
			const key = st.tex + '|' + st.discs.join(',');
			if (prev.get(st.rid) !== key) { prev.set(st.rid, key); Q.log.push({ t: +now.toFixed(1), tick: Q.tick, n: st.n, rid: st.rid, tex: st.tex, drawing: st.dr, f: st.f, state: undefined, discs: st.discs.join(''), born: +Q.firstSeen.get(st.rid).toFixed(1) }); }
		}
		const c = Q.cap;
		if (c && c.root) {
			if (c.root.destroyed) { c.done = 'destroyed'; Q.finished.push(c); Q.cap = null; return; }
			const st = Q.state(c.root);
			const drawing = st.dr;
			if (drawing) c.seenDrawing = true;
			// one extract per CHANGE of what the subject shows (extracting every frame stalls software GL);
			// the per-frame log above still says how long each drawing stayed up
			const k = (st.dr ? 'f' + st.f : 'rest') + (st.discs.length ? '[discs ' + st.discs.map(Number).join('') + ']' : '');
			if ((c.seenDrawing || c.always) && k !== c.lastKey) {
				const cv = app.renderer.extract.canvas({ target: c.root, resolution: c.res });
				c.frames.push({ cv, tick: Q.tick, t: +(performance.now() - Q.t0).toFixed(1), tex: st.tex, f: st.f, drawing, discs: st.discs.join('') });
			}
			c.lastKey = k;
			if (c.seenDrawing) c.held = [...(c.held || []), k];
			if (c.seenDrawing && !drawing) { c.after = (c.after || 0) + 1; if (c.after >= 3) { c.done = true; Q.finished.push(c); Q.cap = null; } }
		} else if (c && c.arm) {
			// arm: the first root of one of these names that shows a drawing (win / landing)
			for (const r of roots()) { const st = Q.state(r); if (c.arm.includes(st.n) && st.dr && st.vis && Q.firstSeen.get(st.rid) >= (c.armFrom ?? 0)) { c.root = r; c.name = st.n; c.seenDrawing = true; c.lastKey = 'f' + st.f + (st.discs.length ? '[discs ' + st.discs.map(Number).join('') + ']' : ''); c.held = [c.lastKey];
				c.frames.push({ cv: app.renderer.extract.canvas({ target: r, resolution: c.res }), tick: Q.tick, t: +(performance.now() - Q.t0).toFixed(1), tex: st.tex, f: st.f, drawing: true, discs: st.discs.join('') }); break; } }
		}
	}, null, -50);
	Q.strip = (frames, label) => { const w = frames[0].cv.width, h = frames[0].cv.height, pad = 6, top = 26; const cv = document.createElement('canvas'); cv.width = frames.length * (w + pad) + pad; cv.height = h + top + pad;
		const g = cv.getContext('2d'); g.fillStyle = '#20222e'; g.fillRect(0, 0, cv.width, cv.height); g.fillStyle = '#e5e2d6'; g.font = '15px monospace';
		frames.forEach((f, i) => { g.drawImage(f.cv, pad + i * (w + pad), top); g.fillText((f.drawing ? 'drawing ' + f.f : 'rest') + ' #' + f.tick + ' ' + f.t.toFixed(0) + 'ms', pad + i * (w + pad), 18); });
		return cv.toDataURL('image/png'); };
	return true;
})()`);
await sleep(1500);
console.log('rest textures learned', JSON.stringify(await p.evaluate('window.__ss.learnRest()')));

const spin = async () => { await p.evaluate(`window.__ss.spinAt = performance.now() - window.__ss.t0; true`); await p.space(); };
const SEVEN = ['H1', 'H2', 'H3', 'H4', 'W', 'P', 'S'];
const report = { size, mode, book, strips: {} };

const finishStrip = async (tag) => {
	const r = await p.evaluate(`(() => { const Q = window.__ss; const c = Q.finished.at(-1); if (!c) return null;
		const seq = c.frames.map((f) => (f.drawing ? 'D' + f.tex : 'r' + f.tex) + (f.discs ? '[' + f.discs + ']' : ''));
		return { name: c.name || Q.capName, done: c.done, n: c.frames.length, ticks: c.frames.map((f) => f.tick), ms: c.frames.map((f) => f.t), seq: (c.held || []), png: Q.strip(c.frames) }; })()`);
	if (!r) return null;
	save(`strip_${tag}_${r.name}.png`, r.png); delete r.png;
	// runs of the same texture -> how many rendered frames each drawing stayed up
	const runs = []; for (const x of r.seq) { if (runs.length && runs.at(-1)[0] === x) runs.at(-1)[1]++; else runs.push([x, 1]); }
	r.runs = runs.map(([x, k]) => `${x}x${k}`).join(' ') + '  (x = rendered frames held)';
	r.spanMs = +(r.ms.at(-1) - r.ms[0]).toFixed(0);
	delete r.seq; delete r.ms; delete r.ticks;
	report.strips[`${tag}_${r.name}`] = r; console.log(tag, JSON.stringify(r)); return r;
};

if (mode === 'idle') {
	await spin();
	await sleep(11500); // settle + the round's win/collect presentation (book 12 remounts the Relay ~9.2 s in)
	console.log('rest after spin', JSON.stringify(await p.evaluate('window.__ss.learnRest()')));
	await shot('board_settled.png');
	for (const n of (flags.syms ? flags.syms.split(',') : SEVEN)) {
		const ok = await p.evaluate(`(() => { const Q = window.__ss; const r = Q.roots().find((r) => r.label === 'radioSymbol ${n}' && Q.state(r).vis && !Q.state(r).dr);
			if (!r) return false; const app = window.__PIXI_APP__;
			Q.capName = '${n}';
			Q.cap = { root: r, name: '${n}', res: 1.5, frames: [{ cv: app.renderer.extract.canvas({ target: r, resolution: 1.5 }), tick: Q.tick, t: +(performance.now() - Q.t0).toFixed(1), tex: Q.state(r).tex, drawing: false, discs: Q.state(r).discs.join('') }] }; return true; })()`);
		if (!ok) { console.log(n, 'not on this board', JSON.stringify(await p.evaluate(`window.__ss.roots().filter((r) => r.label === 'radioSymbol ${n}').map((r) => window.__ss.state(r))`))); report.strips[n] = 'not on board'; continue; }
		// mid-act full screenshot of the board, for the look in context
		let shotTaken = false;
		for (let i = 0; i < 120 && (await p.evaluate('!!window.__ss.cap')); i++) {
			if (!shotTaken && (await p.evaluate(`!!(window.__ss.cap && window.__ss.cap.seenDrawing)`))) { await shot(`board_midact_${n}.png`); shotTaken = true; }
			await sleep(60);
		}
		await finishStrip('idle');
	}
} else if (mode === 'win' || mode === 'land') {
	const arm = mode === 'win' ? (flags.syms ? flags.syms.split(',') : ['H1', 'H2', 'H3', 'H4']) : ['W', 'S', 'P'];
	await p.evaluate(`(() => { const Q = window.__ss; Q.capName = '${mode}'; Q.cap = { arm: ${JSON.stringify(arm)}, res: 1.5, frames: [], armFrom: performance.now() - Q.t0 + 2500 }; Q.armedAt = performance.now() - Q.t0; return true; })()`);
	await spin();
	let shotTaken = false;
	for (let i = 0; i < 250 && (await p.evaluate('!!window.__ss.cap')); i++) {
		if (!shotTaken && (await p.evaluate(`!!(window.__ss.cap && window.__ss.cap.root)`))) { await shot(`board_${mode}_drawing.png`); shotTaken = true; }
		await sleep(40);
	}
	await finishStrip(mode);
	await sleep(mode === 'win' ? 4000 : 6000);
	await shot(`board_${mode}_after.png`);
	// every drawing that appeared after the spin: which instance, when it was mounted, when its drawings started
	const acts = await p.evaluate(`(() => { const Q = window.__ss; const t0 = Q.spinAt; const out = {}; for (const e of Q.log) { if (e.t < t0 || !e.drawing) continue; const k = e.n + '#' + e.rid; (out[k] ??= { born: +(e.born - t0).toFixed(0), first: +(e.t - t0).toFixed(0), last: 0, changes: 0 }); out[k].last = +(e.t - t0).toFixed(0); out[k].changes++; out[k].seq = (out[k].seq || '') + e.f; } return out; })()`);
	report.actsAfterSpin = acts; console.log('acts after spin (ms from spin)', JSON.stringify(acts));
}
report.problems = [...new Set(p.problems)];
report.console = p.consoleLog.filter((l) => !/^log \[stub\]/.test(l)).slice(0, 40);
writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 1));
console.log('problems', JSON.stringify(report.problems.map((x) => x.slice(0, 160))));
p.cleanup(); process.exit(0);
