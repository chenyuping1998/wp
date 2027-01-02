// node shot.mjs <debug port> <steps.json> [out folder]   steps: [{go},{wait},{click:[x,y]},{key},{js},{shot:name,q}]  {size:[w,h]} {until:<js>,max:ms}
// Screenshots of a game served by serve.py in its own headless Chrome (own profile, real GPU); PNG/JPG go to <T>/shots.
// Use it when the desktop app's browser pane has fallen back to software rendering (3 fps, whole CPU busy).
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os';
const [port, file] = process.argv.slice(2), steps = JSON.parse(fs.readFileSync(file, 'utf8')), T = process.argv[4] || 'D:/AI-work/temp/sandbox-shots';
fs.mkdirSync(`${T}/shots`, { recursive: true });
const c = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${T}/chrome-${port}`, '--no-first-run', '--mute-audio', '--window-size=1600,900', '--use-angle=d3d11', '--force_high_performance_gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' });
try { os.setPriority(c.pid, -7); } catch {}
const zz = (ms) => new Promise((r) => setTimeout(r, ms)); let t;
for (let i = 0; i < 40 && !t; i++) { await zz(250); try { t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === 'page'); } catch {} }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let id = 0, film = null; const wait = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) wait.get(d.id)?.(d); else if (d.method === 'Page.screencastFrame') { ws.send(JSON.stringify({ id: ++id, method: 'Page.screencastFrameAck', params: { sessionId: d.params.sessionId } })); if (film) film.push([d.params.metadata.timestamp, d.params.data]); } else if (d.method === 'Runtime.exceptionThrown') console.log('EXC', (d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text).slice(0, 400)); else if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') console.log('ERR', d.params.args.map((a) => a.value || a.description).join(' ').slice(0, 300)); };
const cmd = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
await cmd('Page.enable'); await cmd('Runtime.enable');
const kill = setTimeout(() => { console.log('TIMEOUT'); c.kill(); process.exit(1); }, 100000);
for (const s of steps) {
	if (s.size) await cmd('Emulation.setDeviceMetricsOverride', { width: s.size[0], height: s.size[1], deviceScaleFactor: 1, mobile: false });
	if (s.go) await cmd('Page.navigate', { url: s.go });
	if (s.js) { const r = await cmd('Runtime.evaluate', { expression: s.js, awaitPromise: true, returnByValue: true }); console.log('JS', JSON.stringify(r.result?.result?.value ?? r.result?.exceptionDetails?.text)); }
	if (s.click) for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await cmd('Input.dispatchMouseEvent', { type, x: s.click[0], y: s.click[1], button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 });
	if (s.key) for (const type of ['keyDown', 'keyUp']) await cmd('Input.dispatchKeyEvent', { type, key: s.key, code: s.key === ' ' ? 'Space' : s.key, windowsVirtualKeyCode: s.key === ' ' ? 32 : 0, text: type === 'keyDown' && s.key === ' ' ? ' ' : undefined });
	if (s.until) { const t0 = Date.now(); let ok; while (Date.now() - t0 < (s.max || 60000)) { ok = (await cmd('Runtime.evaluate', { expression: s.until, returnByValue: true })).result?.result?.value; if (ok) break; await zz(500); } console.log('until', ok, Date.now() - t0); }
	if (s.wait) await zz(s.wait);
	if (s.film) { film = []; await cmd('Page.startScreencast', { format: 'jpeg', quality: 80, everyNthFrame: s.nth || 3 }); await zz(s.ms); await cmd('Page.stopScreencast'); const d = `${T}/${s.film}`; fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d, { recursive: true }); film.forEach(([ts, b], i) => fs.writeFileSync(`${d}/${String(Math.round((ts - film[0][0]) * 1000)).padStart(6, '0')}.jpg`, Buffer.from(b, 'base64'))); console.log('film', s.film, film.length); film = null; }
	if (s.shot) { const r = await cmd('Page.captureScreenshot', { format: 'jpeg', quality: 85 }); fs.writeFileSync(`${T}/shots/${s.shot}.jpg`, Buffer.from(r.result.data, 'base64')); }
}
clearTimeout(kill); cmd('Browser.close'); await zz(400); c.kill(); process.exit(0);
