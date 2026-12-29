// 下注列按下去有沒有反應：在打包版真的按 turbo、押注 +／−，拍鈕面、記下實際播出來的聲音（house-rules D12–D14／preflight B23）。
// 平常不直接叫它：由 ui_feedback.py 呼叫、判定、寫 <app>/design/qa/ui-feedback.json。
//   arch -arm64 node ui_feedback.mjs --dir <upload/<Game>/frontend> --stub <dist/<game>-playtest> --out <資料夾>
//        [--turbo x,y --plus x,y --minus x,y --buy x,y]（像素比例 0–1；下注列沒掛 bar:… 標籤的款才要給）[--pick x,y]（選角畫面）[--intro 3]
// 聲音不靠檔名：攔 AudioBufferSourceNode.start，按下後新開始的就是這一下的聲音，乘上它到喇叭之間每一段的音量，
// 和當下正在放的音樂（同樣乘上音量）逐頻段比。--mute-audio 只關喇叭，量的是送出去的訊號。
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { createReadStream, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const dir = path.resolve(arg('dir', '')), stub = path.resolve(arg('stub', '')), out = path.resolve(arg('out', 'ui-feedback'));
const [W, H] = arg('size', '1000x452').split('x').map(Number);
const at = (s) => (s ? s.split(',').map(Number) : null);
const spots = { turbo: at(arg('turbo')), plus: at(arg('plus')), minus: at(arg('minus')), buy: at(arg('buy')) };
const pickAt = at(arg('pick')), introClicks = Number(arg('intro', '3'));
if (!existsSync(path.join(dir, 'index.html')) || !existsSync(path.join(stub, 'stub.js'))) { console.error('missing index.html or stub.js', dir, stub); process.exit(2); }
mkdirSync(out, { recursive: true });

const NEST = '/games/studio/game-slug/1/';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf' };
const server = createServer((req, res) => {
	const name = decodeURIComponent(new URL(req.url, 'http://x').pathname).slice(NEST.length);
	const file = ['stub.js', 'stub-data.js'].includes(name) ? path.join(stub, name) : path.join(dir, name || 'index.html');
	if ((!file.startsWith(dir) && !file.startsWith(stub)) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
	res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
	if (!name || name === 'index.html') res.end(readFileSync(file, 'utf8').replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script>'));
	else createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));

const root = mkdtempSync(path.join(tmpdir(), 'ui-feedback-'));
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', '--remote-debugging-port=0', `--user-data-dir=${root}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { server.close(); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} });
for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => process.exit(130));
setTimeout(() => { console.error('overall timeout'); process.exit(3); }, Number(arg('timeout', '240')) * 1000);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let info; for (let i = 0; i < 150 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${readFileSync(path.join(root, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim()}/json/version`)).json(); } catch { await sleep(200); } }
if (!info) { console.error('headless Chrome did not start'); process.exit(3); }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
ws.addEventListener('close', () => { console.error('connection to headless Chrome dropped: nothing measured'); process.exit(4); });
let seq = 0, sid; const errors = [], pending = new Map();
ws.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(Error(JSON.stringify(m.error))) : p.res(m.result); return; }
	if (m.method === 'Runtime.exceptionThrown') errors.push(String(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId: sid } = await send('Target.attachToTarget', { targetId, flatten: true }));
await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 2, mobile: false });

const PROBE = `
globalThis.__PIXI_APP_INIT__ = (app) => { (globalThis.__apps ||= []).push(app); };
globalThis.__walk = (visit) => { const app = (globalThis.__apps || []).slice().sort((a, b) => (b.renderer?.screen?.width || 0) - (a.renderer?.screen?.width || 0))[0]; if (!app) return;
	const c = (app.canvas || app.view).getBoundingClientRect(), kx = c.width / app.renderer.screen.width, ky = c.height / app.renderer.screen.height;
	const go = (n, a) => { if (!n || n.visible === false || n.renderable === false) return; a *= n.alpha ?? 1; if (a < 0.05) return;
		visit(n, () => { const b = n.getBounds(), o = n.getGlobalPosition(); return { x: c.left + b.x * kx, y: c.top + b.y * ky, w: b.width * kx, h: b.height * ky, ox: c.left + o.x * kx, oy: c.top + o.y * ky }; });
		for (const k of n.children || []) go(k, a); }; go(app.stage, 1); };
globalThis.__label = (names) => { let hit = null; __walk((n, box) => { if (!hit && names.includes(n.label)) hit = box(); }); return hit; };
// the smallest pressable node under a place given by hand
globalThis.__under = (x, y) => { let hit = null; __walk((n, box) => { if (n.eventMode !== 'static' && n.eventMode !== 'dynamic') return; const b = box(); if (b.w > innerWidth * 0.5 || x < b.x || y < b.y || x > b.x + b.w || y > b.y + b.h) return; if (!hit || b.w * b.h < hit.w * hit.h) hit = b; }); return hit; };
(() => {
	const starts = globalThis.__starts = [], edges = new WeakMap(), N = AudioNode.prototype, connect = N.connect, disconnect = N.disconnect;
	N.connect = function (d, ...r) { if (d instanceof AudioNode) { if (!edges.has(this)) edges.set(this, new Set()); edges.get(this).add(d); } return connect.call(this, d, ...r); };
	N.disconnect = function (...r) { const e = edges.get(this); if (e) { if (r[0] instanceof AudioNode) e.delete(r[0]); else e.clear(); } return disconnect.apply(this, r); };
	const out = (n, depth = 0) => { if (n instanceof AudioDestinationNode) return 1; if (depth > 14) return 0; const own = n instanceof GainNode ? n.gain.value : 1; let s = 0; for (const d of edges.get(n) || []) s += out(d, depth + 1); return own * s; };
	globalThis.__gain = out;
	const S = AudioBufferSourceNode.prototype, start = S.start;
	S.start = function (when, off, dur) {
		const rec = { node: this, t: performance.now(), off: off || 0, dur, gain: 0, live: true }; starts.push(rec);
		this.addEventListener('ended', () => { rec.live = false; });
		const r = start.apply(this, arguments); for (const ms of [0, 15, 40, 90]) setTimeout(() => { rec.gain = Math.max(rec.gain, out(this)); }, ms); return r;
	};
	// music and one-shots played by <audio> elements: decoded on their own, volume = the element's own times its routed gain
	const routed = new WeakMap(), M = BaseAudioContext.prototype, wrap = AudioContext.prototype.createMediaElementSource, play = HTMLMediaElement.prototype.play, files = new Map();
	AudioContext.prototype.createMediaElementSource = function (el) { const n = wrap.call(this, el); routed.set(el, n); return n; };
	const loud = (el) => (el.muted || el.paused ? 0 : el.volume * (routed.has(el) ? out(routed.get(el)) : 1));
	HTMLMediaElement.prototype.play = function () {
		const el = this, rec = { el, node: { buffer: null, loop: el.loop, loopStart: 0, loopEnd: 0 }, t: performance.now(), off: 0, gain: 0, get live() { return !el.paused && !el.ended; } }; starts.push(rec);
		const src = el.currentSrc || el.src; if (!files.has(src)) files.set(src, fetch(src).then((r) => r.arrayBuffer()).then((b) => M.decodeAudioData.call(new OfflineAudioContext(1, 1, 48000), b)).catch(() => null));
		rec.ready = files.get(src).then((b) => { rec.node.buffer = b; });
		for (const ms of [0, 15, 40, 90]) setTimeout(() => { rec.gain = Math.max(rec.gain, loud(el)); }, ms); return play.apply(this, arguments);
	};
	const level = (r) => (r.el ? loud(r.el) : out(r.node));
	addEventListener('pointerdown', () => { globalThis.__downAt = performance.now(); }, true);
	const BANDS = [[250, 500], [500, 1000], [1000, 2000], [2000, 4000], [4000, 8000]];
	const mono = (rec, sr, secs, gain) => { const b = rec.node.buffer; const from = Math.round(rec.off * b.sampleRate), loop = rec.node.loop;
		const ls = loop && rec.node.loopEnd > 0 ? Math.round(rec.node.loopStart * b.sampleRate) : 0, le = loop && rec.node.loopEnd > 0 ? Math.round(rec.node.loopEnd * b.sampleRate) : b.length;
		const end = rec.dur && !loop ? Math.min(b.length, from + Math.round(rec.dur * b.sampleRate)) : le, n = Math.round(secs * sr), x = new Float32Array(n), k = b.sampleRate / sr;
		for (let c = 0; c < b.numberOfChannels; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) { let p = from + Math.round(i * k); if (p >= end) { if (!loop) break; p = ls + ((p - ls) % Math.max(1, le - ls)); } x[i] += (d[p] * gain) / b.numberOfChannels; } } return x; };
	const WIN = 2048, hann = Float64Array.from({ length: WIN }, (_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / WIN)), norm = hann.reduce((s, v) => s + v * v, 0) * WIN;
	const fft = (re, im) => { const n = re.length; for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
		for (let len = 2; len <= n; len <<= 1) { const a = (-2 * Math.PI) / len, wr = Math.cos(a), wi = Math.sin(a); for (let i = 0; i < n; i += len) { let cr = 1, ci = 0; for (let k = 0; k < len / 2; k++) { const p = i + k, q = p + len / 2, tr = re[q] * cr - im[q] * ci, ti = re[q] * ci + im[q] * cr; re[q] = re[p] - tr; im[q] = im[p] - ti; re[p] += tr; im[p] += ti; [cr, ci] = [cr * wr - ci * wi, cr * wi + ci * wr]; } } } };
	const levels = (x, sr) => { const rows = [], hop = WIN / 2; for (let s = 0; s === 0 || s + WIN <= x.length; s += hop) { const re = new Float64Array(WIN), im = new Float64Array(WIN); for (let i = 0; i < WIN && s + i < x.length; i++) re[i] = x[s + i] * hann[i]; fft(re, im);
		rows.push(BANDS.map(([a, b]) => { let p = 0; for (let k = Math.ceil((a * WIN) / sr); k < (b * WIN) / sr; k++) p += re[k] * re[k] + im[k] * im[k]; return 10 * Math.log10((2 * p) / norm + 1e-12); })); } return rows; };
	const add = (list, sr, secs) => { const mix = new Float32Array(Math.round(secs * sr)); for (const [rec, gain] of list) { const x = mono(rec, sr, secs, gain); for (let i = 0; i < mix.length; i++) mix[i] += x[i]; } return mix; };
	const isMusic = (r) => r.live && r.node.buffer && (r.dur ?? r.node.buffer.duration) > 8;
	globalThis.__music = async () => { await Promise.all(starts.map((r) => r.ready)); const on = [...new Map(starts.filter(isMusic).map((r) => [r.el || r, r])).values()].map((r) => [r, level(r)]).filter(([, g]) => g > 0.001); if (!on.length) return null;
		const sr = on[0][0].node.buffer.sampleRate, rows = levels(add(on, sr, Math.min(60, Math.max(...on.map(([r]) => r.node.buffer.duration)))), sr);
		return { stems: on.map(([r, g]) => ({ secs: +r.node.buffer.duration.toFixed(1), gain: +g.toFixed(3) })), p90: BANDS.map((_, b) => +rows.map((r) => r[b]).sort((p, q) => p - q)[Math.floor(rows.length * 0.9)].toFixed(1)) }; };
	globalThis.__press = async () => { const t = globalThis.__downAt; await Promise.all(starts.map((r) => r.ready)); const on = starts.filter((r) => r.t >= t - 5 && r.t <= t + 400 && r.node.buffer && !isMusic(r) && r.gain > 0.001); if (!on.length) return { sounds: 0 };
		const sr = on[0].node.buffer.sampleRate, rows = levels(add(on.map((r) => [r, r.gain]), sr, 0.5), sr);
		return { sounds: on.length, secs: on.map((r) => +(r.dur ?? r.node.buffer.duration).toFixed(2)), gain: on.map((r) => +r.gain.toFixed(3)), peak: BANDS.map((_, b) => +Math.max(...rows.map((r) => r[b])).toFixed(1)) }; };
})();`;
await send('Page.addScriptToEvaluateOnNewDocument', { source: PROBE });
const js = async (expression) => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description ?? 'evaluate failed'); return r.result.value; };
const move = (x, y) => send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y });
const press = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) { await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); await sleep(40); } };
const click = async (x, y) => { await move(x, y); await press(x, y); };
const park = async () => { await move(W * 0.5, H * 0.06); await sleep(450); };
const clip = async (name, b) => { const x = Math.max(0, b.x), y = Math.max(0, b.y); writeFileSync(path.join(out, `${name}.png`), Buffer.from((await send('Page.captureScreenshot', { format: 'png', clip: { x, y, width: Math.min(W, b.x + b.w) - x, height: Math.min(H, b.y + b.h) - y, scale: 1 } })).data, 'base64')); return { x, y }; };
const where = async (key, names) => { const p = spots[key]; return (await js(`__label(${JSON.stringify(names)})`)) || (p && ((await js(`__under(${p[0] * W}, ${p[1] * H})`)) || null)); };

const report = { size: [W, H], turbo: null, buy: null, bet: null, missing: [], errors };
await send('Page.navigate', { url: `http://127.0.0.1:${server.address().port}${NEST}?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en` });
for (let i = 0; i < 200 && !(await js('!!(globalThis.__apps || []).length').catch(() => false)); i++) await sleep(200);
await sleep(Number(arg('settle', '5000')));
for (let i = 0; i < introClicks; i++) { await click(W / 2, H * 0.32); await sleep(1100); }
if (pickAt) { await click(pickAt[0] * W, pickAt[1] * H); await sleep(2500); }
await sleep(2500); await park();

const turbo = await where('turbo', ['bar:turbo']);
if (!turbo) report.missing.push('turbo');
else {
	const r = Math.min(turbo.w, turbo.h) / 2, mid = [turbo.x + turbo.w / 2, turbo.y + turbo.h / 2];
	const c = Math.hypot(turbo.ox - mid[0], turbo.oy - mid[1]) < r * 0.5 ? [turbo.ox, turbo.oy] : mid;
	const box = { x: c[0] - r, y: c[1] - r, w: r * 2, h: r * 2 };
	const o = await clip('turbo_off', box); await move(...c); await sleep(450); await clip('turbo_off_hover', box);
	for (const k of ['1', '2', '3']) { await click(...c); await sleep(450); await clip(`turbo_${k}_hover`, box); await park(); await clip(`turbo_${k}`, box); await move(...c); await sleep(200); }
	report.turbo = { cx: c[0] - o.x, cy: c[1] - o.y, r };
	await park();
}
const buy = await where('buy', ['bar:buy']);
if (!buy) report.missing.push('buy');
else { const pad = Math.max(10, Math.min(buy.w, buy.h) * 0.25), o = await clip('buy', { x: buy.x - pad, y: buy.y - pad, w: buy.w + pad * 2, h: buy.h + pad * 2 }); report.buy = { x: buy.x - o.x, y: buy.y - o.y, w: buy.w, h: buy.h }; }
const plus = await where('plus', ['bar:plus', 'bar:up']), minus = await where('minus', ['bar:minus', 'bar:down']);
if (!plus || !minus) report.missing.push('stepper');
else {
	const presses = [];
	for (const [k, b] of [['plus', plus], ['minus', minus], ['plus', plus], ['plus', plus], ['minus', minus], ['minus', minus]]) {
		await move(b.x + b.w / 2, b.y + b.h / 2); await sleep(500); await press(b.x + b.w / 2, b.y + b.h / 2); await sleep(500);
		presses.push({ key: k, ...(await js('__press()')) }); await park();
	}
	report.bet = { music: await js('__music()'), presses };
	if (!report.bet.music) report.missing.push('music');
}
await clip('screen', { x: 0, y: H * 0.7, w: W, h: H * 0.3 });
writeFileSync(path.join(out, 'raw.json'), JSON.stringify(report, null, 1));
console.log(JSON.stringify(report));
process.exit(0);
