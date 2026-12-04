#!/usr/bin/env node
/**
 * Hypno Monkey headless timeline (copied from Dragon Tide qa-1110): plays one dev book in the dev server (dragontide-dev, port
 * 3061) through headless Chrome — no hidden-pane throttling — and prints every event-bus beat
 * in seconds after the spin press, to compare with the 天使奧丁 timeline
 * (~/.claude/skills/xinstar-spec/references/angel-odin.md §4).
 *
 *   node timeline_cdp.mjs --book baseMultiThrow [--quiet 7] [--timeout 200] [--size 1422x800] [--turbo]
 *
 * The round counts as over once nothing has been broadcast for --quiet seconds. No npm
 * dependencies: Chrome DevTools Protocol over Node's own WebSocket. Do not edit the app's
 * src/ while it runs (Vite reloads the page).
 */
import { spawn } from 'node:child_process';
import { rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const arg = (name, fallback) => {
	const i = process.argv.indexOf(`--${name}`);
	return i >= 0 ? process.argv[i + 1] : fallback;
};
const book = arg('book', 'baseMultiThrow');
const base = arg('url', 'http://127.0.0.1:3047');
const quietS = Number(arg('quiet', '7'));
const timeoutS = Number(arg('timeout', '200'));
const [W, H] = arg('size', '1422x800').split('x').map(Number);
const turbo = process.argv.includes('--turbo');
// --screen: snaps are real screenshots (Page.captureScreenshot), not a Pixi extract of the stage
const screenMode = process.argv.includes('--screen');
const out = arg('out', path.join(HERE, 'timeline-runs'));
// --snap-on winUpdate --snap-at 0.5,3.4 --snap-max 3: Pixi-extract PNGs that many seconds after
// each of the first --snap-max broadcasts of that type
const snapOn = arg('snap-on', '');
const snapAt = (arg('snap-at', '') || '').split(',').filter(Boolean).map(Number);
const snapMax = Number(arg('snap-max', '3'));
// --record: canvas + the game's own audio mix (dev tap in Sound.svelte) into one video file
const record = process.argv.includes('--record');
const videoBps = Number(arg('vbps', '1500000'));
// --stages: sample the mix's ducking stages and the limiter (dev hook in Sound.svelte) every 50 ms
const stages = process.argv.includes('--stages');
mkdirSync(out, { recursive: true });

const url = `${base}/?mock=1&sessionID=qa&rgs_url=mock.local&lang=en&currency=${arg("currency", "USD")}&device=desktop&skipLoading=1&book=${book}${arg("latency", "") ? "&latency=" + arg("latency", "") : ""}`;
const port = 9300 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `hm-cdp-${process.pid}-${Date.now()}`);
const chrome = spawn(CHROME, ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', `--window-size=${W},${H}`, '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', '--mute-audio', '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
const cleanup = () => {
	try { chrome.kill('SIGKILL'); } catch {}
	try { rmSync(profile, { recursive: true, force: true }); } catch {}
};
process.on('exit', cleanup);
process.on('SIGINT', () => { cleanup(); process.exit(130); });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) {
	try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); }
}
if (!wsUrl) throw new Error('Chrome did not open its debugging port');
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let nextId = 0;
const pending = new Map();
const events = [];
ws.addEventListener('message', (ev) => {
	const msg = JSON.parse(ev.data);
	if (msg.id && pending.has(msg.id)) {
		const { resolve, reject } = pending.get(msg.id);
		pending.delete(msg.id);
		msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
	} else if (msg.method) events.push(msg);
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
	const id = ++nextId;
	pending.set(id, { resolve, reject });
	ws.send(JSON.stringify({ id, method, params, sessionId }));
});
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
await send('Target.activateTarget', { targetId }).catch(() => {});
await send('Page.enable', {}, sessionId);
await send('Page.bringToFront', {}, sessionId).catch(() => {});
await send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId).catch(() => {});
await send('Runtime.enable', {}, sessionId);
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false }, sessionId);
const evaluate = async (expression, deadlineMs = 20000) => {
	const call = send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId);
	const { result, exceptionDetails } = await Promise.race([call, sleep(deadlineMs).then(() => { throw new Error(`page did not answer in ${deadlineMs} ms: ${expression.slice(0, 80)}`); })]);
	if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? JSON.stringify(exceptionDetails));
	return result.value;
};
const errors = [];
const drain = () => {
	while (events.length) {
		const ev = events.shift();
		if (ev.method === 'Runtime.exceptionThrown') errors.push(`EXCEPTION ${ev.params.exceptionDetails.exception?.description ?? ev.params.exceptionDetails.text}`.slice(0, 500));
		else if (ev.method === 'Runtime.consoleAPICalled' && ev.params.type === 'error') {
			const text = `ERROR ${(ev.params.args || []).map((a) => a.value ?? a.description ?? a.type).join(' ')}`.slice(0, 500);
			if (!/favicon|lingui|Uncompiled/i.test(text)) errors.push(text);
		}
	}
};

