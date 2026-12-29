// play_matrix.mjs — 共用的實機錄影／截圖工具（2026-12-15，Stone 12-14「整體要加速、品質要不變」問答選「共用實機錄影工具」）。
// Shared film / screenshot tool for the acceptance matrix (SKILL.md 製程總表「驗收矩陣」: sizes × states), on the UPLOAD
// package served under the platform's deep path, playing real books through the playtest stub.
//
// Replaces the per-game copies (film.mjs / film_cmp / film_shots(2) / film_from / film_round / cap / shots / capture …,
// see references/packaging.md §7c). Old scripts stay where they are; new work uses this one.
//
//   node play_matrix.mjs --dir upload/<Game>/frontend --stub dist/<game>-playtest --out <dir>
//        [--plan <app>/design/play_matrix.json] [--ui-steps <app>/design/ui_shots.json] [--sizes 1440x900,390x844]
//        [--only idle,dead] [--lang en] [--preload a.js,b.js] [--load-wait 14000] [--fixed-wait] [--no-browser-wait]
//
// From Python always `["arch", "-arm64", "node", …]` (anaconda python3 is x86_64: a node it starts runs as x64 and the
// Chrome that node starts is translated too — the game cannot draw, black frames, false FAIL; tooling-pitfalls).
//
// What it does, per size (the plan's "sizes", default the whole matrix):
//   load the package (deep path, stub injected into a scratch copy) → <size>_loading.png at 1 s → wait until loaded and
//   the network is quiet 1.5 s + 3 s (capped at --load-wait 14 s; 載好就量, same as package_ui_shots.mjs) →
//   <size>_intro.png (opening card, before continuing) → each scene of the plan in order.
//
// Plan (JSON; without --plan a generic default plan is used — write a per-game one in <app>/design/play_matrix.json):
//   { "sizes": ["1440x900", …], "query": "currency=USD&lang=en", "dpr": 1, "touch": false,
//     "enter": [{"click":[0.5,0.5],"wait":1500}, ×3],          // how to get past the opening card (default: film.mjs family)
//     "scenes": [ … ] }
// Scene fields (all optional except name):
//   name       folder / file name                      sizes   ["1440x900", "portrait", "landscape"] limit
//   book       which book the next round plays (forced with __stub.force): an id, or a selector resolved from the stub's
//              own data (report.json lists the id and payout it resolved to):
//                cat:<name>   __STUB_CATALOGUE__[mode][name]        dead       payout 0
//                pay>=25      lowest payout ≥ 25× (also > < <= =)  max        highest payout
//                event:<type> has that event (freeSpinTrigger, freeSpinRetrigger, wincap …)    noevent:<type>
//                winlevel:<n> highest setWin/finalWin winLevel is n; "winlevel:each" expands into one scene per level
//              comma = and ("event:freeSpinTrigger,pay<5"); | = first alternative that exists ("cat:trigger|event:freeSpinTrigger");
//              among matches the lowest payout wins (highest for max), then the lowest id
//   mode       which mode's books (default BASE). The stub plays the book in the mode the GAME sends, so a bought mode needs
//              a real buy click-through in steps/press (a BONUS id forced before a BASE spin is refused here, not guessed)
//   balance    __stub.setBalance(<units>) first (insufficient balance: 0)
//   expectError  regex: page errors this scene provokes on purpose become notes (lowbal: "ERR_IPB|insufficient")
//   steps      clicks before the press, in package_ui_shots' format: {"click":[fx,fy]} {"key":"Escape"} {"wait":ms}
//              {"name":"x"} (screenshot <size>_x.png) {"eval":"expr","expect":true} {"js":"expr"} {"spin":true};
//              "@ui" = this size's / orientation's steps from --ui-steps, "@ui:replay" = its "replay" list;
//              or an object keyed like ui_shots.json ({"1440x900":[…], "portrait":[…]}) when click points differ by size
//   enter      false: run on the opening card (a fresh page; e.g. "@ui", which clicks the card itself)
//   fresh      true: reload the page first     query  extra query for that fresh page (lang=de, social=true …)
//   replay     {"mode":"BASE","book":"pay>=25"}: a fresh page in replay mode (?replay=true&mode=&event=&amount=1000000)
//   idle       ms: screenshots <size>_<name>_<ms>.png every "every" ms (default 2500) for that long, nothing pressed
//   press      "space" (default when a film is set) | "none" | [steps]: the action the film is timed from (a buy confirm)
//   film       {"clock":"slow", "slow":0.25, "step":33, "secs":7, "tap":0, "at":[ms…], "slam":ms, "dump":"__GLOBAL__"}
//                the film_shots(2).mjs way: game clock slowed to 0.25×, a JPEG every 33 ms of GAME time named
//                f<game ms>.jpg + frames.json; tap = Space + centre click every N game ms (free-game cards);
//                at = PNG stills <size>_<name>_<ms>.png at those game ms instead of the film
//              {"clock":"real", "secs":120, "nth":1, "gap":0, "tail":3000, "quiet":5000, "hold":0, "slam":ms}
//                the film_round.mjs way: CDP screencast at the page's own rate, f_<ms>.jpg (ms from the press) +
//                index.json + calls.json; ends tail ms after /wallet/end-round (a dead round never calls it: then secs);
//                nth 2 = film_round's 30 fps; gap 110 = film.mjs's "~110 ms a frame" for long rounds (60 fps × 150 s ≈ 1 GB);
//                a centre click after quiet ms with no RGS call (intro / outro cards); hold = Space held N s (turbo)
//   after      ms to wait after the scene (slow films: 1500 at 1× like film_shots2)
// The page is reused between scenes; a steps scene leaves it "dirty" (menus may be open), so the next scene that needs
// the board reloads and clicks through the card again.
//
// Writes <out>/shots/<size>_<name>.png, <out>/<size>/<scene>/(frames), <out>/report.json, <out>/sheets/ (native-size
// contact sheets of the shots and a labelled overview strip per film, via play_matrix_sheets.py → contact_sheet.py).
// Exit 1 when a request failed, a page error was thrown, an expectation failed, a book could not be resolved, a press
// started no round, a shot/frame came out one flat colour (the game did not draw), or the package changed mid-run.
//
// Waiting and timing values are the old scripts' own (Stone: do not change them for speed): 3 centre clicks 1.5 s
// apart after load, Space held 40 ms, 1.5 s between slow films, 0.5 s after force before a real film, 5 s quiet click,
// 3 s after end-round, slow 0.25 / step 33. Only the load wait is 載好就量 (capped at the old 14 s; --fixed-wait = 14 s).
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import vm from 'node:vm';

