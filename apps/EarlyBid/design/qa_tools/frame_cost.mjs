#!/usr/bin/env node
/** Script time per frame while a round plays, per book event (dev server, real speed): node design/qa_tools/frame_cost.mjs --books base.swanWakes[,…] [--secs 9] [--base http://localhost:3070] */
import { spawn } from 'node:child_process'; import { rmSync } from 'node:fs'; import { tmpdir } from 'node:os'; import path from 'node:path';
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const port = 9800 + Math.floor(Math.random() * 90), profile = path.join(tmpdir(), `sw-cost-${process.pid}`), secs = Number(arg('secs', '9')), base = arg('base', 'http://localhost:3070');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--window-size=1440,900', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} });
setTimeout(() => process.exit(2), 70000).unref();
let info; for (let i = 0; i < 80 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r)); let seq = 0, sid; const pending = new Map();
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const { result: { targetId } } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).result.sessionId;
await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
// script time of a frame = from the first rAF callback to the last one's end
await send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => { const raf = requestAnimationFrame; let frame = -1, cost = 0; window.__cost = []; const mc = new MessageChannel();
	window.requestAnimationFrame = (cb) => raf((t) => { if (t !== frame) { if (frame >= 0) window.__cost.push([performance.now(), cost, t - frame]); frame = t; cost = 0; } const a = performance.now(); cb(t); cost += performance.now() - a; }); })();` });
const ev = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result.result?.value;
for (const book of arg('books').split(',')) {
	await send('Page.navigate', { url: `${base}/?${new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: 'desktop', hmdebug: '1', skipLoading: '1', book })}` });
	for (let i = 0; i < 100; i++) { if (await ev('!!(window.__ef && window.__HM_EMIT__ && window.__ef.stateApp?.loaded && !window.__ef.stateLayout.showLoadingScreen)')) break; await sleep(300); }
	for (let i = 0; i < 12; i++) { await ev(`document.querySelector('.swan-intro')?.click(); 1`); await sleep(400); if (!(await ev(`!!document.querySelector('.swan-intro')`))) break; }
	await sleep(1500);
	await ev(`window.__HM_BETMODE__('${book.split('.')[0].toUpperCase()}'); window.__HM_TRACE__ = []; window.__cost.length = 0; window.__marks = []; const push = window.__HM_TRACE__.push.bind(window.__HM_TRACE__); window.__HM_TRACE__.push = (r) => { window.__marks.push([performance.now(), r.type, r.phase]); return push(r); }; window.__HM_EMIT__({ type: 'bet' }); 1`);
	await sleep(secs * 1000);
	const { cost, marks } = JSON.parse(await ev('JSON.stringify({ cost: window.__cost, marks: window.__marks })'));
	const enters = marks.filter((m) => m[2] !== 'exit'); const rows = {};
	for (const [t, c, dt] of cost) { const e = enters.filter((m) => m[0] <= t).at(-1)?.[1] ?? 'bet'; (rows[e] ??= []).push([c, dt]); }
	const q = (a, p) => a.sort((x, y) => x - y)[Math.floor(p * (a.length - 1))].toFixed(1);
	console.log(book); for (const [e, a] of Object.entries(rows)) console.log(`  ${e.padEnd(18)} ${String(a.length).padStart(4)} frames  script p50 ${q(a.map((x) => x[0]), 0.5)} p95 ${q(a.map((x) => x[0]), 0.95)} ms   gap p50 ${q(a.map((x) => x[1]), 0.5)} p95 ${q(a.map((x) => x[1]), 0.95)} ms`);
}
console.log(await ev(`(() => { const g = document.createElement('canvas').getContext('webgl2'); const x = g.getExtension('WEBGL_debug_renderer_info'); return x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''; })()`));
process.exit(0);
