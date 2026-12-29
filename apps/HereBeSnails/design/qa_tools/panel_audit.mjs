// node design/qa_tools/panel_audit.mjs social|center <WxH> [lang]：每個面板開一次，跑限用字或按鈕文字置中稽核。需要 pnpm dev（3071）
import { readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
const [kind, size, lang] = process.argv.slice(2); const [w, h] = size.split('x').map(Number); const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const code = readFileSync(`${path.resolve(import.meta.dirname, '../../../../..')}/wp/.claude/skills/stake-engine-slot/scripts/${kind === 'social' ? 'social_text_audit' : 'ui_center_audit'}.js`, 'utf8');
const port = 9700 + Math.floor(Math.random() * 90), prof = path.join(tmpdir(), `snails-audit-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, '--no-first-run', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
try {
	let v; for (let i = 0; i < 60 && !v; i++) { await sleep(300); v = await fetch(`http://127.0.0.1:${port}/json/version`).then((r) => r.json()).catch(() => null); }
	const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let id = 0; const P = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (P.has(d.id)) { P.get(d.id)(d.result ?? d); P.delete(d.id); } };
	const send = (method, params = {}, sessionId) => new Promise((r) => { P.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId })); });
	const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true }); const c = (m, p) => send(m, p, sessionId);
	await c('Page.enable'); await c('Runtime.enable'); await c('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 });
	const ev = async (e) => { const r = await c('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); return r.exceptionDetails ? 'ERR ' + r.exceptionDetails.exception?.description?.slice(0, 200) : r.result?.value; };
	const q = `mock=1&sessionID=qa&rgs_url=mock.local&currency=${kind === 'social' ? 'XSC&social=true' : 'USD'}&device=${w < 700 ? 'mobile' : 'desktop'}&hmdebug=1&skipLoading=1${lang ? '&lang=' + lang : ''}`;
	await c('Page.navigate', { url: `http://localhost:3071/?${q}` });
	for (let i = 0; i < 80; i++) { await sleep(500); if (await ev('!!(window.__ef&&window.__ef.stateApp&&window.__ef.stateApp.loaded&&window.__SNAILS_PANEL__)') === true) break; }
	await sleep(1500); await ev(code + ';1');
	const run = kind === 'social' ? 'JSON.stringify(__textAudit.scan())' : "JSON.stringify({html:__centerAudit.html(),over:__centerAudit.overflow?__centerAudit.overflow():[],glyphs:__centerAudit.glyphs()})";
	const say = async (n) => console.log(n.padEnd(12), String(await ev(run)).slice(0, 900));
	await say('table');
	const m = { buyBonus: 'buy', gameRules: 'rules', payTable: 'paytable', settings: 'settings', autoSpin: 'auto', betAmountMenu: 'bet' };
	for (const [name, label] of Object.entries(m)) { await ev(`window.__SNAILS_PANEL__({name:'${name}'}),1`); await sleep(1200); await say(label);
		if (name === 'buyBonus') { await ev("document.querySelector('.ticket button').click(),1"); await sleep(1000); await say('confirm'); } }
	await ev("window.__SNAILS_PANEL__({name:'message',message:'insufficientFunds'}),1"); await sleep(900); await say('notice');
	await ev('window.__SNAILS_PANEL__(null),1'); await sleep(500);
	await ev('window.__ef.stateUi.menuOpen=true,1'); await sleep(700); await say('menu');
	ws.close();
} finally { chrome.kill('SIGKILL'); await sleep(400); try { rmSync(prof, { recursive: true, force: true }); } catch {} }
process.exit(0);