// Rosetta (2026-12-15): see the header. Say so instead of failing falsely.
let rosetta = false;
if (process.platform === 'darwin' && process.arch === 'x64') { try { rosetta = execFileSync('sysctl', ['-in', 'sysctl.proc_translated'], { encoding: 'utf8' }).trim() === '1'; } catch {} }
if (rosetta) console.log('WARNING: node runs under Rosetta (x64), so headless Chrome is translated and too slow: these results are not valid. Launch as `arch -arm64 node ...` (tooling-pitfalls).');

const argv = process.argv;
const arg = (n, d) => { const i = argv.indexOf(`--${n}`); return i >= 0 ? argv[i + 1] : d; };
const has = (n) => argv.includes(`--${n}`);
const HERE = path.dirname(new URL(import.meta.url).pathname);
const PY = '/Applications/anaconda3/bin/python3';
const MATRIX = ['1440x900', '1280x800', '1024x768', '390x844', '425x812', '320x568', '400x225', '800x450'];
const dir = path.resolve(arg('dir', ''));
const stubDir = arg('stub') ? path.resolve(arg('stub')) : null;
const out = path.resolve(arg('out', 'play-matrix'));
const lang = arg('lang', 'en');
const loadWait = Number(arg('load-wait', '14000'));
const fixedWait = has('fixed-wait');
const QUIET = 1500, SETTLE = Number(arg('settle', '3000'));
const only = arg('only') ? new Set(arg('only').split(',')) : null;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
if (!existsSync(path.join(dir, 'index.html'))) { console.error('no index.html in --dir', dir); process.exit(2); }
if (!stubDir || !existsSync(path.join(stubDir, 'stub.js')) || !existsSync(path.join(stubDir, 'stub-data.js'))) { console.error('--stub must be a playtest shell with stub.js and stub-data.js:', stubDir); process.exit(2); }

// ---- plan --------------------------------------------------------------------------------------------------------
if (arg('ui-steps') && !existsSync(arg('ui-steps'))) { console.error(`--ui-steps ${arg('ui-steps')}: no such file (cwd ${process.cwd()})`); process.exit(2); }
const uiSteps = arg('ui-steps') ? JSON.parse(readFileSync(arg('ui-steps'), 'utf8')) : null;
const BIG = ['1440x900', '390x844'];
const DEFAULT_PLAN = {
	_comment: 'generic default (no --plan): the matrix states every game has; write <app>/design/play_matrix.json for the game-specific ones (anticipation tiers, buy click-through, each big-win tier).',
	sizes: MATRIX,
	scenes: [
		...(uiSteps ? [{ name: 'ui', enter: false, steps: '@ui' }] : []),
		{ name: 'idle', idle: 10000, every: 2500 },
		{ name: 'dead', book: 'dead', film: { clock: 'real', secs: 6, nth: 2 } },
		{ name: 'small', book: 'pay>0,pay<1', film: { clock: 'real', secs: 30, nth: 2 } },
		{ name: 'win25', book: 'pay>=25', film: { clock: 'real', secs: 90, gap: 110 }, sizes: BIG },
		{ name: 'top', book: 'max', film: { clock: 'real', secs: 150, gap: 110 }, sizes: BIG },
		{ name: 'fg', book: 'cat:trigger|cat:scatter3|event:freeSpinTrigger', film: { clock: 'real', secs: 150, gap: 110 }, sizes: BIG },
		{ name: 'retrigger', book: 'cat:retrigger|event:freeSpinRetrigger', film: { clock: 'real', secs: 150, gap: 110 }, sizes: ['1440x900'] },
		{ name: 'lowbal', balance: 0, expectError: 'ERR_IPB|insufficient', steps: [{ spin: true, wait: 2500, name: 'lowbal' }], sizes: BIG },
		...(uiSteps?.replay ? [{ name: 'replay', replay: { mode: 'BASE', book: 'pay>=25' }, steps: '@ui:replay', sizes: ['1440x900'] }] : []),
	],
};
const plan = arg('plan') ? JSON.parse(readFileSync(arg('plan'), 'utf8')) : DEFAULT_PLAN;
const sizes = (arg('sizes') ? arg('sizes').split(',') : plan.sizes || MATRIX).map((s) => s.split('x').map(Number));
const baseQuery = `rgs_url=stub.local&sessionID=playtest&currency=USD&lang=${lang}${plan.query ? '&' + plan.query : ''}`;
const ENTER = plan.enter || [0, 1, 2].map(() => ({ click: [0.5, 0.5], wait: 1500 }));
const DPR = Number(plan.dpr || 1);