await send('Page.navigate', { url }, sessionId);
let ready = false;
// the loading cards wait for a press once the assets are in: tap them like a player would
const tap = async (x, y) => {
	for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }, sessionId);
};
for (let i = 0; i < 90 && !ready; i++) {
	const state = await evaluate('window.__ef && window.__hypnoEmit && window.__ef.stateLayout ? (window.__ef.stateLayout.showLoadingScreen ? "loading" : "ready") : "boot"').catch(() => 'boot');
	ready = state === 'ready';
	if (state === 'loading' && i % 4 === 3) await tap(Math.round(W * 0.31), Math.round(H * 0.61));
	if (!ready) await sleep(500);
}
if (!ready) {
	drain();
	const why = await evaluate(`JSON.stringify({ href: location.href, ef: window.__ef ? Object.keys(window.__ef).slice(0, 60) : null, emit: !!window.__hypnoEmit, loading: window.__ef?.stateLayout?.showLoadingScreen, canvases: document.querySelectorAll('canvas').length, body: document.body ? document.body.innerText.slice(0, 200) : '' })`).catch((e) => String(e));
	console.error('[timeline] the game never came up', why, errors.join('\n'));
	process.exit(2);
}
await sleep(4000);
const fps = await evaluate(`new Promise((r) => { const t0 = performance.now(); let n = 0; const tick = () => { n++; if (performance.now() - t0 < 1000) requestAnimationFrame(tick); else r(n); }; requestAnimationFrame(tick); })`);
if (turbo) {
	// set twice: a feature-mode book switches the bet mode after load, which can reset turbo
	// persistent, like the player's own turbo button, so nothing in the round turns it back off
	await evaluate('(() => { const d = window.__ef.stateBetDerived; if (d && d.updateIsTurbo) d.updateIsTurbo(true, { persistent: true }); else window.__ef.stateBet.isTurbo = true; return true; })()');
	await sleep(500);
	console.log('[timeline] turbo', await evaluate('window.__ef.stateBet.isTurbo'), 'mode', await evaluate('window.__ef.stateBet.activeBetModeKey'));
}
// one row per broadcast; awaited broadcasts also log when every handler has resolved
await evaluate(`(() => {
	const e = window.__hypnoEmit;
	const L = (window.__tl = { rows: [], last: performance.now(), shots: [], snaps: 0 });
	const snapOn = ${JSON.stringify(snapOn)}, snapAt = ${JSON.stringify(snapAt)}, snapMax = ${snapMax};
	window.__shotQueue = [];
	const snap = async (label) => {
		if (${JSON.stringify(process.argv.includes('--screen'))}) { window.__shotQueue.push(label); return; }
		const app = globalThis.__PIXI_APP__;
		if (!app) return;
		try { L.shots.push([label, await app.renderer.extract.base64({ target: app.stage, format: 'jpg', quality: 0.85, resolution: 0.6 })]); } catch (e) { L.shots.push([label + '-failed', String(e)]); }
	};
	const skip = /^(soundLoop|soundStop|soundMusic|soundScatter|medusaPose|uiShow|uiHide)$/;
	const detail = (ev) => ev.cue ?? ev.name ?? ev.animation ?? ev.kind ?? ev.tone ?? (ev.explodingSymbols ? ev.explodingSymbols.length : '') ?? '';
	for (const fn of ['broadcast', 'broadcastAsync']) {
		const orig = e[fn].bind(e);
		e[fn] = (ev) => {
			const type = ev && ev.type;
			if (typeof type !== 'string' || skip.test(type) || (type === 'soundOnce' && !/explode|scatter|win|transition|multiplier/.test(ev.name || ''))) return orig(ev);
			const t = performance.now();
			L.last = t;
			L.rows.push([t, type, String(detail(ev)), fn === 'broadcastAsync' ? 'await' : '']);
			if (type === snapOn && L.snaps < snapMax) {
				const n = ++L.snaps;
				for (const s of snapAt) setTimeout(() => void snap(type + n + '-' + s.toFixed(1) + 's'), s * 1000);
			}
			const result = orig(ev);
			if (fn === 'broadcastAsync') Promise.resolve(result).then(() => { const d = performance.now(); L.last = d; L.rows.push([d, type, 'done ' + ((d - t) / 1000).toFixed(2) + ' s', '']); });
			return result;
		};
	}
	return true;
})()`);
if (record) {
	const mime = await evaluate(`(() => {
		const A = globalThis.__hypnoAudio;
		if (!A) return 'no-audio-tap';
		const canvas = document.querySelector('canvas');
		const stream = new MediaStream([...canvas.captureStream(30).getVideoTracks(), ...A.tap().getAudioTracks()]);
		const types = ['video/mp4;codecs=avc1.42E01E,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'];
		const mime = types.find((type) => MediaRecorder.isTypeSupported(type));
		const rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: ${videoBps}, audioBitsPerSecond: 160000 });
		window.__recChunks = [];
		rec.ondataavailable = (e) => { if (e.data.size) window.__recChunks.push(e.data); };
		rec.start(1000);
		window.__recorder = rec;
		return mime + ' / audio ' + (globalThis.__hypnoAudio && 'tapped');
	})()`);
	console.log('[timeline] recording', mime);
}
if (stages)
	await evaluate(`(() => {
		window.__stages = [];
		setInterval(() => { const A = globalThis.__hypnoAudio; if (A && A.stages) window.__stages.push([performance.now(), A.stages()]); }, 50);
		return true;
	})()`);
