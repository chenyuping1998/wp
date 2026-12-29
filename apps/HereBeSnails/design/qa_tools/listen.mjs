#!/usr/bin/env node
/**
 * Plays rounds and writes down what the sound player did (window.__SNAILS_AUDIO__, ?hmdebug=1): every sound with its time on
 * the audio clock, the music track, both layers of GILT TRIP, the duck, and how loud the output really was.
 *
 *   node design/qa_tools/listen.mjs --books base.strikeOut,base.trigGold [--turbo 1|2] [--hide book] [--out dir]
 *
 * Every banner of the book has to be heard: a fanfare for each title it climbs through, max_win at the cap. The first book is the
 * first round after the page has loaded.
 * `--no-fanfares`: their files never arrive. Then the music has to go on as it is all through the banner.
 * `--hide <book>`: during that round the tab is hidden for 2 s and shown again (as switching tabs does). One Chrome, killed at the end.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (name, fallback) => (process.argv.includes(`--${name}`) ? process.argv[process.argv.indexOf(`--${name}`) + 1] : fallback);
const books = arg('books', 'base.strikeOut').split(',');
const turbo = Number(arg('turbo', '0'));
const hide = arg('hide', '');
const out = path.resolve(arg('out', 'design/qa/listen'));
mkdirSync(out, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const port = 9400 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `snails-listen-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
	'--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check',
	'--window-size=1000,700', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank',
], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); rmSync(profile, { recursive: true, force: true }); } catch {} });
for (const signal of ['SIGINT', 'SIGTERM', 'SIGALRM']) process.on(signal, () => process.exit(130));
setTimeout(() => { console.error('overall timeout'); process.exit(2); }, (books.length * 170 + 60) * 1000);

let target;
for (let i = 0; i < 80 && !target; i++) {
	try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'); } catch { await sleep(250); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));
let id = 0;
const pending = new Map();
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (pending.has(m.id)) { pending.get(m.id)(m.result); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise((r) => { pending.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.value;
await send('Page.enable'); await send('Runtime.enable');
const withheld = process.argv.includes('--no-fanfares');
if (withheld) await send('Network.enable'), await send('Network.setBlockedURLs', { urls: ['*bigwin_start*', '*max_win*'] });
await send('Page.navigate', { url: `http://localhost:3071/?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&hmdebug=1&skipLoading=1&book=${books.join(',')}` });
for (let i = 0; i < 240 && !(await evaluate('!!(window.__SNAILS_AUDIO__ && window.__ef && window.__SNAILS_AUDIO__().ready)')); i++) await sleep(250);
const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };
const before = await evaluate('window.__SNAILS_AUDIO__().context');
await click(500, 350); await sleep(900); await click(500, 350); await sleep(900);
console.log(`context before the first tap: ${before}, after: ${await evaluate('window.__SNAILS_AUDIO__().context')}`);
if (turbo) await evaluate(`window.__HM_TURBO__ ? window.__HM_TURBO__(${turbo}) : null`);
await evaluate("document.querySelector('.marg-intro')?.click(), window.__HM_TRACE__ = [], 1");
await sleep(2200);
const report = {};
const devBooks = JSON.parse(readFileSync(path.resolve(import.meta.dirname, '../../src/dev/devBooks.json'), 'utf8'));
let deaf = 0;
for (const book of books) {
	const from = await evaluate('window.__SNAILS_AUDIO__().played.length');
	const traced = await evaluate('(window.__HM_TRACE__||[]).length');
	await evaluate("window.__HM_EMIT__({ type: 'bet' }), 1");
	const samples = [];
	let hidden = 0;
	for (let i = 0; i < 1600; i++) {
		const s = JSON.parse(await evaluate('JSON.stringify((({played,...rest})=>rest)(window.__SNAILS_AUDIO__()))'));
		samples.push(s);
		if (book === hide && i === 25) {
			const set = (v) => evaluate(`Object.defineProperty(document,'hidden',{configurable:true,get:()=>${v}}), document.dispatchEvent(new Event('visibilitychange')), 1`);
			await set(true); await sleep(1200); hidden = JSON.parse(await evaluate('JSON.stringify(window.__SNAILS_AUDIO__().context)')); await sleep(800); await set(false);
		}
		if (await evaluate(`(window.__HM_TRACE__||[]).slice(${traced}).some((r) => r.type==='finalWin' && r.phase==='exit')`)) break;
		await sleep(90);
	}
	await sleep(1800);
	samples.push(JSON.parse(await evaluate('JSON.stringify((({played,...rest})=>rest)(window.__SNAILS_AUDIO__()))')));
	const played = JSON.parse(await evaluate(`JSON.stringify(window.__SNAILS_AUDIO__().played.slice(${from}))`));
	report[book] = { played, samples };
	const start = played[0]?.at ?? 0;
	console.log(`\n== ${book}: ${played.length} sounds, loudest output ${Math.max(...samples.map((s) => s.level))}, silent samples ${samples.filter((s) => s.level < 0.0005).length}/${samples.length}, decoded ${samples.at(-1).decodedMB} MB, music after: ${samples.at(-1).music} (${samples.at(-1).context})${hidden ? `, while hidden: ${hidden}` : ''}`);
	console.log(played.map((p) => `${(p.at - start).toFixed(2)} ${p.what === 'play' ? '' : p.what + ' '}${p.name}${p.from ? `@${p.from.toFixed(3)}` : ''}`).join(' | '));
	const wants = [];
	for (const e of devBooks[book][0].state) {
		const level = e.type === 'wincap' ? 5 : e.type === 'setWin' && !wants.includes('max_win') ? e.winLevel : 0;
		for (let n = 1; n < level; n++) wants.push(`bigwin_start_${n}`);
		if (e.type === 'wincap') wants.push('max_win');
	}
	const heard = played.filter((p) => /^(bigwin_start_|max_win)/.test(p.name)).map((p) => p.name);
	if (withheld) {
		const quietest = Math.min(...samples.filter((s) => s.loops.includes('count_loop')).map((s) => s.duck));
		if (heard.length || !wants.length || quietest < -20) deaf++;
		console.log(`no fanfare has arrived: the music is at ${quietest} dB at the least while the banner counts`);
	} else if (heard.join() !== wants.join()) deaf++;
	if (!withheld && wants.length || heard.length) console.log(`fanfares: ${heard.join() === wants.join() ? 'all' : 'WRONG'}, heard ${heard.join(' ') || 'none'}${heard.join() === wants.join() ? '' : `, the book has ${wants.join(' ')}`}`);
	const drive = [...new Set(samples.flatMap((s) => s.layers.filter((l) => l.cue === 'bgm_gold_drive').map((l) => l.level.toFixed(1))))];
	if (drive.length) console.log(`GILT TRIP: both layers ${JSON.stringify(samples.find((s) => s.music === 'bgm_gold')?.layers)}, drive levels seen ${drive.join(' ')}`);
}
writeFileSync(path.join(out, 'listen.json'), JSON.stringify(report));
process.exit(deaf ? 1 : 0);