// ---- books: resolved from the stub's own data, so a plan names states, not ids ----------------------------------
const ctx = { window: {} };
vm.runInNewContext(readFileSync(path.join(stubDir, 'stub-data.js'), 'utf8'), ctx);
const DATA = ctx.window.__STUB_DATA__, CAT = ctx.window.__STUB_CATALOGUE__ || {};
const pay = (b) => Number(b.payoutMultiplier);
const topLevel = (b) => b.events.reduce((m, e) => (e.winLevel != null && /^(setWin|setTotalWin|finalWin)$/.test(e.type) ? Math.max(m, e.winLevel) : m), -1);
const CMP = { '>=': (a, b) => a >= b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '<': (a, b) => a < b, '=': (a, b) => a === b };
function pickOne(alt, mode) {
	const m = DATA[mode];
	if (alt.startsWith('cat:')) { const v = CAT[mode]?.[alt.slice(4)]; return v != null && m.books[String(v)] ? Number(v) : null; }
	let list = Object.entries(m.books).map(([id, b]) => ({ id: Number(b.id ?? id), b }));
	let high = false;
	for (const f of alt.split(',').map((s) => s.trim())) {
		let r;
		if (f === 'dead') list = list.filter((x) => pay(x.b) === 0);
		else if (f === 'max') high = true;
		else if ((r = f.match(/^pay(>=|<=|>|<|=)([\d.]+)$/))) list = list.filter((x) => CMP[r[1]](pay(x.b), Math.round(Number(r[2]) * 100)));
		else if ((r = f.match(/^(no)?event:(\w+)$/))) list = list.filter((x) => x.b.events.some((e) => e.type === r[2]) === !r[1]);
		else if ((r = f.match(/^winlevel:(\d+)$/))) list = list.filter((x) => topLevel(x.b) === Number(r[1]));
		else throw new Error(`unknown book filter "${f}"`);
	}
	list.sort((a, b) => (high ? pay(b.b) - pay(a.b) : pay(a.b) - pay(b.b)) || a.id - b.id);
	return list.length ? list[0].id : null;
}
function resolveBook(sel, mode = 'BASE') {
	const m = DATA[mode];
	if (!m) throw new Error(`mode ${mode} is not in stub-data.js (${Object.keys(DATA).join(', ')})`);
	if (typeof sel === 'number' || /^\d+$/.test(String(sel))) {
		if (!m.books[String(sel)]) throw new Error(`book ${sel} is not in ${mode} (the stub would silently play a random one)`);
		return Number(sel);
	}
	for (const alt of String(sel).split('|')) { const id = pickOne(alt.trim(), mode); if (id != null) return id; }
	throw new Error(`no ${mode} book matches "${sel}"`);
}
// winlevel:each → one scene per level present in that mode
const scenes = [];
for (const sc of plan.scenes || []) {
	if (sc.book === 'winlevel:each') {
		const levels = [...new Set(Object.values(DATA[sc.mode || 'BASE'].books).map(topLevel))].filter((l) => l >= (sc.minLevel ?? 1)).sort((a, b) => a - b);
		for (const l of levels) scenes.push({ ...sc, name: `${sc.name}_L${l}`, book: `winlevel:${l}` });
	} else scenes.push(sc);
}

