// Bounty Blade self-check 11-14: headless Chrome + CDP (adapted from qa/1114b/tools/cdp_lib.mjs
// for the packaged playtest bundle on :4264 with the fake RGS stub). Read-only QA.
import { spawn } from 'node:child_process';
import { mkdirSync, rmSync, writeFileSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const BASE = process.env.BB_BASE || 'http://localhost:4264';
export const AUDIT_DIR = '/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts';

// raw: full query (without ?). default adds stub params + currency USD.
export async function open({ size = '1440x900', params = '', out, mobile, preload, query, debug = true, blockUrls = [], network, startUrl } = {}) {
	const [vw, vh] = size.split('x').map(Number);
	const isMobile = mobile ?? (vw < 700 && vh > vw);
	mkdirSync(out, { recursive: true });
	const q = query ?? `rgs_url=stub.local&sessionID=playtest&device=${isMobile ? 'mobile' : 'desktop'}${debug ? '&hmdebug=1' : ''}&${params}`;
	const url = startUrl ?? `${BASE}/?${q}`;
	const port = 9700 + Math.floor(Math.random() * 400);
	const profile = path.join(tmpdir(), `bb-rc1117-${process.pid}-${Date.now()}`);
	const chrome = spawn(CHROME, ['--headless', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-extensions', '--disable-component-update', '--disable-sync', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', `--window-size=${vw},${vh}`, '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
	const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} };
	process.on('exit', cleanup);
	process.on('SIGTERM',()=>{cleanup();process.exit(143)});
	process.on('SIGINT',()=>{cleanup();process.exit(130)});
	let wsUrl;
	for (let i = 0; i < 80 && !wsUrl; i++) {
		try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); }
	}
	if(!wsUrl)throw new Error('QA Chrome did not expose its debug port within 20 seconds');
	const ws = new WebSocket(wsUrl);
	await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
	let nextId = 0;
	const pending = new Map();
	ws.addEventListener('close',()=>{for(const {reject} of pending.values())reject(new Error('QA Chrome closed before replying'));pending.clear();});
	const problems = [];
	const requests = [];
	const consoleLog = [];
	const reqUrls = new Map();
	const listeners = [];
	const blocked = [];
	const networkTargets = [];
	ws.addEventListener('message', (ev) => {
		const msg = JSON.parse(ev.data);
		if (msg.method) for (const l of listeners) if (l.method === msg.method) l.fn(msg.params, msg.sessionId);
		if (msg.id && pending.has(msg.id)) { const { resolve, reject } = pending.get(msg.id); pending.delete(msg.id); msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result); return; }
		if (msg.method === 'Network.requestWillBeSent') {
			reqUrls.set(msg.params.requestId, msg.params.request.url);
		} else if (msg.method === 'Network.responseReceived') {
			const r = msg.params.response;
			requests.push({ url: r.url, status: r.status, type: msg.params.type, t: Date.now() });
			if (r.status >= 400) problems.push(`HTTP ${r.status} ${r.url}`);
		} else if (msg.method === 'Network.loadingFailed') {
			problems.push(`LOADFAIL ${msg.params.errorText} ${reqUrls.get(msg.params.requestId) || msg.params.requestId}`);
		} else if (msg.method === 'Runtime.exceptionThrown') {
			const d = msg.params.exceptionDetails;
			problems.push(`EXCEPTION ${(d.exception?.description ?? d.text ?? '').slice(0, 2200)}`);
		} else if (msg.method === 'Runtime.consoleAPICalled') {
			const text = (msg.params.args || []).map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 2200);
			consoleLog.push(`${msg.params.type} ${text}`);
			if ((msg.params.type === 'error' || msg.params.type === 'warning') && !/Uncompiled message|lingui/i.test(text)) problems.push(`${msg.params.type.toUpperCase()} ${text}`);
		}
	});
	const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => { const id = ++nextId; const timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP timeout: '+method));},45000);pending.set(id, { resolve:v=>{clearTimeout(timer);resolve(v)}, reject:e=>{clearTimeout(timer);reject(e)} }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
	const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
	const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
	await send('Target.activateTarget', { targetId }).catch(() => {});
	await send('Page.enable', {}, sessionId);
	await send('Page.bringToFront', {}, sessionId).catch(() => {});
	await send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId).catch(() => {});
	await send('Runtime.enable', {}, sessionId);
	await send('Network.enable', {}, sessionId);
	if(network) {
		await send('Network.emulateNetworkConditions', network, sessionId);
		networkTargets.push('page');
		// Chrome 158 rejects worker-scoped emulate calls as Not supported.
		// Keep the supported page profile; report its scope explicitly.
	}
	await send('Emulation.setDeviceMetricsOverride', { width: vw, height: vh, deviceScaleFactor: isMobile ? 2 : 1, mobile: isMobile }, sessionId);
	if (isMobile) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }, sessionId).catch(() => {});
	const evaluate = async (expression) => {
		const { result, exceptionDetails } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId);
		if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? JSON.stringify(exceptionDetails));
		return result.value;
	};
	const waitFor = async (expr, tries = 240, every = 250) => { for (let i = 0; i < tries; i++) { if (await evaluate(expr).catch(() => false)) return true; await sleep(every); } return false; };
	const css = async (name) => { const { data } = await send('Page.captureScreenshot', { format: 'png' }, sessionId); writeFileSync(path.join(out, `${name}.png`), Buffer.from(data, 'base64')); return `${out}/${name}.png`; };
	const mouse = async (type, x, y, extra = {}) => send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: type === 'mouseMoved' ? 0 : 1, ...extra }, sessionId);
	const click = async (x, y) => {
		if (isMobile) {
			await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }, sessionId); await sleep(60);
			await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }, sessionId); return;
		}
		await mouse('mouseMoved', x, y, { button: 'none' }); await mouse('mousePressed', x, y); await sleep(60); await mouse('mouseReleased', x, y);
	};
	const keyEv = async (type, autoRepeat = false) => send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', text: type === 'keyDown' ? ' ' : undefined, windowsVirtualKeyCode: 32, nativeVirtualKeyCode: 32, autoRepeat }, sessionId);
	const space = async () => { await keyEv('keyDown'); await sleep(50); await keyEv('keyUp'); };
	const inject = async (file) => evaluate(readFileSync(file, 'utf8') + '\n;true');
	if (preload) await send('Page.addScriptToEvaluateOnNewDocument', { source: preload }, sessionId);
	if (blockUrls.length) {
		listeners.push({ method: 'Fetch.requestPaused', fn: (pr, sid) => { blocked.push(pr.request.url); send('Fetch.failRequest', { requestId: pr.requestId, errorReason: 'Aborted' }, sid).catch(() => {}); } });
		await send('Fetch.enable', { patterns: blockUrls.map((u) => ({ urlPattern: u })) }, sessionId);
	}
	await send('Page.navigate', { url }, sessionId);
	const clip = async (name, c) => { const { data } = await send('Page.captureScreenshot', { format: 'png', clip: { ...c, scale: 1 } }, sessionId); writeFileSync(path.join(out, `${name}.png`), Buffer.from(data, 'base64')); return `${out}/${name}.png`; };
	const tap = async (x, y, hold = 60) => { await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }, sessionId); await sleep(hold); await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }, sessionId); };
	return { clip, tap, blocked, networkTargets, on: (method, fn) => {const l={method,fn};listeners.push(l);return()=>{const i=listeners.indexOf(l);if(i>=0)listeners.splice(i,1);};}, send, sessionId, evaluate, waitFor, css, mouse, click, keyEv, space, inject, problems, requests, consoleLog, cleanup, vw, vh, out, url, isMobile };
}
