// Record a PUBLISHED front build playing a chosen real book, every screencast frame with its time
// (house-rules G9). Nothing in any app tree is touched: the build in upload/<Game>/frontend is served
// from a throwaway local server, and a script injected before the page loads answers the RGS calls
// (rgs_url=mock.local) in the page itself, the way the live RGS does: /wallet/play debits the bet,
// /wallet/end-round credits the win.
//
//   node record_clip.mjs --front upload/DragonTide/frontend --book run/book.json --out run \
//        [--book2 run/other.json] [--size 1280x720] [--secs 60] [--every 2] [--balance 1000] [--bet 1] \
//        [--steps "wait:10000,click,wait:3500,click,wait:3000,rec,wait:1500,space"]
//
// --steps (comma separated): wait:MS | click | click:X:Y | space | rec (start recording) | shot:NAME
// Books are served in order (--book, then --book2 ...), then the last one repeats.
// Output: <out>/f/00000.jpg ..., <out>/frames.json [[file, ms since rec], ...], <out>/run.json.
// Then: cut_clip.py <out> --overview, and cut_clip.py <out> --t0 .. --t1 .. --out .../clip.mp4.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, rmSync, statSync, writeFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const args = {};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i += 2) args[argv[i].replace(/^--/, '')] = argv[i + 1];
const front = path.resolve(args.front ?? '');
const out = path.resolve(args.out ?? '');
if (!existsSync(path.join(front, 'index.html')) || !args.out || !args.book) {
	console.error('usage: node record_clip.mjs --front upload/<Game>/frontend --book book.json --out dir [...]');
	process.exit(2);
}
const bookFiles = Object.keys(args).filter((k) => /^book\d*$/.test(k)).sort().map((k) => args[k]);
const books = bookFiles.map((f) => JSON.parse(readFileSync(f, 'utf8')));
const [VW, VH] = (args.size ?? '1280x720').split('x').map(Number);
const secs = Number(args.secs ?? 60);
const EVERY = Number(args.every ?? 2); // 2 = ~30 fps, ~200 MB per 30 s at 1280x720; delete run/f after cutting
const steps = (args.steps ?? 'wait:10000,click,wait:3500,click,wait:3000,rec,wait:1500,space').split(',');
mkdirSync(path.join(out, 'f'), { recursive: true });

