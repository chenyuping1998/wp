// Measure the PACKAGED bet bar the way a reviewer reads it (house-rules D10, preflight B17).
//
// Why: "Poor bet UI bar" was opened on Hairpin Heat (12-03, 12-06) and then on Tunnel Teller (12-07) for the same
// layout — BALANCE, an empty span, a boxed BET with tiny stacked arrows, no WIN until a win, a buy button whose name
// is a few pixels high. Sumo Monkey's bar passed (12-03): every figure on its own plate with its caption (BALANCE /
// WIN / BET), WIN shown at 0, − BET ＋, a buy button that says BUY BONUS. A screenshot does not stop the next game
// shipping the rejected layout; this measures it on the package and preflight B17 refuses a package without a pass.
//
//   node bar_audit.mjs --dir <upload/<Game>/frontend> --stub <playtest shell with stub.js + stub-data.js>
//        --out <app>/design/qa/bar-audit.json [--sizes 1000x452,390x844,1920x1080] [--no-buy] [--shots <dir>]
//        [--query 'lang=de&currency=MXN'] (looking only: the gate's report is en / USD)
//
// How: the package is served under a deep sub-path (as package_ui_shots.mjs), pixi's own devtools hook
// (globalThis.__PIXI_APP_INIT__, called by Application.init in production builds too) hands over the app, the intro
// is dismissed with clicks, and at rest every visible Text in the bar zone is read: its words, its cap height in
// CSS px (font size x world scale x 0.70, the display faces' cap / figure height) and its bounds.
// Verdict per size: BALANCE, WIN and BET captions visible at rest (WIN before any win), each with a figure under or
// beside it, captions and figures at least the sizes below, and (unless --no-buy) a visible label containing BUY.
// Thresholds sit just under Sumo Monkey v51 (passed 12-03) and Hairpin Heat v14 (12-07, Sumo's layout); Tunnel Teller
// v16 (rejected 12-07) fails them. Exit 1 when any size fails.
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
// Rosetta (2026-12-15): /Applications/anaconda3/bin/python3 is x86_64; a node it launches runs as x64 and the Chrome that node
// starts is translated too — the game cannot draw in time and every size fails with a black page. Say so instead of failing falsely.
if (process.platform === 'darwin' && process.arch === 'x64') { try { if (execFileSync('sysctl', ['-in', 'sysctl.proc_translated'], { encoding: 'utf8' }).trim() === '1') console.log('WARNING: node runs under Rosetta (x64), so headless Chrome is translated and too slow: these results are not valid. Launch as `arch -arm64 node ...` (tooling-pitfalls).'); } catch {} }
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const flag = (n) => process.argv.includes(`--${n}`);
const dir = path.resolve(arg('dir', ''));
const stubDir = arg('stub') ? path.resolve(arg('stub')) : null;
const outFile = path.resolve(arg('out', 'bar-audit.json'));
const shotsDir = arg('shots') ? path.resolve(arg('shots')) : null;
const sizes = arg('sizes', '1000x452,390x844,1920x1080').split(',').map((s) => s.split('x').map(Number));
const needBuy = !flag('no-buy');
const devUrl = arg('url');
// Load wait (2026-12-14, Stone「整體要加速、品質要不變」): wait until the page has loaded and no request has been in
// flight for QUIET ms, then SETTLE ms more; never longer than --load-wait (the old fixed 14 s). The intro clicks and
// the 2.5 s rest before reading are unchanged. --fixed-wait sleeps the full --load-wait as before.
const loadWait = Number(arg('load-wait', '14000'));
const fixedWait = flag('fixed-wait');
const QUIET = 1500, SETTLE = Number(arg('settle', '3000'));
if (!devUrl && !existsSync(path.join(dir, 'index.html'))) { console.error('no index.html in --dir', dir); process.exit(2); }
if (shotsDir) mkdirSync(shotsDir, { recursive: true });

