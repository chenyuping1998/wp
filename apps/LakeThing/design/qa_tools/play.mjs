#!/usr/bin/env node
/**
 * Plays dev-server rounds in one isolated headless Chrome and compares what the game SAYS with what the book pays.
 *
 *   node design/qa_tools/play.mjs --books base.stirHit,base.trigHold [--size 1440x900] [--turbo 0|1|2] [--mode <not the book's own>]
 *        [--on "lakeStir:0.2,lakePay:0.7"]  a shot N seconds after the event starts (every occurrence, up to --max per name)
 *        [--panels]  no round: the buy menu, a confirm card, rules, pay table, settings, bet menu, autoplay, a notice
 *        [--do "<shot>=<js>;;<shot>=<js>"]  no round: runs each script in the page, prints what it returns, then takes that shot
 *        [--every 0] [--timeout 180] [--out design/qa/<name>] [--resume k] [--replay [--again <x>x<y>]] [--keep-loading [--lang all]] [--social] [--query minround=4000&nobuy=1]
 *
 * Amounts are checked against the book, not against the game's own state: a sampler in the page lists every text that is
 * really drawn (visible pixi Text) during every event, and wantedTexts() below says what each event has to put on the
 * screen. Texts that may never appear at all (×0, "0 / 10", an unfilled {hole}) are listed too.
 *
 * One Chrome, one hard overall timeout, killed in `finally`. Needs `pnpm dev` (port 3072). No npm dependencies.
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
/** the mode a round is bet in: the book's own (`tipoff.dead`), unless --mode names another */
const modeOf = (book) => arg('mode') || (book.includes('.') ? book.split('.')[0] : 'base');
const timeoutS = Number(arg('timeout', '180'));
const every = Number(arg('every', '0'));
const maxShots = Number(arg('max', '3'));
const base = arg('url', 'http://localhost:3072');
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
/** a number on the wall, as components/LakeRow.svelte writes it */
const figure = (value) => new Intl.NumberFormat(`${arg('lang', 'en')}-u-nu-latn`).format(value).replace(/\s/g, '\u00a0');
const CAP = 2_500_000;
/** beside a total that is more than the round can pay, on two lines. In other languages than English it is not looked for */
const CAPPED = 'MAX WIN 25,000×';
const ENGLISH = arg('lang', 'en') === 'en';
const { applyEvent, emptyView } = await import('../../src/game/roundView.ts');
const { segmentsOf } = await import('../../src/game/segments.ts');
/** what the wall says: a stool its tenth, a cabinet every number of its own and what they make together, as soon as it stands */
const lakeTexts = (view) => segmentsOf(view.lake).flatMap(({ from, to, values, product }) => {
	if (view.feature === 'hold' && values.every((value) => value === 1)) return values.map(String);
	if (from === to) return [`${figure(product / 10)}×`];
	return [...values.map(String), `${figure(product)}×`];
});
const boardTexts = (view) => (view.board ?? []).flat().flatMap((cell) => (cell.value === undefined ? [] : [cell.name === 'J' ? `+${cell.value}` : `${cell.value}`]));
/** what the player has to be able to read while each event plays (USD, bet 1): one entry per event of the book */
const wantedTexts = (events) => {
	let view = emptyView();
	return events.map((e) => {
		const was = view;
		view = applyEvent(view, e);
		switch (e.type) {
			case 'winInfo': {
				// each no more than what is left under the cap; one that comes after it says nothing
				let room = CAP - was.total - was.tumble;
				return e.wins.flatMap(({ win }) => {
					const amount = Math.min(room, win);
					room -= amount;
					return amount > 0 ? [money(amount)] : [];
				});
			}
			case 'reveal': case 'tumbleBoard': case 'lakeStir': case 'jamBurst': return [...lakeTexts(view), ...boardTexts(view)];
			case 'lakePay': return e.segments.filter(({ amount }) => amount > 0).map(({ from, to, product }) => (from === to ? `${figure(product / 10)}×` : `${figure(product)}×`)).concat(was.total + was.tumble + e.amount > CAP && ENGLISH ? [CAPPED] : []);
			case 'backsGrow': return [...view.lake.map(String), `${figure(e.product)}×`, ...(was.total + was.tumble + e.product * 100 > CAP && ENGLISH ? [CAPPED] : [])];
			case 'updateTumbleWin': return [money(view.total + e.amount)];
			// the cap has had its banner: the spin's own amount comes without one
			case 'setWin': return !view.capped && e.winLevel >= 2 ? [money(e.amount)] : [];
			case 'wincap': return [money(e.amount)];
			case 'setTotalWin': return [money(e.amount)];
			case 'freeSpinTrigger': return [`${e.totalFs} SPINS`];
			case 'updateFreeSpin': return [`${e.amount} / ${e.total}`];
			// the card says what WIN says: the round, not the feature alone
			case 'freeSpinEnd': return [money(was.total)];
			default: return [];
		}
	});
};
/** the events that give the WIN field its next amount */
const AMOUNTS = new Set(['updateTumbleWin', 'wincap', 'setTotalWin', 'freeSpinEnd', 'finalWin']);
const NEVER = [/^×0/, /^0×/, /^0$/, /^0 \//, /\{\w+\}/, /undefined|NaN/, /^[–-]$/];
const SAMPLER = `(() => {
	const seen = (window.__QA_TEXTS__ = {});
	clearInterval(window.__QA_TIMER__);
	const walk = (node, alpha, out) => {
		if (!node.visible) return;
		const a = alpha * node.alpha;
		if (a < 0.25) return;
		if (typeof node.text === 'string' && node.text) out.push(node.text.replace(/[\u2066-\u2069]/g, '').replace(/\\n/g, ' '));
		for (const child of node.children ?? []) walk(child, a, out);
	};
	window.__QA_TIMER__ = setInterval(() => {
		const stage = window.__ef.stateApp.pixiApplication?.stage;
		if (!stage) return;
		const enter = (window.__LAKE_TRACE__ ?? []).filter((r) => r.phase === 'enter').length - 1;
		const out = [];
		walk(stage, 1, out);
		const slot = (seen[enter] ??= {});
		for (const text of out) slot[text] = (slot[text] ?? 0) + 1;
	}, 25);
	return true;
})()`;

const port = 9400 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `lake-qa-${process.pid}-${Date.now()}`);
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
	const q = new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: arg('currency', 'USD'), device: vw < 700 ? 'mobile' : 'desktop', lakedebug: '1' });
	// a resumed round starts by itself when the loading screen goes: it has to go by the player's tap, not by the dev flag
	const byTap = !!arg('resume');
	if (!flag('keep-loading') && !byTap) q.set('skipLoading', '1');
	if (book) q.set('book', book);
	if (arg('resume')) q.set('resume', arg('resume'));
	if (lang) q.set('lang', lang);
	if (flag('social')) q.set('social', 'true');
	for (const pair of arg('query', '').split('&').filter(Boolean)) q.set(...pair.split('='));
	if (flag('replay')) for (const [k, v] of Object.entries({ replay: 'true', game: 'g', version: '1', mode: modeOf(book), event: '1', amount: '1000000' })) q.set(k, v);
	await cdp('Page.navigate', { url: `${base}/?${q}` });
	let ready = false;
	for (let i = 0; i < 240 && !ready; i++) {
		ready = await evaluate(`(() => { const ef = window.__ef; return !!(ef && window.__LAKE_EMIT__ && ef.stateApp && ef.stateApp.loaded ${flag('keep-loading') || byTap ? '' : '&& !ef.stateLayout.showLoadingScreen'}); })()`).catch(() => false);
		if (!ready) await sleep(400);
	}
	if (!ready) { errors.push(`${book}: the game never became ready`); await shot(`${book || 'boot'}-stuck`); failed++; continue; }
	if (flag('keep-loading')) {
		await sleep(2500);
		await shot(`loading-card-${vw}x${vh}-${lang ?? 'en'}`);
		// what a reader gets: the real size of the running text, and whether anything runs out of its card or the window
		const card = await evaluate(`(() => {
			const stage = document.querySelector('.lake-stage');
			const fit = stage.getBoundingClientRect().height / stage.offsetHeight;
			const bad = [];
			const on = { l: 0, t: 0, r: innerWidth, b: innerHeight };
			for (const panel of [...document.querySelectorAll('.lake-panel'), document.querySelector('.lake-foot')]) {
				const box = panel.getBoundingClientRect(), edge = parseFloat(getComputedStyle(panel).borderTopWidth) * fit * 0.55;
				if (box.left < on.l - 1 || box.top < on.t - 1 || box.right > on.r + 1 || box.bottom > on.b + 1) bad.push('a card leaves the window');
				for (const el of panel.querySelectorAll('h2, p')) {
					if (!el.offsetHeight) continue;
					const range = document.createRange(); range.selectNodeContents(el);
					for (const r of range.getClientRects()) if (r.left < box.left + edge || r.right > box.right - edge || r.top < box.top + edge || r.bottom > box.bottom - edge) { bad.push('words over the frame: ' + el.textContent.slice(0, 24)); break; }
				}
			}
			const foot = document.querySelector('.lake-foot').getBoundingClientRect(), studio = document.querySelector('.lake-studio').getBoundingClientRect();
			if (foot.left < studio.right && foot.right > studio.left && foot.top < studio.bottom && foot.bottom > studio.top) bad.push('the foot covers the studio line');
			const p = document.querySelector('.lake-panel p');
			return { px: Math.round(parseFloat(getComputedStyle(p).fontSize) * fit * 10) / 10, shown: !!p.offsetHeight, fit: Math.round(fit * 100) / 100, bad };
		})()`);
		if (card.bad.length || (card.shown && card.px < (vw >= 1500 ? 16 : 13))) failed++;
		console.log(`card ${vw}x${vh} ${lang ?? 'en'}: text ${card.shown ? card.px + ' px' : 'titles only'}, scaled ${card.fit}${card.bad.length ? ' BAD ' + card.bad.join(' | ') : ''}`);
		continue;
	}
	const listen = async () => {
		await evaluate('window.__LAKE_TRACE__ = []; (window.__LAKE_SHOWN__ || []).length = 0; true');
		await evaluate(SAMPLER);
		if (turbo) await evaluate(`window.__LAKE_TURBO__(${turbo})`);
	};
	let early = 0;
	if (byTap) {
		await listen();
		await sleep(2500);
		early = await evaluate('window.__LAKE_TRACE__.length');
	}
	await sleep(700);
	// the first-screen card: tap it until it has gone (a vite reload can bring it back), and say so when it will not go
	let intro = true;
	for (let i = 0; i < 24 && intro; i++) {
		if (i % 6 === 0) await evaluate(`document.querySelector('.lake-intro')?.click(); true`).catch(() => {});
		await sleep(500);
		intro = await evaluate(`!!document.querySelector('.lake-intro')`).catch(() => true);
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
	if (book && !byTap) await evaluate(`window.__LAKE_BETMODE__('${modeOf(book).toUpperCase()}')`);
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
		await evaluate(`window.__LAKE_PANEL__(${JSON.stringify(modal ?? { name: 'buyBonus' })}), 1`);
		if (!modal) { await sleep(700); await evaluate(`document.querySelectorAll('.ticket button')[1]?.click(), 1`); }
		await sleep(900);
		await shot(`panel-${name}`);
		const more = await evaluate(`(() => { const els = [...document.querySelectorAll('*')].filter((e) => e.scrollHeight > e.clientHeight + 40 && /auto|scroll/.test(getComputedStyle(e).overflowY) && e.clientHeight > 120); const e = els.at(-1); if (!e) return 0; window.__E__ = e; return Math.ceil(e.scrollHeight / e.clientHeight); })()`);
		for (let page = 1; page < Math.min(more, 9); page++) {
			await evaluate(`window.__E__.scrollTop = ${page} * window.__E__.clientHeight * 0.92, 1`);
			await sleep(250);
			await shot(`panel-${name}-${page}`);
		}
		await evaluate('window.__LAKE_PANEL__(null), 1');
		await sleep(400);
	}
	if (!book) continue;
	const purse = await evaluate('({ balance: window.__ef.stateBet.balanceAmount, cost: window.__ef.stateBetDerived.betCost() })');
	if (flag('replay')) await evaluate(`(() => { const b = document.querySelector('[data-qa="replay-start"], .replay-start'); if (b) b.click(); return !!b; })()`);
	else if (!arg('resume')) await evaluate(`window.__LAKE_EMIT__({ type: 'bet' }); true`);
	const start = Date.now();
	const moneyBefore = purse;
	const queue = [];
	const counts = {};
	let seen = 0, done = false, lastEvery = 0, reloaded = false;
	while (Date.now() - start < timeoutS * 1000) {
		const got = await evaluate(`window.__LAKE_TRACE__ ? JSON.stringify({ all: window.__LAKE_TRACE__.length, rows: window.__LAKE_TRACE__.slice(${seen}) }) : 'null'`).catch(() => 'null');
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
		// a round resumed after its last event has only its table to put up
		const last = Number(arg('resume', '0')) >= devBooks[book][0].state.length ? 'createBonusSnapshot' : 'finalWin';
		if (rows.some((r) => r.type === last && r.phase === 'exit')) { done = true; break; }
	}
	if (reloaded) {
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
			const rows = JSON.parse(await evaluate('JSON.stringify(window.__LAKE_TRACE__)'));
			if (!rows.slice(first).some((r) => r.type === 'finalWin' && r.phase === 'exit')) continue;
			const names = (list) => list.filter((r) => r.phase === 'enter').map((r) => r.type).join();
			secondRun = names(rows.slice(first)) === names(rows.slice(0, first)) ? 'same' : 'different';
		}
	}
	await sleep(700);
	await shot(`${book}-end`);
	const res = JSON.parse(await evaluate(`JSON.stringify({ trace: window.__LAKE_TRACE__, shown: window.__LAKE_SHOWN__ || [], check: window.__LAKE_CHECK__ ? window.__LAKE_CHECK__() : null, cast: window.__LAKE_CAST__ ? window.__LAKE_CAST__().log : null })`));
	writeFileSync(path.join(out, `${book}-trace.json`), JSON.stringify(res.trace));
	writeFileSync(path.join(out, `${book}-shown.json`), JSON.stringify({ shown: res.shown, check: res.check, cast: res.cast }, null, 1));
	const bad = [...(res.check?.problems ?? [])];
	if (early) bad.push(`${early} events played behind the first-screen card`);
	if (flag('again') && secondRun !== 'same') bad.push(`replay again: ${secondRun ?? 'never started or never ended'}`);
	// the money: WIN is the book's payout, and the balance is what the bet took and the payout gave back
	const payout = devBooks[book][0].payoutMultiplier;
	// while the wall pays, WIN goes up number by number and ends on what the book has for it next
	let steps = 0;
	res.shown.filter(({ kind }) => kind === 'win').forEach(({ amount, at }, n, wins) => {
		const next = wins[n + 1];
		if (at !== 'lakePay') return;
		steps++;
		if (amount > CAP || (n && amount < wins[n - 1].amount && wins[n - 1].at === 'lakePay')) bad.push(`WIN goes from ${wins[n - 1]?.amount} to ${amount} while the wall pays`);
		if (next && next.at !== 'lakePay' && next.amount !== amount) bad.push(`the wall leaves WIN on ${amount}, the book has ${next.amount}`);
	});
	// ... once for every number, and once more as a cabinet is done; the sections without a part in a spin of LEAVE IT UP (1) are not counted
	const holding = devBooks[book][0].state.some(({ type, feature }) => type === 'freeSpinTrigger' && feature === 'hold');
	const struck = (values) => values.filter((value) => !holding || value > 1).length;
	const paying = devBooks[book][0].state.filter(({ type }) => type === 'lakePay').flatMap(({ segments }) => segments.filter(({ amount }) => amount > 0).map(({ values }) => (values.length > 1 ? struck(values) + 1 : 1))).reduce((sum, count) => sum + count, 0);
	if (done && !arg('resume') && !flag('again') && steps < paying) bad.push(`WIN stepped ${steps} times, not ${paying}`);
	const purseAfter = await evaluate('({ balance: window.__ef.stateBet.balanceAmount, win: window.__ef.stateBet.winBookEventAmount })');
	if (done && !flag('replay') && purseAfter.win !== payout) bad.push(`WIN ends on ${purseAfter.win}, the book pays ${payout}`);
	const owed = moneyBefore.balance - moneyBefore.cost + payout / 100;
	if (done && !flag('replay') && !arg('resume') && Math.abs(purseAfter.balance - owed) > 0.005) bad.push(`the balance is ${purseAfter.balance}, not ${owed}`);
	const texts = JSON.parse(await evaluate('JSON.stringify(window.__QA_TEXTS__ ?? {})'));
	const state = devBooks[book][0].state;
	const from = arg('resume') ? Number(arg('resume')) : null;
	const played = from !== null || flag('replay') ? [{ type: 'createBonusSnapshot' }, ...state.slice(from ?? 0)] : state;
	let read = 0;
	const took = res.trace.filter((row) => row.phase === 'exit').map((row) => row.ms);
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
		// what an event of no length puts up is there during the next one that takes its time; the WIN field counts up to its
		// amount until another amount comes
		let last = i;
		while (last < wanted.length - 1 && (took[last] ?? 0) < 60) last++;
		last = Math.min(wanted.length - 1, last + 1);
		// (a bag that reaches no part takes no time either: the next one that does is looked at)
		while (last < wanted.length - 1 && (took[last] ?? 0) < 60) last++;
		// a group says what it pays from the moment it is lit until the board falls
		if (played[i]?.type === 'winInfo') while (last < wanted.length - 1 && played[last + 1]?.type === 'updateTumbleWin') last++;
		if (played[i]?.type === 'updateTumbleWin') while (last < wanted.length - 1 && !(AMOUNTS.has(played[last + 1]?.type) && wanted[last + 1].length && !wanted[last + 1].includes(list[0]))) last++;
		const during = Object.assign({}, ...Array.from({ length: last - i + 1 }, (_, k) => texts[i + k] ?? {}));
		for (const text of list) {
			read++;
			if (!during[text]) bad.push(`event ${i} ${played[i].type}: "${text}" was never on the screen`);
		}
	});
	for (const [i, slot] of Object.entries(texts)) for (const text of Object.keys(slot)) if (NEVER.some((rule) => rule.test(text))) bad.push(`event ${i} ${played[i]?.type}: "${text}" may never be shown`);
	// no win is ever written over the cap; the purse may be fuller than that, and counts up to what it holds as the round ends
	const cents = (text) => (text.startsWith(before) && text.endsWith(after) && /^[\d,]+\.\d\d$/.test(text.slice(before.length, text.length - after.length)) ? Math.round(Number(text.slice(before.length, text.length - after.length).replaceAll(',', '')) * 100) : 0);
	const purses = [moneyBefore.balance, moneyBefore.balance - moneyBefore.cost, purseAfter.balance].map((amount) => money(Math.round(amount * 100)));
	for (const [i, slot] of Object.entries(texts)) for (const text of Object.keys(slot)) if (cents(text) > CAP && !purses.includes(text) && !(played[i]?.type === 'finalWin' && cents(text) < purseAfter.balance * 100)) bad.push(`event ${i} ${played[i]?.type}: "${text}" is more than the round can pay`);
	writeFileSync(path.join(out, `${book}-texts.json`), JSON.stringify(texts));
	if (!done || bad.length) failed++;
	const line = `${done ? 'done' : 'TIMEOUT'} ${book} ${((Date.now() - start) / 1000).toFixed(1)}s ${bad.length ? `MISMATCH (${bad.length}) ` + bad.slice(0, 4).join(' | ') : `${read} texts of the book read on screen, WIN ${purseAfter.win} = payout ${payout}, table matches`}`;
	report.push(line);
	console.log(line);
}
writeFileSync(path.join(out, 'errors.txt'), errors.join('\n'));
if (errors.length) console.log(`page errors (${errors.length}):\n  ` + [...new Set(errors)].slice(0, 12).join('\n  '));
console.log(`[qa] output ${out}`);
clearTimeout(overall);
process.exit(failed ? 1 : 0);
