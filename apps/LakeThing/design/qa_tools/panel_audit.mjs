// node design/qa_tools/panel_audit.mjs social|center <WxH> [lang] [--prove]：每個面板開一次，跑限用字或按鈕文字置中稽核。需要 pnpm dev（3072），環境變數 HOUSE_AUDITS＝放兩支稽核腳本的資料夾。
// 會捲的面板一頁一頁捲到底，每一頁都量；有東西就 exit 1。稽核腳本拿每一行字和最近一個有框的盒子比，說明和賠付表的框不捲、裡面才捲，
// 捲到框外、本來就看不到的字會被它當成跑出去；所以交給它的高度先裁到捲動區看得到的那一段（只裁上下，左右照舊）。
// 置中是和沒有附加符號的大寫字母比的：帶符號或往下伸的字母（Ä、Й、Д、Щ）會被報 1–2 px 或 7–10%，那幾條要自己看圖。
// --prove（配 center）：把一段說明改成不換行、再把捲動區改成不捲，兩種都要被抓到。
import { readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
const prove = process.argv.includes('--prove'); const [kind, size, lang] = process.argv.slice(2).filter((one) => one !== '--prove'); const [w, h] = size.split('x').map(Number); const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const code = readFileSync(`${process.env.HOUSE_AUDITS}/${kind === 'social' ? 'social_text_audit' : 'ui_center_audit'}.js`, 'utf8');
let wrong = 0;
const port = 9700 + Math.floor(Math.random() * 90), prof = path.join(tmpdir(), `lake-audit-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, '--no-first-run', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
try {
	let v; for (let i = 0; i < 60 && !v; i++) { await sleep(300); v = await fetch(`http://127.0.0.1:${port}/json/version`).then((r) => r.json()).catch(() => null); }
	const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let id = 0; const P = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (P.has(d.id)) { P.get(d.id)(d.result ?? d); P.delete(d.id); } };
	const send = (method, params = {}, sessionId) => new Promise((r) => { P.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId })); });
	const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true }); const c = (m, p) => send(m, p, sessionId);
	await c('Page.enable'); await c('Runtime.enable'); await c('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 });
	const ev = async (e) => { const r = await c('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); return r.exceptionDetails ? 'ERR ' + r.exceptionDetails.exception?.description?.slice(0, 200) : r.result?.value; };
	const q = `mock=1&sessionID=qa&rgs_url=mock.local&currency=${kind === 'social' ? 'XSC&social=true' : 'USD'}&device=${w < 700 ? 'mobile' : 'desktop'}&lakedebug=1&skipLoading=1${lang ? '&lang=' + lang : ''}`;
	await c('Page.navigate', { url: `http://localhost:3072/?${q}` });
	for (let i = 0; i < 80; i++) { await sleep(500); if (await ev('!!(window.__ef&&window.__ef.stateApp&&window.__ef.stateApp.loaded&&window.__LAKE_PANEL__)') === true) break; }
	await sleep(1500); await ev(code + ';1');
	await ev(`{ const whole = Range.prototype.getBoundingClientRect, all = window.__centerAudit?.overflow;
		const seenOnly = function () {
			const r = whole.call(this); let box = this.startContainer.parentElement;
			while (box && !(/auto|scroll/.test(getComputedStyle(box).overflowY) && box.scrollHeight > box.clientHeight + 1)) box = box.parentElement;
			if (!box || box === document.scrollingElement) return r;
			const seen = box.getBoundingClientRect(), top = Math.max(r.top, seen.top), bottom = Math.min(r.bottom, seen.bottom);
			return bottom <= top ? new DOMRect(r.left, r.top, 0, 0) : new DOMRect(r.left, top, r.width, bottom - top);
		};
		if (all) __centerAudit.overflow = () => { Range.prototype.getBoundingClientRect = seenOnly; try { return all(); } finally { Range.prototype.getBoundingClientRect = whole; } }; } 1`);
	const run = kind === 'social' ? 'JSON.stringify(__textAudit.scan())' : "JSON.stringify({html:__centerAudit.html(),over:__centerAudit.overflow?__centerAudit.overflow():[],glyphs:__centerAudit.glyphs()})";
	const found = (text) => { try { const said = JSON.parse(text); return kind === 'social' ? said.verdict !== 'PASS' : !!(said.html.length || said.over.length || said.glyphs.length); } catch { return true; } };
	const next = "(() => { const box = document.querySelector('.lake-book-scroll'); if (!box) return false; const from = box.scrollTop; box.scrollTop = from + box.clientHeight * 0.8; return box.scrollTop > from + 1; })()";
	const say = async (n) => {
		for (let part = 1; part < 40; part++) {
			const text = String(await ev(run)); const bad = found(text);
			if (bad) wrong++;
			if (bad || part === 1) console.log((part > 1 ? `${n} ${part}` : n).padEnd(12), text.slice(0, 900));
			if ((await ev(next)) !== true) break;
			await sleep(120);
		}
	};
	if (prove) {
		for (const [what, spoil] of Object.entries({ 'a line that does not wrap': "document.querySelector('.lake-book-scroll .wp-control-text').style.whiteSpace = 'nowrap', 1", 'a page that does not scroll': "document.querySelector('.lake-book-scroll').style.cssText = 'overflow: visible; min-height: 0; height: 200px', 1" })) {
			await ev("window.__LAKE_PANEL__({name:'gameRules'}),1"); await sleep(1200); const before = found(String(await ev(run))); await ev(spoil); await sleep(200); const after = found(String(await ev(run)));
			console.log(`${!before && after ? 'noticed' : 'MISSED '} ${what}`); if (before || !after) wrong++;
			await ev('window.__LAKE_PANEL__(null),1'); await sleep(600);
		}
		ws.close(); throw 'done';
	}
	await say('table');
	const m = { buyBonus: 'buy', gameRules: 'rules', payTable: 'paytable', settings: 'settings', autoSpin: 'auto', betAmountMenu: 'bet' };
	for (const [name, label] of Object.entries(m)) { await ev(`window.__LAKE_PANEL__({name:'${name}'}),1`); await sleep(1200); await say(label);
		if (name === 'buyBonus') { await ev("document.querySelector('.ticket button').click(),1"); await sleep(1000); await say('confirm'); } }
	await ev("window.__LAKE_PANEL__({name:'message',message:'insufficientFunds'}),1"); await sleep(900); await say('notice');
	await ev('window.__LAKE_PANEL__(null),1'); await sleep(500);
	await ev('window.__ef.stateUi.menuOpen=true,1'); await sleep(700); await say('menu');
	ws.close();
} catch (error) { if (error !== 'done') throw error; } finally { chrome.kill('SIGKILL'); await sleep(400); try { rmSync(prof, { recursive: true, force: true }); } catch {} }
process.exit(wrong ? 1 : 0);
