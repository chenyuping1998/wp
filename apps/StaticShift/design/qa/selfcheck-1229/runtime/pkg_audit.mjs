// 12-16 Static Shift copy of new-games/fishnet-fatale/qa/1213-selfcheck/runtime/pkg_audit.mjs (runtime half of the
// official Engine self-check on the v31 package). Only the stub patches differ: Static's playtest stub already reads
// ?bal=, ?jurisdictionSocial=true, ?forceBook=, ?shortLadder; this copy adds ?qa_nostub, ?qa_ladder=long, ?qa_def=
// (default bet) and ?qa_resume=<MODE>&qa_book=<id>&qa_ramt=<stake> (authenticate returns that round active, #187).
// 12-13 Fishnet Fatale copy of the 12-10 Hairpin Heat driver (new-games/hairpin-heat/qa/opt-1210/runtime), plus clickText
// (a visible pixi Text matching a regex: the menu panel's rows carry no label) and tapText (a DOM button by its text).
// Original header: runtime self-check on the PACKAGE (upload/<Game>/frontend), served the way the platform
// serves it (a deep sub-path, house-rules D9), with the playtest stub answering the RGS. Same server and CDP plumbing
// as wp/.claude/skills/game-reskin/scripts/package_ui_shots.mjs, plus:
//   · any query per page (social=true, currency=XGC/MXN/EUR, replay=true…, rgs_url=example.com)
//   · a scratch copy of stub.js that also reads ?qa_bal= (balance), ?qa_ladder=long (1 … 1,000,000) and ?qa_def= (default bet)
//   · step kinds: click [fx,fy] | tap (DOM selector) | key | wait | eval (kept) | scan (social_text_audit.js) |
//     center (ui_center_audit.js html()) | overflow (DOM text boxes leaving their parents / the viewport) | shot
//   · every request to a host other than the local server is listed (external requests), and console
//     errors/warnings are kept (lingui warnings included)
//   node pkg_audit.mjs --plan <plan.json> --out <dir> [--only <page name substring>]
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i >= 0 ? process.argv[i + 1] : d; };
const plan = JSON.parse(readFileSync(arg('plan'), 'utf8'));
const out = path.resolve(arg('out'));
const only = arg('only');
// 12-29: --slice 0-14 runs those pages only (a fresh Chrome per slice); each slice keeps its own report file
const slice = arg('slice');
if (slice) { const [a, b] = slice.split('-').map(Number); plan.pages = plan.pages.slice(a, b); }
const REPORT = slice ? `report_${slice}.json` : 'report.json';
mkdirSync(out, { recursive: true });
const FRONT = plan.dir || '/Users/stone/stake-engine/upload/StaticShift/frontend';
const STUB = plan.stub || '/Users/stone/stake-engine/dist/staticshift-playtest';
const SKILL = '/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts';
const SOCIAL = readFileSync(path.join(SKILL, 'social_text_audit.js'), 'utf8');
const CENTER = readFileSync(path.join(SKILL, 'ui_center_audit.js'), 'utf8');