// ---- the package plus the stub, in a scratch copy under the deep path (the upload folder itself is never touched) -
const treeHash = (d) => {
	const h = createHash('sha256');
	const walk = (p, rel) => { for (const n of readdirSync(p).sort()) { const f = path.join(p, n), r = rel ? rel + '/' + n : n; if (statSync(f).isDirectory()) walk(f, r); else { h.update(r + '\0'); h.update(createHash('sha256').update(readFileSync(f)).digest()); } } };
	walk(d, ''); return h.digest('hex');
};
const pkgHash = treeHash(dir);
const stubHash = createHash('sha256').update(readFileSync(path.join(stubDir, 'stub.js'))).update(readFileSync(path.join(stubDir, 'stub-data.js'))).digest('hex');
const root = mkdtempSync(path.join(tmpdir(), 'play-matrix-'));
const NEST = '/games/studio/game-slug/1/';
const site = path.join(root, NEST);
cpSync(dir, site, { recursive: true });
for (const f of ['stub.js', 'stub-data.js']) cpSync(path.join(stubDir, f), path.join(site, f));
{ const html = readFileSync(path.join(site, 'index.html'), 'utf8'); if (!html.includes('stub.js')) writeFileSync(path.join(site, 'index.html'), html.replace('<head>', '<head><script src="./stub-data.js"></script><script src="./stub.js"></script>')); }
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.atlas': 'text/plain', '.skel': 'application/octet-stream', '.wasm': 'application/wasm' };
const missing = new Set();
const server = createServer((req, res) => {
	const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	const file = path.join(root, url.endsWith('/') ? url + 'index.html' : url);
	const inside = file.startsWith(site);
	if (!inside || !existsSync(file) || !statSync(file).isFile()) {
		if (!url.endsWith('favicon.ico')) missing.add(url + (inside ? '' : '   ← outside the package (relative path climbs too far)'));
		res.writeHead(404); res.end(); return;
	}
	res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
	res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const httpPort = server.address().port;

// ---- one headless browser at a time across sessions (8 GB Mac; verify_package.py waits the same way) --------------
function otherBrowserJobs() {
	const rows = execFileSync('ps', ['-Ao', 'pid=,ppid=,command='], { encoding: 'utf8' }).split('\n');
	const procs = new Map();
	for (const r of rows) { const m = r.trim().match(/^(\d+)\s+(\d+)\s+(.*)$/); if (m) procs.set(Number(m[1]), [Number(m[2]), m[3]]); }
	const mine = (pid) => { const seen = new Set(); while (procs.has(pid) && !seen.has(pid)) { if (pid === process.pid) return true; seen.add(pid); pid = procs.get(pid)[0]; } return false; };
	// my own ancestors (verify_package.py calling me) are not "other" jobs either
	const anc = new Set(); { let p = process.ppid; while (procs.has(p) && !anc.has(p)) { anc.add(p); p = procs.get(p)[0]; } }
	return [...procs].filter(([pid, [ppid, cmd]]) => /Google Chrome --headless|phone_memory_probe\.py|wkmem/.test(cmd) && !mine(pid) && !anc.has(pid) && !(ppid === 1 && cmd.includes('--headless'))).map(([, [, cmd]]) => cmd.slice(0, 120));
}
const notes = [];
if (!has('no-browser-wait')) {
	const t0 = Date.now(); let quietSince = null, said = false;
	while (Date.now() - t0 < 1200e3) {
		if (otherBrowserJobs().length) { quietSince = null; if (!said) { console.log('another session is running a headless browser: waiting for it (up to 20 min; one at a time on this Mac)'); said = true; } }
		else if (quietSince == null) quietSince = Date.now();
		else if (Date.now() - quietSince >= 5000) break;
		await sleep(2000);
	}
	const left = otherBrowserJobs();
	if (left.length) notes.push(`waited ${Math.round((Date.now() - t0) / 60000)} min and another headless browser is still running: timings may be slow; rerun alone before trusting a failure`);
	else if (Date.now() - t0 > 30000) notes.push(`waited ${Math.round((Date.now() - t0) / 1000)} s for another session's headless browser`);
}

// a console argument / thrown value as text; a plain object prints its fields, not just "Object"
function remote(a) {
	if (a.value !== undefined) return typeof a.value === 'string' ? a.value : JSON.stringify(a.value);
	const pr = a.preview?.properties;
	const one = (q) => q.valuePreview?.properties?.length ? `{${q.valuePreview.properties.map((r) => `${r.name}: ${r.value ?? r.type}`).join(', ')}}` : (q.value ?? q.valuePreview?.description ?? q.type);
	if (pr?.length) return `${a.description || a.className || ''} {${pr.map((q) => `${q.name}: ${one(q)}`).join(', ')}}`;
	return a.description ?? a.type ?? '';
}

// ---- Chrome (port 0 + DevToolsActivePort, as package_ui_shots.mjs) -----------------------------------------------
// Same flags as package_ui_shots.mjs. No --hide-scrollbars: the rules / paytable / buy panels have styled scrollbars
// that belong to the screen under review, and hiding them also re-wraps the text (12-15 proof, Ahoy 390x844 rules).
const profile = path.join(root, 'profile');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--mute-audio', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' });
const cleanup = () => { try { chrome.kill('SIGKILL'); } catch {} try { server.close(); } catch {} try { rmSync(root, { recursive: true, force: true }); } catch {} };
process.on('exit', cleanup);
process.on('SIGINT', () => process.exit(130)); process.on('SIGTERM', () => process.exit(143));
let info; for (let i = 0; i < 150 && !info; i++) { try { const port = readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim(); info = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
if (!info) { console.error('headless Chrome did not start (no DevToolsActivePort after 30 s)'); cleanup(); process.exit(3); }
const ws = new WebSocket(info.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
let seq = 0, sid; const pending = new Map(), errors = [], calls = [], errWait = [];
// a preview stops one level down ("Object {error: Object}"): ask the page for the object's JSON too, so the code
// (ERR_IPB …) is in the text. Awaited before each scene's checks and before the report.
function pushError(text, objs) {
	const i = errors.push(text) - 1;
	for (const o of objs || []) if (o?.objectId) errWait.push(send('Runtime.callFunctionOn', { objectId: o.objectId, returnByValue: true,
		functionDeclaration: 'function(){try{return JSON.stringify(this)}catch(e){return String(this)}}' })
		.then((r) => { const j = r?.result?.value; if (typeof j === 'string' && errors[i] === text) errors[i] = `${text} ${j}`.slice(0, 500); }).catch(() => {}));
}
const inflight = new Set(); let lastNet = Date.now(), loaded = false, rec = null;
ws.addEventListener('message', (e) => {
	const m = JSON.parse(e.data);
	if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(Error(JSON.stringify(m.error))) : p.res(m.result); return; }
	if (m.method === 'Page.screencastFrame') {
		send('Page.screencastFrameAck', { sessionId: m.params.sessionId }).catch(() => {});
		if (rec?.real && rec.on) {
			const ms = Date.now() - rec.t0;
			if (!rec.gap || ms - rec.last >= rec.gap) { rec.last = ms; writeFileSync(path.join(rec.dir, `f_${String(ms).padStart(6, '0')}.jpg`), Buffer.from(m.params.data, 'base64')); rec.index.push(ms); }
		}
		return;
	}
	// blob: / data: (web workers, inlined assets) never report loadingFinished in headless Chrome: not network
	if (m.method === 'Network.requestWillBeSent') { if (!/^(blob|data):/.test(m.params.request?.url || '')) { inflight.add(m.params.requestId); lastNet = Date.now(); } }
	else if (m.method === 'Network.loadingFinished' || m.method === 'Network.loadingFailed') { inflight.delete(m.params.requestId); lastNet = Date.now(); }
	else if (m.method === 'Page.loadEventFired') loaded = true;
	if (m.method === 'Runtime.exceptionThrown') {
		const x = m.params.exceptionDetails;
		pushError(`${x.text || ''} ${remote(x.exception || {})}`.trim().slice(0, 300) + (x.url ? ` @ ${x.url.split('/').pop()}:${x.lineNumber}` : ''), [x.exception]);
	} else if (m.method === 'Runtime.consoleAPICalled') {
		const text = m.params.args.map(remote).join(' ');
		if (m.params.type === 'error') pushError(text.slice(0, 300), m.params.args);
		// every stub route logs "[stub] /wallet/play BASE" — the RGS call log (a round that pays nothing never ends-round)
		const r = text.match(/^\[stub\] (\/[\w/-]+)\s*(\w*)/);
		if (r) calls.push({ path: r[1], mode: r[2] || undefined, at: Date.now() });
		const rp = text.match(/^\[stub\] replay (\w+) book (\d+)/); // the /bet/replay route logs this instead
		if (rp) calls.push({ path: '/bet/replay', mode: rp[1], book: Number(rp[2]), at: Date.now() });
	}
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, ...(sid ? { sessionId: sid } : {}) })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
({ sessionId: sid } = await send('Target.attachToTarget', { targetId, flatten: true }));
// focus calls from the film_round / cap family (cdp_lib.mjs): with them the screencast keeps its full rate
await send('Target.activateTarget', { targetId }).catch(() => {});
await send('Page.enable'); await send('Page.bringToFront').catch(() => {});
await send('Emulation.setFocusEmulationEnabled', { enabled: true }).catch(() => {});
await send('Runtime.enable'); await send('Network.enable');
// the game clock warp from film_shots(2).mjs (only when a slow film is planned; at 1× it is transparent)
if (scenes.some((s) => s.film?.clock === 'slow')) await send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => {
  const rp = performance.now.bind(performance), rd = Date.now, rst = setTimeout, rsi = setInterval, rraf = requestAnimationFrame;
  let k = 1, anchorReal = rp(), anchorGame = anchorReal;
  const now = () => anchorGame + (rp() - anchorReal) * k;
  window.__slow = (nk) => { anchorGame = now(); anchorReal = rp(); k = nk; };
  performance.now = now; const d0 = rd(), p0 = rp(); Date.now = () => d0 + (now() - p0);
  window.setTimeout = (fn, ms, ...a) => rst(fn, Math.max(0, (ms || 0) / k), ...a);
  window.setInterval = (fn, ms, ...a) => rsi(fn, Math.max(1, (ms || 0) / k), ...a);
  window.requestAnimationFrame = (cb) => rraf(() => cb(now()));
})();` });
// /wallet/balance is not in stub.js; some games call it after ERR_IPB (insufficient balance): answer from the stub's balance
await send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => {
  const native = window.fetch; let top = native, set = false, inner = native;
  const wrapped = async (input, init) => {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    if (/^https?:\\/\\/[^/]+\\/wallet\\/balance(\\?|$)/.test(url) && window.__stub) { const st = window.__stub.stats(); console.log('[stub] /wallet/balance'); return new Response(JSON.stringify({ balance: { amount: Math.round(st.balance * 1e6), currency: new URLSearchParams(location.search).get('currency') || 'USD' } }), { status: 200, headers: { 'Content-Type': 'application/json' } }); }
    return inner(input, init);
  };
  Object.defineProperty(window, 'fetch', { configurable: true, get() { return top; }, set(v) { if (!set) { inner = v; set = true; top = wrapped; } else top = v; } });
})();` });
for (const f of (arg('preload') ? arg('preload').split(',') : [])) await send('Page.addScriptToEvaluateOnNewDocument', { source: readFileSync(f, 'utf8') });

