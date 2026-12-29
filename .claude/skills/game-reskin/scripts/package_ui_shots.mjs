// Screenshot the PACKAGED front end the way the platform serves it: under a deep sub-path, in an isolated
// headless Chrome, and list every request the package could not answer (house-rules D9, preflight B15).
//
// Why: a relative asset URL can resolve inside the package on localhost (the browser clamps "../" at the
// site root) and still point above the package on the platform, which serves every game several folders
// deep. Tunnel Teller front v10-v13 shipped every HTML panel without its painted frame that way
// (Modals.svelte, "../../../assets" from a bundle two folders down) and nobody saw it until Stone did
// (2026-12-06, 「這太鳥了 你根本沒檢查到 以後檢查都要看這些啊」).
//
//   node package_ui_shots.mjs --dir <upload/<Game>/frontend> --stub <dist/<game>-playtest> --out <dir>
//        [--steps <design/ui_shots.json>] [--sizes 1000x452,1440x900,390x844] [--lang en]
//
// --dir    the staged front end (what gets uploaded); never the dev server
// --stub   a playtest shell whose stub.js / stub-data.js answer the RGS (copied next to index.html)
// --steps  per-size ("1000x452") or per-orientation clicks after load: {"landscape":[{"name":"buy","click":[0.08,0.9],"wait":1500}], "portrait":[...]}
//          click = fractions of the viewport; {"key":"Escape"} presses a key; "name" takes a screenshot after the wait.
//          {"eval":"<expr>"} keeps a measurement in report.json; with "expect": true the expression must return an
//          object whose `ok` is not false, or the run fails (12-07 Hairpin Heat: at 1440x900 all four BUY pills sat
//          under the buy window's scroll cue; the step now measures every pill against the cue).
// Writes <out>/<size>_<name>.png for "intro" (loaded, before continuing) and every named step, plus report.json.
// Exit 1 when a request failed, a page error was thrown or an expectation failed.
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

// Rosetta (2026-12-15): /Applications/anaconda3/bin/python3 is x86_64; a node it launches runs as x64 and the Chrome that node
// starts is translated too — the game cannot draw in time and every size fails with a black page. Say so instead of failing falsely.
if (process.platform === 'darwin' && process.arch === 'x64') { try { if (execFileSync('sysctl', ['-in', 'sysctl.proc_translated'], { encoding: 'utf8' }).trim() === '1') console.log('WARNING: node runs under Rosetta (x64), so headless Chrome is translated and too slow: these results are not valid. Launch as `arch -arm64 node ...` (tooling-pitfalls).'); } catch {} }
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const dir = path.resolve(arg('dir', ''));
const stubDir = arg('stub') ? path.resolve(arg('stub')) : null;
const out = path.resolve(arg('out', 'package-ui-shots'));
const sizes = arg('sizes', '1000x452,1440x900,390x844').split(',').map((s) => s.split('x').map(Number));
const steps = arg('steps') ? JSON.parse(readFileSync(arg('steps'), 'utf8')) : {};
const lang = arg('lang', 'en');
// Load wait (2026-12-14, Stone「整體要加速、品質要不變」): wait until the page has loaded and no request has been in
// flight for QUIET ms, then SETTLE ms more for the opening card's entrance; never longer than --load-wait (the old
// fixed 14 s). --fixed-wait sleeps the full --load-wait as before. report.json keeps each size's load_ms.
const loadWait = Number(arg('load-wait', '14000'));
const fixedWait = process.argv.includes('--fixed-wait');
const QUIET = 1500, SETTLE = Number(arg('settle', '3000'));
// --url <page>: shoot a running dev server instead (iteration only; acceptance is always the package under --dir)
const devUrl = arg('url');
if (!devUrl && !existsSync(path.join(dir, 'index.html'))) { console.error('no index.html in --dir', dir); process.exit(2); }
mkdirSync(out, { recursive: true });

