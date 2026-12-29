#!/usr/bin/env node
/**
 * Dev-build screenshots through one isolated headless Chrome (no hidden-pane throttling; killed on exit, 4 min cap).
 *   node shots.mjs --size 1440x900 --out <dir> --tag <name> [--intro] [--book <devBooks key>] [--every 1 --for 20]
 *                  [--after "<js run in the page before the screenshots>"] [--lang en]
 * --intro: one screenshot of the loading cards before the game is entered. --book: presses Space once, then a
 * screenshot every --every seconds for --for seconds. Prints console errors.
 */
import { spawn } from 'node:child_process';
import { rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (n, f) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : f; };
const has = (n) => process.argv.includes(`--${n}`);
const [W, H] = arg('size', '1440x900').split('x').map(Number);
const out = arg('out', '.'); const tag = arg('tag', 'shot'); const book = arg('book', '');
mkdirSync(out, { recursive: true });
const url = `${arg('url', 'http://127.0.0.1:3047')}/?mock=1&sessionID=qa&rgs_url=mock.local&lang=${arg('lang', 'en')}&currency=USD&device=${W < H ? 'mobile' : 'desktop'}${book ? '&book=' + book : ''}`;
const port = 9300 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `hm-shots-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', `--window-size=${W},${H}`, '--hide-scrollbars', '--mute-audio', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' });
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
setTimeout(() => { console.error('[shots] 4 min cap'); process.exit(3); }, 240000).unref();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) { try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); } }
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let nextId = 0; const pending = new Map(); const errors = [];
ws.addEventListener('message', (ev) => {
	const m = JSON.parse(ev.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result); }
	else if (m.method === 'Runtime.exceptionThrown') errors.push('EXCEPTION ' + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text).slice(0, 400));
	else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') { const t = (m.params.args || []).map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 400); if (!/favicon/i.test(t)) errors.push('ERROR ' + t); }
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => { const id = ++nextId; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
await send('Page.enable', {}, sessionId); await send('Runtime.enable', {}, sessionId);
await send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId).catch(() => {});
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: W < H }, sessionId);
const evaluate = async (expression) => { const { result, exceptionDetails } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId); if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'eval'); return result.value; };
const shot = async (name) => { const { data } = await send('Page.captureScreenshot', { format: 'jpeg', quality: 78 }, sessionId); const f = path.join(out, `${tag}_${W}x${H}_${name}.jpg`); writeFileSync(f, Buffer.from(data, 'base64')); console.log('[shots]', f); };
const tap = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }, sessionId); };
await send('Page.navigate', { url }, sessionId);
let state = 'boot';
for (let i = 0; i < 120 && state !== 'loading' && state !== 'ready'; i++) { state = await evaluate('window.__ef && window.__ef.stateLayout ? (window.__ef.stateLayout.showLoadingScreen ? "loading" : "ready") : "boot"').catch(() => 'boot'); await sleep(500); }
await sleep(6000); // assets in, cards dropped
if (has('intro')) await shot('intro');
for (let i = 0; i < 40 && state !== 'ready'; i++) { await tap(Math.round(W * 0.5), Math.round(H * 0.6)); await sleep(700); state = await evaluate('window.__ef.stateLayout.showLoadingScreen ? "loading" : "ready"'); }
await sleep(3500);
// --taps "0.147,0.897;0.5,0.5": click these points (fractions of the window) once the game is ready, 1.8 s apart
for (const t of arg('taps', '').split(';').filter(Boolean)) { const [fx, fy] = t.split(',').map(Number); await tap(Math.round(W * fx), Math.round(H * fy)); await sleep(1800); }
if (arg('after', '')) { console.log('[shots] after ->', JSON.stringify(await evaluate(arg('after', '')))); await sleep(1500); }
await shot('rest');
if (book) {
	for (const type of ['keyDown', 'keyUp']) { await send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', windowsVirtualKeyCode: 32, nativeVirtualKeyCode: 32, text: type === 'keyDown' ? ' ' : undefined }, sessionId); await sleep(80); }
	const every = Number(arg('every', '1')), total = Number(arg('for', '20')), t0 = Date.now();
	for (let n = 1; n * every <= total; n++) { await sleep(Math.max(0, t0 + n * every * 1000 - Date.now())); await shot(`t${String(Math.round(n * every * 10)).padStart(4, '0')}`); }
}
if (arg('end', '')) console.log('[shots] end ->', JSON.stringify(await evaluate(arg('end', ''))));
console.log('[shots] errors', errors.length, errors.slice(0, 8).join('\n'));
process.exit(0);