const ev = async (expression) => { const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result?.value; };
const shotsDir = path.join(out, 'shots'); mkdirSync(shotsDir, { recursive: true });
const shot = async (name) => { const r = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(path.join(shotsDir, name), Buffer.from(r.data, 'base64')); shots.push(name); };
let touch = false;
const click = async (x, y) => {
	if (touch) { await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await sleep(60); await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); return; }
	for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
};
const KEYS = { Escape: 27, Enter: 13, Space: 32 };
const key = async (k) => { for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: k === 'Space' ? ' ' : k, code: k, windowsVirtualKeyCode: KEYS[k] || 0 }); };
// the films' Space press (film_shots / film_round): keyDown with text, 40 ms, keyUp
const spaceEv = (type) => send('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', windowsVirtualKeyCode: 32, text: type === 'keyDown' ? ' ' : undefined });
const space = async () => { await spaceEv('keyDown'); await sleep(40); await spaceEv('keyUp'); };

const shots = [], measures = [], failed = [], load_ms = {}, results = [];
const navigateReady = async (url, tag, loadingShot) => {
	const t0 = Date.now();
	inflight.clear(); loaded = false; lastNet = t0;
	await send('Page.navigate', { url });
	// the loading screen: from 1 s on, the first capture that is not one flat colour (12-15 Hairpin 390x844 was still
	// black at 1 s while 1440x900 already showed the loader); a flat PNG compresses to almost nothing, so its size tells.
	// If the loader never draws before the load ends the last (flat) capture is kept and listed, not failed.
	let took = !loadingShot, tries = 0;
	const maybeLoading = async (last = false) => {
		if (took || Date.now() - t0 < 1000 || (!last && Date.now() - t0 < 1000 + tries * 300)) return;
		tries++;
		const r = await send('Page.captureScreenshot', { format: 'png' });
		const buf = Buffer.from(r.data, 'base64');
		if (buf.length > (W0 * H0) / 100 || last) { took = true; writeFileSync(path.join(shotsDir, `${tag}_loading.png`), buf); shots.push(`${tag}_loading.png`); }
	};
	const [W0, H0] = tag.split('x').map(Number);
	if (fixedWait) { while (Date.now() - t0 < loadWait) { await maybeLoading(); await sleep(100); } await maybeLoading(true); return loadWait; }
	while (Date.now() - t0 < loadWait - SETTLE) {
		await maybeLoading();
		if (loaded && inflight.size === 0 && Date.now() - lastNet >= QUIET) break;
		await sleep(100);
	}
	await maybeLoading(true);
	await sleep(Math.max(0, Math.min(SETTLE, loadWait - (Date.now() - t0))));
	return Date.now() - t0;
};
const stepsFor = (ref, W, H) => {
	if (Array.isArray(ref)) return ref;
	if (ref === '@ui') { if (!uiSteps) throw new Error('scene uses "@ui" but no --ui-steps'); return uiSteps[`${W}x${H}`] || uiSteps[H > W ? 'portrait' : 'landscape'] || []; }
	if (ref === '@ui:replay') return uiSteps?.replay || [];
	if (ref && typeof ref === 'object') return ref[`${W}x${H}`] || ref[H > W ? 'portrait' : 'landscape'] || [];
	throw new Error(`steps must be a list, an object keyed by size / orientation, "@ui" or "@ui:replay" (got ${JSON.stringify(ref)})`);
};
// package_ui_shots.mjs step semantics (click → key → wait → eval → name), plus {"spin":true} and {"js":"…"}
const runSteps = async (steps, W, H, tag) => {
	for (const s of steps) {
		if (s.click) await click(s.click[0] * W, s.click[1] * H);
		if (s.key) await key(s.key);
		if (s.spin) await space();
		if (s.js) await ev(s.js).catch((e) => failed.push({ size: tag, name: s.name || 'js', value: String(e).slice(0, 200) }));
		await sleep(s.wait ?? 1500);
		if (s.eval) {
			const r = await send('Runtime.evaluate', { expression: s.eval, returnByValue: true });
			const value = r.result?.value ?? r.exceptionDetails?.text;
			measures.push({ size: tag, name: s.name || s.eval.slice(0, 40), value });
			if (s.expect && (r.exceptionDetails || value == null || value.ok === false)) failed.push({ size: tag, name: s.name || s.eval.slice(0, 40), value });
		}
		if (s.name) await shot(`${tag}_${s.name}.png`);
	}
};
const fits = (sc, W, H) => !sc.sizes || sc.sizes.some((s) => s === `${W}x${H}` || (s === 'portrait' && H > W) || (s === 'landscape' && W >= H));

