// Every event the maths writes must have a handler.
//
// The runner plays book events in order; an event with no handler is skipped
// with a console error, and a hold-and-win round that skips its events shows a
// board that disagrees with the win (stake-submission-rules trap 3). The event
// list comes from the maths itself (library/configs/event_config_<mode>.json,
// one key per event type it can emit) plus the dev catalogue books, and is
// checked against the handler map and the BOOK_EVENT_TYPES list.
// Usage: node design/check_book_events.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import zlib from 'node:zlib';
import readline from 'node:readline';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const configs = path.resolve(appRoot, '../../../math-sdk/games/YachtParty/library/configs');
const types = new Set();
// this game's modes (EVENTS.md); a missing file fails: never fall back to another game's maths
for (const mode of ['base', 'ante', 'buy_fg', 'buy_bonus', 'buy_fg_deluxe']) {
	const file = path.join(configs, `event_config_${mode}.json`);
	if (!fs.existsSync(file)) {
		console.error(`missing ${file} (the YachtParty maths has not been generated yet)`);
		process.exit(1);
	}
	for (const t of Object.keys(JSON.parse(fs.readFileSync(file, 'utf8')))) types.add(t);
}
// the dev catalogue (design/build_playtest_stub_data.py) and every smoke / published book
const dev = path.join(appRoot, 'src/dev/devBooks.json');
const books = [];
if (fs.existsSync(dev)) for (const [name, book] of Object.entries(JSON.parse(fs.readFileSync(dev, 'utf8')))) books.push({ where: `devBooks ${name}`, book });
// the hand-made QA books (src/dev/devBooksExtra.json, dev server only) are held to the same contract
const devExtra = path.join(appRoot, 'src/dev/devBooksExtra.json');
if (fs.existsSync(devExtra)) for (const [name, book] of Object.entries(JSON.parse(fs.readFileSync(devExtra, 'utf8')))) books.push({ where: `devBooksExtra ${name}`, book });
const publish = path.resolve(configs, '../publish_files');
// Full-run books are 100k/50k per mode (up to ~90 KB each parsed): stream them and keep the first
// BOOKS_PER_MODE per mode (env CHECK_BOOKS_PER_MODE, default 5000) so this stays well under 1 GB on the
// 8 GB Mac. Every published book is checked against EVENTS.md by math-sdk's design/check_books.py.
const perMode = Number(process.env.CHECK_BOOKS_PER_MODE || 5000);
for (const mode of ['base', 'ante', 'buy_fg', 'buy_bonus', 'buy_fg_deluxe']) {
	const file = path.join(publish, `books_${mode}.jsonl.zst`);
	if (!fs.existsSync(file)) continue;
	const input = fs.createReadStream(file);
	const rl = readline.createInterface({ input: input.pipe(zlib.createZstdDecompress()), crlfDelay: Infinity });
	let n = 0;
	for await (const line of rl) {
		if (!line.trim()) continue;
		const book = JSON.parse(line);
		books.push({ where: `${mode} #${book.id}`, book });
		if (++n >= perMode) break;
	}
	rl.close();
	input.destroy();
}
const actions = new Set();
for (const { book } of books)
	for (const e of book.events) {
		types.add(e.type);
		if (e.action) actions.add(`${e.type}/${e.action}`);
	}
const map = fs.readFileSync(path.join(appRoot, 'src/game/bookEventHandlerMap.ts'), 'utf8');
const body = map.slice(map.indexOf('export const bookEventHandlerMap'));
const handled = new Set([...body.matchAll(/^\t(\w+): async/gm)].map((m) => m[1]));
const listed = fs.readFileSync(path.join(appRoot, 'src/game/typesBookEvent.ts'), 'utf8');
let problems = 0;
for (const t of [...types].sort()) {
	if (!handled.has(t)) (problems++, console.log(`  !! no handler for '${t}'`));
	if (!listed.includes(`'${t}'`)) (problems++, console.log(`  !! '${t}' is not in typesBookEvent.ts`));
}
for (const a of [...actions].sort()) {
	const [, action] = a.split('/');
	if (!map.includes(`'${action}'`)) (problems++, console.log(`  !! ${a}: the handler never tests action '${action}'`));
}

