// 2026-12-04 replay-card check (Delft port): copy of 1120-symbol-frames/mockrgs_staged.mjs whose /bet/replay/ serves
// the real book with that event id from the staged math (base / bonus / super), so a replay link can be opened at
// a chosen payout (0x, 0.5x, ...). GET /__find?mode=base&mult=50 lists ids (payoutMultiplier in hundredths).
// Self-check mock RGS (route B) for Hypno Monkey (copied from Dragon Tide qa-1112, 2026-11-18) + static server for the staged build.
//   node mockrgs.mjs   -> RGS on :4312, staged frontend on :4311
// Admin: POST /__admin {balance, levels:[..], def, min, max, round:{mode,amount,key}|null, seq:[keys], social, failPlay}
// GET /__log -> every RGS request (path, body, reply summary); POST /__reset clears the log.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import readline from 'node:readline';

const M = 1_000_000;
const STAGED = '/Users/stone/stake-engine/upload/HypnoMonkey/frontend';
const LIB = '/Users/stone/stake-engine/upload/HypnoMonkey/math';
const dev = JSON.parse(fs.readFileSync('/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/src/dev/devBooks.json', 'utf8'));
const books = {};
for (const [k, v] of Object.entries(dev)) v.forEach((b, i) => { books[i ? `${k}#${i}` : k] = b; });

// a few real books straight from the published math v3
async function pick(mode, want) {
	const got = {};
	const rs = fs.createReadStream(`${LIB}/books_${mode}.jsonl.zst`).pipe(zlib.createZstdDecompress());
	const rl = readline.createInterface({ input: rs, crlfDelay: Infinity });
	for await (const line of rl) {
		const b = JSON.parse(line);
		for (const [key, test] of Object.entries(want)) if (!got[key] && test(b)) got[key] = { id: b.id, payoutMultiplier: b.payoutMultiplier, state: b.events };
		if (Object.keys(got).length === Object.keys(want).length) break;
	}
	rl.close(); rs.destroy();
	return got;
}
const has = (b, t) => b.events.some((e) => e.type === t);
Object.assign(books, await pick('base', {
	zero: (b) => b.payoutMultiplier === 0,
	smallWin: (b) => b.payoutMultiplier > 0 && b.payoutMultiplier < 100,
	subCent: (b) => b.payoutMultiplier > 0 && b.payoutMultiplier <= 20,
	bigWin: (b) => b.payoutMultiplier >= 3000 && !has(b, 'freeSpinTrigger'),
}));
console.log('books', Object.entries(books).map(([k, b]) => `${k}:${b.id}:${b.payoutMultiplier}`).join(' '));

const S = { balance: 1000, levels: [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100], def: 1, min: null, max: null, round: null, seq: ['baseWin'], i: 0, social: false, failPlay: false };
let log = [];
const cors = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'GET,POST,OPTIONS', 'content-type': 'application/json' };
const send = (res, code, body) => { res.writeHead(code, cors); res.end(JSON.stringify(body)); };
const readBody = (req) => new Promise((r) => { let d = ''; req.on('data', (c) => (d += c)); req.on('end', () => { try { r(d ? JSON.parse(d) : {}); } catch { r({ raw: d }); } }); });
const cur = (q) => q || 'USD';
let currency = 'USD';
const bal = () => ({ amount: Math.round(S.balance * M), currency });
const roundOf = (book, mode, amount, active) => ({ betID: 5000 + S.i, amount: amount * M, payout: Math.round(amount * (book.payoutMultiplier / 100) * M), payoutMultiplier: book.payoutMultiplier / 100, costMultiplier: 1, active, state: book.state, mode, event: null });