// slow film: film_shots2.mjs, verbatim timing
async function filmSlow(sc, f, d, tag, W, H, press) {
	const o = { slow: 0.25, step: 33, secs: 7, quality: 80, ...f };
	await ev(`window.__slow(${o.slow})`);
	const frames = []; let next = 0, tapAt = o.tap || 0, slammed = false; const at = [...(o.at || [])];
	const g0 = await ev('performance.now()');
	await press();
	for (;;) {
		const g = Math.round((await ev('performance.now()')) - g0);
		if (g > o.secs * 1000) break;
		if (o.tap && g >= tapAt) { tapAt = g + o.tap; await spaceEv('keyDown'); await spaceEv('keyUp'); await click(W / 2, H / 2); }
		if (o.slam != null && !slammed && g >= o.slam) { slammed = true; await space(); }
		if (o.at) {
			if (at.length && g >= at[0]) await shot(`${tag}_${sc.name}_${at.shift()}.png`);
			else if (!at.length) break;
			else await sleep(5);
			continue;
		}
		if (g >= next) {
			const s = await send('Page.captureScreenshot', { format: 'jpeg', quality: o.quality });
			if (s?.data) { writeFileSync(path.join(d, `f${String(g).padStart(5, '0')}.jpg`), Buffer.from(s.data, 'base64')); frames.push(g); }
			next = g + o.step;
		} else await sleep(5);
	}
	if (o.dump) { writeFileSync(path.join(d, 'dump.json'), JSON.stringify({ g0, log: await ev(`JSON.stringify(window.${o.dump} ?? [])`) })); await ev(`window.${o.dump} = []`); }
	if (!o.at) writeFileSync(path.join(d, 'frames.json'), JSON.stringify({ slow: o.slow, frames: frames.map((g) => ({ name: `f${String(g).padStart(5, '0')}.jpg`, gameMs: g })) }));
	await ev('window.__slow(1)'); await sleep(sc.after ?? 1500);
	return { frames: frames.length, gameSecs: o.secs };
}