// What the presentation relies on (EVENTS.md), book by book:
//  - a respin's held scatters (every scatter not moving, plus the moved pairs at toRow) are
//    exactly where the next reveal shows them (the client keeps them, it does not redraw them);
//  - counting the hosts on each FREE GAME board reproduces levelUp.wilds (the strip shows it);
//  - wildCollect lands on the figure its winInfo entry pays (the client lands on the event);
//  - every winInfo adds up to finalWin.
let contract = 0;
const bad = (where, what) => {
	if (contract++ < 12) console.log(`  !! ${where}: ${what}`);
};
for (const { where, book } of books) {
	const ev = book.events;
	let board = null;
	let wilds = 0;
	let inFree = false;
	let pending = null;
	let sum = 0;
	for (let i = 0; i < ev.length; i++) {
		const e = ev[i];
		if (e.type === 'freeSpinTrigger') inFree = e.bonusType === 'FREE';
		if (e.type === 'reveal') {
			if (pending) {
				for (const h of pending) if (e.board[h.reel][h.row].name !== h.name) bad(where, `held ${h.name} at ${h.reel},${h.row} is ${e.board[h.reel][h.row].name} on the next reveal`);
				pending = null;
			}
			board = e.board;
			if (inFree && e.gameType === 'freegame') wilds += board.flat().filter((s) => s.name === 'W').length;
		}
		if (e.type === 'reelIn' && inFree) wilds += e.toSymbols.filter((s) => (s.name ?? s) === 'W').length - e.fromSymbols.filter((s) => (s.name ?? s) === 'W').length;
		if (e.type === 'scatterRespin' && board) {
			const moving = new Set(e.moves.map((m) => `${m.reel},${m.row}`));
			pending = [];
			board.forEach((col, reel) => col.forEach((s, row) => { if ((s.name === 'S1' || s.name === 'S2') && !moving.has(`${reel},${row}`)) pending.push({ reel, row, name: s.name }); }));
			for (const m of e.moves) pending.push({ reel: m.reel, row: m.toRow, name: m.symbol });
		}
		// a balloon's LEVEL 2 arrives before the first spin and sets the count it starts from
		if (e.type === 'levelUp' && inFree && !ev.slice(0, i).some((x) => x.type === 'updateFreeSpin')) wilds = e.wilds;
		else if (e.type === 'levelUp' && inFree && e.wilds !== wilds) bad(where, `levelUp.wilds ${e.wilds}, hosts counted on the boards ${wilds}`);
		if (e.type === 'wildCollect') {
			const info = ev.slice(i + 1).find((x) => x.type === 'winInfo');
			const entry = info?.wins.find((w) => w.meta?.wildCollect);
			// a capped round clamps the entry (the client lands on the entry, see wildCollect)
			if (!entry || (entry.win !== e.win && !ev.some((x) => x.type === 'wincap'))) bad(where, `wildCollect.win ${e.win} but its winInfo entry pays ${entry?.win}`);
		}
		if (e.type === 'winInfo') sum += e.wins.reduce((a, w) => a + w.win, 0);
		if (e.type === 'finalWin' && !ev.some((x) => x.type === 'wincap') && sum !== e.amount) bad(where, `winInfo adds up to ${sum}, finalWin ${e.amount}`);
	}
}
if (contract) {
	problems += contract;
	console.log(`  ${contract} contract problem(s) in ${books.length} books`);
} else console.log(`  contract: held scatters, host counts, collect figures and totals agree in ${books.length} books`);
console.log(problems ? `${problems} book event problem(s)` : `OK: ${types.size} event types (${[...actions].join(', ')}) all handled`);
process.exit(problems ? 1 : 0);
