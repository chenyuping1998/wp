// Films the dev game (or any URL) at an exact 60 fps: takes over the page's clock (performance.now, Date.now, timers, rAF) and steps it 1/60 s per picture,
// so a slow machine records the same frames a fast one shows.
//   node film60.mjs --out dir [--url base] [--query 'book=x'] [--size 1440x900] [--dpr 1] [--clip x,y,w,h] [--secs 4] [--skip 0] [--every 1] [--eval 'js before'] [--key space|none] [--warm 40 frames]
import { spawn } from 'node:child_process'; import { mkdirSync, writeFileSync, rmSync } from 'node:fs'; import { tmpdir } from 'node:os'; import path from 'node:path';
const arg = (n, d) => { const e = process.argv.find((a) => a.startsWith(`--${n}=`)); if (e) return e.slice(n.length + 3); const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const out = path.resolve(arg('out', 'film')), [W, H] = arg('size', '1440x900').split('x').map(Number), dpr = Number(arg('dpr', '1')), clip = arg('clip', '')?.split(',').map(Number), sleep = (ms) => new Promise((r) => setTimeout(r, ms)); mkdirSync(out, { recursive: true });
const port = 9500 + Math.floor(Math.random() * 90), profile = path.join(tmpdir(), `tt-f60-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--enable-unsafe-swiftshader', `--window-size=${W},${H}`, '--mute-audio', 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} });
setTimeout(() => { console.error('time limit'); process.exit(2); }, Number(arg('limit', '110')) * 1000).unref();
let info; for (let i = 0; i < 80 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid; const pending = new Map(), errors = [];
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  else if (m.method === 'Runtime.exceptionThrown') errors.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 400));
  else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300)); });
const { result: { targetId } } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).result.sessionId;
const CLOCK = `(() => { const rp = performance.now.bind(performance), rd = Date.now, d0 = rd(), p0 = rp(), RT = setTimeout.bind(window), RC = clearTimeout.bind(window), RA = requestAnimationFrame.bind(window); let held = false, now = 0, id = 1e6; const T = new Map(), F = new Map();
  const cur = () => held ? now : rp(); performance.now = cur; Date.now = () => Math.round(d0 + cur() - p0); const RealDate = Date; window.Date = class extends RealDate { constructor(...a) { if (a.length) super(...a); else super(RealDate.now()); } static now() { return RealDate.now(); } };
  const due = () => { let n = 0; for (;;) { let b = null; for (const [k, t] of T) if (t.at <= cur() && (!b || t.at < b[1].at)) b = [k, t]; if (!b || n++ > 2000) break; const [k, t] = b; if (t.every != null) t.at = Math.max(t.at + t.every, cur() - 1000); else T.delete(k); try { t.fn(...t.a); } catch (e) { console.error(e); } } };
  window.setTimeout = (fn, ms = 0, ...a) => { const k = ++id; T.set(k, { at: cur() + (Number(ms) || 0), fn: typeof fn === 'function' ? fn : () => (0, eval)(fn), a }); return k; }; window.setInterval = (fn, ms = 0, ...a) => { const k = ++id; T.set(k, { at: cur() + Math.max(4, Number(ms) || 0), every: Math.max(4, Number(ms) || 0), fn, a }); return k; }; window.clearTimeout = window.clearInterval = (k) => { T.delete(k); };
  window.requestAnimationFrame = (fn) => { const k = ++id; F.set(k, fn); return k; }; window.cancelAnimationFrame = (k) => { F.delete(k); };
  const frame = () => { const q = [...F]; F.clear(); for (const [, fn] of q) { try { fn(cur()); } catch (e) { console.error(e); } } };
  const pump = () => { if (!held) due(); RT(pump, 4); }; pump(); const raf = () => { if (!held) frame(); RA(raf); }; RA(raf);
  window.__hold = () => { now = rp(); held = true; }; window.__step = async (ms) => { now += ms; due(); await new Promise((r) => RT(r, 0)); due(); frame(); await new Promise((r) => RT(r, 0)); }; window.__now = cur; })()`;
await send('Page.enable'); await send('Runtime.enable'); await send('Page.addScriptToEvaluateOnNewDocument', { source: CLOCK }); await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: dpr, mobile: W < 700 });
const ev = async (expression) => { const r = (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result; if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result?.value; };
await send('Page.navigate', { url: arg('raw', '') || `${arg('url', 'http://localhost:3066/')}?mock=1&skipLoading=1&sessionID=qa&rgs_url=mock.local&currency=USD&lang=en&${arg('query', '')}` });
const T0 = Date.now(), say = (x) => console.log(((Date.now() - T0) / 1000).toFixed(1), x); let ready = false;
for (let i = 0; i < 160 && !ready; i++) { await sleep(300); ready = await ev(arg('ready', `!!globalThis.__PIXI_APP__ && Object.keys(window.__ttCast ?? {}).length > 0`)).catch(() => false); } say('ready ' + ready); await sleep(Number(arg('settle', '1500')));
await ev('__hold()'); if (arg('eval', '')) say('eval ' + JSON.stringify(await ev(arg('eval')))); for (let i = 0; i < Number(arg('warm', '20')); i++) await ev('__step(1000/60)');
if (arg('tap', '')) { const [x, y] = arg('tap').split(',').map(Number); for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 }); for (let i = 0; i < Number(arg('tap-steps', '180')); i++) await ev('__step(1000/60)'); }
const key = arg('key', 'space'); if (key === 'space') { for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', windowsVirtualKeyCode: 32, ...(type === 'keyDown' ? { text: ' ' } : {}) }); }
const n = Math.round(Number(arg('secs', '4')) * 60), skip = Math.round(Number(arg('skip', '0')) * 60), every = Number(arg('every', '1')), log = []; let k = 0;
for (let i = 0; i < skip + n; i++) { await ev('__step(1000/60)'); if (i < skip || (i - skip) % every) continue;
  const p = { format: 'jpeg', quality: 90, optimizeForSpeed: true, ...(clip?.length === 4 ? { clip: { x: clip[0], y: clip[1], width: clip[2], height: clip[3], scale: 1 } } : {}) };
  writeFileSync(path.join(out, `f${String(k).padStart(4, '0')}.jpg`), Buffer.from((await send('Page.captureScreenshot', p)).result.data, 'base64')); log.push({ k: k++, ms: Math.round((i + 1) * 1000 / 60), ...(arg('probe', '') ? { p: await ev(arg('probe')) } : {}) }); }
writeFileSync(path.join(out, 'log.json'), JSON.stringify(log)); say(`${k} frames`); console.log('errors', errors.length, [...new Set(errors)].slice(0, 4)); process.exit(0);