// real-time film: film_round.mjs, verbatim timing
async function filmReal(sc, f, d, tag, W, H, press, before) {
	const o = { secs: 120, nth: 1, gap: 0, tail: 3000, quiet: 5000, quality: 70, ...f };
	rec = { real: true, on: false, dir: d, t0: 0, last: -1e9, gap: o.gap, index: [] };
	await send('Page.startScreencast', { format: 'jpeg', quality: o.quality, maxWidth: W, maxHeight: H, everyNthFrame: o.nth });
	await sleep(500);
	const MAX = o.secs * 1000, log = [];
	rec.t0 = Date.now(); rec.on = true;
	const mine = () => calls.slice(before);
	if (o.hold) {
		await spaceEv('keyDown');
		while (Date.now() - rec.t0 < o.hold * 1000) await sleep(100);
		await spaceEv('keyUp'); await sleep(6000);
	} else {
		await press();
		let last = mine().length, lastT = Date.now(), slammed = false, endT = 0;
		while (Date.now() - rec.t0 < MAX) {
			const c = mine();
			if (c.length !== last) { last = c.length; lastT = Date.now(); }
			if (o.slam != null && !slammed && c.some((x) => x.path === '/wallet/play')) { await sleep(o.slam); await space(); slammed = true; log.push({ stop: Date.now() - rec.t0 }); }
			if (!endT && c.some((x) => x.path === '/wallet/end-round')) endT = Date.now();
			if (endT && Date.now() - endT > o.tail) break;
			if (!endT && o.quiet && Date.now() - lastT > o.quiet) { await click(W / 2, H / 2); lastT = Date.now(); log.push({ click: Date.now() - rec.t0 }); }
			await sleep(100);
		}
	}
	rec.on = false;
	await send('Page.stopScreencast').catch(() => {});
	const t0 = rec.t0, index = rec.index; rec = null;
	if (o.dump) { writeFileSync(path.join(d, 'dump.json'), JSON.stringify({ log: await ev(`JSON.stringify(window.${o.dump} ?? [])`) })); await ev(`window.${o.dump} = []`); }
	writeFileSync(path.join(d, 'index.json'), JSON.stringify(index));
	writeFileSync(path.join(d, 'calls.json'), JSON.stringify({ calls: mine().map((c) => ({ path: c.path, mode: c.mode, t: c.at - t0 })), log }));
	if (sc.after) await sleep(sc.after);
	return { frames: index.length, secs: +(((index.at(-1) || 0) / 1000).toFixed(1)) };
}

for (const [W, H] of sizes) {
	const tag = `${W}x${H}`;
	await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: DPR, mobile: W < 600 });
	touch = !!plan.touch && H > W;
	await send('Emulation.setTouchEmulationEnabled', { enabled: touch, maxTouchPoints: touch ? 5 : 1 }).catch(() => {});
	// a scene's own query wins over the run's: a second currency= behind the first one is never read (the pages take the first)
	const urlFor = (extra) => {
		const query = new URLSearchParams(baseQuery);
		for (const [key, value] of new URLSearchParams(extra || '')) query.set(key, value);
		return `http://127.0.0.1:${httpPort}${NEST}?${query}`;
	};
	load_ms[tag] = await navigateReady(urlFor(''), tag, plan.loading !== false);
	await shot(`${tag}_intro.png`);
	let state = 'intro';
	const fresh = async (extra) => { await navigateReady(urlFor(extra), tag, false); state = 'intro'; };
	const enter = async () => { await runSteps(ENTER, W, H, tag); state = 'entered'; };
	for (const sc of scenes) {
		if (only && !only.has(sc.name) && !only.has(sc.name.replace(/_L\d+$/, ''))) continue;
		if (!fits(sc, W, H)) continue;
		const res = { size: tag, name: sc.name, t: new Date().toTimeString().slice(0, 8) };
		const e0 = errors.length, c0 = calls.length, f0 = failed.length;
		try {
			const mode = sc.replay?.mode || sc.mode || 'BASE';
			const sel = sc.replay ? sc.replay.book : sc.book;
			const id = sel != null ? resolveBook(sel, mode) : null;
			if (id != null) Object.assign(res, { mode, book: id, payout: pay(DATA[mode].books[String(id)]) / 100, selector: String(sel) });
			if (sc.replay) await fresh(`replay=true&game=play_matrix&version=1&mode=${mode}&event=${id}&amount=1000000${sc.query ? '&' + sc.query : ''}`);
			else if (sc.fresh || sc.query || (sc.enter === false ? state !== 'intro' : state === 'dirty')) await fresh(sc.query);
			if (!sc.replay && sc.enter !== false && state === 'intro') await enter();
			if (sc.balance != null) await ev(`window.__stub.setBalance(${Number(sc.balance)})`);
			if (sc.idle) {
				const every = sc.every || 2500, t0 = Date.now();
				for (let t = 0; t <= sc.idle; t += every) { await sleep(Math.max(0, t0 + t - Date.now())); await shot(`${tag}_${sc.name}_${String(t).padStart(5, '0')}.png`); }
				res.kind = 'idle';
			}
			if (sc.steps && !sc.film) { await runSteps(stepsFor(sc.steps, W, H), W, H, tag); res.kind = 'steps'; }
			if (sc.film) {
				if (sc.steps) await runSteps(stepsFor(sc.steps, W, H), W, H, tag);
				const d = path.join(out, tag, sc.name); rmSync(d, { recursive: true, force: true }); mkdirSync(d, { recursive: true });
				const pressSpec = sc.press ?? 'space';
				const press = async () => { if (pressSpec === 'space') await space(); else if (pressSpec && typeof pressSpec === 'object') await runSteps(stepsFor(pressSpec, W, H), W, H, tag); };
				if (id != null && !sc.replay) await ev(`window.__stub.force(${id})`);
				const before = calls.length;
				const clock = sc.film.clock || 'real';
				Object.assign(res, { kind: `film:${clock}`, dir: path.relative(out, d) }, clock === 'slow' ? await filmSlow(sc, sc.film, d, tag, W, H, press) : await filmReal(sc, sc.film, d, tag, W, H, press, before));
				if (pressSpec !== 'none' && !sc.replay && !sc.film.hold && !calls.slice(before).some((c) => c.path === '/wallet/play')) {
					res.noPlay = true; failed.push({ size: tag, name: sc.name, value: 'the press started no round (/wallet/play never called): opening card still up, a panel open, or the buy click missed' });
				}
				if (id != null && !sc.replay) {
					const played = calls.slice(before).find((c) => c.path === '/wallet/play');
					if (played && played.mode && played.mode.toUpperCase() !== mode.toUpperCase()) failed.push({ size: tag, name: sc.name, value: `the game played mode ${played.mode}, the plan forced a ${mode} book: the stub ignored it and played a random one` });
				}
				state = 'entered';
				// cut by film.secs while the round still runs (a paying round that never reached end-round): the next
				// scene would press into this round's tail (12-15, Hairpin win_L4 231x at 90 s -> fg "no round"). Reload.
				const mineNow = calls.slice(before);
				if (!sc.replay && mineNow.some((c) => c.path === '/wallet/play') && !mineNow.some((c) => c.path === '/wallet/end-round') && (id == null || res.payout > 0)) {
					state = 'dirty'; res.cut = id != null; // a random book may be a dead one, which never ends-round
					if (res.cut) notes.push(`${tag} ${sc.name}: film stopped at film.secs before /wallet/end-round — the end of the round is not in it; raise "secs" to see it (the page reloads before the next scene)`);
				}
			}
			if (sc.replay) {
				const rp = calls.slice(c0).find((c) => c.path === '/bet/replay');
				if (!rp) failed.push({ size: tag, name: sc.name, value: 'replay mode never fetched /bet/replay (the replay URL was not honoured)' });
				else if (rp.book !== id || rp.mode.toUpperCase() !== mode.toUpperCase()) failed.push({ size: tag, name: sc.name, value: `replay fetched ${rp.mode} book ${rp.book}, the plan asked for ${mode} ${id}` });
			}
			if ((sc.steps && !sc.film && !sc.clean) || sc.enter === false || sc.replay) state = 'dirty';
		} catch (e) {
			res.error = String(e.message || e).slice(0, 300);
			failed.push({ size: tag, name: sc.name, value: res.error });
			state = 'dirty';
		}
		res.calls = calls.slice(c0).map((c) => c.path + (c.mode ? ' ' + c.mode : ''));
		res.endRound = res.calls.includes('/wallet/end-round');
		await Promise.all(errWait.splice(0));
		if (sc.expectError) { // the scene provokes this error on purpose (lowbal: the RGS answers ERR_IPB): a note, not a failure
			const re = new RegExp(sc.expectError, 'i'), mine = errors.splice(e0), exp = mine.filter((e) => re.test(e));
			errors.push(...mine.filter((e) => !re.test(e)));
			if (exp.length) { res.expectedErrors = exp; notes.push(`${tag} ${sc.name}: expected page error (${sc.expectError}): ${exp[0]}`); }
		}
		res.pageErrors = errors.length - e0;
		if (res.pageErrors) res.errorText = errors.slice(e0);
		res.failed = failed.length - f0;
		results.push(res);
		console.log(`${tag} ${sc.name}${res.book != null ? ` book ${res.mode} ${res.book} (${res.payout}×)` : ''}: ${res.kind || ''} ${res.frames != null ? res.frames + ' frames' : ''}${res.error ? ' ERROR ' + res.error : ''}${res.noPlay ? ' NO ROUND' : ''}${res.cut ? ' (cut before end-round)' : ''}${res.pageErrors ? ' page error: ' + errors.at(-1) : ''}`);
	}
}
await Promise.all(errWait.splice(0));
ws.close();
try { chrome.kill('SIGKILL'); } catch {}
const pkgAfter = treeHash(dir);
if (pkgAfter !== pkgHash) failed.push({ size: '-', name: 'package', value: 'the upload package changed during the run (another session re-staged it?): these results are not that package\'s; rerun' });

