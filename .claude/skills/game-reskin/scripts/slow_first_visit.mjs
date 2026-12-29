// 慢線路第一次開遊戲（house-rules A35）：開場卡一說可以點就點，看後面是不是黑的；也測線路中途斷掉再恢復。
//   arch -arm64 node slow_first_visit.mjs --dir <dist/<game>-playtest> --out <截圖資料夾> [--mbps 1.6] [--dead 4,28] [--size 320x568] [--cta .wa-cta,.hm-cta,.swan-cta] [--tap 0.5,0.905] [--then '.pick .start|...']
// --dead 4,28＝第一張圖之後 4 秒斷線 28 秒：要看到錯誤訊息在最上層，恢復後自己收掉、繼續載入。
// --then＝進去以後還要點的東西（選擇器，用 | 分開）：每點一個拍 1 秒、3 秒、7 秒後三張（Rap Sheet 選囚犯的 START）。
//   A>>B＝點 A 後 0.25 秒就點 B：玩家手快時，A 才開始載的東西來不及（'.card.digger>>.start'，v36 在平台上才看到盤面旁空著）。
// 只有 /assets/sprites、/assets/cast*、/assets/audio 走慢線路（MB/s），假伺服器的牌本不算。結束碼 1＝點完看到黑畫面或畫面上有圖還沒來，2＝時間內沒載完。
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const dir = path.resolve(arg('dir', '')), out = path.resolve(arg('out', 'slow-visit')), mbps = Number(arg('mbps', 1.6));
const [deadAt, deadFor] = arg('dead', '0,0').split(',').map(Number), [W, H] = arg('size', '320x568').split('x').map(Number), [tx, ty] = arg('tap', '0.5,0.905').split(',').map(Number), cta = arg('cta', '.wa-cta,.hm-cta,.swan-cta');
if (!existsSync(path.join(dir, 'stub.js'))) { console.error('no stub.js in', dir); process.exit(2); }
mkdirSync(out, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.woff2': 'font/woff2' };
let free = 0, first = 0;
const server = createServer((q, r) => {
	const u = decodeURIComponent(new URL(q.url, 'http://x').pathname), f = path.join(dir, u.replace(/\/$/, '/index.html'));
	if (!f.startsWith(dir) || !existsSync(f) || !statSync(f).isFile()) { r.writeHead(404); return r.end(); }
	const body = readFileSync(f), head = () => r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'content-length': body.length, 'cache-control': 'public, max-age=600' }), send = () => { head(); r.end(body); };
	if (!/\/assets\/(sprites|cast|audio)/.test(u)) return send();
	first ||= Date.now(); const took = body.length / (mbps * 1e3); free = Math.max(free, Date.now()) + took;
	const from = first + deadAt * 1e3, to = from + deadFor * 1e3; if (deadFor && free > from && free < to) free = to + took;
	if (body.length < 3e5) return setTimeout(send, free - Date.now());
	// 大檔分十段送，像真的線路：畫面上的百分比才會走
	const start = free - took, bit = Math.ceil(body.length / 10); let k = 0;
	const next = () => { if (!k) head(); r.write(body.subarray(k * bit, (k + 1) * bit)); if (++k * bit >= body.length) return r.end(); setTimeout(next, start + (took * (k + 1)) / 10 - Date.now()); };
	setTimeout(next, start + took / 10 - Date.now());
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = 9700 + Math.floor(Math.random() * 90), profile = mkdtempSync(path.join(tmpdir(), 'slow-visit-'));
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--mute-audio', `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
const end = async (code) => { chrome.kill('SIGKILL'); server.close(); await sleep(300); rmSync(profile, { recursive: true, force: true }); process.exit(code); };
setTimeout(() => { console.log('time is up'); end(2); }, 110_000);
let list; for (let i = 0; i < 80 && !list; i++) { try { list = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
const coming = new Map(); let n = 0; const waiting = new Map(); ws.addEventListener('message', (e) => { const m = JSON.parse(e.data), id = m.params?.requestId; waiting.get(m.id)?.(m);
	if (m.method === 'Network.requestWillBeSent' && m.params.type === 'Image') coming.set(id, m.params.request.url.split('/').pop()); else if (/Network.loading(Finished|Failed)/.test(m.method)) coming.delete(id); });
const send = (method, params = {}) => new Promise((r) => { waiting.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })); });
const js = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true })).result?.result?.value;
const shot = async (name) => { const b = Buffer.from((await send('Page.captureScreenshot', { format: 'jpeg', quality: 60 })).result.data, 'base64'); writeFileSync(path.join(out, `${name}.jpg`), b); return b.length; };
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
const T0 = Date.now(), t = () => ((Date.now() - T0) / 1000).toFixed(1); const flat = await shot('blank');
await send('Network.enable'); await send('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en` });
const LOOK = `(() => { const words = (document.querySelector(${JSON.stringify(cta)})?.textContent ?? '').trim(); const all = [...document.querySelectorAll('span')].filter((x) => /something went wrong/.test(x.textContent)); if (!all.length) return words;
	const top = (e) => { const b = e.getBoundingClientRect(), h = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return h && (h.contains(e) || e.contains(h)); }; return words + ' | NOTICE ' + (all.some(top) ? 'on top' : 'covered'); })()`;
for (let last = ''; ;) {
	await sleep(400); const words = (await js(LOOK)) ?? '';
	if (words !== last) { console.log(t(), 'card:', words || '(none)'); if (/NOTICE/.test(words)) await shot('notice'); last = words; }
	if (/TAP|CONTINUE/.test(words) && !/LOADING|NOTICE/.test(words)) break;
}
await sleep(300); for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x: W * tx, y: H * ty, button: 'left', clickCount: 1 });
// 點完 1.2 秒還在路上的圖：<img> 和 CSS 背景都算（選角畫面的人物、按鈕底圖就是這種，排在一點就開始載的音效後面）
await sleep(1200); const size = await shot('after-tap'), black = size < flat * 1.6, late = [...coming.values()].join(', ');
console.log(t(), late ? `FAIL: pictures not there yet: ${late}` : 'every picture on screen is there'); await sleep(2500); await shot('after-tap-later');
console.log(t(), black ? 'FAIL: black behind the card' : 'OK: the game is there', `(${size} bytes, blank page ${flat}) — look at after-tap.jpg too`);
let step = 0; for (const what of arg('then', '').split('|').filter(Boolean)) {
	step++; for (const one of what.split('>>')) {
		const at = await js(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(one)})].map((e) => e.getBoundingClientRect()).find((r) => r.width && r.bottom > 0 && r.top < innerHeight); return b ? [b.x + b.width / 2, b.y + b.height / 2] : null; })()`);
		if (!at) { console.log(t(), 'not on screen:', one); continue; }
		for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x: at[0], y: at[1], button: 'left', clickCount: 1 });
		await sleep(250);
	}
	await sleep(1000); await shot(`then-${step}-soon`); console.log(t(), 'tapped', what); await sleep(2000); await shot(`then-${step}-mid`); await sleep(3500); await shot(`then-${step}-later`);
}
await end(black || late ? 1 : 0);
