// node design/qa_tools/bar_captions.mjs [WxH] [語言,語言…]：下注列每個小標題、金額、購買鈕的字，實際畫出來的大寫高（CSS px）。
// 一行一種語言，最後列出最小的幾個（Engine [195] 看 400x225）。需要 pnpm dev（3071）
import { rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
const [size = '400x225', only] = process.argv.slice(2); const [w, h] = size.split('x').map(Number); const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const LANGS = (only ?? 'en,ar,de,es,fi,fr,hi,id,ja,ko,pl,pt,ru,tr,vi,zh,en-social').split(',');
const port = 9700 + Math.floor(Math.random() * 90), prof = path.join(tmpdir(), `snails-caps-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, '--no-first-run', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const READ = `(() => {
	const app = window.__ef.stateApp.pixiApplication, out = [], ctx = document.createElement('canvas').getContext('2d');
	const walk = (n, a) => {
		if (!n.visible || (a *= n.alpha) < 0.25) return;
		if (typeof n.text === 'string' && n.text.trim() && n.style) {
			const t = n.worldTransform, k = Math.hypot(t.b, t.d), s = n.style, str = n.text.replace(/[\\u2066-\\u2069]/g, '');
			ctx.font = (s.fontWeight ?? 'normal') + ' 100px ' + [].concat(s.fontFamily).map((f) => (/[" ,]/.test(f) ? f : '"' + f + '"')).join(',');
			const m = ctx.measureText(str), b = n.getBounds();
			out.push({ str, ink: (m.actualBoundingBoxAscent * s.fontSize * k) / 100, font: s.fontSize * k, x: b.x, y: b.y, w: b.width });
		}
		for (const c of n.children ?? []) walk(c, a);
	};
	walk(app.stage, 1);
	return JSON.stringify(out.filter((o) => o.y > innerHeight * 0.8).sort((p, q) => p.x - q.x || p.y - q.y));
})()`;
const all = [];
try {
	let v; for (let i = 0; i < 60 && !v; i++) { await sleep(300); v = await fetch(`http://127.0.0.1:${port}/json/version`).then((r) => r.json()).catch(() => null); }
	const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let id = 0; const P = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (P.has(d.id)) { P.get(d.id)(d.result ?? d); P.delete(d.id); } };
	const send = (method, params = {}, sessionId) => new Promise((r) => { P.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId })); });
	const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true }); const c = (m, p) => send(m, p, sessionId);
	await c('Page.enable'); await c('Runtime.enable'); await c('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: false });
	const ev = async (e) => { const r = await c('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); return r.exceptionDetails ? 'ERR ' + r.exceptionDetails.exception?.description?.slice(0, 200) : r.result.value; };
	for (const one of LANGS) {
		const [lang, social] = one.split('-');
		await c('Page.navigate', { url: `http://localhost:3071/?mock=1&sessionID=qa&rgs_url=mock.local&currency=${social ? 'XSC&social=true' : 'USD'}&device=desktop&hmdebug=1&skipLoading=1&lang=${lang}` });
		await sleep(600);
		for (let i = 0; i < 80; i++) { if ((await ev('!!(window.__ef?.stateApp?.loaded&&window.__SNAILS_PANEL__)')) === true) break; await sleep(400); }
		await sleep(1200); await ev('document.fonts.ready.then(()=>1)');
		const got = await ev(READ); if (String(got).startsWith('ERR')) { console.log(one, got); continue; }
		const rows = JSON.parse(got); for (const r of rows) all.push({ ...r, one });
		console.log(one.padEnd(10), rows.map((r) => `${r.str} ${r.ink.toFixed(1)}/${r.font.toFixed(1)}`).join('  |  '));
	}
	console.log('smallest:', all.sort((a, b) => a.font - b.font).slice(0, 14).map((r) => `${r.one} ${r.str} ${r.ink.toFixed(1)}/${r.font.toFixed(1)}`).join('  ;  '));
	ws.close();
} finally { chrome.kill('SIGKILL'); await sleep(400); try { rmSync(prof, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch {} }
process.exit(0);
