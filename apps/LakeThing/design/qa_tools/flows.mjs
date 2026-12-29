#!/usr/bin/env node
/**
 * The things a player can do BETWEEN rounds that once went wrong here, each played for real in one headless Chrome (real key
 * events, real clicks on the panels) and checked. node design/qa_tools/flows.mjs [--only space,refused] [--out design/qa/flows]
 *      [--url http://localhost:3072]
 *
 *   card      M and Shift+Up on the opening card reach nothing under it; a Space held down closes it and bets nothing, and the
 *             next press of Space does
 *   doubletap two quick taps on the opening card, on Spin's place and on the card's own line, 60, 250 and 500 ms apart: no bet;
 *             the first tap after the cover is over does bet; and a press that began on the cover does not
 *   lostkey   Space held, then the page loses the keyboard, the tab is hidden, or the release goes to a text field: it stops
 *   panels    menu, autoplay panel, a failure notice: no shortcut steps the stake, buys, starts autoplay or takes their place
 *   closing   the end of a round fails once: paid all the same, no notice; twice: a notice, autoplay over, no further bet
 *   noanswer  a bet that is never answered, then the end of a round that is not: 30 s, then the notice, and nothing else asked for
 *   badlink   a replay link with a mode that is not this game's: its notice, and no empty replay card after OK
 *   coin      a replay in XSC without social=true speaks as social play does; the same link in USD does not
 *   boost     a feature bought with GAP IN THE MIDDLE on: it is on again afterwards, and BET shows its price
 *   refused   a refused purchase (ERR_IPB): a notice, the old table, BET back to what it was, and the next spin plays
 *   hold      turbo chosen by the player survives a held Space; without it the hold leaves no turbo behind
 *   nospace   a jurisdiction without the space bar: neither a press nor a hold bets
 *   heldmenu  Space held on the open menu closes it and nothing more: the keyboard's repeats do not bet
 *   region    a jurisdiction without buying and turbo: Shift+B opens nothing, a held Space plays without turbo
 *   exact     a balance of exactly the price (1.1 x 100) can buy
 *   heldcard  Space held (with the keyboard's repeats) while a feature starts: its card stays up to be read, and a fresh press goes on
 *   reload    the last round was a finished purchase: BET opens on the stake, not on the purchase
 * Needs `pnpm dev` (port 3072).
 */