// ---- static server for the published build ----
const MIME = {
	'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
	'.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
	'.webp': 'image/webp', '.avif': 'image/avif', '.svg': 'image/svg+xml', '.ico': 'image/x-icon',
	'.gif': 'image/gif', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav', '.m4a': 'audio/mp4',
	'.webm': 'video/webm', '.mp4': 'video/mp4', '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf',
	'.otf': 'font/otf', '.wasm': 'application/wasm', '.atlas': 'text/plain', '.skel': 'application/octet-stream',
	'.txt': 'text/plain', '.fnt': 'text/plain', '.xml': 'text/xml',
};
const server = createServer((req, res) => {
	let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	if (p.endsWith('/')) p += 'index.html';
	const file = path.join(front, p);
	if (!file.startsWith(front) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
	res.writeHead(200, { 'content-type': MIME[path.extname(file).toLowerCase()] ?? 'application/octet-stream' });
	res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}`;

// ---- the RGS, answered inside the page (no network, no CORS) ----
const preload = `(() => {
  const M = 1000000;
  const books = ${JSON.stringify(books.map((b) => ({ id: b.id, mode: b.mode, payoutMultiplier: b.payoutMultiplier, events: b.events })))};
  const costs = ${JSON.stringify(Object.fromEntries(books.map((b) => [String(b.mode).toLowerCase(), b.cost ?? 1])))};
  let index = 0, balance = ${Number(args.balance ?? 1000)}, lastPayout = 0;
  const currency = new URLSearchParams(location.search).get('currency') || 'USD';
  const bal = () => ({ amount: Math.round(balance * M), currency });
  const json = (body) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } });
  const realFetch = window.fetch.bind(window);
  window.fetch = async (input, init) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
    if (!url.includes('mock.local')) return realFetch(input, init);
    const body = init && init.body ? JSON.parse(String(init.body)) : {};
    if (url.endsWith('/wallet/authenticate')) return json({ balance: bal(), round: null, config: {
      minBet: 0.1 * M, maxBet: 100 * M, stepBet: 0.1 * M, defaultBetLevel: ${Number(args.bet ?? 1)} * M,
      betLevels: [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100].map((l) => l * M), betModes: {},
      jurisdiction: { socialCasino: false, disabledFullscreen: false, disabledTurbo: false, disabledSuperTurbo: false,
        disabledAutoplay: false, disabledSlamstop: false, disabledSpacebar: false, disabledBuyFeature: false,
        displayNetPosition: false, displayRTP: false, displaySessionTimer: false, minimumRoundDuration: 0 } } });
    if (url.endsWith('/wallet/play')) {
      const amount = (body.amount ?? M) / M;
      const mode = String(body.mode || 'base').toLowerCase();
      const book = books[Math.min(index, books.length - 1)]; index += 1;
      const ratio = book.payoutMultiplier / 100;
      // the RGS debits the bet times the mode's cost; the payout multiplier is on the base bet
      balance -= amount * (costs[mode] ?? 1); lastPayout = amount * ratio;
      console.log('[promoRgs] book id=' + book.id + ' payout=' + ratio + 'x played as ' + mode
        + (String(book.mode).toLowerCase() !== mode ? ' MODE MISMATCH: book is ' + book.mode + ' (use a book of the mode the clip plays)' : ''));
      return json({ balance: bal(), round: { betID: 1000 + index, amount: amount * M, payout: lastPayout * M,
        payoutMultiplier: ratio, active: lastPayout > 0, state: book.events, mode: body.mode || 'base', event: null } });
    }
    if (url.endsWith('/wallet/end-round')) { balance += lastPayout; lastPayout = 0; return json({ balance: bal() }); }
    if (url.endsWith('/wallet/balance')) return json({ balance: bal() });
    if (url.endsWith('/bet/event')) return json({ event: body.event ?? '' });
    return json({});
  };
})();`;

// ---- headless Chrome over CDP ----
const port = 9300 + Math.floor(Math.random() * 500);
const profile = path.join(tmpdir(), `promo-clip-${process.pid}-${Date.now()}`);
const chrome = spawn(CHROME, ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
	'--no-first-run', '--no-default-browser-check', `--window-size=${VW},${VH}`, '--hide-scrollbars',
	'--autoplay-policy=no-user-gesture-required', '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} try { server.close(); } catch {} };
process.on('exit', cleanup);

let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) {
	try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); }
}
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let nextId = 0;
const pending = new Map();
const problems = [];
const rgsLog = [];
const frames = [];
let rec = false, t0 = 0, sessionId;
const send = (method, params = {}, sid) => new Promise((resolve, reject) => {
	const id = ++nextId; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params, sessionId: sid }));
});
ws.addEventListener('message', (ev) => {
	const msg = JSON.parse(ev.data);
	if (msg.id && pending.has(msg.id)) { const { resolve, reject } = pending.get(msg.id); pending.delete(msg.id); msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result); return; }
	if (msg.method === 'Page.screencastFrame') {
		send('Page.screencastFrameAck', { sessionId: msg.params.sessionId }, sessionId).catch(() => {});
		if (!rec) return;
		const f = `f/${String(frames.length).padStart(5, '0')}.jpg`;
		writeFileSync(path.join(out, f), Buffer.from(msg.params.data, 'base64'));
		frames.push([f, Date.now() - t0]);
	} else if (msg.method === 'Runtime.exceptionThrown') {
		const d = msg.params.exceptionDetails; problems.push(`EXCEPTION ${(d.exception?.description ?? d.text ?? '').slice(0, 300)}`);
	} else if (msg.method === 'Runtime.consoleAPICalled') {
		const text = (msg.params.args || []).map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 300);
		if (text.startsWith('[promoRgs]')) rgsLog.push(text);
		else if (msg.params.type === 'error') problems.push(`ERROR ${text}`);
	} else if (msg.method === 'Network.loadingFailed') {
		problems.push(`LOADFAIL ${msg.params.errorText}`);
	}
});
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId } = await send('Target.attachToTarget', { targetId, flatten: true }));
for (const m of ['Page.enable', 'Runtime.enable', 'Network.enable']) await send(m, {}, sessionId);
await send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId).catch(() => {});
await send('Emulation.setDeviceMetricsOverride', { width: VW, height: VH, deviceScaleFactor: 1, mobile: false }, sessionId);
await send('Page.addScriptToEvaluateOnNewDocument', { source: preload }, sessionId);
const query = `rgs_url=mock.local&sessionID=promo&currency=USD&device=desktop&lang=en`;
await send('Page.navigate', { url: `${base}/?${query}` }, sessionId);

const mouse = (type, x, y) => send('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 }, sessionId);
const click = async (x, y) => { await mouse('mouseMoved', x, y); await mouse('mousePressed', x, y); await sleep(60); await mouse('mouseReleased', x, y); };
const key = (type) => send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', text: type === 'keyDown' ? ' ' : undefined, windowsVirtualKeyCode: 32, nativeVirtualKeyCode: 32 }, sessionId);
const shot = async (name) => { const { data } = await send('Page.captureScreenshot', { format: 'png' }, sessionId); writeFileSync(path.join(out, `${name}.png`), Buffer.from(data, 'base64')); };

for (const step of steps) {
	const [op, a1, a2] = step.trim().split(':');
	if (op === 'wait') await sleep(Number(a1));
	else if (op === 'click') await click(a1 ? Number(a1) : VW / 2, a2 ? Number(a2) : VH / 2);
	else if (op === 'space') { await key('keyDown'); await sleep(50); await key('keyUp'); }
	else if (op === 'shot') await shot(a1);
	else if (op === 'rec') {
		await send('Page.startScreencast', { format: 'jpeg', quality: 85, maxWidth: VW, maxHeight: VH, everyNthFrame: EVERY }, sessionId);
		rec = true; t0 = Date.now();
	} else throw new Error(`unknown step ${step}`);
}
if (!rec) { await send('Page.startScreencast', { format: 'jpeg', quality: 85, maxWidth: VW, maxHeight: VH, everyNthFrame: EVERY }, sessionId); rec = true; t0 = Date.now(); }
while (Date.now() - t0 < secs * 1000) await sleep(500);
rec = false;
await send('Page.stopScreencast', {}, sessionId).catch(() => {});
writeFileSync(path.join(out, 'frames.json'), JSON.stringify(frames));
const dur = (frames.at(-1)?.[1] ?? 1) / 1000;
const mismatch = rgsLog.some((l) => l.includes('MODE MISMATCH'));
if (mismatch) problems.push('MODE MISMATCH: the served book is from another mode than the one played; balance and flow would not match the live game');
const info = { front, books: books.map((b) => ({ game: b.game, mode: b.mode, id: b.id, payout: b.payoutMultiplier / 100 })), size: `${VW}x${VH}`, steps, frames: frames.length, fps: +(frames.length / dur).toFixed(1), rgsLog, problems: [...new Set(problems)].slice(0, 20) };
writeFileSync(path.join(out, 'run.json'), JSON.stringify(info, null, 1));
console.log(JSON.stringify(info, null, 1));
cleanup();
process.exit(0);