// cap height (CSS px) a caption / a figure must reach, per size
export const MIN = {
	// Sumo v51 / Hairpin v14 measured: 1000x452 captions 8.96 / 8.99, figures 8.96 / 14.5, BUY 12.66 / 10.86;
	// 390x844 captions 9.21 / 9.35, BUY 4.55 / 7.99; 1920x1080 captions 21.4 / 21.7, BUY 30.2 / 26.2.
	// Tunnel v16 (rejected 12-07): 6.15 / 5.31 / 14.7, BUY 5.86 / 5.06 / 14, no WIN at rest.
	// The buy label is held to the captions' size (the upright phone keeps Sumo's small corner button: 4).
	'1000x452': { caption: 8, amount: 8, buy: 8 },
	'390x844': { caption: 8.5, amount: 8.5, buy: 4 },
	'1920x1080': { caption: 19, amount: 19, buy: 19 },
};
const minFor = (tag) => MIN[tag] || MIN['1920x1080'];

const root = mkdtempSync(path.join(tmpdir(), 'bar-audit-'));
const NEST = '/games/studio/game-slug/1/';
const site = path.join(root, NEST);
if (!devUrl) {
	cpSync(dir, site, { recursive: true });
	if (stubDir) {
		for (const f of ['stub.js', 'stub-data.js']) if (existsSync(path.join(stubDir, f))) cpSync(path.join(stubDir, f), path.join(site, f));
		const html = readFileSync(path.join(site, 'index.html'), 'utf8');
		if (!html.includes('stub.js')) writeFileSync(path.join(site, 'index.html'), html.replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script>'));
	}
}
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.atlas': 'text/plain', '.skel': 'application/octet-stream' };
const server = createServer((req, res) => {
	const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	const file = path.join(root, url.endsWith('/') ? url + 'index.html' : url);
	if (!file.startsWith(site) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
	res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
	res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const httpPort = server.address().port;
// --remote-debugging-port=0: Chrome picks a free port and writes it to DevToolsActivePort (2026-12-14 hardening: a random
// port in a fixed range could land on another session's headless Chrome; not observed — the failures that day were Rosetta).
const profile = path.join(root, 'profile');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { server.close(); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
let info; for (let i = 0; i < 150 && !info; i++) { try { const port = readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim(); info = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
if (!info) { console.error('headless Chrome did not start (no DevToolsActivePort after 30 s)'); cleanup(); process.exit(3); }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
// a dropped connection never answers: say so and stop (12-25 it waited 6 h and held the browser lock)
ws.addEventListener('close', (e) => { console.error(`connection to headless Chrome dropped (code ${e.code}, last command ${lastCmd}): nothing measured`); process.exit(4); });
let seq = 0, sid, lastCmd = ''; const pending = new Map(), errors = [];
const inflight = new Set(); let lastNet = Date.now(), loaded = false;
ws.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(Error(JSON.stringify(m.error))) : p.res(m.result); return; }
	// blob: / data: (web workers, inlined assets) never report loadingFinished in headless Chrome: not network
	if (m.method === 'Network.requestWillBeSent') { if (!/^(blob|data):/.test(m.params.request?.url || '')) { inflight.add(m.params.requestId); lastNet = Date.now(); } }
	else if (m.method === 'Network.loadingFinished' || m.method === 'Network.loadingFailed') { inflight.delete(m.params.requestId); lastNet = Date.now(); }
	else if (m.method === 'Page.loadEventFired') loaded = true;
	if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; lastCmd = method; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId: sid } = await send('Target.attachToTarget', { targetId, flatten: true }));
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
// navigate, then wait for load + a quiet network + SETTLE (capped at loadWait); returns the ms waited
const navigateReady = async (url) => {
	const t0 = Date.now();
	inflight.clear(); loaded = false; lastNet = t0;
	await send('Page.navigate', { url });
	if (fixedWait) { await sleep(loadWait); return loadWait; }
	while (Date.now() - t0 < loadWait - SETTLE) {
		if (loaded && inflight.size === 0 && Date.now() - lastNet >= QUIET) break;
		await sleep(100);
	}
	await sleep(Math.max(0, Math.min(SETTLE, loadWait - (Date.now() - t0))));
	return Date.now() - t0;
};
await send('Page.addScriptToEvaluateOnNewDocument', { source: 'globalThis.__PIXI_APP_INIT__ = (app) => { (globalThis.__barAuditApps ||= []).push(app); };' });
// Node's built-in WebSocket drops the connection on a message over 4 MB (hard-coded, Node 24.16), and a 1920x1080 PNG of
// textured art is bigger than that in base64 (Here Be Snails 12-25). Big frames travel as JPEG 95 and are saved as PNG;
// the picture is for looking, the verdict is read from the scene before it.
const shot = async (file, px) => {
	if (px <= 1.5e6) { writeFileSync(file, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64')); return; }
	const jpg = path.join(root, 'shot.jpg');
	writeFileSync(jpg, Buffer.from((await send('Page.captureScreenshot', { format: 'jpeg', quality: 95 })).data, 'base64'));
	execFileSync('sips', ['-s', 'format', 'png', jpg, '--out', file], { stdio: 'ignore' });
};
const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };

// every visible Text of the biggest pixi app, in CSS px
const READ = `(() => {
	const apps = globalThis.__barAuditApps || [];
	const app = apps.slice().sort((a, b) => (b.renderer?.screen?.width || 0) * (b.renderer?.screen?.height || 0) - (a.renderer?.screen?.width || 0) * (a.renderer?.screen?.height || 0))[0];
	if (!app) return { error: 'no pixi app (globalThis.__PIXI_APP_INIT__ never called)' };
	const cv = app.canvas || app.view; const rect = cv.getBoundingClientRect();
	const kx = rect.width / app.renderer.screen.width, ky = rect.height / app.renderer.screen.height;
	const out = [];
	const shown = (n) => { let a = 1; for (let p = n; p; p = p.parent) { if (p.visible === false || p.renderable === false) return 0; a *= p.alpha ?? 1; } return a; };
	const walk = (n) => {
		if (!n || n.visible === false) return;
		if (typeof n.text === 'string' && n.style && n.text.trim()) {
			const a = shown(n);
			if (a > 0.25) {
				const b = n.getBounds();
				const wt = n.worldTransform; const sy = Math.hypot(wt.b, wt.d);
				const fs = typeof n.style.fontSize === 'number' ? n.style.fontSize : parseFloat(n.style.fontSize) || 0;
				out.push({ text: n.text.replace(/\\s+/g, ' ').trim(), cap: +(fs * sy * 0.7 * ky).toFixed(2), x0: +(rect.left + b.x * kx).toFixed(1), y0: +(rect.top + b.y * ky).toFixed(1), x1: +(rect.left + (b.x + b.width) * kx).toFixed(1), y1: +(rect.top + (b.y + b.height) * ky).toFixed(1), alpha: +a.toFixed(2) });
			}
		}
		for (const c of n.children || []) walk(c);
	};
	walk(app.stage);
	return { w: innerWidth, h: innerHeight, texts: out };
})()`;

const results = [];
for (const [W, H] of sizes) {
	const tag = `${W}x${H}`;
	await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: W < 600 });
	// --query lang=de&currency=MXN: other languages / currencies (the verdict is meant for en / USD; others are for looking)
	const q = new URLSearchParams('rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en');
	for (const [k, v] of new URLSearchParams(arg('query', ''))) q.set(k, v);
	const url = devUrl || `http://127.0.0.1:${httpPort}${NEST}?${q}`;
	const loadMs = await navigateReady(url);
	// past the intro: a few clicks on the upper board (no bar control lives there), then rest
	for (let i = 0; i < 3; i++) { await click(W / 2, H * 0.32); await sleep(1400); }
	await sleep(2500);
	const r = (await send('Runtime.evaluate', { expression: READ, returnByValue: true })).result?.value || { error: 'evaluate failed' };
	if (shotsDir) await shot(path.join(shotsDir, `${tag}_bar.png`), W * H);
	const res = { size: tag, ok: false, problems: [], captions: {}, buy: null, load_ms: loadMs };
	if (r.error) { res.problems.push(r.error); results.push(res); continue; }
	const portrait = H > W;
	const zone = r.texts.filter((t) => (t.y0 + t.y1) / 2 > H * (portrait ? 0.5 : 0.62) && t.y1 <= H + 2 && t.x1 >= 0 && t.x0 <= W);
	const min = minFor(tag);
	// the figure that belongs to a caption: a text with digits under it (or beside it on one line), the nearest one
	const cx = (o) => (o.x0 + o.x1) / 2, cy = (o) => (o.y0 + o.y1) / 2;
	const near = (cap) => zone
		.filter((o) => o !== cap && /\d/.test(o.text) && o.y0 > cap.y0 - 4 && o.y0 < cap.y1 + (cap.y1 - cap.y0) * 3 + 30
			&& (Math.abs(cx(o) - cx(cap)) < Math.max(cap.x1 - cap.x0, o.x1 - o.x0) * 0.75 + 12 || (Math.abs(cy(o) - cy(cap)) < (cap.y1 - cap.y0) && o.x0 >= cap.x1 - 2 && o.x0 - cap.x1 < 60)))
		.sort((a, b) => Math.hypot(cx(a) - cx(cap), cy(a) - cy(cap)) - Math.hypot(cx(b) - cx(cap), cy(b) - cy(cap)));
	for (const word of ['BALANCE', 'WIN', 'BET']) {
		const cap = zone.filter((t) => t.text.toUpperCase() === word).sort((a, b) => b.cap - a.cap)[0];
		if (!cap) { res.problems.push(`${word}: no caption on the bar at rest`); continue; }
		const fig = near(cap)[0];
		res.captions[word] = { caption: cap.cap, amount: fig?.cap ?? null, figure: fig?.text ?? null };
		if (cap.cap < min.caption) res.problems.push(`${word}: caption ${cap.cap} px < ${min.caption}`);
		if (!fig) res.problems.push(`${word}: no figure with its caption`);
		else if (fig.cap < min.amount) res.problems.push(`${word}: figure ${fig.cap} px < ${min.amount}`);
	}
	if (needBuy) {
		const buy = zone.concat(r.texts.filter((t) => (t.y0 + t.y1) / 2 > H * 0.4)).filter((t) => /\bBUY\b/i.test(t.text)).sort((a, b) => b.cap - a.cap)[0];
		res.buy = buy ? { text: buy.text, cap: buy.cap } : null;
		if (!buy) res.problems.push('no visible label saying BUY on the buy button');
		else if (buy.cap < min.buy) res.problems.push(`buy label ${buy.cap} px < ${min.buy}`);
	}
	res.ok = res.problems.length === 0;
	res.zone = zone;
	results.push(res);
	console.log(tag, res.ok ? 'PASS' : 'FAIL', JSON.stringify(res.captions), res.buy ? JSON.stringify(res.buy) : '', res.problems.join('; '));
}

let frontend_tree_sha256 = null;
if (!devUrl) {
	try {
		frontend_tree_sha256 = execFileSync('/Applications/anaconda3/bin/python3', ['-I', '-c', `import sys; from pathlib import Path; sys.path.insert(0, ${JSON.stringify(HERE)}); from phone_memory_probe import tree_hash; print(tree_hash(Path(${JSON.stringify(dir)})))`], { encoding: 'utf8' }).trim();
	} catch (e) { console.error('tree hash failed', e.message); }
}
const report = { tool: 'bar_audit.mjs', measured_at: new Date().toISOString(), frontend: dir, frontend_tree_sha256, need_buy: needBuy, fixed_wait: fixedWait, thresholds: MIN, ok: results.length > 0 && results.every((r) => r.ok), results, page_errors: errors.slice(0, 10) };
mkdirSync(path.dirname(outFile), { recursive: true });
writeFileSync(outFile, JSON.stringify(report, null, 1));
console.log(report.ok ? 'bar audit PASS' : 'bar audit FAIL', '->', outFile);
ws.close(); cleanup();
process.exit(report.ok ? 0 : 1);