// sheets + flat-colour check (PIL; no Chrome, so the x86_64 anaconda Python is fine here)
let post = { sheets: [], blank: [] };
if (!has('no-sheets') && existsSync(PY)) {
	try {
		execFileSync(PY, [path.join(HERE, 'play_matrix_sheets.py'), out], { stdio: ['ignore', 'inherit', 'inherit'] });
		post = JSON.parse(readFileSync(path.join(out, 'sheets', 'index.json'), 'utf8'));
	} catch (e) { notes.push('sheets: ' + String(e.message || e).slice(0, 200)); }
}
for (const b of post.blank || []) {
	// a loading screen that is still one colour when the load ends is a fact to look at, not a drawing failure
	if (/_loading\.png$/.test(b)) notes.push(`${b}: the loading screen was one flat colour until the load finished`);
	else failed.push({ size: '-', name: 'blank', value: `${b} is one flat colour (the game did not draw)` });
}
const report = { served: NEST, package: { dir, tree_sha256: pkgHash, changed_during_run: pkgAfter !== pkgHash }, stub: { dir: stubDir, sha256: stubHash }, plan: arg('plan') || 'default', query: baseQuery, rosetta, notes, load_ms, scenes: results, shots, sheets: post.sheets, missing: [...missing].sort(), errors, failed, measures, fixed_wait: fixedWait };
writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 1));
for (const m of measures) console.log('measure', m.size, m.name, JSON.stringify(m.value));
console.log(`scenes: ${results.length}; shots: ${shots.length} in ${shotsDir}; sheets: ${(post.sheets || []).length} in ${path.join(out, 'sheets')}`);
for (const n of notes) console.log('note: ' + n);
console.log(`requests the package could not answer: ${report.missing.length}`);
for (const m of report.missing.slice(0, 30)) console.log('  ' + m);
console.log(`page errors: ${errors.length}`);
for (const e of errors.slice(0, 8)) console.log('  ' + e.slice(0, 200));
console.log(`failed: ${failed.length}`);
for (const f of failed) console.log(`  ${f.size} ${f.name} ${JSON.stringify(f.value).slice(0, 300)}`);
cleanup();
process.exit(report.missing.length || errors.length || failed.length ? 1 : 0);
