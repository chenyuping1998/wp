#!/usr/bin/env node
/**
 * Plays dev-server rounds in one isolated headless Chrome and compares what the game SAYS with what the book pays.
 *
 *   node design/qa_tools/play.mjs --books base.digit2,base.swanAsleep [--size 1440x900] [--turbo 0|1|2] [--mode <not the book's own>]
 *        [--on "bidRead:0.7,paddleRaise:0.4"]  a shot N seconds after the event starts (every occurrence, up to --max per name)
 *        [--panels]  no round: the buy menu, a confirm card, rules, pay table, settings, bet menu, autoplay, a notice
 *        [--do "<shot>=<js>;;<shot>=<js>"]  no round: runs each script in the page, prints what it returns, then takes that shot
 *        [--every 0] [--timeout 180] [--out design/qa/<name>] [--resume k] [--replay [--again <x>x<y>]] [--keep-loading [--lang all]] [--social]
 *
 * Amounts are checked against the book, not against the game's own state: a sampler in the page lists every text that is
 * really drawn (visible pixi Text) during every event, and wantedTexts() below says what each event has to put on the
 * screen. Texts that may never appear at all (×0, a digit 0, "0 / 10") are listed too.
 *
 * One Chrome, one hard overall timeout, killed in `finally`. Needs `pnpm dev` (port 3070). No npm dependencies.
 * Writes trace.json (every book event with its start / end), shown.json (every amount the UI showed), errors.txt, *.png.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const arg = (name, fallback) => {
	const i = process.argv.indexOf(`--${name}`);
	return i >= 0 ? process.argv[i + 1] : fallback;
};
const flag = (name) => process.argv.includes(`--${name}`);
const books = arg('books', '').split(',').filter(Boolean);
const [vw, vh] = arg('size', '1440x900').split('x').map(Number);
const turbo = Number(arg('turbo', '0'));
/** the mode a round is bet in: the book's own (`warm.digit3`), unless --mode names another */
const modeOf = (book) => arg('mode') || (book.includes('.') ? book.split('.')[0] : 'base');
const timeoutS = Number(arg('timeout', '180'));
const every = Number(arg('every', '0'));
const maxShots = Number(arg('max', '3'));
const base = arg('url', 'http://localhost:3070');
const out = path.resolve(arg('out', `design/qa/run-${Date.now()}`));
const on = arg('on', '').split(',').filter(Boolean).map((s) => ({ type: s.split(':')[0], delay: Number(s.split(':')[1] ?? 0) }));
mkdirSync(out, { recursive: true });

