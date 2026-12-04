#!/usr/bin/env node
/**
 * Hard Time 2026-11-12 (Turf port) headless QA: the built playtest in its own
 * Chrome (the app's browser pane throttles rAF when hidden), at one viewport,
 * through the states that matter for the new cast and the v3 bar.
 *
 *   node qa_cdp.mjs --size 1920x1080 --out <dir> [--url http://localhost:4231] [--fg] [--menu]
 *
 * Shots: 00 intro card, 01 base idle, 02/03 the prisoner's big-win reaction,
 * 04/05 his feature-trigger reaction, 06 a spin mid-reel, 07 its result,
 * (--menu) 08 menu open, 09 autoplay panel; (--fg) 10 free-spin card,
 * 11 free spins with the warden, 12/13 his big-win reaction.
 * Also writes problems.txt: console errors, exceptions, HTTP >= 400.
 * Same CDP plumbing as new-games/wild-alchemy/qa/shot_ui_cdp.mjs.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const arg = (name, fallback) => {
	const i = process.argv.indexOf(`--${name}`);
	return i >= 0 ? process.argv[i + 1] : fallback;
};
const base = arg('url', 'http://localhost:4231');
const [vw, vh] = arg('size', '1920x1080').split('x').map(Number);
const out = arg('out', `/tmp/ht-qa-${vw}x${vh}`);
const fg = process.argv.includes('--fg');
const menu = process.argv.includes('--menu');
const hover = process.argv.includes('--hover');
const replay = process.argv.includes('--replay');
const audit = process.argv.includes('--audit');
const SCRIPTS = '/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts';
mkdirSync(out, { recursive: true });
const url = replay
	? `${base}/?replay=true&rgs_url=stub.local&game=hard_time&version=1&mode=BASE&event=50&amount=1000000&currency=USD&lang=en&hmdebug=1`
	: `${base}/?rgs_url=stub.local&sessionID=playtest&currency=${audit ? 'GC&social=true' : 'USD'}&lang=en&hmdebug=1&device=${vw < 700 ? 'mobile' : 'desktop'}`;
const port = 9222 + Math.floor(Math.random() * 500);
const profile = path.join(tmpdir(), `ht-qa-${process.pid}-${Date.now()}`);
const chrome = spawn(CHROME, ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run',
	'--no-default-browser-check', `--window-size=${vw},${vh}`, '--hide-scrollbars', '--mute-audio', '--enable-unsafe-swiftshader', 'about:blank'],
	{ stdio: 'ignore' });
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) {
	try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); }
}
if (!wsUrl) throw new Error('Chrome did not open its debugging port');
const browser = new WebSocket(wsUrl);
await new Promise((r, j) => { browser.addEventListener('open', r); browser.addEventListener('error', j); });
let id = 0;
const pending = new Map();
const problems = [];
let sessionId;
browser.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.j(new Error(JSON.stringify(m.error))) : p.r(m.result); return; }
	if (m.method === 'Runtime.exceptionThrown') problems.push('exception: ' + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text));
	if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') problems.push('console.error: ' + m.params.args.map((a) => a.value ?? a.description).join(' '));
	if (m.method === 'Network.responseReceived' && m.params.response.status >= 400) problems.push(`HTTP ${m.params.response.status}: ${m.params.response.url}`);
});
const send = (method, params = {}) => new Promise((r, j) => { const i = ++id; pending.set(i, { r, j }); browser.send(JSON.stringify({ id: i, method, params, ...(sessionId ? { sessionId } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId } = await send('Target.attachToTarget', { targetId, flatten: true }));
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
await send('Emulation.setDeviceMetricsOverride', { width: vw, height: vh, deviceScaleFactor: 1, mobile: vw < 700 });
const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.value;
const shot = async (name) => {
	const { data } = await send('Page.captureScreenshot', { format: 'png' });
	writeFileSync(path.join(out, `${name}.png`), Buffer.from(data, 'base64'));
	console.log('shot', name);
};
const click = async (x, y) => {
	for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
};
const key = async (code, k) => {
	for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, code, key: k, windowsVirtualKeyCode: k === ' ' ? 32 : 13 });
};
const waitFor = async (expr, ms = 60000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await evaluate(expr)) return true; await sleep(300); } return false; };
const idle = () => waitFor(`(window.__HM_REELS__?.() ?? []).every(r => r.motion === 'stopped' || r.motion === undefined)`, 90000);

await send('Page.navigate', { url });
await waitFor('!!document.querySelector("canvas")', 90000);
await sleep(6000);
await shot('00_intro');
await click(vw / 2, vh / 2); // the opening card
await sleep(2500);
await key('Space', ' '); // loading screen: press to continue
await sleep(4000);
await click(vw / 2, vh * 0.3);
await sleep(2500);
await shot('01_base_idle');
if (audit) {
	// the house runtime audits (stake-engine-slot/scripts): text centring and
	// overflow, and social-mode words / K-M amounts, on the screens the bar adds
	await evaluate(readFileSync(`${SCRIPTS}/ui_center_audit.js`, 'utf8'));
	await evaluate(readFileSync(`${SCRIPTS}/social_text_audit.js`, 'utf8'));
	const s = vw / 1920, gx = vw / 2 - 764 * s;
	const at = (x, y) => [gx + x * s, vh + (y - 1080) * s];
	const results = {};
	const scan = async (label) => {
		results[label] = {
			glyphs: await evaluate(`(async () => { try { return await __centerAudit.glyphs(); } catch (e) { return String(e); } })()`),
			overflow: await evaluate(`(async () => { try { return await __centerAudit.overflow(); } catch (e) { return String(e); } })()`),
			social: await evaluate(`(async () => { try { return await __textAudit.scan(); } catch (e) { return String(e); } })()`),
		};
		console.log('audit', label);
	};
	await scan('base');
	await click(...at(264, 969)); await sleep(700); await scan('menu'); await shot('40_audit_menu');
	await click(...at(264, 969)); await sleep(500);
	await click(...at(1462, 926)); await sleep(700); await scan('autoplay'); await shot('41_audit_autoplay');
	await click(vw * 0.5, vh * 0.3); await sleep(500);
	results.all = await evaluate(`(async () => { try { return await __textAudit.all(); } catch (e) { return String(e); } })()`);
	writeFileSync(path.join(out, 'audit.json'), JSON.stringify(results, null, 1));
	writeFileSync(path.join(out, 'problems.txt'), problems.join('\n') + '\n');
	console.log('problems', problems.length);
	process.exit(0);
}
if (replay) {
	await shot('20_replay_card');
	await evaluate(`[...document.querySelectorAll('button')].find(b => /replay/i.test(b.textContent))?.click()`);
	await sleep(6000); await shot('20b_replay_running');
	await sleep(15000); await shot('21_replay_after');
	writeFileSync(path.join(out, 'problems.txt'), problems.join('\n') + '\n');
	console.log('problems', problems.length);
	process.exit(0);
}
if (hover) {
	// every bar control under the mouse (16:9 coordinates, see --menu): each
	// must light in brass, never grey; crops of the bar only
	const s = vw / 1920, gx = vw / 2 - 764 * s;
	const at = (x, y) => [gx + x * s, vh + (y - 1080) * s];
	const controls = { buy: [87, 968], menu: [264, 969], bet: [1016, 969], up: [1152, 941], down: [1152, 997], spin: [1314, 969], auto: [1462, 926], turbo: [1462, 1008] };
	for (const [name, [x, y]] of Object.entries(controls)) {
		await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: at(x, y)[0], y: at(x, y)[1] });
		await sleep(350);
		const { data } = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: vh * 0.78, width: vw, height: vh * 0.22, scale: 1 } });
		writeFileSync(path.join(out, `30_hover_${name}.png`), Buffer.from(data, 'base64'));
		console.log('hover', name);
	}
	await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: vw / 2, y: vh * 0.3 });
}
await evaluate(`window.__HM_CAST__('winBig')`); await sleep(380); await shot('02_prisoner_winBig_strike');
await sleep(700); await shot('03_prisoner_winBig_hold');
await sleep(1500);
await evaluate(`window.__HM_CAST__('trigger')`); await sleep(330); await shot('04_prisoner_trigger_crouch');
await sleep(1000); await shot('05_prisoner_trigger_hold');
await sleep(1500);
await key('Space', ' '); await sleep(450); await shot('06_spin_midreel');
await idle(); await sleep(1500); await shot('07_spin_result');
if (menu) {
	// the bar's controls are canvas: press them where ui/mummyBarGeometry.ts puts
	// them (WIDE group, scale min(1,(W-32)/1528), floor on the screen bottom) —
	// valid for 16:9 viewports
	const s = Math.min(1, (vw * (1920 / vw) - 32) / 1528) * (vw / 1920);
	const gx = vw / 2 - (1528 / 2) * s;
	const gy = vh;
	const at = (x, y) => [gx + x * s, gy + (y - 1080) * s];
	await click(...at(264, 969)); await sleep(600); await shot('08_menu_open');
	await click(...at(264, 969)); await sleep(500);
	await click(...at(1462, 926)); await sleep(600); await shot('09_autoplay_panel');
	await click(vw * 0.5, vh * 0.3); await sleep(500);
	await click(...at(1462, 1008)); await sleep(500); await shot('09b_turbo_on');
	await click(...at(1462, 1008)); await sleep(400);
}
if (fg) {
	// a bought round, as the buy menu's confirm starts it (Space would count as
	// a space-hold and the bar resets a buy mode to BASE for that)
	await evaluate(`window.__HM_BETMODE__('BONUS')`);
	await sleep(500);
	await evaluate(`window.__HM_EMIT__({ type: 'bet' })`);
	await waitFor(`window.__HM_GAME__?.().gameType === 'freegame'`, 60000);
	await sleep(2500); await shot('10_fs_card');
	await sleep(1500); await click(vw / 2, vh / 2); await sleep(500); await key('Space', ' ');
	await sleep(4000); await shot('11_fs_warden');
	await evaluate(`window.__HM_CAST__('winBig')`); await sleep(380); await shot('12_warden_winBig_strike');
	await sleep(700); await shot('13_warden_winBig_hold');
	await evaluate(`window.__HM_CAST__('trigger')`); await sleep(470); await shot('14_warden_trigger_up');
}
writeFileSync(path.join(out, 'problems.txt'), problems.join('\n') + '\n');
console.log('problems', problems.length);
process.exit(0);