import { spawn } from 'node:child_process';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (name, fallback) => { const i = process.argv.indexOf(`--${name}`); return i >= 0 ? process.argv[i + 1] : fallback; };
const base = arg('url', 'http://localhost:3072');
const only = arg('only', '').split(',').filter(Boolean);
const out = path.resolve(arg('out', 'design/qa/flows'));
mkdirSync(out, { recursive: true });
const port = 9900 + Math.floor(Math.random() * 90);
const profile = path.join(tmpdir(), `lake-flows-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--window-size=1280,800', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} });
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(130));
setTimeout(() => { console.error('overall timeout'); process.exit(2); }, 900_000);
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
const KEYS = { Space: [' ', 'Space', 32], Enter: ['Enter', 'Enter', 13], m: ['m', 'KeyM', 77], A: ['A', 'KeyA', 65], I: ['I', 'KeyI', 73], B: ['B', 'KeyB', 66], Up: ['ArrowUp', 'ArrowUp', 38] };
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
	const q = new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: 'desktop', lakedebug: '1', ...(card ? {} : { skipLoading: '1' }), ...extra });
	await cdp('Page.navigate', { url: `${base}/?${q}` });
	await until(`!!(window.__ef?.stateApp?.loaded ${card ? '' : '&& !window.__ef.stateLayout.showLoadingScreen'})`, 60_000, 'the game to load');
	await sleep(2500);
	if (!card) { await key('Enter'); await sleep(2200); }
};
/** the round is over: nothing asked for, nothing playing */
const over = (plays, ms = 60_000) => until(`(window.__plays ?? 0) >= ${plays} && window.__ef.stateXstateDerived.isIdle()`, ms, `round ${plays} to end`);
const click = (selector, i = 0) => js(`(() => { const el = [...document.querySelectorAll(${JSON.stringify(selector)})].filter((b) => b.getBoundingClientRect().width)[${i}]; if (!el) return 'nothing at ${selector.replace(/'/g, '')}'; el.click(); return 'ok'; })()`);
const buy = async () => {
	await js(`window.__LAKE_PANEL__({ name: 'buyBonus' }), 1`); await sleep(700);
	await click('.ticket button', 0); await sleep(700);
	const said = await click('[data-test=confirm-button]'); if (said !== 'ok') throw new Error(said);
};
const set = (code) => js(`(() => { const e = window.__ef; ${code}; return 1; })()`);
const is = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${what}: ${JSON.stringify(got)}, wanted ${JSON.stringify(want)}`); };

const FLOWS = {
	card: async () => {
		await open({}, true);
		const before = await state();
		for (const press of [['m'], ['Up', { modifiers: 8 }]]) { await key(...press); await sleep(700); }
		await shot('card'); let now = await state(); is('loading screen', now.loading, before.loading); is('bet', now.bet, before.bet);
		await key('Space', { hold: 3200, repeat: true }); await sleep(900); await shot('card-gone'); now = await state();
		is('card and loading screen after Space', [await js(`!!document.querySelector('.lake-intro')`), now.loading], [false, false]); is('plays, holding', [now.plays, now.hold], [0, false]);
		await key('Space'); await over(1); is('plays after a fresh press', (await state()).plays, 1);
	},
	doubletap: async () => {
		const tap = async ({ x, y }, down = true, up = true) => { if (down) await cdp('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 }); if (down && up) await sleep(40); if (up) await cdp('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 }); };
		const plate = () => js(`(() => { const r = document.querySelector('.lake-cta').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; })()`);
		const armed = () => until(`!!document.querySelector('.lake-intro.armed') && !document.querySelector('.lake-cta.waiting')`, 30_000, 'the card');
		const cover = `(() => { let on; const walk = (n) => { if (n.label === 'scene-cover') on = n.visible; for (const c of n.children ?? []) walk(c); }; walk(window.__ef.stateApp.pixiApplication.stage); return on; })()`;
		await open(); const spin = await js(`(() => { let at; const walk = (n) => { if (n.label === 'bar:spin') { const b = n.getBounds(); at = { x: b.x + b.width / 2, y: b.y + b.height / 2 }; } for (const c of n.children ?? []) walk(c); }; walk(window.__ef.stateApp.pixiApplication.stage); return at; })()`);
		for (const where of ['spin', 'line']) for (const gap of [60, 250, 500]) {
			await open({}, true); await armed(); const at = where === 'spin' ? spin : await plate();
			await tap(at); await sleep(gap); await tap(at); await sleep(2600); is(`plays after two taps on ${where}, ${gap} ms apart`, (await state()).plays, 0);
		}
		// open again the moment the cover is over
		await until(`${cover} === false`, 5000, 'the cover to be over'); await tap(spin); await over(1); is('plays after a tap on the table', (await state()).plays, 1);
		await open({}, true); await armed(); await tap(spin); await sleep(400); is('the cover is over the page', await js(cover), true); await tap(spin, true, false);
		await until(`${cover} === false`, 5000, 'the cover to be over'); await sleep(200); await tap(spin, false, true); await sleep(1200); is('plays after a press that began on the cover', (await state()).plays, 0);
	},
	lostkey: async () => {
		const lose = {
			'the page round the game is clicked': `window.dispatchEvent(new Event('blur'))`,
			'the tab is hidden': `Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }), document.dispatchEvent(new Event('visibilitychange')), delete document.hidden`,
			'the release goes to a text field': `(() => { const field = document.body.appendChild(document.createElement('input')); field.focus(); })()`,
		};
		for (const [what, how] of Object.entries(lose)) {
			await open({ book: 'dead' }); const down = key('Space', { hold: 1700, repeat: true }); await sleep(1200); is(`holding before ${what}`, (await state()).hold, true);
			await js(`${how}, 1`); if (!what.includes('field')) { await sleep(150); is(`holding when ${what}`, (await state()).hold, false); }
			await down; await sleep(200); const { plays } = await state(); await until(`window.__ef.stateXstateDerived.isIdle()`, 20_000, 'the round to end'); await sleep(4000);
			const now = await state(); is(`plays 4 s after, when ${what}`, now.plays, plays); is('holding, turbo', [now.hold, now.turbo], [false, false]);
		}
	},
	panels: async () => {
		const PANELS = {
			menu: ['e.stateUi.menuOpen = true', 'e.stateUi.menuOpen'], autoplay: [null, 'e.stateUi.barPanelOpen'],
			failure: [`e.stateModal.modal = { name: 'error', error: new Error('gone') }`, `e.stateModal.modal?.name === 'error'`],
			notice: [`e.stateModal.modal = { name: 'message', message: 'insufficientFunds' }`, `e.stateModal.modal?.name === 'message'`],
		};
		for (const [what, [show, there]] of Object.entries(PANELS)) {
			await open(); if (show) await set(show); else await key('A', { modifiers: 8 }); await sleep(500); is(`${what} open`, await js(`((e) => !!(${there}))(window.__ef)`), true);
			const before = await state();
			for (const press of ['Up', 'B', 'I', 'A']) { await key(press, { modifiers: 8 }); await sleep(250); }
			await shot(`panels-${what}`); const now = await state(); is(`${what}: bet, modal, plays`, [now.bet, now.modal, now.plays], [before.bet, before.modal, 0]);
			is(`${what} still open`, await js(`((e) => !!(${there}))(window.__ef)`), true);
		}
	},
	closing: async () => {
		await open({ book: 'smallWin' }); await js(`window.__line = { end: ['fail', 'ok'] }, 1`); await key('Space'); await over(1); await sleep(300); let now = await state();
		is('asked for twice, no notice', [await js('window.__ends'), now.modal], [2, null]); if (now.balance <= 999) throw new Error(`the win is not in the balance: ${now.balance}`);
		await open({ book: 'smallWin' }); await js(`window.__line = { end: ['fail'] }, 1`); await set(`e.stateBet.autoSpinsCounter = 10; e.stateBet.autoSpinsLossLimitAmount = Infinity; e.stateBet.autoSpinsSingleWinLimitAmount = Infinity; e.eventEmitter.broadcast({ type: 'autoBet' })`);
		await until(`window.__ef.stateModal.modal?.name === 'error'`, 40_000, 'the notice'); await sleep(5000); await shot('closing'); now = await state();
		is('asked for twice, one bet, autoplay over', [await js('window.__ends'), now.plays, await js('window.__ef.stateBet.autoSpinsCounter'), now.modal], [2, 1, 0, 'error']);
		await key('Space'); await key('I', { modifiers: 8 }); await sleep(500); now = await state(); is('the notice stays, nothing is bet', [now.modal, now.plays], ['error', 1]);
	},
	noanswer: async () => {
		for (const kind of ['play', 'end']) {
			await open({ book: 'smallWin' }); await js(`window.__line = { ${kind}: ['hang'] }, 1`); const start = Date.now(); const down = key('Space', { hold: 2500, repeat: true });
			await until(`window.__ef.stateModal.modal?.name === 'error'`, 45_000, `the notice (${kind})`); await down; const took = (Date.now() - start) / 1000; await sleep(2500); await shot(`noanswer-${kind}`); const now = await state();
			if (took < 29 || took > 42) throw new Error(`${kind}: the notice came after ${took.toFixed(1)} s`);
			is(`${kind}: bets, ends, holding, idle`, [now.plays, (await js('window.__ends')) ?? 0, now.hold, now.idle], [1, kind === 'end' ? 1 : 0, false, true]);
		}
	},
	badlink: async () => {
		const link = { replay: 'true', game: 'g', version: '1', event: '1', amount: '1000000', book: 'smallWin' };
		await open({ ...link, mode: 'super' }); is('notice', (await state()).modal, 'error'); await click('.lake-error .ok'); await sleep(900); await shot('badlink');
		is('notice, replay card', [(await state()).modal, await js(`!!document.querySelector('.replay-card')`)], [null, false]);
		await key('Space', { hold: 1200, repeat: true }); for (const press of ['A', 'B', 'Up']) { await key(press, { modifiers: 8 }); await sleep(250); } await sleep(700); const now = await state(); is('nothing to play with behind it', [now.plays, now.modal, now.bet], [0, null, 1]);
		await open({ ...link, mode: 'base' }); is('a good link has its card', await js(`!!document.querySelector('.replay-card')`), true);
	},
	coin: async () => {
		const link = { replay: 'true', game: 'g', version: '1', event: '1', amount: '1000000', book: 'smallWin', mode: 'base' };
		for (const [currency, wanted] of [['XSC', true], ['USD', false]]) { await open({ ...link, currency }); await shot(`coin-${currency}`); is(`${currency}: Base Play`, /Base Play/i.test(await js(`document.querySelector('.replay-card').innerText`)), wanted); }
	},
	boost: async () => {
		await open(); await set(`e.stateBet.activeBetModeKey = 'TWOLOGS'; e.stateBetDerived.updateIsTurbo(true, { persistent: true })`);
		const cost = (await state()).cost; is('TWOLOGS price', cost, 6);
		await buy(); await over(1, 150_000); await sleep(500); await shot('boost');
		const now = await state(); is('mode', now.mode, 'TWOLOGS'); is('BET', now.cost, 6);
	},
	refused: async () => {
		await open(); await key('Space'); await over(1); const was = await state(); const table = await js(`JSON.stringify(window.__LAKE_CHECK__().now)`); await shot('refused-before');
		await js(`window.__refuse = 'ERR_IPB', 1`); await buy(); await sleep(2600); await shot('refused');
		const now = await state(); is('mode', now.mode, 'BASE'); is('BET', now.cost, was.cost); if (!now.modal) throw new Error('no notice');
		is('table', await js(`JSON.stringify(window.__LAKE_CHECK__().now)`), table);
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
		await open(); await set(`e.stateBet.betAmount = 1.1; e.stateBet.balanceAmount = 110`); await js(`window.__LAKE_PANEL__({ name: 'buyBonus' }), 1`); await sleep(700);
		is('cards that can be bought', await js(`[...document.querySelectorAll('.ticket button')].map((b) => !b.disabled)`), [true, false, false, false]);
	},
	heldcard: async () => {
		await open({ book: 'base.trigHold' }); await key('Space', { hold: 9000, repeat: true }); await sleep(400); await shot('heldcard'); let now = await state();
		is('hold after letting go', now.hold, false); if (now.idle) throw new Error('the round was over before the card was seen');
		for (let i = 0; i < 60 && !(await state()).idle; i++) { await key('Space'); await sleep(2500); }
		now = await state(); is('round over', now.idle, true); is('no turbo left behind', now.turbo, false); if (now.modal) throw new Error(`a notice: ${now.modal}`);
	},
	reload: async () => {
		await open({ book: 'holdstill.feature', resume: '3', ended: '1' }); await sleep(800); await shot('reload'); const now = await state(); is('mode', now.mode, 'BASE'); is('BET', now.cost, 1); is('plays', now.plays, 0);
	},
};
let bad = 0;
for (const [name, run] of Object.entries(FLOWS)) {
	if (only.length && !only.includes(name)) continue;
	const start = Date.now();
	try { await run(); console.log(`OK   ${name} ${((Date.now() - start) / 1000).toFixed(0)}s`); } catch (error) { bad++; await shot(`${name}-failed`).catch(() => {}); console.log(`FAIL ${name}: ${error.message}`); }
}
process.exit(bad ? 1 : 0);