http.createServer(async (req, res) => {
	if (req.method === 'OPTIONS') return send(res, 204, {});
	const url = new URL(req.url, 'http://x');
	if (url.pathname === '/__log') return send(res, 200, log);
	if (url.pathname === '/__reset') { log = []; return send(res, 200, { ok: 1 }); }
	if (url.pathname === '/__admin') { const b = await readBody(req); Object.assign(S, b); if (b.seq) S.i = 0; return send(res, 200, S); }
	const body = req.method === 'POST' ? await readBody(req) : {};
	const entry = { t: Date.now(), path: url.pathname, body };
	log.push(entry);
	if (url.pathname === '/wallet/authenticate') {
		const levels = S.levels.map((l) => Math.round(l * M));
		const reply = {
			balance: bal(),
			config: {
				minBet: Math.round((S.min ?? S.levels[0]) * M), maxBet: Math.round((S.max ?? S.levels.at(-1)) * M), stepBet: Math.round(S.levels[0] * M),
				defaultBetLevel: Math.round(S.def * M), betLevels: levels, betModes: {},
				jurisdiction: { socialCasino: S.social, disabledFullscreen: false, disabledTurbo: false, disabledSuperTurbo: false, disabledAutoplay: false, disabledSlamstop: false, disabledSpacebar: false, disabledBuyFeature: false, displayNetPosition: false, displayRTP: false, displaySessionTimer: false, minimumRoundDuration: 0 },
			},
			round: S.round ? roundOf(books[S.round.key], S.round.mode, S.round.amount, true) : null,
		};
		entry.reply = `round=${!!S.round}`;
		return send(res, 200, reply);
	}
	if (url.pathname === '/wallet/balance') return send(res, 200, { balance: bal() });
	if (url.pathname === '/wallet/play') {
		const amount = (body.amount ?? M) / M;
		const cost = { base: 1, bonus: 100, super: 400 }[String(body.mode ?? 'base').toLowerCase()] ?? 1;
		if (amount * cost > S.balance + 1e-9) { entry.reply = 'ERR_IPB'; return send(res, 400, { error: 'ERR_IPB', message: 'insufficient balance' }); }
		const book = books[S.seq[S.i % S.seq.length]]; S.i++;
		const win = amount * book.payoutMultiplier / 100;
		S.balance = S.balance - amount * cost + win;
		const active = book.payoutMultiplier > 0;
		entry.reply = `book ${book.id} x${book.payoutMultiplier / 100} active=${active}`;
		const r = roundOf(book, body.mode ?? 'base', amount, active);
		r.payout = Math.round(win * M);
		return send(res, 200, { balance: bal(), round: r });
	}
	if (url.pathname === '/wallet/end-round') { S.round = null; return send(res, 200, { balance: bal() }); }
	if (url.pathname === '/bet/event') return send(res, 200, { event: body.event });
	if (url.pathname === '/__find') {
		const mode = url.searchParams.get('mode') || 'base', mult = Number(url.searchParams.get('mult'));
		const ids = [];
		const rs = fs.createReadStream(`${LIB}/books_${mode}.jsonl.zst`).pipe(zlib.createZstdDecompress());
		const rl = readline.createInterface({ input: rs, crlfDelay: Infinity });
		for await (const line of rl) { const b = JSON.parse(line); if (b.payoutMultiplier === mult) ids.push(b.id); if (ids.length >= 5) break; }
		rl.close(); rs.destroy();
		return send(res, 200, ids);
	}
	if (url.pathname.startsWith('/bet/replay/')) {
		const [, , , game, version, mode, event] = url.pathname.split('/');
		const m = mode.toLowerCase();
		const cost = { base: 1, bonus: 100, super: 400 }[m] ?? 1;
		let book = null;
		const rs = fs.createReadStream(`${LIB}/books_${m}.jsonl.zst`).pipe(zlib.createZstdDecompress());
		const rl = readline.createInterface({ input: rs, crlfDelay: Infinity });
		for await (const line of rl) { const b = JSON.parse(line); if (String(b.id) === String(event)) { book = b; break; } }
		rl.close(); rs.destroy();
		entry.reply = book ? `replay ${m} ${book.id} x${book.payoutMultiplier / 100}` : 'replay not found';
		if (!book) return send(res, 404, { error: 'ERR_VAL', message: 'event not found' });
		return send(res, 200, { payoutMultiplier: book.payoutMultiplier / 100, costMultiplier: cost, state: book.events });
	}
	return send(res, 404, { error: 'ERR_VAL', message: 'unknown' });
}).listen(4312, () => console.log('rgs :4312'));

// currency follows the launch URL: the driver tells us
http.createServer((req, res) => {
	const url = new URL(req.url, 'http://x');
	if (url.searchParams.get('currency')) currency = url.searchParams.get('currency');
	let p = path.join(STAGED, decodeURIComponent(url.pathname));
	if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html');
	if (!fs.existsSync(p)) { res.writeHead(404); return res.end('404'); }
	const ext = path.extname(p);
	const type = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.ogg': 'audio/ogg', '.wav': 'audio/wav', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.atlas': 'text/plain', '.gif': 'image/gif', '.mp3': 'audio/mpeg' }[ext] ?? 'application/octet-stream';
	res.writeHead(200, { 'content-type': type });
	fs.createReadStream(p).pipe(res);
}).listen(4311, () => console.log('static :4311'));
