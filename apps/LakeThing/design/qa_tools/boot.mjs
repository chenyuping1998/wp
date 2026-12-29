#!/usr/bin/env node
/**
 * Opens the game over a bad line and tells what the player sees until the page is open: a small proxy stands before the dev
 * server (pixi fetches its pictures in workers, which the page's own network emulation does not reach).
 *
 *   node design/qa_tools/boot.mjs [--size 1280x800] [--out design/qa/<name>]
 *        [--kbps 1500]        the assets share a line of that many kilobits a second
 *        [--drop a.webp,cast.json]  the first request for each of these is cut off (the second goes through)
 *        [--dead a.webp]      every request for it is cut off
 *        [--stall 40]         after that many assets nothing more is answered
 *        [--login fail|cut|hang]  the server's answer to the login: an error, a cut line, none
 *        [--replay <book>]    a replay link instead of a session
 *        [--query "a=b&c=d"]  more for the address
 *        [--shots 3,9]        a shot at these seconds
 *        [--tap ready|<s>]    a real tap in the middle of the window, when the card (or the loading screen) takes one
 *        [--after "<shot>=<js>;;<shot>=<js>"]  4 s after the tap: runs each script, prints what it returns, takes that shot
 *        [--for 30]           seconds to watch
 *
 * One Chrome with the browser's own autoplay rule (no flag), killed at the end. Needs `pnpm dev` (port 3072).
 */