const SPLASH = ["اضغط في أي مكان للمتابعة", "zum fortfahren beliebig tippen", "press anywhere to continue", "pulsa en cualquier lugar para continuar", "appuyez n'importe où pour continuer", "tekan di mana saja untuk melanjutkan", "画面をタップして続行", "계속하려면 아무 곳이나 누르세요", "naciśnij w dowolnym miejscu, aby kontynuować", "toque em qualquer lugar para continuar", "нажмите в любом месте, чтобы продолжить", "devam etmek i̇çi̇n herhangi̇ bi̇r yere dokunun", "nhấn vào bất kỳ đâu để tiếp tục", "點擊任意處繼續", "jatka painamalla mitä tahansa kohtaa", "जारी रखने के लिए कहीं भी दबाएँ"];
const root = mkdtempSync(path.join(tmpdir(), 'ss-pkg-audit-'));
const NEST = '/games/studio/game-slug/1/';
const site = path.join(root, NEST);
cpSync(FRONT, site, { recursive: true });
cpSync(path.join(STUB, 'stub-data.js'), path.join(site, 'stub-data.js'));
let stub = readFileSync(path.join(STUB, 'stub.js'), 'utf8');
const patch = (a, b) => { if (!stub.includes(a)) throw new Error('stub patch missing: ' + a); stub = stub.replace(a, b); };
patch('(function () {\n  var DATA = window.__STUB_DATA__;', "(function () {\n  if (new URLSearchParams(location.search).get('qa_nostub')) { console.log('[stub] off (qa_nostub)'); return; }\n  var DATA = window.__STUB_DATA__;");
patch("(params.has('shortLadder') ? [1, 1.25, 1.5, 2] :", "(params.get('qa_ladder') === 'long' ? [1, 5, 10, 50, 100, 500, 1000, 2000, 10000, 50000, 120000, 500000, 750000, 1000000] : params.has('shortLadder') ? [1, 1.25, 1.5, 2] :");
patch("defaultBetLevel: Math.round((params.has('shortLadder') ? 1.5 : 1) * MUL),", "defaultBetLevel: Math.round((params.has('qa_def') ? Number(params.get('qa_def')) : params.has('shortLadder') ? 1.5 : 1) * MUL),");
patch('round: null,', "round: params.get('qa_resume') ? (function () { var rm = params.get('qa_resume'); var m = DATA[rm] || DATA.BASE; var bk = m.books[String(params.get('qa_book') || m.pool[0])]; var amt = Math.round(Number(params.get('qa_ramt') || 2) * MUL); var mult = bk.payoutMultiplier / 100; current = { payout: Math.round(amt * mult), mode: rm }; return { roundID: 99, amount: amt, payout: Math.round(amt * mult), payoutMultiplier: mult, active: true, mode: rm, state: bk.events }; })() : null,");
patch('disabledBuyFeature: false', "disabledBuyFeature: params.has('qa_nobuy')");
patch("if (cost > balance) {", "if (cost > balance) { requests.push({ path: '/wallet/play', ipb: true, amount: body.amount, mode: body.mode });");
writeFileSync(path.join(site, 'stub.js'), stub);
const html = readFileSync(path.join(site, 'index.html'), 'utf8');
writeFileSync(path.join(site, 'index.html'), html.replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script>'));

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.wav': 'audio/wav', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.atlas': 'text/plain', '.txt': 'text/plain', '.skel': 'application/octet-stream' };
const missing = new Set();
const server = createServer((req, res) => {
	const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	const file = path.join(root, url.endsWith('/') ? url + 'index.html' : url);
	const inside = file.startsWith(site);
	if (!inside || !existsSync(file) || !statSync(file).isFile()) {
		if (!url.endsWith('favicon.ico')) missing.add(url + (inside ? '' : '   <- outside the package'));
		res.writeHead(404); res.end(); return;
	}
	// byte ranges, as any CDN answers them: without them a looping media element cannot seek back to 0 and the music
	// "goes silent" after one pass (12-29: a false A1)
	const type = TYPES[path.extname(file)] || 'application/octet-stream', data = readFileSync(file), m = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || '');
	if (m && +m[1] < data.length) {
		const from = +m[1], to = m[2] ? Math.min(+m[2], data.length - 1) : data.length - 1;
		res.writeHead(206, { 'content-type': type, 'accept-ranges': 'bytes', 'content-range': `bytes ${from}-${to}/${data.length}`, 'content-length': to - from + 1 });
		res.end(data.subarray(from, to + 1)); return;
	}
	res.writeHead(200, { 'content-type': type, 'accept-ranges': 'bytes', 'content-length': data.length });
	res.end(data);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const httpPort = server.address().port;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const cdpPort = 9200 + Math.floor(Math.random() * 300), profile = path.join(root, 'profile');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { server.close(); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
process.on('SIGINT', () => process.exit(130));
process.on('SIGTERM', () => process.exit(143));
let info; for (let i = 0; i < 100 && !info; i++) { try { info = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid; const pending = new Map();
let pageLog = null;
ws.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(Error(JSON.stringify(m.error))) : p.res(m.result); return; }
	if (!pageLog) return;
	if (m.method === 'Runtime.exceptionThrown') pageLog.errors.push('EXCEPTION ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text || '').slice(0, 300));
	else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) {
		const t = m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300);
		(/lingui|Uncompiled message|ICU/i.test(t) ? pageLog.lingui : pageLog.errors).push(m.params.type + ' ' + t);
	} else if (m.method === 'Network.requestWillBeSent') {
		const u = m.params.request.url;
		if (!/^(data|blob):/.test(u) && !u.startsWith(`http://127.0.0.1:${httpPort}/`)) pageLog.external.push(u.slice(0, 200));
	}
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId: sid } = await send('Target.attachToTarget', { targetId, flatten: true }));
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
const evaluate = async (expression) => { const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); return r.exceptionDetails ? { __error: (r.exceptionDetails.exception?.description || r.exceptionDetails.text || '').slice(0, 300) } : r.result?.value; };
const click = async (x, y, mobile) => {
	if (mobile) {
		await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await sleep(60);
		await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); return;
	}
	await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y, button: 'none' });
	for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
};
const KEYS = { Escape: 27, Enter: 13, Space: 32, ArrowUp: 38, ArrowDown: 40 };
const key = async (k, shift = false) => {
	const letter = /^[A-Za-z]$/.test(k);
	const code = letter ? 'Key' + k.toUpperCase() : k;
	const vk = KEYS[k] || (letter ? k.toUpperCase().charCodeAt(0) : 0);
	const name = k === 'Space' ? ' ' : letter ? (shift ? k.toUpperCase() : k.toLowerCase()) : k;
	for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: name, code, modifiers: shift ? 8 : 0, text: type === 'keyDown' && (k === 'Space' || letter) ? name : undefined, windowsVirtualKeyCode: vk });
};
// DOM text boxes that leave their nearest clipping parent or the viewport (the 12-03 overflow check, DOM only)
const OVERFLOW = `(() => { const out = []; const vis = (e) => { const s = getComputedStyle(e); return s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.01; };
  for (const e of document.querySelectorAll('body *')) { if (!e.childNodes.length || ![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue; if (!vis(e)) continue; const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    if (r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1 || r.top < -1) { let p = e.parentElement, clipped = false; while (p) { const s = getComputedStyle(p); if (/(auto|scroll|hidden)/.test(s.overflowY + s.overflowX)) { clipped = true; break; } p = p.parentElement; } if (!clipped) out.push({ why: 'viewport', text: e.textContent.trim().slice(0, 40), r: [r.left, r.top, r.right, r.bottom].map(Math.round) }); continue; }
    if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible' && e.clientWidth > 0) out.push({ why: 'clipped-x', text: e.textContent.trim().slice(0, 40), sw: e.scrollWidth, cw: e.clientWidth }); }
  return out.slice(0, 20); })()`;

