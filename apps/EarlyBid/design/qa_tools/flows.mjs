#!/usr/bin/env node
/**
 * The things a player can do BETWEEN rounds that once went wrong here, each played for real in one headless Chrome (real key
 * events, real clicks on the panels) and checked. node design/qa_tools/flows.mjs [--only space,refused] [--out design/qa/flows]
 *
 *   card      Space, M and Shift+Up on the opening card reach nothing under it; Enter then opens the table
 *   boost     a feature bought with WARM ROOM on: WARM ROOM is on again afterwards, and BET shows its price
 *   refused   a refused purchase (ERR_IPB): a notice, the old table, BET back to what it was, and the next spin plays
 *   hold      turbo chosen by the player survives a held Space; without it the hold leaves no turbo behind
 *   nospace   a jurisdiction without the space bar: neither a press nor a hold bets
 *   heldmenu  Space held on the open menu closes it and nothing more: the keyboard's repeats do not bet
 *   region    a jurisdiction without buying and turbo: Shift+B opens nothing, a held Space plays without turbo
 *   exact     a balance of exactly the price (1.1 x 100) can buy
 *   heldcard  Space held (with the keyboard's repeats) while a feature starts: its card stays up to be read, and a fresh press goes on
 *   reload    the last round was a finished purchase: BET opens on the stake, not on the purchase
 * Needs `pnpm dev` (port 3070).
 */