const devBooks = JSON.parse(readFileSync(path.resolve(import.meta.dirname, '../../src/dev/devBooks.json'), 'utf8'));
const unknown = books.filter((book) => !devBooks[book]);
if (unknown.length) {
	console.error(`no such scenario: ${unknown.join(', ')}`);
	process.exit(2);
}
/** the way utils-shared/amount.ts writes it, for the currencies the runs use */
const FORMS = { USD: ['$', ''], MXN: ['MX$', ''], XSC: ['', ' SC'], XGC: ['', ' GC'] };
const [before, after] = FORMS[arg('currency', 'USD')] ?? ['', ''];
const money = (cents) => before + (cents / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + after;
const numberOf = (digits) => {
	const end = digits.findIndex((d) => !d);
	return digits.slice(0, end < 0 ? digits.length : end).join('');
};
/** what the player has to be able to read while each event plays (USD, bet 1): one entry per event of the book */
const wantedTexts = (events) => {
	let total = 0;
	return events.map((e, i) => {
		const x = (digits) => (numberOf(digits) ? [`×${numberOf(digits)}`] : []);
		switch (e.type) {
			case 'winInfo': return e.wins.length <= 4 ? e.wins.map((w) => money(w.win)) : [money(e.totalWin)];
			case 'updateTumbleWin': return [money(total + e.amount)];
			case 'paddleRaise': case 'swanCall': case 'saleStart': return x(e.digits);
			case 'bidRead': return e.value > 1 ? [`${money(e.lineWin)} × ${e.value}`, `×${e.value}`, money(events[i + 1].amount)] : [];
			case 'setWin': return e.winLevel >= 2 ? [money(e.amount)] : [];
			case 'wincap': return [money(e.amount)];
			case 'setTotalWin': total = e.amount; return [money(e.amount)];
			case 'updateFreeSpin': return [`${e.amount + 1} / ${e.total}`];
			case 'saleCount': return [`${Math.min(e.count, e.target)} / ${e.target}`];
			case 'freeSpinEnd': return [money(e.amount)];
			default: return [];
		}
	});
};
/** the events that give the WIN field its next amount */
const AMOUNTS = new Set(['updateTumbleWin', 'setWin', 'setTotalWin', 'bidRead', 'freeSpinEnd', 'finalWin']);
const NEVER = [/^×0/, /^0$/, /^0 \/ (?!20$)/, /\{\w+\}/, /undefined|NaN/, /Early Bid/i, /^[–-]$/];
const SAMPLER = `(() => {
	const seen = (window.__QA_TEXTS__ = {});
	clearInterval(window.__QA_TIMER__);
	const walk = (node, alpha, out) => {
		if (!node.visible) return;
		const a = alpha * node.alpha;
		if (a < 0.25) return;
		if (typeof node.text === 'string' && node.text) out.push(node.text.replace(/[\u2066-\u2069]/g, ''));
		for (const child of node.children ?? []) walk(child, a, out);
	};
	window.__QA_TIMER__ = setInterval(() => {
		const stage = window.__ef.stateApp.pixiApplication?.stage;
		if (!stage) return;
		const enter = (window.__HM_TRACE__ ?? []).filter((r) => r.phase === 'enter').length - 1;
		const out = [];
		walk(stage, 1, out);
		const slot = (seen[enter] ??= {});
		for (const text of out) slot[text] = (slot[text] ?? 0) + 1;
	}, 25);
	return true;
})()`;

const port = 9400 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `swan-qa-${process.pid}-${Date.now()}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
	'--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check',
	`--window-size=${vw},${vh}`, '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', '--mute-audio',
	'--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank',
], { stdio: 'ignore' });
const cleanup = () => {
	try { chrome.kill('SIGKILL'); } catch {}
	try { rmSync(profile, { recursive: true, force: true }); } catch {}
};
process.on('exit', cleanup);
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(130));
const overall = setTimeout(() => { console.error('[qa] overall timeout'); process.exit(2); }, (timeoutS * Math.max(1, books.length) + 90) * 1000);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 80 && !wsUrl; i++) {
	try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { await sleep(250); }
}
if (!wsUrl) { console.error('[qa] Chrome did not open its port'); process.exit(2); }
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j); });
let id = 0;
const pending = new Map();
const errors = [];
ws.addEventListener('message', (ev) => {
	const msg = JSON.parse(ev.data);
	if (msg.id && pending.has(msg.id)) {
		const { resolve, reject } = pending.get(msg.id);
		pending.delete(msg.id);
		msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
	} else if (msg.method === 'Runtime.exceptionThrown') errors.push(`EXCEPTION ${msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text}`.slice(0, 700));
	else if (msg.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(msg.params.type)) {
		const text = msg.params.args.map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 500);
		if (!/favicon|Uncompiled message|lingui/i.test(text)) errors.push(`${msg.params.type.toUpperCase()} ${text}`);
	}
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
	pending.set(++id, { resolve, reject });
	ws.send(JSON.stringify({ id, method, params, sessionId }));
});
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const cdp = (m, p) => send(m, p, sessionId);
await cdp('Page.enable');
await cdp('Page.bringToFront').catch(() => {});
await cdp('Emulation.setFocusEmulationEnabled', { enabled: true }).catch(() => {});
await cdp('Runtime.enable');
await cdp('Emulation.setDeviceMetricsOverride', { width: vw, height: vh, deviceScaleFactor: vw < 700 ? 2 : 1, mobile: vw < 700 });
const evaluate = async (expression) => {
	const { result, exceptionDetails } = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
	if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'evaluate failed');
	return result.value;
};
const shot = async (name) => {
	const grab = cdp('Page.captureScreenshot', { format: 'jpeg', quality: 86 });
	const got = await Promise.race([grab, sleep(8000).then(() => null)]);
	if (got) writeFileSync(path.join(out, `${name}.jpg`), Buffer.from(got.data, 'base64'));
	else errors.push(`QA screenshot ${name} timed out`);
};

let failed = 0;
const report = [];
// --keep-loading takes a list of languages (--lang en,de or all): the card once in each
const LANGS = ['en', 'ar', 'de', 'es', 'fi', 'fr', 'hi', 'id', 'ja', 'ko', 'pl', 'pt', 'ru', 'tr', 'vi', 'zh'];
const cards = flag('keep-loading') ? (arg('lang') === 'all' ? LANGS : (arg('lang') ?? 'en').split(',')) : null;
const turns = [...(cards ?? (books.length ? books : ['']))];
const again = {};
for (const turn of turns) {
	const book = cards ? '' : turn;
	const lang = cards ? turn : arg('lang');
	const q = new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: arg('currency', 'USD'), device: vw < 700 ? 'mobile' : 'desktop', hmdebug: '1' });
	// a resumed round starts by itself when the loading screen goes: it has to go by the player's tap, not by the dev flag
	const byTap = !!arg('resume');
	if (!flag('keep-loading') && !byTap) q.set('skipLoading', '1');
	if (book) q.set('book', book);
	if (arg('resume')) q.set('resume', arg('resume'));
	if (lang) q.set('lang', lang);
	if (flag('social')) q.set('social', 'true');
	if (flag('replay')) for (const [k, v] of Object.entries({ replay: 'true', game: 'g', version: '1', mode: modeOf(book), event: '1', amount: '1000000' })) q.set(k, v);
	await cdp('Page.navigate', { url: `${base}/?${q}` });
	let ready = false;
	for (let i = 0; i < 240 && !ready; i++) {
		ready = await evaluate(`(() => { const ef = window.__ef; return !!(ef && window.__HM_EMIT__ && ef.stateApp && ef.stateApp.loaded ${flag('keep-loading') || byTap ? '' : '&& !ef.stateLayout.showLoadingScreen'}); })()`).catch(() => false);
		if (!ready) await sleep(400);
	}
	if (!ready) { errors.push(`${book}: the game never became ready`); await shot(`${book || 'boot'}-stuck`); failed++; continue; }
	if (flag('keep-loading')) {
		await sleep(2500);
		await shot(`loading-card-${vw}x${vh}-${lang ?? 'en'}`);
		// what a reader gets: the real size of the running text, and whether anything runs out of its card or the window
		const card = await evaluate(`(() => {
			const stage = document.querySelector('.swan-stage');
			const fit = stage.getBoundingClientRect().height / stage.offsetHeight;
			const bad = [];
			const on = { l: 0, t: 0, r: innerWidth, b: innerHeight };
			for (const panel of [...document.querySelectorAll('.swan-panel'), document.querySelector('.swan-foot')]) {
				const box = panel.getBoundingClientRect(), edge = parseFloat(getComputedStyle(panel).borderTopWidth) * fit * 0.55;
				if (box.left < on.l - 1 || box.top < on.t - 1 || box.right > on.r + 1 || box.bottom > on.b + 1) bad.push('a card leaves the window');
				for (const el of panel.querySelectorAll('h2, p')) {
					if (!el.offsetHeight) continue;
					const range = document.createRange(); range.selectNodeContents(el);
					for (const r of range.getClientRects()) if (r.left < box.left + edge || r.right > box.right - edge || r.top < box.top + edge || r.bottom > box.bottom - edge) { bad.push('words over the frame: ' + el.textContent.slice(0, 24)); break; }
				}
			}
			const foot = document.querySelector('.swan-foot').getBoundingClientRect(), studio = document.querySelector('.swan-studio').getBoundingClientRect();
			if (foot.left < studio.right && foot.bottom > studio.top) bad.push('the foot covers the studio line');
			const p = document.querySelector('.swan-panel p');
			return { px: Math.round(parseFloat(getComputedStyle(p).fontSize) * fit * 10) / 10, shown: !!p.offsetHeight, fit: Math.round(fit * 100) / 100, bad };
		})()`);
		if (card.bad.length || (card.shown && card.px < (vw >= 1500 ? 16 : 13))) failed++;
		console.log(`card ${vw}x${vh} ${lang ?? 'en'}: text ${card.shown ? card.px + ' px' : 'titles only'}, scaled ${card.fit}${card.bad.length ? ' BAD ' + card.bad.join(' | ') : ''}`);
		continue;
	}
	const listen = async () => {
		await evaluate('window.__HM_TRACE__ = []; (window.__SWAN_SHOWN__ || []).length = 0; true');
		await evaluate(SAMPLER);
		if (turbo) await evaluate(`window.__SWAN_TURBO__ ? window.__SWAN_TURBO__(${turbo}) : window.__HM_TURBO__(true)`);
	};
	let early = 0;
	if (byTap) {
		await listen();
		await sleep(2500);
		early = await evaluate('window.__HM_TRACE__.length');
	}
	await sleep(700);
	// the first-screen card: tap it until it has gone (a vite reload can bring it back), and say so when it will not go
	let intro = true;
	for (let i = 0; i < 24 && intro; i++) {
		if (i % 6 === 0) await evaluate(`document.querySelector('.swan-intro')?.click(); true`).catch(() => {});
		await sleep(500);
		intro = await evaluate(`!!document.querySelector('.swan-intro')`).catch(() => true);
	}
	if (intro) {
		await shot(`${book || 'boot'}-intro-stuck`);
		console.error(`FAIL ${book || 'boot'}: the first-screen card is still up 12 s after the first of 4 taps (was src/ edited meanwhile?)`);
		failed++;
		continue;
	}
	if (!byTap) {
		await sleep(2200);
		await listen();
	}
	if (book && !byTap) await evaluate(`window.__HM_BETMODE__('${modeOf(book).toUpperCase()}')`);
	await shot(`${book || 'boot'}-0`);
	for (const step of arg('do', '').split(';;').filter(Boolean)) {
		const at = step.indexOf('=');
		const said = await evaluate(step.slice(at + 1));
		if (said !== undefined && said !== null) console.log(`${step.slice(0, at)}: ${typeof said === 'string' ? said : JSON.stringify(said)}`);
		await sleep(900);
		await shot(step.slice(0, at));
	}
	if (flag('panels')) for (const [name, modal] of Object.entries({
		buy: { name: 'buyBonus' }, confirm: null, rules: { name: 'gameRules' }, paytable: { name: 'payTable' }, settings: { name: 'settings' },
		bet: { name: 'betAmountMenu' }, autoplay: { name: 'autoSpin' }, notice: { name: 'message', message: 'insufficientFunds' },
	})) {
		await evaluate(`window.__SWAN_PANEL__(${JSON.stringify(modal ?? { name: 'buyBonus' })}), 1`);
		if (!modal) { await sleep(700); await evaluate(`document.querySelectorAll('.ticket button')[1]?.click(), 1`); }
		await sleep(900);
		await shot(`panel-${name}`);
		const more = await evaluate(`(() => { const els = [...document.querySelectorAll('*')].filter((e) => e.scrollHeight > e.clientHeight + 40 && /auto|scroll/.test(getComputedStyle(e).overflowY) && e.clientHeight > 120); const e = els.at(-1); if (!e) return 0; window.__E__ = e; return Math.ceil(e.scrollHeight / e.clientHeight); })()`);
		for (let page = 1; page < Math.min(more, 9); page++) {
			await evaluate(`window.__E__.scrollTop = ${page} * window.__E__.clientHeight * 0.92, 1`);
			await sleep(250);
			await shot(`panel-${name}-${page}`);
		}
		await evaluate('window.__SWAN_PANEL__(null), 1');
		await sleep(400);
	}
	if (!book) continue;
	if (flag('replay')) await evaluate(`(() => { const b = document.querySelector('[data-qa="replay-start"], .replay-start'); if (b) b.click(); return !!b; })()`);
	else if (!arg('resume')) await evaluate(`window.__HM_EMIT__({ type: 'bet' }); true`);
	const start = Date.now();
	const queue = [];
	const counts = {};
	let seen = 0, done = false, lastEvery = 0, reloaded = false;
	while (Date.now() - start < timeoutS * 1000) {
		const got = await evaluate(`window.__HM_TRACE__ ? JSON.stringify({ all: window.__HM_TRACE__.length, rows: window.__HM_TRACE__.slice(${seen}) }) : 'null'`).catch(() => 'null');
		const trace = JSON.parse(got);
		if (!trace || trace.all < seen) { reloaded = true; break; }
		const rows = trace.rows;
		seen += rows.length;
		for (const row of rows) if (row.phase === 'enter') for (const rule of on) if (rule.type === row.type) {
			const key = `${rule.type}@${rule.delay}`;
			if ((counts[key] = (counts[key] ?? 0) + 1) <= maxShots) queue.push({ at: Date.now() + rule.delay * 1000, name: `${book}-${rule.type}${counts[key]}-${rule.delay}` });
		}
		const due = queue.findIndex((s) => s.at <= Date.now());
		if (due >= 0) await shot(queue.splice(due, 1)[0].name);
		else if (every && (Date.now() - start) / 1000 - lastEvery >= every) { lastEvery = (Date.now() - start) / 1000; await shot(`${book}-t${lastEvery.toFixed(1).padStart(5, '0')}`); }
		else await sleep(30);
		if (rows.some((r) => r.type === 'finalWin' && r.phase === 'exit')) { done = true; break; }
	}	if (reloaded) {
		// somebody saved a file the page uses: the round is gone, not wrong. Once more, at the end
		again[turn] = (again[turn] ?? 0) + 1;
		console.log(`RELOADED ${book}: vite reloaded the page during the round${again[turn] < 3 ? ', played again at the end' : ''}`);
		if (again[turn] < 3) turns.push(turn);
		else failed++;
		continue;
	}

	// --again (with --replay): the replay-again button is clicked (where it stands is given: 1026x740 at 1280x800). The second run has to be the first one over again
	let secondRun = null;
	if (done && flag('again')) {
		await sleep(1200);
		const [x, y] = arg('again').split('x').map(Number);
		for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await cdp('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 }), await sleep(60);
		const first = seen;
		for (const until = Date.now() + timeoutS * 1000; Date.now() < until && !secondRun; await sleep(200)) {
			const rows = JSON.parse(await evaluate('JSON.stringify(window.__HM_TRACE__)'));
			if (!rows.slice(first).some((r) => r.type === 'finalWin' && r.phase === 'exit')) continue;
			const names = (list) => list.filter((r) => r.phase === 'enter').map((r) => r.type).join();
			secondRun = names(rows.slice(first)) === names(rows.slice(0, first)) ? 'same' : 'different';
		}
	}
	await sleep(700);
	await shot(`${book}-end`);
	const res = JSON.parse(await evaluate(`JSON.stringify({ trace: window.__HM_TRACE__, shown: window.__SWAN_SHOWN__ || [], check: window.__SWAN_CHECK__ ? window.__SWAN_CHECK__() : null, cast: window.__SWAN_CAST__ ? window.__SWAN_CAST__().log : null })`));
	writeFileSync(path.join(out, `${book}-trace.json`), JSON.stringify(res.trace));
	writeFileSync(path.join(out, `${book}-shown.json`), JSON.stringify({ shown: res.shown, check: res.check, cast: res.cast }, null, 1));
	const bad = [...(res.check?.problems ?? [])];
	if (early) bad.push(`${early} events played behind the first-screen card`);
	if (flag('again') && secondRun !== 'same') bad.push(`replay again: ${secondRun ?? 'never started or never ended'}`);
	const texts = JSON.parse(await evaluate('JSON.stringify(window.__QA_TEXTS__ ?? {})'));
	const state = devBooks[book][0].state;
	const from = arg('resume') ? Number(arg('resume')) : null;
	const played = from !== null || flag('replay') ? [{ type: 'createBonusSnapshot' }, ...state.slice(from ?? 0)] : state;
	let read = 0;
	const wanted = from !== null ? [[], ...wantedTexts(state).slice(from)] : flag('replay') ? [[], ...wantedTexts(state)] : wantedTexts(state);
	// a replay's bar shows the round's summary in place of the WIN field: no running total, but the round's total win
	if (flag('replay')) {
		wanted.forEach((_, i) => ['updateTumbleWin', 'setTotalWin'].includes(played[i]?.type) && (wanted[i] = []));
		const all = Object.assign({}, ...Object.values(texts));
		const pays = money(devBooks[book][0].payoutMultiplier);
		read++;
		if (!all[pays]) bad.push(`replay card: the round's total win ${pays} was never on the screen`);
	}
	wanted.forEach((list, i) => {
		// an event of 0 ms is on the screen in the next one; the WIN field counts up to its amount until the next amount comes
		let last = i + 1;
		if (played[i]?.type === 'updateTumbleWin') while (last < wanted.length - 1 && !AMOUNTS.has(played[last + 1]?.type)) last++;
		// the gavel gives WIN its next amount when it lands, not when the event starts
		if (played[i]?.type === 'updateTumbleWin' && played[last + 1]?.type === 'bidRead') last++;
		const during = Object.assign({}, ...Array.from({ length: last - i + 1 }, (_, k) => texts[i + k] ?? {}));
		for (const text of list) {
			read++;
			if (!during[text]) bad.push(`event ${i} ${played[i].type}: "${text}" was never on the screen`);
		}
	});
	for (const [i, slot] of Object.entries(texts)) for (const text of Object.keys(slot)) if (NEVER.some((rule) => rule.test(text))) bad.push(`event ${i} ${played[i]?.type}: "${text}" may never be shown`);
	writeFileSync(path.join(out, `${book}-texts.json`), JSON.stringify(texts));
	if (!done || bad.length) failed++;
	const line = `${done ? 'done' : 'TIMEOUT'} ${book} ${((Date.now() - start) / 1000).toFixed(1)}s ${bad.length ? `MISMATCH (${bad.length}) ` + bad.slice(0, 4).join(' | ') : `${read} texts of the book read on screen, table matches`}`;
	report.push(line);
	console.log(line);
}
writeFileSync(path.join(out, 'errors.txt'), errors.join('\n'));
if (errors.length) console.log(`page errors (${errors.length}):\n  ` + [...new Set(errors)].slice(0, 12).join('\n  '));
console.log(`[qa] output ${out}`);
clearTimeout(overall);
process.exit(failed ? 1 : 0);
