// 長按空白鍵實機測試（house-rules A30／B21）：在打包版（假伺服器、自己開的無頭 Chrome）按鍵，數真的送出幾次 /wallet/play。
//   arch -arm64 node held_space.mjs --dir <upload/<Game>/frontend> --stub <dist/<game>-playtest> --out <截圖資料夾> [--only menu,round,tap]
// 必跑 menu（選單開著長按）、round（回合中開選單再長按）、auto（自動轉面板開著按一下，要 0 局，A33）、tap、hold、buy、connect（登入失敗時錯誤訊息要在最上層，[274]）；其他：refused region noturbo exact ended bare silent。
// 找不到按鈕時給位置：--menu x,y --auto x,y（像素比例 0–1）；選角畫面 --pick x,y；有加注的款 --ante ANTE。一次只跑一款（8 GB）。
// 結果寫 <out>/held-space.json；有 FAIL 時結束碼 1。只按一下測不出這個錯，一定要送鍵盤重複（autoRepeat）。
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { createReadStream, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const dir = path.resolve(arg('dir', '')), stub = path.resolve(arg('stub', '')), out = path.resolve(arg('out', 'held-space'));
const only = arg('only', '').split(',').filter(Boolean);
const [W, H] = arg('size', '1000x452').split('x').map(Number);
const at = (s) => (s ? s.split(',').map(Number) : null);
const menuAt = at(arg('menu')), autoAt = at(arg('auto')), pickAt = at(arg('pick'));
const introClicks = Number(arg('intro', '3')), ante = arg('ante', '');
if (!existsSync(path.join(dir, 'index.html')) || !existsSync(path.join(stub, 'stub.js'))) { console.error('missing index.html or stub.js', dir, stub); process.exit(2); }
mkdirSync(out, { recursive: true });

const NEST = '/games/studio/game-slug/1/';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.atlas': 'text/plain' };
// wraps the stub's fetch: logs each play, serves a short book, bends the answers a scenario asks for (window.__want)
const PROBE = `(() => {
	const D = window.__STUB_DATA__, inner = window.fetch, want = window.__want = JSON.parse(sessionStorage.getItem('want') || '{}');
	window.__plays = []; const short = {};
	for (const [mode, m] of Object.entries(D)) if (m && m.books) short[mode] = Object.entries(m.books).map(([id, b]) => [Number(id), Number(b.payoutMultiplier), b.events.length]).sort((a, b) => (m.cost > 20 ? a[2] - b[2] : (a[1] > 0) - (b[1] > 0) || a[2] - b[2]))[0][0];
	const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
	window.fetch = async (input, init) => {
		const p = (typeof input === 'string' ? input : input?.url || '').replace(/^https?:\\/\\/[^/]+/, '').split('?')[0];
		if (p === '/wallet/authenticate') {
			if (want.silent) return new Promise(() => {});
			if (want.broken) throw new TypeError('Failed to fetch');
			const b = await (await inner(input, init)).json();
			if (want.jurisdiction) Object.assign(b.config.jurisdiction, want.jurisdiction);
			if (want.bare) delete b.config.jurisdiction;
			if (want.ended) b.round = want.ended;
			if (want.stake) { b.config.betLevels = [want.stake, ...b.config.betLevels].sort((x, y) => x - y); b.config.defaultBetLevel = want.stake; }
			if (want.balance) { window.__stub.setBalance(want.balance / 1e6); b.balance.amount = want.balance; }
			return json(b);
		}
		if (p === '/wallet/play') {
			const body = JSON.parse(init?.body || '{}'), mode = String(body.mode || 'BASE').toUpperCase();
			window.__plays.push({ t: Math.round(performance.now()), mode, amount: body.amount });
			if (want.refuse) { want.refuse = false; return json({ error: 'ERR_IPB', message: 'refused by the test' }, 400); }
			window.__stub.force(short[mode] ?? short.BASE);
		}
		if (p === '/wallet/balance') return json({ balance: { amount: window.__balance ?? 1e9, currency: 'USD' } });
		const res = await inner(input, init); if (p.startsWith('/wallet/')) res.clone().json().then((b) => { if (b?.balance?.amount !== undefined) window.__balance = b.balance.amount; }).catch(() => {});
		return res;
	};
})();`;
const server = createServer((req, res) => {
	const name = decodeURIComponent(new URL(req.url, 'http://x').pathname).slice(NEST.length);
	if (name === 'probe.js') { res.writeHead(200, { 'content-type': 'text/javascript' }); res.end(PROBE); return; }
	const file = ['stub.js', 'stub-data.js'].includes(name) ? path.join(stub, name) : path.join(dir, name || 'index.html');
	if ((!file.startsWith(dir) && !file.startsWith(stub)) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
	res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
	if (!name || name === 'index.html') res.end(readFileSync(file, 'utf8').replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script><script src="./probe.js"></script>'));
	else createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const page = `http://127.0.0.1:${server.address().port}${NEST}?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en`;

const root = mkdtempSync(path.join(tmpdir(), 'held-space-'));
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', '--remote-debugging-port=0', `--user-data-dir=${root}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { server.close(); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} });
for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => process.exit(130));
setTimeout(() => { console.error('overall timeout'); process.exit(3); }, Number(arg('timeout', '900')) * 1000);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let info; for (let i = 0; i < 150 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${readFileSync(path.join(root, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim()}/json/version`)).json(); } catch { await sleep(200); } }
if (!info) { console.error('headless Chrome did not start'); process.exit(3); }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid, errors = []; const pending = new Map();
ws.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(Error(JSON.stringify(m.error))) : p.res(m.result); return; }
	if (m.method === 'Runtime.exceptionThrown') errors.push(String(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId: sid } = await send('Target.attachToTarget', { targetId, flatten: true }));
await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send('Page.addScriptToEvaluateOnNewDocument', { source: `globalThis.__PIXI_APP_INIT__ = (app) => { (globalThis.__apps ||= []).push(app); };
globalThis.__walk = (visit) => { const app = (globalThis.__apps || []).slice().sort((a, b) => (b.renderer?.screen?.width || 0) - (a.renderer?.screen?.width || 0))[0]; if (!app) return;
	const c = (app.canvas || app.view).getBoundingClientRect(), kx = c.width / app.renderer.screen.width, ky = c.height / app.renderer.screen.height;
	const go = (n, a) => { if (!n || n.visible === false || n.renderable === false) return; a *= n.alpha ?? 1; if (a < 0.05) return; visit(n, () => { const b = n.getBounds(); return [c.left + (b.x + b.width / 2) * kx, c.top + (b.y + b.height / 2) * ky]; }); for (const k of n.children || []) go(k, a); }; go(app.stage, 1); };
globalThis.__label = (name) => { let hit = null; __walk((n, mid) => { if (!hit && n.label === name) hit = mid(); }); return hit; };
globalThis.__texts = () => { const t = []; __walk((n) => { if (typeof n.text === 'string' && n.text.trim()) t.push(n.text.trim()); }); return t; };
globalThis.__shown = (el) => { const r = el.getBoundingClientRect(); return r.width > 4 && r.height > 4 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight && (!el.checkVisibility || el.checkVisibility({ opacityProperty: true, visibilityProperty: true })); };
globalThis.__mid = (b) => { if (!b) return null; b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, off: !!b.disabled, text: b.textContent.trim().slice(0, 40) }; };` });
const js = async (expression) => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description ?? 'evaluate failed'); return r.result.value; };
const shot = async (name) => { try { writeFileSync(path.join(out, `${name}.jpg`), Buffer.from((await send('Page.captureScreenshot', { format: 'jpeg', quality: 80 })).data, 'base64')); } catch {} };
const click = async (x, y) => { await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y }); for (const type of ['mousePressed', 'mouseReleased']) { await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); await sleep(30); } };
const KEYS = { Space: [' ', 'Space', 32], Escape: ['Escape', 'Escape', 27], B: ['B', 'KeyB', 66] };
const key = (type, name, extra = {}) => { const [k, code, vk] = KEYS[name]; return send('Input.dispatchKeyEvent', { type, key: k, code, windowsVirtualKeyCode: vk, ...extra }); };
const press = async (name, modifiers = 0) => { await key('keyDown', name, { modifiers }); await sleep(60); await key('keyUp', name, { modifiers }); };
/** Space held the way a keyboard holds it: one keydown, autoRepeat keydowns every 33 ms, keyup */
const hold = async (ms, half) => {
	await key('keyDown', 'Space'); const start = Date.now(); let done = false;
	while (Date.now() - start < ms) { await sleep(33); await key('keyDown', 'Space', { autoRepeat: true }); if (half && !done && Date.now() - start > ms / 2) { done = true; await half(); } }
	await key('keyUp', 'Space');
};
const plays = () => js('window.__plays'), count = async () => (await plays()).length;
const rest = async (ms = Number(arg('rest', '4500'))) => { let n = await count(), t = Date.now(); while (Date.now() - t < ms) { await sleep(250); const now = await count(); if (now !== n) { n = now; t = Date.now(); } } return n; };
const until = async (test, ms, what) => { const end = Date.now() + ms; while (Date.now() < end) { if (await test()) return true; await sleep(200); } throw Error(`waited ${ms / 1000} s for ${what}`); };
const SHOWN = `[...document.querySelectorAll('button')].filter(__shown)`;
// also what has to be scrolled to inside the buy menu
const THERE = `((all) => { const up = all.filter((e) => e.closest('.pop-up-wrap')); return up.length ? up : all; })([...document.querySelectorAll('button')].filter((e) => e.getBoundingClientRect().width > 4 && (!e.checkVisibility || e.checkVisibility({ opacityProperty: true, visibilityProperty: true }))))`;
const dialogs = () => js(`${SHOWN}.map((b) => b.textContent.trim().slice(0, 30))`);
const CONFIRM = `__mid(${THERE}.find((b) => /^confirm|confirm-button/i.test(b.textContent.trim()) || /confirm/i.test(b.getAttribute('data-test') || '')))`;
const BUYS = `${THERE}.filter((b) => /\\b(BUY|PLAY)\\b/i.test(b.textContent))`;
const open = async (want = {}, board = true) => {
	errors = []; await send('Page.navigate', { url: page }); await sleep(400);
	await js(`sessionStorage.setItem('want', ${JSON.stringify(JSON.stringify(want))})`); await send('Page.navigate', { url: page });
	if (!board) return;
	await until(() => js('!!(globalThis.__apps || []).length').catch(() => false), 40_000, 'the pixi app'); await sleep(Number(arg('settle', '3500')));
	for (let i = 0; i < introClicks; i++) { await click(W / 2, H * 0.32); await sleep(1000); }
	if (pickAt && (await js(`/choose your inmate/i.test(__texts().join(' ') + ' ' + document.body.innerText)`))) { await click(pickAt[0] * W, pickAt[1] * H); await sleep(2500); }
	await sleep(1200); if (await count()) throw Error('a round started while the intro was being closed');
};
const openPanel = async (label, spot) => {
	const p = (await js(`__label(${JSON.stringify(label)})`)) || (spot && [spot[0] * W, spot[1] * H]); if (!p) throw Error(`no ${label} label on the bar: give its place`);
	const before = new Set(await js('__texts()')); await click(...p); await sleep(700);
	const fresh = (await js('__texts()')).filter((t) => !before.has(t)); if (!fresh.length) { await shot('not-open'); throw Error(`${label}: nothing opened`); } return fresh;
};
const isOpen = async (fresh) => { const now = new Set(await js('__texts()')); return fresh.filter((t) => now.has(t)).length >= Math.ceil(fresh.length / 2); };
const is = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) throw Error(`${what}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`); };
const buy = async (index = 0) => {
	await press('B', 8); await sleep(1500); const b = await js(`__mid(${BUYS}[${index}])`); if (!b || b.off) { await shot('no-buy'); throw Error(`no usable BUY button after Shift+B: ${JSON.stringify(await dialogs())}`); }
	await click(b.x, b.y); await sleep(1200); const c = await js(CONFIRM); if (!c) { await shot('no-confirm'); throw Error(`no CONFIRM button: ${JSON.stringify(await dialogs())}`); } await click(c.x, c.y);
};
const turnOn = async () => {
	await press('B', 8); await sleep(1500);
	const b = await js(`__mid(${THERE}.find((b) => /^(turn on|activate|on|off|enable)/i.test(b.textContent.trim()) || b.getAttribute('role') === 'switch' || b.hasAttribute('aria-pressed')))`); if (!b) { await shot('no-ante'); throw Error(`no switch in the buy menu: ${JSON.stringify(await js(`${THERE}.map((b) => b.textContent.trim())`))}`); }
	await click(b.x, b.y); await sleep(1200); const c = await js(CONFIRM); if (c) { await click(c.x, c.y); await sleep(900); }
	if ((await dialogs()).length) { await press('Escape'); await sleep(700); }
};
const before = async () => { if (ante) await turnOn(); await press('Space'); await rest(); const p = (await plays()).at(-1); if (!p) throw Error('no round'); if (ante) is('the switched-on mode', p.mode, ante); return p; };
/** press Space every 1.6 s until another round starts: goes through whatever cards the feature shows */
const nextRound = async (from, ms = 240_000) => { const end = Date.now() + ms; while (Date.now() < end) { const all = await plays(); if (all.length > from) return all[from]; await press('Space'); await sleep(1600); } await shot('stuck'); throw Error('no further round'); };
let gapHeld = null;
const gapOf = (p) => Math.round((p.at(-1).t - p[0].t) / (p.length - 1));

const NOTICE = `/ERR_|went wrong|insufficient|funds|balance to|not enough/i.test([...document.querySelectorAll('body *')].filter((e) => !e.children.length && __shown(e)).map((e) => e.textContent).join(' '))`;

// is the connection notice what the player sees, or does something lie on it? 'none' / 'covered' / 'on top'
const TOP = `(() => { const said = [...document.querySelectorAll('body *')].filter((e) => !e.children.length && /went wrong|connection|network|failed|try again|reload|no answer/i.test(e.textContent) && __shown(e)); if (!said.length) return 'none'; return said.some((e) => { const b = e.getBoundingClientRect(), hit = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return hit && (hit === e || e.contains(hit) || hit.contains(e)) && !(hit === document.body || hit === document.documentElement); }) ? 'on top' : 'covered'; })()`;

const SCENARIOS = {
	menu: async () => { await open(); await shot('board'); const fresh = await openPanel('bar:menu', menuAt); await shot('menu'); await hold(2600, async () => { if (await isOpen(fresh)) await click(W / 2, H * 0.12); }); await sleep(1500); if (await isOpen(fresh)) throw Error('the menu is still open: this run did not reach the bug'); is('plays', await count(), 0); },
	round: async () => { await open(); await press('Space'); await until(async () => (await count()) > 0, 4000, 'the round'); await openPanel('bar:menu', menuAt); await hold(6000); await sleep(800); await shot('round'); is('rounds behind the menu', (await count()) - 1, 0); },
	auto: async () => { await open(); await openPanel('bar:auto', autoAt); await shot('auto'); await press('Space'); await sleep(9000); is('rounds after one Space press with the autoplay panel open', await count(), 0); },
	tap: async () => { await open(); await press('Space'); await rest(); is('plays', await count(), 1); await press('Space'); await rest(); is('plays after the second press', await count(), 2); },
	hold: async () => { await open(); await hold(9000); const p = await plays(); if (p.length < 2) { await shot('hold'); throw Error(`${p.length} rounds in 9 s of holding`); } const late = (await rest()) - p.length; if (late > 1) throw Error(`${late} more rounds after letting go`); gapHeld = gapOf(p); return `${p.length} rounds, ${gapHeld} ms apart`; },
	buy: async () => { await open(); const back = await before(), n = await count(); await buy(); await until(async () => (await count()) > n, 8000, 'the purchase'); const bought = (await plays())[n]; if (bought.mode === back.mode) throw Error(`the purchase was sent as ${bought.mode}`); await shot('buy'); const next = await nextRound(n + 1); await shot('after-buy'); is(`mode after ${bought.mode}`, next.mode, back.mode); is('stake', next.amount, back.amount); return `${back.mode} -> ${bought.mode} -> ${next.mode}`; },
	refused: async () => { await open(); const back = await before(), n = await count(); await js('window.__want.refuse = true, 1'); await buy(); await until(async () => (await count()) > n, 8000, 'the purchase'); const t0 = Date.now(); const notice = () => js(NOTICE); await until(notice, 15_000, 'the notice'); const waited = ((Date.now() - t0) / 1000).toFixed(1); await sleep(600); await shot('refused'); await press('Escape'); await sleep(700); await click(W * 0.03, H * 0.06); await sleep(1500); await shot('refused-closed'); if (await notice()) return `INFO notice after ${waited} s; it does not close (server-error box, reload only)`; is('mode after the refusal', (await nextRound(n + 1, 20_000)).mode, back.mode); return `notice after ${waited} s, next round ${back.mode}`; },
	region: async () => { await open({ jurisdiction: { disabledBuyFeature: true, disabledSpacebar: true } }); await press('B', 8); await sleep(1200); await shot('region'); is('buttons after Shift+B', (await dialogs()).filter((t) => /buy/i.test(t)), []); await press('Escape'); await sleep(500); await press('Space'); await sleep(1500); await hold(2500); await sleep(1500); is('plays with the spacebar off', await count(), 0); },
	noturbo: async () => { await open({ jurisdiction: { disabledTurbo: true } }); await hold(14_000); const p = await plays(); if (p.length < 2) throw Error(`${p.length} rounds in 14 s of holding`); const gap = gapOf(p); if (gapHeld && gap < gapHeld * 1.05) throw Error(`rounds ${gap} ms apart, as fast as with turbo (${gapHeld})`); return `rounds ${gap} ms apart (turbo hold: ${gapHeld ?? 'not measured'})`; },
	exact: async () => {
		await open(); const costs = await js(`Object.values(window.__STUB_DATA__).filter((m) => m && m.cost > 20).map((m) => m.cost).sort((a, b) => a - b)`); let hit = null;
		for (const c of costs) for (const s of [1.1, 1.2, 1.3, 1.4, 1.6, 1.7, 2.2, 2.3, 2.6, 3.3, 0.3, 0.6, 0.7, 4.1, 4.6, 5.1, 8.2]) if (!hit && s * c > Math.round(s * c * 1e6) / 1e6) hit = [s, c];
		if (!hit) return `INFO no stake shows a float error with these prices (${costs})`;
		const [s, c] = hit, balance = Math.round(s * c * 1e6); await open({ stake: Math.round(s * 1e6), balance }); await press('B', 8); await sleep(1500); await shot('exact');
		const usable = await js(`${BUYS}.map((b) => !b.disabled)`); await press('Escape'); await sleep(700); if (!usable.some(Boolean)) throw Error(`stake ${s} x ${c}, balance ${balance / 1e6}: every BUY is off`);
		await buy(usable.lastIndexOf(true)); await until(async () => (await count()) > 0, 6000, `the purchase of ${s} x ${c} with exactly that balance`); const p = (await plays())[0]; if (!Number.isInteger(p.amount)) throw Error(`amount ${p.amount} is not whole`); return `${s} x ${c}, sent ${p.mode} ${p.amount}`;
	},
	ended: async () => { await open(); const mode = await js(`Object.entries(window.__STUB_DATA__).find(([, m]) => m && m.cost > 20)?.[0]`); await open({ ended: { roundID: 1, amount: 5_000_000, payout: 0, payoutMultiplier: 0, active: false, mode, state: [] } }); await press('Space'); await rest(); const p = (await plays())[0]; if (!p) throw Error('no round'); is('stake', p.amount, 1_000_000); if (p.mode === mode) throw Error(`opened on the finished round's mode ${mode}`); return `${p.mode} ${p.amount / 1e6}`; },
	bare: async () => { await open({ bare: true }); await press('Space'); await rest(); is('plays', await count(), 1); if (errors.length) throw Error(errors[0]); },
	connect: async () => {
		// [274] (Rap Sheet self-check 2026-12-24): the notice existed, but the intro card and then the pick screen lay on top of it
		await open({ broken: true }, false); await sleep(6000); const first = await js(TOP); await shot('connect-first');
		for (let i = 0; i < introClicks; i++) { await click(W / 2, H * 0.32); await sleep(1000); }
		await sleep(1500); const then = await js(TOP); await shot('connect'); if (then !== 'on top') throw Error(`the error notice is ${then} after ${introClicks} taps`);
		await press('B', 8); await sleep(1200); await press('Escape'); await sleep(700); await click(W / 2, H * 0.92); await press('Space'); await sleep(2500);
		if ((await js(TOP)) !== 'on top') { await shot('connect-lost'); throw Error('the error notice went away: the game can be used without a connection'); }
		is('plays without a connection', await count(), 0); return first === 'on top' ? 'notice on top from the start' : `notice ${first} until the intro was tapped`;
	},
	silent: async () => { await open({ silent: true }, false); await sleep(6000); for (let i = 0; i < introClicks; i++) { await click(W / 2, H * 0.32); await sleep(1000); } await until(() => js(`/connection|network|went wrong|reload|try again|no answer/i.test([...document.querySelectorAll('body *')].filter((e) => !e.children.length && __shown(e)).map((e) => e.textContent).join(' ') + ' ' + __texts().join(' '))`), 22_000, 'a notice that the server does not answer').finally(() => shot('silent')); await sleep(800); const seen = await js(TOP); if (seen !== 'on top') throw Error(`the notice is ${seen} (drawn on the canvas? look at silent.jpg)`); return 'notice on top'; },
};
let bad = 0; const report = { measured_at: new Date().toISOString(), frontend: dir, size: `${W}x${H}`, results: {} };
for (const [name, run] of Object.entries(SCENARIOS)) {
	if (only.length && !only.includes(name)) continue;
	const start = Date.now(); let line;
	try { const note = String((await run()) ?? ''); line = note.startsWith('INFO') ? note : `OK ${note}`.trim(); } catch (error) { bad++; await shot(`${name}-failed`); line = `FAIL ${error.message}`; }
	report.results[name] = { verdict: line, plays: await plays().catch(() => null), errors: errors.slice(0, 5) };
	console.log(`${name.padEnd(8)} ${line}  (${((Date.now() - start) / 1000).toFixed(0)} s)${errors.length ? `\n         page errors ${errors.length}: ${errors[0]}` : ''}`);
}
report.ok = bad === 0; writeFileSync(path.join(out, 'held-space.json'), JSON.stringify(report, null, 1));
process.exit(bad ? 1 : 0);