const t0 = await evaluate('performance.now()');
for (const type of ['keyDown', 'keyUp']) {
	await send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', windowsVirtualKeyCode: 32, nativeVirtualKeyCode: 32, text: type === 'keyDown' ? ' ' : undefined }, sessionId);
	await sleep(80);
}
const started = Date.now();
let over = false;
while (Date.now() - started < timeoutS * 1000) {
	await sleep(screenMode ? 40 : 500);
	if (screenMode) {
		const labels = await evaluate('window.__shotQueue ? window.__shotQueue.splice(0) : []').catch(() => []);
		for (const label of labels) {
			const { data } = await send('Page.captureScreenshot', { format: 'jpeg', quality: 85 }, sessionId);
			writeFileSync(path.join(out, `${book}-${label}.jpg`), Buffer.from(data, 'base64'));
		}
	}
	drain();
	const state = await evaluate('(() => window.__tl ? { n: window.__tl.rows.length, quiet: (performance.now() - window.__tl.last) / 1000 } : { reloaded: true })()').catch((e) => ({ stuck: String(e) }));
	if (state.stuck) { console.error('[timeline] the page stopped answering:', state.stuck); break; }
	if (state.reloaded) { console.error('[timeline] the page reloaded mid-round'); process.exit(3); }
	if (state.n > 0 && state.quiet > quietS) { over = true; break; }
}
drain();
if (record) {
	const size = await evaluate(`new Promise((resolve) => {
		const rec = window.__recorder;
		if (!rec) return resolve(0);
		rec.onstop = async () => {
			const blob = new Blob(window.__recChunks, { type: rec.mimeType });
			const bytes = new Uint8Array(await blob.arrayBuffer());
			let s = '';
			for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
			window.__recB64 = btoa(s);
			resolve(bytes.length);
		};
		rec.stop();
	})`, 120000);
	const mime = await evaluate('window.__recorder ? window.__recorder.mimeType : ""');
	const parts = [];
	const total = await evaluate('window.__recB64 ? window.__recB64.length : 0');
	for (let i = 0; i < total; i += 4_000_000) parts.push(await evaluate(`window.__recB64.slice(${i}, ${i + 4_000_000})`, 60000));
	const file = path.join(out, `${book}${turbo ? '-turbo' : ''}.${mime.includes('mp4') ? 'mp4' : 'webm'}`);
	writeFileSync(file, Buffer.from(parts.join(''), 'base64'));
	console.log(`[timeline] recorded ${size} bytes (${mime}) -> ${file}`);
}
const audioLog = await evaluate('globalThis.__hypnoAudio ? globalThis.__hypnoAudio.log : []');
// watches the board-at-rest check had to add or remove (MedusaThrow reconcileWatches, dev only)
const watchFixes = await evaluate('window.__watchFixes || []').catch(() => []);
if (stages) {
	const rowsS = await evaluate('window.__stages', 60000);
	const names = Object.keys(rowsS.at(-1)?.[1] ?? {});
	const toDb = (name, v) => (name === 'limiter' || name === 'musicLowMid' || name === 'musicMid' || name === 'effectsLow' ? v : 20 * Math.log10(Math.max(v, 1e-4)));
	const lines = rowsS.map(([t, v]) => `${((t - t0) / 1000).toFixed(2).padStart(7)}  ` + names.map((n) => `${n} ${toDb(n, v[n]).toFixed(1)}`).join('  '));
	const summary = names.map((n) => {
		const vals = rowsS.map(([, v]) => toDb(n, v[n]));
		return `${n}: lowest ${Math.min(...vals).toFixed(1)} dB, below -1 dB ${((100 * vals.filter((x) => x < -1).length) / vals.length).toFixed(0)}% of the time`;
	});
	const sfile = path.join(out, `${book}${turbo ? '-turbo' : ''}-stages.txt`);
	writeFileSync(sfile, [...summary, '', ...lines].join('\n') + '\n');
	console.log(summary.join('\n'));
	console.log(`[timeline] stages -> ${sfile}`);
}
const rows = await evaluate('window.__tl.rows');
const shotCount = await evaluate('window.__tl.shots.length');
for (let i = 0; i < shotCount; i++) {
	const [label, data] = await evaluate(`window.__tl.shots[${i}]`, 60000);
	if (!String(data).startsWith('data:')) { console.error('[timeline] snap failed', label, String(data).slice(0, 200)); continue; }
	writeFileSync(path.join(out, `${book}-${label}.jpg`), Buffer.from(data.split(',')[1], 'base64'));
}
if (shotCount) console.log(`[timeline] ${shotCount} snaps in ${out}`);
const lines = [
	...rows.map(([t, type, d, a]) => [t, `${((t - t0) / 1000).toFixed(2).padStart(7)}  ${type}${d ? ' ' + d : ''}${a ? ' (' + a + ')' : ''}`]),
	...audioLog.filter(([t]) => t >= t0 - 50).map(([t, cue, gain, rate, loop]) => [t, `${((t - t0) / 1000).toFixed(2).padStart(7)}  ♪ ${cue}${cue.startsWith('stop ') ? '' : ` ${gain.toFixed(2)}${rate !== 1 ? ' x' + rate.toFixed(2) : ''}${loop ? ' loop' : ''}`}`]),
].sort((a, b) => a[0] - b[0]).map(([, line]) => line);
const report = [`book ${book}${turbo ? ' turbo' : ''} at ${W}x${H}, rAF ${fps}/s, ${over ? 'round over' : 'TIMEOUT'}`, ...lines, `watch fixes: ${watchFixes.length ? watchFixes.join('; ') : 'none'}`, errors.length ? `page errors:\n${errors.join('\n')}` : 'page errors: none'].join('\n');
const file = path.join(out, `${book}${turbo ? '-turbo' : ''}.txt`);
writeFileSync(file, report + '\n');
console.log(report);
console.log(`[timeline] saved ${file}`);
cleanup();
process.exit(over ? 0 : 1);