const report = { served: NEST, pages: [] };
for (const page of plan.pages) {
	if (only && !new RegExp(only).test(page.name)) continue;
	const [W, H] = page.size.split('x').map(Number);
	const mobile = W < 700 && H > W;
	await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: Number(process.env.AUDIT_DPR || 1), mobile });
	await send('Emulation.setTouchEmulationEnabled', { enabled: mobile, maxTouchPoints: mobile ? 5 : 1 }).catch(() => {});
	pageLog = { name: page.name, size: page.size, query: page.query, errors: [], lingui: [], external: [], records: [] };
	const q = page.query.includes('rgs_url=') ? page.query : `rgs_url=stub.local&sessionID=playtest&${page.query}`;
	// page.init runs before the page's own scripts (the audio probe), removed again after this page
	const initId = page.init ? (await send('Page.addScriptToEvaluateOnNewDocument', { source: page.init })).identifier : null;
	await send('Page.navigate', { url: `http://127.0.0.1:${httpPort}${NEST}?${q}` });
	// 12-29: ready when the splash line (any language) or an error notice is on screen, +1.5 s; at most the old flat wait
	if (page.loadWait) await sleep(page.loadWait);
	else {
		const t0 = Date.now(); await sleep(2500);
		while (Date.now() - t0 < 25000) {
			const ready = await evaluate(`(() => { const T = ${JSON.stringify(SPLASH)}; if (document.querySelector('.pop-up-wrap,.ss-error,[data-test=error]')) return true; const app = globalThis.__PIXI_APP__; if (!app) return false; let hit = false; const walk = (o) => { if (hit || o.visible === false) return; if (typeof o.text === 'string' && T.some((t) => o.text.toLowerCase().includes(t))) hit = true; for (const c of o.children || []) walk(c); }; walk(app.stage); return hit; })()`);
			if (ready === true) break; await sleep(300);
		}
		pageLog.load_ms = Date.now() - t0; await sleep(1500);
	}
	let n = 0;
	for (const s of page.steps || []) {
		n += 1;
		if (s.click) await click(s.click[0] * W, s.click[1] * H, mobile);
		if (s.tap) await evaluate(`(() => { const e = [...document.querySelectorAll(${JSON.stringify(s.tap)})].find((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.top < innerHeight; }); if (e) { e.click(); return true; } return false; })()`);
		if (s.clickLabel) {
			const b = await evaluate(`(() => { const app = globalThis.__PIXI_APP__; let hit = null; const walk = (o) => { if (!hit && o.label === ${JSON.stringify(s.clickLabel)} && o.visible) hit = o; for (const c of o.children || []) walk(c); }; walk(app.stage); if (!hit) return null; const r = hit.getBounds(); return { x: r.x + r.width / 2, y: Math.min(r.y + r.height / 2, innerHeight - 4) }; })()`);
			pageLog.records.push({ name: (s.name || 'step') + '_target', kind: 'eval', value: b ?? { ok: false, why: 'no ' + s.clickLabel } });
			if (b) await click(b.x, b.y, mobile);
		}
		if (s.clickText) {
			const b = await evaluate(`(() => { const app = globalThis.__PIXI_APP__; const rx = new RegExp(${JSON.stringify(s.clickText)}, 'i'); let hit = null; const shown = (o) => { for (let n = o; n; n = n.parent) if (!n.visible || n.alpha <= 0.01) return false; return true; }; const walk = (o) => { if (!hit && typeof o.text === 'string' && rx.test(o.text.trim()) && shown(o)) hit = o; for (const c of o.children || []) walk(c); }; walk(app.stage); if (!hit) return null; const r = hit.getBounds(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, text: hit.text }; })()`);
			pageLog.records.push({ name: (s.name || 'step') + '_target', kind: 'eval', value: b ?? { ok: false, why: 'no text ' + s.clickText } });
			if (b) await click(b.x, b.y, mobile);
		}
		if (s.tapText) {
			const b = await evaluate(`(() => { const rx = new RegExp(${JSON.stringify(s.tapText)}, 'i'); const e = [...document.querySelectorAll('button, [role=button], a')].find((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.top < innerHeight && rx.test((e.innerText || '').trim()); }); if (!e) return null; const r = e.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, text: e.innerText.trim().slice(0, 40) }; })()`);
			pageLog.records.push({ name: (s.name || 'step') + '_target', kind: 'eval', value: b ?? { ok: false, why: 'no button ' + s.tapText } });
			if (b) await click(b.x, b.y, mobile);
		}
		if (s.move) await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: s.move[0] * W, y: s.move[1] * H });
		if (s.key) await key(s.key, !!s.shift);
		if (s.hold) { const t0 = Date.now(); let first = true; while (Date.now() - t0 < s.hold) { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: ' ', code: 'Space', text: ' ', windowsVirtualKeyCode: 32, autoRepeat: !first }); first = false; await sleep(120); } await send('Input.dispatchKeyEvent', { type: 'keyUp', key: ' ', code: 'Space', windowsVirtualKeyCode: 32 }); }
		if (s.wheel) await send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: s.wheel[0] * W, y: s.wheel[1] * H, deltaX: 0, deltaY: s.wheel[2] ?? 600 });
		await sleep(s.wait ?? 1200);
		const name = s.name || `step${n}`;
		if (s.eval) pageLog.records.push({ name, kind: 'eval', value: await evaluate(s.eval) });
		if (s.scan) pageLog.records.push({ name, kind: 'scan', value: await evaluate(`(() => { if (!globalThis.__textAudit) { ${SOCIAL} } const s = globalThis.__textAudit.scan(); return { verdict: s.verdict, social: s.social, pixiTexts: s.pixiTexts, hits: (s.hits || []).slice(0, 12).map((h) => ({ kind: h.kind, match: h.match, hidden: !!h.hidden, source: h.source, text: String(h.text).slice(0, 80) })) }; })()`) });
		if (s.center) pageLog.records.push({ name, kind: 'center', value: await evaluate(`(() => { if (!globalThis.__centerAudit) { ${CENTER} } const h = globalThis.__centerAudit.html(); const o = globalThis.__centerAudit.overflow(); return { html: Array.isArray(h) ? h.slice(0, 15) : h, overflow: Array.isArray(o) ? o.slice(0, 15) : o }; })()`) });
		if (s.overflow) pageLog.records.push({ name, kind: 'overflow', value: await evaluate(OVERFLOW) });
		if (s.text) pageLog.records.push({ name, kind: 'text', value: await evaluate(`(document.body.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 600)`) });
		if (s.shot !== false && (s.name || s.shot)) { const r = await send('Page.captureScreenshot', { format: 'jpeg', quality: 80 }); writeFileSync(path.join(out, `${page.name}_${name}.jpg`), Buffer.from(r.data, 'base64')); }
	}
	if (initId) await send('Page.removeScriptToEvaluateOnNewDocument', { identifier: initId });
	report.pages.push(pageLog);
	const bad = pageLog.records.filter((r) => (r.kind === 'scan' && r.value?.verdict !== 'PASS') || (r.kind === 'center' && ((Array.isArray(r.value?.html) && r.value.html.length) || (Array.isArray(r.value?.overflow) && r.value.overflow.length))) || (r.kind === 'overflow' && Array.isArray(r.value) && r.value.length) || r.value?.__error || (r.kind === 'eval' && r.value && r.value.ok === false));
	console.log(`${page.name} ${page.size}: ${pageLog.records.length} records, ${bad.length} to look at, errors ${pageLog.errors.length}, lingui ${pageLog.lingui.length}, external ${pageLog.external.length}`);
	for (const b of bad.slice(0, 8)) console.log('   ', b.name, b.kind, JSON.stringify(b.value).slice(0, 260));
	for (const e of pageLog.errors.slice(0, 4)) console.log('    !', e.slice(0, 200));
	writeFileSync(path.join(out, REPORT), JSON.stringify({ ...report, missing: [...missing].sort() }, null, 1));
}
report.missing = [...missing].sort();
writeFileSync(path.join(out, REPORT), JSON.stringify(report, null, 1));
console.log(`requests the package could not answer: ${report.missing.length}`);
for (const m of report.missing.slice(0, 20)) console.log('  ' + m);
ws.close(); cleanup();
process.exit(0);