// the package plus the stub shell, in a scratch copy (the upload folder itself is never touched)
const root = mkdtempSync(path.join(tmpdir(), 'pkg-ui-'));
const NEST = '/games/studio/game-slug/1/'; // as deep as the platform's own URLs
const site = path.join(root, NEST);
if (!devUrl) cpSync(dir, site, { recursive: true });
if (stubDir && !devUrl) {
	for (const f of ['stub.js', 'stub-data.js']) if (existsSync(path.join(stubDir, f))) cpSync(path.join(stubDir, f), path.join(site, f));
	const html = readFileSync(path.join(site, 'index.html'), 'utf8');
	if (!html.includes('stub.js')) writeFileSync(path.join(site, 'index.html'), html.replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script>'));
}

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.atlas': 'text/plain', '.skel': 'application/octet-stream' };
const missing = new Set();
const server = createServer((req, res) => {
	const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	const file = path.join(root, url.endsWith('/') ? url + 'index.html' : url);
	const inside = file.startsWith(site);
	if (!inside || !existsSync(file) || !statSync(file).isFile()) {
		if (!url.endsWith('favicon.ico')) missing.add(url + (inside ? '' : '   ← outside the package (relative path climbs too far)'));
		res.writeHead(404); res.end(); return;
	}
	res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
	res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const httpPort = server.address().port;

// --remote-debugging-port=0: Chrome picks a free port and writes it to DevToolsActivePort (2026-12-14 hardening: a random
// port in a fixed range could land on another session's headless Chrome; not observed — the failures that day were Rosetta).
const profile = path.join(root, 'profile');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--mute-audio', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { server.close(); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
let info; for (let i = 0; i < 150 && !info; i++) { try { const port = readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim(); info = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
if (!info) { console.error('headless Chrome did not start (no DevToolsActivePort after 30 s)'); cleanup(); process.exit(3); }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid; const pending = new Map(), errors = [];
const inflight = new Set(); let lastNet = Date.now(), loaded = false;
ws.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(Error(JSON.stringify(m.error))) : p.res(m.result); return; }
	// blob: / data: (web workers, inlined assets) never report loadingFinished in headless Chrome: not network
	if (m.method === 'Network.requestWillBeSent') { if (!/^(blob|data):/.test(m.params.request?.url || '')) { inflight.add(m.params.requestId); lastNet = Date.now(); } }
	else if (m.method === 'Network.loadingFinished' || m.method === 'Network.loadingFailed') { inflight.delete(m.params.requestId); lastNet = Date.now(); }
	else if (m.method === 'Page.loadEventFired') loaded = true;
	if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
	else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300));
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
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
const shot = async (name) => { const r = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(path.join(out, name), Buffer.from(r.data, 'base64')); };
const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };
const KEYS = { Escape: 27, Enter: 13, Space: 32 };
const key = async (k) => { for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: k === 'Space' ? ' ' : k, code: k, windowsVirtualKeyCode: KEYS[k] || 0 }); };
const shots = [];
const measures = [];
const failed = [];
const load_ms = {};
for (const [W, H] of sizes) {
	await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: W < 600 });
	const url = devUrl || `http://127.0.0.1:${httpPort}${NEST}?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=${lang}`;
	const tag = `${W}x${H}`;
	load_ms[tag] = await navigateReady(url);
	await shot(`${tag}_intro.png`); shots.push(`${tag}_intro.png`);
	for (const s of steps[`${W}x${H}`] || steps[H > W ? 'portrait' : 'landscape'] || []) {
		if (s.click) await click(s.click[0] * W, s.click[1] * H);
		if (s.key) await key(s.key);
		await sleep(s.wait ?? 1500);
		// {"eval": "<expression>"}: a measurement in the page (e.g. a panel's scrollHeight vs clientHeight), kept in report.json
		if (s.eval) {
			const r = await send('Runtime.evaluate', { expression: s.eval, returnByValue: true });
			const value = r.result?.value ?? r.exceptionDetails?.text;
			measures.push({ size: `${W}x${H}`, name: s.name || s.eval.slice(0, 40), value });
			// an expectation: a thrown expression, no answer, or ok === false all fail the run
			if (s.expect && (r.exceptionDetails || value == null || value.ok === false)) failed.push({ size: `${W}x${H}`, name: s.name || s.eval.slice(0, 40), value });
		}
		if (s.name) { await shot(`${tag}_${s.name}.png`); shots.push(`${tag}_${s.name}.png`); }
	}
}
const report = { served: NEST, missing: [...missing].sort(), errors, failed, shots, measures, load_ms, fixed_wait: fixedWait };
for (const m of measures) console.log('measure', m.size, m.name, JSON.stringify(m.value));
writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 1));
console.log(`shots: ${shots.length} in ${out}`);
console.log(`requests the package could not answer: ${report.missing.length}`);
for (const m of report.missing.slice(0, 30)) console.log('  ' + m);
console.log(`page errors: ${errors.length}`);
for (const e of errors.slice(0, 8)) console.log('  ' + e);
console.log(`expectations failed: ${failed.length}`);
for (const f of failed) console.log(`  ${f.size} ${f.name} ${JSON.stringify(f.value)}`);
ws.close(); cleanup();
process.exit(report.missing.length || errors.length || failed.length ? 1 : 0);
