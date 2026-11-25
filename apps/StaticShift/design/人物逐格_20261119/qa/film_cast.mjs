// Static Shift 11-19: film the side cast's hand-drawn big win (src/game/castBigWin.ts, played by CastSpine43)
// in the REAL renderer on the dev server, in an isolated headless Chrome over CDP, with the local stub RGS
// playing a published book. Every rendered frame logs what the figure shows (rig clip or drawing index);
// each new drawing is extracted from the figure's own view, and full screenshots are taken at the peak,
// in the loop and after it, so the drawings are seen in place (board edge, logo, bar, portrait mask).
//
//   BB_BASE=http://localhost:3038 node film_cast.mjs <WxH> <book> [--who=dj|host] [--wait=40000]
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const [size, book] = args;
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const i = a.indexOf('='); return [a.slice(2, i), a.slice(i + 1)]; }));
const who = flags.who ?? 'dj';
const [VW, VH] = size.split('x').map(Number);
const mobile = VW < 700 && VH > VW;
const out = path.join('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/人物逐格_20261119/qa/out', `${size}_${book}_${who}`);
mkdirSync(out, { recursive: true });
const preload =
	readFileSync('/Users/stone/stake-engine/dist/staticshift-reelstart1119/stub-data.js', 'utf8') + ';\n' +
	readFileSync('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/playtest_stub.js', 'utf8');
const p = await open({ size, out, preload, query: `rgs_url=stub.local&sessionID=playtest&currency=USD&device=${mobile ? 'mobile' : 'desktop'}&forceBook=${book}` });
const save = (name, dataUrl) => writeFileSync(path.join(out, name), Buffer.from(dataUrl.split(',')[1], 'base64'));
const shot = async (name) => { const { data } = await p.send('Page.captureScreenshot', { format: 'png' }, p.sessionId); writeFileSync(path.join(out, name), Buffer.from(data, 'base64')); };

await p.waitFor('!!window.__PIXI_APP__', 240);
await sleep(9000);
await p.click(VW / 2, VH / 2);
await sleep(4000);

await p.evaluate(`(() => {
	const app = window.__PIXI_APP__;
	const Q = window.__cf = { log: [], caps: [], seen: new Set(), t0: performance.now(), shots: [] };
	const fig = () => (window.__ssCast || {})['ss-cast-${who}'];
	app.ticker.add(() => {
		const f = fig(); if (!f || f.view.destroyed) return;
		const now = +(performance.now() - Q.t0).toFixed(1);
		const d = f.bigDrawing(); const cur = f.current();
		const key = cur + '|' + d;
		if (Q.last !== key) { Q.last = key; Q.log.push({ t: now, cur, d }); }
		if (d !== null && !Q.seen.has(d)) { Q.seen.add(d); Q.caps.push({ d, t: now, cv: app.renderer.extract.canvas({ target: f.view, resolution: 0.5 }) }); }
		if (Q.want && Q.want(cur, d)) { Q.shotNow = (Q.shotNow || []).concat(Q.wantName); Q.want = null; }
	}, null, -50);
	Q.strip = () => { const caps = Q.caps.sort((a, b) => a.d - b.d); const h = Math.max(...caps.map((c) => c.cv.height)); const pad = 6, top = 22;
		const cv = document.createElement('canvas'); cv.width = caps.reduce((s, c) => s + c.cv.width + pad, pad); cv.height = h + top + pad;
		const g = cv.getContext('2d'); g.fillStyle = '#56548c'; g.fillRect(0, 0, cv.width, cv.height); g.fillStyle = '#e5e2d6'; g.font = '14px monospace';
		let x = pad; for (const c of caps) { g.drawImage(c.cv, x, top + h - c.cv.height); g.fillText('#' + c.d, x, 16); x += c.cv.width + pad; } return cv.toDataURL('image/png'); };
	return true;
})()`);
await sleep(800);
console.log('figure', await p.evaluate(`Object.keys(window.__ssCast || {}).join(',')`));
await shot('before.png');

// screenshots when the run reaches: the peak drawing (6), the loop's pump (10, after the in phase), the return to the rig
const wants = [['peak', 'd === 6'], ['loop', "cur === 'win_big_loop' && d === 10"], ['out', "cur === 'win_big_end' && d === 12"]];
for (const [name, cond] of wants) await p.evaluate(`(() => { window.__cf.queue = (window.__cf.queue || []).concat([[${JSON.stringify(name)}, (cur, d) => ${cond}]]); return true; })()`);
await p.evaluate(`(() => { const Q = window.__cf; const next = () => { const n = (Q.queue || []).shift(); if (!n) return; Q.wantName = n[0]; Q.want = (c, d) => n[1](c, d); }; Q.nextWant = next; next(); return true; })()`);

await p.space();
const t0 = Date.now();
const waitMs = Number(flags.wait ?? 40000);
const taken = new Set();
const clickFor = Number(flags.clickFor ?? 0);
let lastClick = 0;
while (Date.now() - t0 < waitMs) {
	// the free game's intro card waits for a tap; only while asked (a tap also closes a big win)
	if (Date.now() - t0 < clickFor && Date.now() - lastClick > 2500) { lastClick = Date.now(); await p.click(VW / 2, VH / 2); }
	const names = await p.evaluate(`(() => { const Q = window.__cf; const s = Q.shotNow || []; Q.shotNow = []; if (s.length) Q.nextWant(); return s; })()`);
	for (const n of names) if (!taken.has(n)) { taken.add(n); await shot(`at_${n}.png`); }
	await sleep(30);
}
await shot('after.png');
const log = await p.evaluate(`window.__cf.log`);
// frames each drawing held, counted on the logged timestamps
const rows = log.map((e, i) => ({ ...e, ms: +((log[i + 1]?.t ?? e.t) - e.t).toFixed(0) }));
writeFileSync(path.join(out, 'log.json'), JSON.stringify({ size, book, who, rows, problems: [...new Set(p.problems)], console: p.consoleLog.filter((l) => !/^log \[stub\]/.test(l)).slice(0, 30) }, null, 1));
console.log(rows.map((r) => `${r.t}:${r.cur}/${r.d}(${r.ms})`).join(' '));
console.log('problems', JSON.stringify([...new Set(p.problems)].map((x) => x.slice(0, 160))));
const strip = await Promise.race([p.evaluate(`window.__cf.caps.length ? window.__cf.strip() : null`), sleep(20000).then(() => null)]);
if (strip) save('drawings_in_game.png', strip);
p.cleanup(); process.exit(0);
