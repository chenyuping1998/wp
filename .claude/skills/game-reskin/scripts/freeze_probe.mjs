#!/usr/bin/env node
/**
 * Does the PACKAGE go on drawing once pictures were thrown away (house rule A39)? Pixi 8.8.1 unloads what was not drawn for 60 s; one destroyed
 * source in a batch it was once drawn with, and that clean-up throws in the middle of a frame: the ticker stops, rounds and sound go on
 * (Rap Sheet v38, One Part Missing 12-28). Plays rounds that hold every kind of event of the game, with the clean-up made to come after one
 * second instead of sixty, and counts the frames the game itself drew.
 *
 *   node freeze_probe.mjs --front upload/<Game>/frontend --stub dist/<game>-playtest --out <file.json>
 *        [--seconds 240] [--size 1280x720] [--books 1,2,3] [--natural] [--query "a=b&c=d"] [--shots <dir>]
 *
 * --query takes the place of lang, currency and so on (lang=zh). --natural leaves the clean-up at 60 s (use --seconds 420). Exit 1: an uncaught error or more than 0.5 s without a drawn frame while playing;
 * exit 2: the run proves nothing (no frames, too few rounds, nothing unloaded, no feature played to its end). Run it in the queue for heavy work; nothing leaves this Mac.
 */
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (name, or = '') => { const i = process.argv.indexOf('--' + name); return i < 0 ? or : (process.argv[i + 1] ?? '').startsWith('--') || process.argv[i + 1] === undefined ? '1' : process.argv[i + 1]; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const front = path.resolve(arg('front')), stub = path.resolve(arg('stub')), out = path.resolve(arg('out', 'freeze.json'));
const seconds = +arg('seconds', '240'), natural = !!arg('natural'), shots = arg('shots');
const [W, H] = arg('size', '1280x720').split('x').map(Number);
for (const f of [path.join(front, 'index.html'), path.join(stub, 'stub.js'), path.join(stub, 'stub-data.js')]) if (!existsSync(f)) { console.log('missing: ' + f); process.exit(2); }

const BEFORE = `(() => {
	const F = window.__freeze = { errors: [], frames: 0, last: 0, first: 0, stops: [], gone: {}, plays: [], played: [], ends: 0, gc: 0, swept: 0 };
	addEventListener('error', (e) => F.errors.length < 50 && F.errors.push([Math.round(performance.now()), String(e.error?.stack ?? e.message).slice(0, 700)]));
	addEventListener('unhandledrejection', (e) => F.errors.length < 50 && F.errors.push([Math.round(performance.now()), 'rejection ' + String(e.reason?.stack ?? e.reason).slice(0, 700)]));
	const books = ${JSON.stringify(arg('books'))}.split(',').filter(Boolean).map(Number);
	const cover = () => { // BASE rounds that hold every kind of event between them, short ones first
		const all = Object.entries(__STUB_DATA__.BASE.books).map(([id, b]) => ({ id: +id, n: b.events.length, kinds: new Set(b.events.map((e) => e.type)) })).sort((a, b) => a.n - b.n);
		const left = new Set(all.flatMap((b) => [...b.kinds])), pick = []; F.kinds = [...left];
		while (left.size) { const best = all.reduce((x, b) => { const c = [...b.kinds].filter((k) => left.has(k)).length; return c > x.c ? { b, c } : x; }, { c: 0 }); if (!best.c) break; pick.push(best.b.id); best.b.kinds.forEach((k) => left.delete(k)); }
		const long = all.filter((b) => b.kinds.has('freeSpinTrigger') || b.kinds.has('updateFreeSpin')).slice(0, 3).map((b) => b.id), won = all.filter((b) => b.kinds.has('setWin') || b.kinds.has('winInfo')).slice(0, 2).map((b) => b.id);
		return [...new Set([...pick, ...won, ...long])];
	};
	let queue = null, turn = 0;
	const late = setInterval(() => { if (!window.__stub || !window.__STUB_DATA__) return; clearInterval(late); queue = books.length ? books : cover(); F.books = queue;
		const f = window.fetch; window.fetch = function (i, o) { const u = typeof i === 'string' ? i : i.url ?? String(i); if (/wallet\\/play/.test(u)) { const id = queue[turn++ % queue.length]; if (JSON.parse(o?.body ?? '{}').mode?.toUpperCase() === 'BASE') { __stub.force(id); F.forced = id; } else F.forced = null; F.plays.push([Math.round(performance.now()), id]); } if (/end-round/.test(u)) { F.ends++; for (const e of __STUB_DATA__.BASE.books[F.forced]?.events ?? []) if (!F.played.includes(e.type)) F.played.push(e.type); } return f.apply(this, arguments); };
	}, 5);
	const seen = new WeakSet();
	const hook = setInterval(() => { const app = globalThis.__PIXI_APP__; if (!app?.renderer?.textureGC) return; clearInterval(hook); const r = app.renderer;
		if (!${natural}) Object.assign(r.textureGC, { maxIdle: 60, checkCountMax: 20 });
		const run = r.textureGC.run.bind(r.textureGC); r.textureGC.run = () => { F.gc++; watch(); run(); };
		const watch = () => { for (const s of r.texture.managedTextures) { if (seen.has(s)) continue; seen.add(s); s.on('unload', () => { F.swept++; }); s.once('destroy', () => { const who = (s.label || '-') + ' ' + s.uploadMethodId + ' ' + s.pixelWidth + 'x' + s.pixelHeight; F.gone[who] = (F.gone[who] ?? 0) + 1; }); } };
		const render = r.render.bind(r); r.render = (...a) => { const target = a[0]?.target, own = !target || target === r.view.renderTarget; /* before the call: Pixi writes the screen's target into a[0] */ const got = render(...a); if (!own) return got; const now = performance.now(); if (F.last && now - F.last > 500) F.stops.push([Math.round(F.last), Math.round(now - F.last)]); F.first ||= now; F.last = now; F.frames++; if (F.frames % 10 === 0) watch(); return got; };
	}, 50);
})();`;

const root = mkdtempSync(path.join(tmpdir(), 'freeze-'));
const page = readFileSync(path.join(front, 'index.html'), 'utf8').replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script>');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.ttf': 'font/ttf' };
const missing = new Set();
const server = createServer((q, r) => {
	const p = decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/^\/g\/s\/1\//, '/');
	if (p === '/' || p === '/index.html') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end(page); }
	const f = /^\/stub(-data)?\.js$/.test(p) ? path.join(stub, p) : path.join(front, p);
	if (!f.startsWith(front) && !f.startsWith(stub) || !existsSync(f) || !statSync(f).isFile()) { missing.add(p); r.writeHead(404); return r.end(); }
	r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(readFileSync(f));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const cdpPort = 9200 + Math.floor(Math.random() * 300);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${path.join(root, 'profile')}`, '--no-first-run', '--no-default-browser-check', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
const bye = () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} };
process.on('exit', bye); for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => process.exit(130));
setTimeout(() => { console.log('took too long'); process.exit(2); }, (seconds + 120) * 1000).unref();

let info; for (let i = 0; i < 100 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid; const pend = new Map();
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data), p = pend.get(m.id); if (p) { pend.delete(m.id); m.error ? p[1](Error(m.error.message)) : p[0](m.result); } });
const send = (method, params = {}) => new Promise((a, b) => { const id = ++seq; pend.set(id, [a, b]); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); ({ sessionId: sid } = await send('Target.attachToTarget', { targetId, flatten: true }));
await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send('Page.addScriptToEvaluateOnNewDocument', { source: BEFORE });
const ev = async (x) => { const r = await send('Runtime.evaluate', { expression: x, returnByValue: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };
const space = async () => { for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', windowsVirtualKeyCode: 32 }); };
const shot = async (name) => { if (!shots) return; mkdirSync(shots, { recursive: true }); writeFileSync(path.join(shots, name + '.jpg'), Buffer.from((await send('Page.captureScreenshot', { format: 'jpeg', quality: 80 })).data, 'base64')); };

await send('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/g/s/1/?${new URLSearchParams({ rgs_url: 'stub.local', sessionID: 'playtest', lang: 'en', currency: 'USD', device: 'desktop', ...Object.fromEntries(new URLSearchParams(arg('query'))) })}` });
for (let i = 0; i < 100 && !(await ev('window.__freeze?.frames > 60')); i++) await sleep(300);
await sleep(4000);
const t0 = Date.now(); let clicked = 0, saved = 0;
while (Date.now() - t0 < seconds * 1000) {
	const n = await ev('__freeze.plays.length');
	// the cards before the first round, and a card a feature waits at, take a click; an ordinary round only the space bar
	const waits = await ev(`(() => { const F = __freeze, l = F.plays.at(-1); return !l || F.ends < F.plays.length && performance.now() - l[0] > 6000; })()`);
	if (waits && clicked++ % 2 === 0) { const start = await ev(`(() => { const b = [...document.querySelectorAll('button, [role=button], .start')].find((e) => /^(start|play|continue|ok)\\b/i.test(e.innerText?.trim() ?? '') && e.getBoundingClientRect().width); if (!b) return null; const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`); await click(...(start ?? [W / 2, H * 0.45])); }
	else await space();
	if (shots && Date.now() - t0 > saved * 20000) { await shot(String(saved++).padStart(2, '0') + '_' + n); }
	await sleep(900);
}
const F = await ev('({ ...__freeze, now: performance.now() })');
if (F.now - F.last > 500) F.stops.push([Math.round(F.last), Math.round(F.now - F.last)]);
const playing = F.stops.filter(([at]) => F.plays.length && at > F.plays[0][0]), longest = Math.max(0, ...playing.map((s) => s[1])), isFeature = (k) => /freeSpin|bonus/i.test(k), features = F.played.filter(isFeature), unplayed = (F.kinds ?? []).filter((k) => !F.played.includes(k));
const report = { front, tree: readFileSync(path.join(front, 'index.html'), 'utf8').match(/bundle\.[\w-]+\.js/)?.[0] ?? '', seconds, natural, size: `${W}x${H}`, rounds: F.plays.length, ended: F.ends, frames: F.frames, fps: Math.round((F.frames / ((F.last - F.first) / 1000)) * 10) / 10, cleanups: F.gc, unloaded: F.swept, longest_ms: longest, stops: playing, destroyed: F.gone, errors: F.errors, books: F.books, kinds: F.kinds, unplayed, plays: F.plays, missing: [...missing] };
const proves = F.frames > 300 && F.ends >= 5 && F.gc > 3 && F.swept > 0 && (features.length > 0 || !F.kinds?.some(isFeature));
report.verdict = F.errors.length || longest > 500 ? 'FAIL' : proves ? 'PASS' : 'PROVES NOTHING';
writeFileSync(out, JSON.stringify(report, null, 1));
console.log(`${report.verdict}: ${report.rounds} rounds (${report.ended} ended), ${report.frames} frames, ${report.fps}/s, ${report.cleanups} clean-ups, ${report.unloaded} pictures unloaded, longest without a frame ${longest} ms, ${Object.values(F.gone).reduce((a, b) => a + b, 0)} sources destroyed, ${F.errors.length} errors; features played: ${features.join(' ') || 'none'}; never played: ${unplayed.join(' ') || '-'}`);
if (report.verdict === 'PROVES NOTHING' && !F.swept && Object.keys(F.gone).length) console.log('  sources were destroyed but no other picture ever fell idle: not seen to stop, not shown to be safe. Try another --size and --query lang=zh.');
if (report.verdict === 'PASS' && !Object.keys(F.gone).length) console.log('  no source was destroyed in this run: it says nothing about code that destroys one. Check whether that code can run while playing.');
for (const [who, n] of Object.entries(F.gone).slice(0, 12)) console.log(`  destroyed ${n}×: ${who}`);
for (const [at, text] of F.errors.slice(0, 3)) console.log(`  ERROR at ${at} ms: ${text.split('\n').slice(0, 5).join(' <- ')}`);
process.exit(report.verdict === 'PASS' ? 0 : report.verdict === 'FAIL' ? 1 : 2);
