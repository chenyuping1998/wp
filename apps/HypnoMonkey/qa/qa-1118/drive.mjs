#!/usr/bin/env node
// Self-check driver: headless Chrome via CDP against the staged build (:4311) or the dev server (:3061).
//   node drive.mjs --size 1024x576 --name tag --q 'currency=USD&lang=en' [--mobile] [--dev] [--steps 'a|b|c']
// Steps (split on |): shot:label | click:x,y | wait:ms | key:Space|Escape | hold:Space,ms | js:expr | admin:{json} | log | reset | scroll
import { spawn } from 'node:child_process';
import { rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { readFileSync } from 'node:fs';
const CENTER = readFileSync('/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts/ui_center_audit.js', 'utf8');
const AUDIT = readFileSync('/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts/social_text_audit.js', 'utf8');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const arg = (n, f) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : f; };
const [W, H] = arg('size', '1024x576').split('x').map(Number);
const out = arg('out', path.join(path.dirname(new URL(import.meta.url).pathname), 'shots'));
const name = arg('name', `${W}x${H}`);
const mobile = process.argv.includes('--mobile');
const dev = process.argv.includes('--dev');
const steps = arg('steps', 'shot:idle').split('|').map((s) => s.trim()).filter(Boolean);
mkdirSync(out, { recursive: true });
const base = dev ? 'http://localhost:3061/' : 'http://localhost:4311/';
const q = arg('q', 'currency=USD&lang=en');
const url = arg('url', `${base}?sessionID=sc&rgs_url=${arg('rgs', 'http://localhost:4312')}&device=${mobile ? 'mobile' : 'desktop'}&demo=false&${q}`);
const port = 9300 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `dt-sc-${process.pid}-${Date.now()}`);
const chrome = spawn(CHROME, ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', `--window-size=${W},${H}`, '--hide-scrollbars', '--mute-audio', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' });
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) { try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); } }
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let nextId = 0; const pending = new Map(); const errors = []; const consoleErr = []; const hosts = new Set();
ws.addEventListener('message', (ev) => {
	const msg = JSON.parse(ev.data);
	if (msg.id && pending.has(msg.id)) { const { resolve, reject } = pending.get(msg.id); pending.delete(msg.id); msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result); }
	else if (msg.method === 'Runtime.exceptionThrown') errors.push(String(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text).slice(0, 300));
	else if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') consoleErr.push(msg.params.args.map((a) => a.value ?? a.description ?? '').join(' ').slice(0, 300));
	else if (msg.method === 'Network.requestWillBeSent') { try { hosts.add(new URL(msg.params.request.url).host); } catch {} }
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => { const id = ++nextId; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
await send('Page.enable', {}, sessionId); await send('Runtime.enable', {}, sessionId); await send('Network.enable', {}, sessionId);
await send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId).catch(() => {});
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile }, sessionId);
if (mobile) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }, sessionId).catch(() => {});
const evaluate = async (expression) => { const { result, exceptionDetails } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId); if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'eval failed'); return result.value; };
const tap = async (x, y) => {
	if (mobile) {
		for (const type of ['touchStart', 'touchEnd']) await send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] }, sessionId);
		return;
	}
	await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y }, sessionId);
	for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }, sessionId);
};
const keyEv = async (k, type) => { const isSp = k === 'Space'; await send('Input.dispatchKeyEvent', { type, key: isSp ? ' ' : k, code: k, windowsVirtualKeyCode: isSp ? 32 : 27, text: type === 'keyDown' && isSp ? ' ' : undefined, autoRepeat: false }, sessionId); };
const rgs = async (p, body) => (await fetch(`http://localhost:4312${p}`, { method: body ? 'POST' : 'GET', body: body ? JSON.stringify(body) : undefined })).json();
console.log('url', url);
await send('Page.navigate', { url }, sessionId);
await sleep(Number(arg('boot', 9000)));
for (const step of steps) {
	const [op, ...rest] = step.split(':'); const v = rest.join(':');
	if (op === 'shot') { const { data } = await send('Page.captureScreenshot', { format: 'jpeg', quality: 85 }, sessionId); const f = path.join(out, `${name}-${v}.jpg`); writeFileSync(f, Buffer.from(data, 'base64')); console.log('shot', f); }
	else if (op === 'click') { const [x, y] = v.split(',').map(Number); await tap(x, y); await sleep(400); }
	else if (op === 'wait') await sleep(Number(v));
	else if (op === 'key') { await keyEv(v, 'keyDown'); await keyEv(v, 'keyUp'); await sleep(300); }
	else if (op === 'hold') { const [k, ms] = v.split(','); await keyEv(k, 'keyDown'); const t = Date.now(); while (Date.now() - t < Number(ms)) { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: ' ', code: k, windowsVirtualKeyCode: 32, autoRepeat: true }, sessionId); await sleep(100); } await keyEv(k, 'keyUp'); }
	else if (op === 'js') console.log('js', JSON.stringify(await evaluate(v)).slice(0, 3000));
	else if (op === 'admin') console.log('admin', JSON.stringify(await rgs('/__admin', JSON.parse(v))).slice(0, 200));
	else if (op === 'reset') await rgs('/__reset');
	else if (op === 'log') console.log('rgslog', JSON.stringify((await rgs('/__log')).map((e) => `${e.path} ${JSON.stringify(e.body)} ${e.reply ?? ''}`), null, 1));
	else if (op === 'scroll') console.log('scroll', JSON.stringify(await evaluate('({sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,iw:innerWidth,ih:innerHeight,ox:getComputedStyle(document.body).overflow,y:(scrollBy(0,500),scrollY),x:(scrollBy(500,0),scrollX)})')));
	else if (op === 'wheel') { const [x, y, dy] = v.split(',').map(Number); await send('Input.dispatchMouseEvent', { type: 'mouseWheel', x, y, deltaX: 0, deltaY: dy }, sessionId); await sleep(500); }
	else if (op === 'audit') { await evaluate(`window.__textAudit || eval(${JSON.stringify(AUDIT)})`); const r = JSON.parse(await evaluate('JSON.stringify(window.__textAudit.scan())')); console.log('audit', v, r.verdict, 'pixi', r.pixiTexts, r.hits.filter((h) => !h.hidden).map((h) => `${h.kind}:${h.match} «${h.text}»`).join(' ‖ ').slice(0, 1500)); }
	else if (op === 'center') { await evaluate(`window.__centerAudit || eval(${JSON.stringify(CENTER)})`); console.log('center', v, JSON.stringify(await evaluate(`(async()=>{const r=await window.__centerAudit.${v.split('=')[1] ?? 'html'}();return r})()`)).slice(0, 2500)); }
	else if (op === 'auditall') console.log('auditall', await evaluate('JSON.stringify(window.__textAudit.all())'));
	else if (op === 'text') console.log('text', JSON.stringify(await evaluate('document.body.innerText')));
}
console.log('hosts', [...hosts].join(' '));
console.log('page errors:', errors.length ? errors.join('\n') : 'none');
console.log('console errors:', consoleErr.length ? consoleErr.join('\n') : 'none');
ws.close(); cleanup(); process.exit(0);