import { spawn } from 'node:child_process';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (name, fallback) => {
	const i = process.argv.indexOf(`--${name}`);
	return i >= 0 ? process.argv[i + 1] : fallback;
};
const list = (name) => arg(name, '').split(',').filter(Boolean);
const [vw, vh] = arg('size', '1280x800').split('x').map(Number);
const out = path.resolve(arg('out', `design/qa/boot-${Date.now()}`));
const watch = Number(arg('for', '30'));
mkdirSync(out, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const started = Date.now();
const now = () => ((Date.now() - started) / 1000).toFixed(1).padStart(5);
const say = (...words) => console.log(now(), ...words);

// ── the line ────────────────────────────────────────────────────────────────────────────────────────────────────────
const kbps = Number(arg('kbps', '0'));
const drop = new Map(list('drop').map((name) => [name, 0]));
const dead = list('dead');
const stall = Number(arg('stall', 'Infinity'));
const login = arg('login');
let served = 0;
let lineFree = 0;
const upstream = { host: 'localhost', port: 3072 };
const proxy = http.createServer((req, res) => {
	if (req.url.startsWith('/norgs/')) {
		say(`login asked: ${login}`);
		if (login === 'hang') return;
		if (login === 'cut') return void req.socket.destroy();
		res.writeHead(500, { 'content-type': 'application/json', 'access-control-allow-origin': '*' });
		return void res.end(JSON.stringify({ error: 'ERR_IS', message: 'invalid session' }));
	}
	const asset = req.url.startsWith('/assets/');
	if (asset) {
		// the stage's requests only: the opening card asks for some of the same pictures as page images
		const name = req.headers['sec-fetch-dest'] === 'image' ? undefined : [...drop.keys(), ...dead].find((one) => req.url.includes(one));
		if (name) say(`asked for: ${req.url}`);
		if (name && (dead.includes(name) || !drop.get(name))) {
			drop.set(name, 1);
			// in the middle of the file: Chrome itself asks again when a line it was reusing closes without a word
			res.writeHead(200, { 'content-length': '100000' });
			res.write('cut');
			return void setTimeout(() => res.destroy(), 30);
		}
		if (++served > stall) return;
	}
	const ask = http.request({ ...upstream, path: req.url, method: req.method, headers: { ...req.headers, host: 'localhost:3072' } }, (answer) => {
		const parts = [];
		answer.on('data', (part) => parts.push(part));
		answer.on('end', async () => {
			const body = Buffer.concat(parts);
			if (asset && kbps) {
				lineFree = Math.max(lineFree, Date.now()) + (body.length * 8) / kbps;
				await sleep(lineFree - Date.now());
			}
			if (res.destroyed) return;
			// nothing kept, so a second run is as slow as the first
			res.writeHead(answer.statusCode, { ...answer.headers, 'cache-control': 'no-store' });
			res.end(body);
		});
	});
	ask.on('error', () => res.destroy());
	req.pipe(ask);
});
// vite's own socket, or its client reloads the page
proxy.on('upgrade', (req, socket, head) => {
	const to = net.connect(upstream.port, upstream.host, () => {
		to.write(`${req.method} ${req.url} HTTP/1.1\r\n${req.rawHeaders.reduce((text, one, i) => text + one + (i % 2 ? '\r\n' : ': '), '')}\r\n`);
		to.write(head);
		to.pipe(socket).pipe(to);
	});
	for (const end of [to, socket]) end.on('error', () => (to.destroy(), socket.destroy()));
});
await new Promise((r) => proxy.listen(0, '127.0.0.1', r));
const origin = `http://127.0.0.1:${proxy.address().port}`;

// ── the browser ─────────────────────────────────────────────────────────────────────────────────────────────────────
const port = 9400 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `lake-boot-${process.pid}-${Date.now()}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
	'--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check',
	`--window-size=${vw},${vh}`, '--hide-scrollbars', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank',
], { stdio: 'ignore' });
const cleanup = () => {
	try { chrome.kill('SIGKILL'); } catch {}
	try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch {}
};
process.on('exit', cleanup);
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(130));
setTimeout(() => { console.error('[boot] overall timeout'); process.exit(2); }, (watch + 60) * 1000).unref();

let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) {
	try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); }
}
if (!wsUrl) { console.error('[boot] Chrome did not open its port'); process.exit(2); }
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let id = 0;
const pending = new Map();
ws.addEventListener('message', (ev) => {
	const msg = JSON.parse(ev.data);
	if (msg.id) return void pending.get(msg.id)?.(msg);
	if (msg.method === 'Log.entryAdded' && msg.params.entry.level !== 'info' && msg.params.entry.level !== 'verbose') say(`LOG ${msg.params.entry.level}`, msg.params.entry.text.slice(0, 220), msg.params.entry.url ?? '');
	else if (msg.method === 'Runtime.exceptionThrown') say('EXCEPTION', String(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text).slice(0, 300));
	else if (msg.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(msg.params.type)) say(msg.params.type.toUpperCase(), msg.params.args.map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 220));
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
	pending.set(++id, (msg) => (msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result)));
	ws.send(JSON.stringify({ id, method, params, sessionId }));
});
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const cdp = (method, params) => send(method, params, sessionId);
await cdp('Page.enable');
await cdp('Runtime.enable');
await cdp('Log.enable');
await cdp('Emulation.setFocusEmulationEnabled', { enabled: true }).catch(() => {});
await cdp('Emulation.setDeviceMetricsOverride', { width: vw, height: vh, deviceScaleFactor: vw < 700 ? 2 : 1, mobile: vw < 700 });
const evaluate = async (expression) => {
	const { result, exceptionDetails } = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
	if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'evaluate failed');
	return result.value;
};
const shot = async (name) => {
	const got = await Promise.race([cdp('Page.captureScreenshot', { format: 'jpeg', quality: 86 }).catch(() => null), sleep(8000)]);
	if (got) writeFileSync(path.join(out, `${name}.jpg`), Buffer.from(got.data, 'base64'));
};

const q = new URLSearchParams({ lakedebug: '1', device: vw < 700 ? 'mobile' : 'desktop', currency: 'USD', lang: 'en' });
const book = arg('replay');
if (login) q.set('sessionID', 'qa'), q.set('rgs_url', `${origin}/norgs`);
else q.set('mock', '1'), q.set('sessionID', 'qa'), q.set('rgs_url', 'mock.local');
if (book) for (const [key, value] of Object.entries({ replay: 'true', game: 'g', version: '1', mode: 'base', event: '1', amount: '1000000', book })) q.set(key, value);
for (const [key, value] of new URLSearchParams(arg('query', ''))) q.set(key, value);
await cdp('Page.navigate', { url: `${origin}/?${q}` });

const LOOK = `(() => {
	const app = window.__ef?.stateApp, card = document.querySelector('.lake-intro'), cta = card?.querySelector('.lake-cta');
	const box = document.querySelector('.lake-error');
	return {
		card: cta ? (cta.classList.contains('waiting') ? 'waits' : 'takes a tap') : 'none',
		says: cta?.textContent ?? '',
		assets: app ? app.assetsDone + ' / ' + app.assetsTotal : '-',
		loaded: !!app?.loaded,
		loading: window.__ef?.stateLayout?.showLoadingScreen ?? null,
		error: box ? box.innerText.replace(/\\s+/g, ' ') : '',
	};
})()`;
const shots = list('shots').map(Number);
const tap = arg('tap');
let tapped = 0;
let before = '';
const began = Date.now();
const at = () => (Date.now() - began) / 1000;
while (at() < watch) {
	const look = await evaluate(LOOK).catch(() => null);
	if (look) {
		const line = `card ${look.card} "${look.says}"  loaded ${look.loaded}  loading screen ${look.loading}${look.error ? `  ERROR BOX "${look.error}"` : ''}`;
		// each change once, the percentage in tens; the count goes with it
		const key = line.replace(/\d%/, '%');
		if (key !== before) say(`${line}  assets ${look.assets}`);
		before = key;
		const open = look.card === 'takes a tap' || (book && look.card === 'none' && look.loaded && look.loading);
		if (tap && !tapped && (tap === 'ready' ? open : at() >= Number(tap))) {
			// the card fades in, the loading screen's bar fills: a tap before that is not taken
			await sleep(book ? 2500 : 600);
			await shot('before-tap');
			for (const type of ['mousePressed', 'mouseReleased']) await cdp('Input.dispatchMouseEvent', { type, x: vw / 2, y: vh / 2, button: 'left', clickCount: 1 });
			tapped = at();
			say('tapped');
			await sleep(700);
			await shot('after-tap');
		}
	}
	while (shots.length && at() >= shots[0]) await shot(`t${shots.shift()}`);
	if (tapped && at() > tapped + 4) break;
	await sleep(150);
}
for (const step of arg('after', '').split(';;').filter(Boolean)) {
	const cut = step.indexOf('=');
	const said = await evaluate(step.slice(cut + 1)).catch((error) => String(error).slice(0, 200));
	if (said !== undefined && said !== null) say(`${step.slice(0, cut)}: ${typeof said === 'string' ? said : JSON.stringify(said)}`);
	await sleep(600);
	await shot(step.slice(0, cut));
}
await shot('end');
say(`output ${out}`);
process.exit(0);