import { spawn } from 'node:child_process';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (name, fallback) => { const i = process.argv.indexOf(`--${name}`); return i >= 0 ? process.argv[i + 1] : fallback; };
const only = arg('only', '').split(',').filter(Boolean);
const out = path.resolve(arg('out', 'design/qa/flows'));
mkdirSync(out, { recursive: true });
const port = 9900 + Math.floor(Math.random() * 90);
const profile = path.join(tmpdir(), `swan-flows-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--window-size=1280,800', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} });
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(130));
setTimeout(() => { console.error('overall timeout'); process.exit(2); }, 420_000);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) { try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); } }
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let id = 0; const pending = new Map();
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result); } });
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => { pending.set(++id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const cdp = (m, p) => send(m, p, sessionId);
await cdp('Page.enable'); await cdp('Runtime.enable'); await cdp('Emulation.setFocusEmulationEnabled', { enabled: true });
await cdp('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
const js = async (expression) => { const { result, exceptionDetails } = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'evaluate failed'); return result.value; };
const shot = async (name) => writeFileSync(path.join(out, `${name}.jpg`), Buffer.from((await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 80 })).data, 'base64'));
const KEYS = { Space: [' ', 'Space', 32], Enter: ['Enter', 'Enter', 13], m: ['m', 'KeyM', 77], B: ['B', 'KeyB', 66], Up: ['ArrowUp', 'ArrowUp', 38] };
const key = async (name, { hold = 40, modifiers = 0, repeat = false } = {}) => {
	const [k, code, vk] = KEYS[name]; const e = { key: k, code, windowsVirtualKeyCode: vk, modifiers };
	await cdp('Input.dispatchKeyEvent', { type: 'keyDown', ...e });
	if (repeat) for (const end = Date.now() + hold; Date.now() < end; await sleep(33)) await cdp('Input.dispatchKeyEvent', { type: 'keyDown', autoRepeat: true, ...e });
	else await sleep(hold);
 await cdp('Input.dispatchKeyEvent', { type: 'keyUp', ...e });
};
const until = async (expression, ms, what) => { const end = Date.now() + ms; while (Date.now() < end) { if (await js(expression).catch(() => false)) return true; await sleep(150); } throw new Error(`waited ${ms} ms for ${what}`); };
const state = () => js(`(() => { const e = window.__ef; const b = e.stateBet; return { mode: b.activeBetModeKey, cost: e.stateBetDerived.betCost(), turbo: b.isTurbo, level: b.turboLevel, hold: b.isSpaceHold, plays: window.__plays ?? 0, modal: e.stateModal.modal?.name ?? null, bet: b.betAmount, balance: b.balanceAmount, idle: e.stateXstateDerived.isIdle(), loading: e.stateLayout.showLoadingScreen }; })()`);
const open = async (extra = {}, card = false) => {
	const q = new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: 'desktop', hmdebug: '1', ...(card ? {} : { skipLoading: '1' }), ...extra });
	await cdp('Page.navigate', { url: `http://localhost:3070/?${q}` });
	await until(`!!(window.__ef?.stateApp?.loaded ${card ? '' : '&& !window.__ef.stateLayout.showLoadingScreen'})`, 60_000, 'the game to load');
	await sleep(2500);
	if (!card) { await key('Enter'); await sleep(2200); }
};
/** the round is over: nothing asked for, nothing playing */
const over = (plays, ms = 60_000) => until(`(window.__plays ?? 0) >= ${plays} && window.__ef.stateXstateDerived.isIdle()`, ms, `round ${plays} to end`);
const click = (selector, i = 0) => js(`(() => { const el = [...document.querySelectorAll(${JSON.stringify(selector)})].filter((b) => b.getBoundingClientRect().width)[${i}]; if (!el) return 'nothing at ${selector.replace(/'/g, '')}'; el.click(); return 'ok'; })()`);
const buy = async () => {
	await js(`window.__SWAN_PANEL__({ name: 'buyBonus' }), 1`); await sleep(700);
	await click('.ticket button', 0); await sleep(700);
	const said = await click('[data-test=confirm-button]'); if (said !== 'ok') throw new Error(said);
};
const set = (code) => js(`(() => { const e = window.__ef; ${code}; return 1; })()`);
const is = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${what}: ${JSON.stringify(got)}, wanted ${JSON.stringify(want)}`); };

const FLOWS = {
	card: async () => {
		await open({}, true);
		const before = await state();
		for (const press of [['Space'], ['Space'], ['m'], ['Up', { modifiers: 8 }], ['Space']]) { await key(...press); await sleep(700); }
		await shot('card'); const now = await state();
		is('plays', now.plays, 0); is('loading screen', now.loading, before.loading); is('bet', now.bet, before.bet);
		await key('Enter'); await sleep(2500); await shot('card-gone'); is('loading screen after Enter', (await state()).loading, false);
		await key('Space'); await over(1); is('plays after Space on the table', (await state()).plays, 1);
	},
	boost: async () => {
		await open(); await set(`e.stateBet.activeBetModeKey = 'WARM'; e.stateBetDerived.updateIsTurbo(true, { persistent: true })`);
		const cost = (await state()).cost; is('WARM price', cost, 3);
		await buy(); await over(1, 150_000); await sleep(500); await shot('boost');
		const now = await state(); is('mode', now.mode, 'WARM'); is('BET', now.cost, 3);
	},
	refused: async () => {
		await open(); await key('Space'); await over(1); const was = await state(); const table = await js(`JSON.stringify(window.__SWAN_CHECK__().now)`); await shot('refused-before');
		await js(`window.__refuse = 'ERR_IPB', 1`); await buy(); await sleep(2600); await shot('refused');
		const now = await state(); is('mode', now.mode, 'BASE'); is('BET', now.cost, was.cost); if (!now.modal) throw new Error('no notice');
		is('table', await js(`JSON.stringify(window.__SWAN_CHECK__().now)`), table);
		await js(`window.__ef.stateModal.modal = null, 1`); await sleep(500); await key('Space'); await over(3); is('mode after the next spin', (await state()).mode, 'BASE');
	},
	hold: async () => {
		await open(); await set(`e.stateBetDerived.updateIsTurbo(true, { persistent: true }); e.stateBet.turboLevel = 2`);
		await key('Space', { hold: 2600 }); await sleep(300); let now = await state(); is('turbo after the hold', [now.turbo, now.level, now.hold], [true, 2, false]);
		await over(1); await set(`e.stateBetDerived.updateIsTurbo(false, { persistent: true })`);
		await key('Space', { hold: 2600 }); await over(2); await sleep(300); now = await state(); is('no turbo left behind', [now.turbo, now.hold], [false, false]);
	},
	nospace: async () => {
		await open({ nospace: '1' }); await key('Space'); await sleep(600); await key('Space', { hold: 1500 }); await sleep(600);
		const now = await state(); is('plays', now.plays, 0); is('hold', now.hold, false);
	},
	heldmenu: async () => {
		await open(); await set(`e.stateUi.menuOpen = true`); await sleep(500); await key('Space', { hold: 1800, repeat: true }); await sleep(600);
		is('menu open', await js(`window.__ef.stateUi.menuOpen`), false); const now = await state(); is('plays', now.plays, 0); is('hold', now.hold, false);
		await key('Space'); await over(1); is('plays after a fresh press', (await state()).plays, 1);
		await key('Space', { hold: 2600, repeat: true }); await over(2); if ((await state()).hold) throw new Error('still holding');
	},
	region: async () => {
		await open({ nobuy: '1', noturbo: '1' }); await key('B', { modifiers: 8 }); await sleep(600); is('modal', (await state()).modal, null);
		const down = key('Space', { hold: 2600, repeat: true }); await sleep(1500); const mid = await state(); await down; is('holding, turbo', [mid.hold, mid.turbo], [true, false]); await over(1);
	},
	exact: async () => {
		await open(); await set(`e.stateBet.betAmount = 1.1; e.stateBet.balanceAmount = 110`); await js(`window.__SWAN_PANEL__({ name: 'buyBonus' }), 1`); await sleep(700);
		is('cards that can be bought', await js(`[...document.querySelectorAll('.ticket button')].map((b) => !b.disabled)`), [true, false, false, false]);
	},
	heldcard: async () => {
		await open({ book: 'base.fgA' }); await key('Space', { hold: 9000, repeat: true }); await sleep(400); await shot('heldcard'); let now = await state();
		is('hold after letting go', now.hold, false); if (now.idle) throw new Error('the round was over before the card was seen');
		for (let i = 0; i < 60 && !(await state()).idle; i++) { await key('Space'); await sleep(2500); }
		now = await state(); is('round over', now.idle, true); is('no turbo left behind', now.turbo, false); if (now.modal) throw new Error(`a notice: ${now.modal}`);
	},
	reload: async () => {
		await open({ book: 'reserve.fgALow', resume: '3', ended: '1' }); await sleep(800); await shot('reload'); const now = await state(); is('mode', now.mode, 'BASE'); is('BET', now.cost, 1); is('plays', now.plays, 0);
	},
};
let bad = 0;
for (const [name, run] of Object.entries(FLOWS)) {
	if (only.length && !only.includes(name)) continue;
	const start = Date.now();
	try { await run(); console.log(`OK   ${name} ${((Date.now() - start) / 1000).toFixed(0)}s`); } catch (error) { bad++; await shot(`${name}-failed`).catch(() => {}); console.log(`FAIL ${name}: ${error.message}`); }
}
process.exit(bad ? 1 : 0);
