#!/usr/bin/env node
/**
 * Slow-motion film of dev-server rounds: one JPEG per --step ms of GAME time, plus when every book event started.
 *
 *   node design/qa_tools/film.mjs --books base.swanWakes[,…] --out <dir> [--secs 12] [--slow 0.3] [--step 33] [--size 1440x900]
 *        [--at "<event>[:<n-th>]" real speed up to there, then --secs of film]
 *        [--from <ms>] [--idle 1 (no bet)] [--turbo 0|1|2] [--stop-at "<event>:<s>" press the stop button there] [--tap 1 click through cards (with --at: up to there)]
 *
 * One Chrome, killed on exit; needs `pnpm dev` (3070). frames.json = { frames: [{gameMs, name}], trace: [[ms, type, phase]] },
 * the shape new-games/tunnel-teller/review-1224/tools/measure_life.py reads.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const out = path.resolve(arg('out')); mkdirSync(out, { recursive: true });
const [W, H] = arg('size', '1440x900').split('x').map(Number);
const slow = Number(arg('slow', '0.3')), secs = Number(arg('secs', '12')), step = Number(arg('step', '33')), at = arg('at')?.split(':'), turbo = Number(arg('turbo', '0'));
let from = at ? Infinity : Number(arg('from', '0')), until = at ? Infinity : secs * 1000;
const stopAt = arg('stop-at') ? { type: arg('stop-at').split(':')[0], after: Number(arg('stop-at').split(':')[1] ?? 0) * 1000 } : null;
const port = 9700 + Math.floor(Math.random() * 90), profile = path.join(tmpdir(), `sw-film-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', `--window-size=${W},${H}`, '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} });
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(130));
setTimeout(() => { console.error('film: time limit'); process.exit(2); }, Number(arg('limit', '100')) * 1000).unref();
let info; for (let i = 0; i < 80 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid, rec = null; const pending = new Map(), errors = [];
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); return; }
	if (m.method === 'Runtime.exceptionThrown') errors.push(String(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text).slice(0, 400));
	if (m.method === 'Page.screencastFrame') { send('Page.screencastFrameAck', { sessionId: m.params.sessionId });
		if (rec) { const g = Math.round((m.params.metadata.timestamp * 1000 - rec.t0) * slow); if (g >= rec.next && g >= from) { rec.next = g - (g % step) + step; const name = `f${String(g).padStart(5, '0')}.jpg`; writeFileSync(path.join(rec.dir, name), Buffer.from(m.params.data, 'base64')); rec.frames.push({ gameMs: g, name }); } } } });
const { result: { targetId } } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).result.sessionId;
await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: W < 700 });
await send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => {
	const rp = performance.now.bind(performance), rd = Date.now, rst = setTimeout, rsi = setInterval, rraf = requestAnimationFrame;
	let k = 1, a = rp(), g = a; const now = () => g + (rp() - a) * k;
	window.__slow = (nk) => { g = now(); a = rp(); k = nk; }; performance.now = now; const d0 = rd(), p0 = rp(); Date.now = () => d0 + (now() - p0);
	window.setTimeout = (fn, ms, ...x) => rst(fn, Math.max(0, (ms || 0) / k), ...x); window.setInterval = (fn, ms, ...x) => rsi(fn, Math.max(1, (ms || 0) / k), ...x);
	window.requestAnimationFrame = (cb) => rraf(() => cb(now())); })();` });
const ev = async (expression) => { const r = (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result; if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result?.value; };
const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };
for (const book of arg('books').split(',')) {
	const q = new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: W < 700 ? 'mobile' : 'desktop', hmdebug: '1', skipLoading: '1', book });
	await send('Page.navigate', { url: `http://localhost:3070/?${q}` });
	let ready = false; for (let i = 0; i < 300 && !ready; i++) { ready = await ev('!!(window.__ef && window.__HM_EMIT__ && window.__ef.stateApp?.loaded && !window.__ef.stateLayout.showLoadingScreen)').catch(() => false); if (!ready) await sleep(300); }
	if (!ready) { console.log(book, 'never ready', errors.slice(0, 3)); continue; }
	await sleep(500);
	for (let i = 0; i < 24; i++) { if (i % 6 === 0) await ev(`document.querySelector('.swan-intro')?.click(); 1`); await sleep(300); if (!(await ev(`!!document.querySelector('.swan-intro')`))) break; }
	await sleep(2500);
	const dir = path.join(out, book); rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
	await ev(`window.__HM_BETMODE__('${(book.includes('.') ? book.split('.')[0] : 'base').toUpperCase()}'); window.__HM_TRACE__ = []; ${turbo ? `window.__SWAN_TURBO__(${turbo});` : ''} 1`);
	// a picture only every --step ms of game time is kept, so before --from the round may run at full speed
	if (at) from = until = Infinity;
	if (at) await ev(`(() => { let n = 0; window.__hit = 0; window.__HM_TRACE__.push = function (...rows) { for (const e of rows) if (e.type === '${at[0]}' && e.phase === 'enter' && ++n === ${Number(at[1] ?? 1)}) { window.__slow(${slow}); window.__hit = performance.now() - window.__t0; } return Array.prototype.push.apply(this, rows); }; })(); 1`);
	const fast = from > 6000 && !stopAt;
	await send('Page.startScreencast', { format: 'jpeg', quality: 82, everyNthFrame: 1 });
	let k = fast ? 1 : slow;
	const wall = Date.now();
	await ev(`window.__slow(${k}); window.__t0 = performance.now(); 1`);
	rec = { dir, t0: Date.now(), next: 0, frames: [] };
	if (fast) rec.t0 = Infinity;
	if (!arg('idle', '')) await ev(`window.__HM_EMIT__({ type: 'bet' }); 1`);
	const rows = []; let seen = 0, stopped = false;
	for (;;) {
		await sleep(40);
		const [g, all] = JSON.parse(await ev(`JSON.stringify([performance.now() - window.__t0, (window.__HM_TRACE__||[]).slice(${seen}).map((r) => [r.type, r.phase])])`));
		// the page itself slows down at the event: this loop can be seconds late on a busy machine
		if (at && from === Infinity) { const hit = await ev('window.__hit ?? 0'); if (hit) { from = hit; until = hit + secs * 1000; k = slow; const now = await ev('performance.now() - window.__t0'); rec.t0 = Date.now() - now / slow; } }
		if (k !== slow && g >= from - 400) { k = slow; const at = await ev(`window.__slow(${slow}); performance.now() - window.__t0`); rec.t0 = Date.now() - at / slow; }
		seen += all.length; for (const r of all) rows.push([Math.round(g), ...r]);
		if (stopAt && !stopped) { const e = rows.find((r) => r[1] === stopAt.type && r[2] === 'enter'); if (e && g >= e[0] + stopAt.after) { stopped = true; rows.push([Math.round(g), 'STOP', 'press']); await ev(`window.__HM_EMIT__({ type: 'stopButtonClick' }); 1`); } }
		if (arg('tap', '') && (!at || from === Infinity)) await click(W / 2, H / 2);
		if (g > until) break;
		if (all.some((r) => r[0] === 'finalWin' && r[1] === 'exit')) { await sleep(500 / k); break; }
	}
	const r = rec; rec = null; await send('Page.stopScreencast'); await ev('window.__slow(1)');
	writeFileSync(path.join(dir, 'frames.json'), JSON.stringify({ frames: r.frames, trace: rows }));
	console.log(book, r.frames.length, 'frames to', r.frames.at(-1)?.gameMs, 'ms in', Math.round((Date.now() - wall) / 1000), 's |', rows.filter((x) => x[2] !== 'exit').map((x) => `${x[1]}@${x[0]}`).join(' '));
}
if (errors.length) console.log('ERRORS', errors.slice(0, 5));
process.exit(errors.length ? 1 : 0);
