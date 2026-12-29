#!/usr/bin/env node
/**
 * Gate: a round that is resumed or replayed shows the same table as one played from its first event (self-check 12-22 [171]).
 *
 * Property test over the real books in src/dev/devBooks.json (every scenario of every mode) with the code the game runs:
 * game/roundView.ts (the table) and game/bookOrder.ts (an event's place in the list being played).
 *
 *   1. for every cut k: fold([snapshot(k), ...events from k]) is the same table, after every single event, as fold(all);
 *   2. the table agrees with an independent reading of the book done here: board = last reveal + every push and paddle
 *      since, digits = the last ones the book states, a scatter's cell still holds S where cellsNow says it is;
 *   3. settledAmount finds the same pay for every bidRead in every list shape (bet, replay, resume at k);
 *   4. no handler uses a book index as a position in the list.
 *
 *   node design/check_replay_order.mjs
 *   node design/check_replay_order.mjs --prove   breaks the code in seven ways; every one has to be noticed
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const SRC = { view: path.join(ROOT, 'src/game/roundView.ts'), order: path.join(ROOT, 'src/game/bookOrder.ts') };
const handlers = readFileSync(path.join(ROOT, 'src/game/bookEventHandlerMap.ts'), 'utf8');
const devBooks = JSON.parse(readFileSync(path.join(ROOT, 'src/dev/devBooks.json'), 'utf8'));
const books = [...new Map(Object.entries(devBooks).filter(([key]) => key.includes('.')).map(([key, [book]]) => [key, book.state]))];

const ROWS = 4;
const readIndependently = (events) => {
	let board = null;
	let digits = [0, 0, 0, 0, 0];
	let sale = false;
	for (const e of events) {
		if (e.type === 'reveal') {
			board = e.board.map((reel) => reel.map((cell) => cell.name));
			if (!sale) digits = [0, 0, 0, 0, 0];
		}
		if (e.type === 'freeSpinTrigger') digits = [0, 0, 0, 0, 0]; // the room changes: nobody's paddle is up
		if (e.type === 'saleStart') sale = true;
		if (e.type === 'rowPush') board = board.map((reel, r) => [e.newRow[r].name, ...reel.slice(0, ROWS - 1)]);
		if (e.type === 'paddleRaise') for (const p of e.paddles) board[p.reel][p.row] = 'W';
		if (e.digits && e.type !== 'bidRead') digits = e.digits;
		if (e.type === 'freeSpinEnd') [board, digits, sale] = [null, [0, 0, 0, 0, 0], false];
	}
	return JSON.stringify([board, digits]);
};
const names = (view) => JSON.stringify([view.board?.map((reel) => reel.map((cell) => cell.name)) ?? null, view.digits]);

const run = async (files) => {
	const { applyEvent, emptyView, foldEvents, cellsNow } = await import(files.view);
	const { settledAmount } = await import(files.order);
	const problems = [];
	const count = { books: 0, cuts: 0, tables: 0, pays: 0 };
	const say = (text) => problems.length < 400 && problems.push(text);
	for (const [name, events] of books) {
		count.books++;
		const straight = [emptyView()];
		for (const e of events) straight.push(applyEvent(straight.at(-1), e));
		events.forEach((e, i) => {
			const view = straight[i + 1];
			if (names(view) !== readIndependently(events.slice(0, i + 1))) say(`${name}: after ${i} ${e.type} the table is ${names(view)}, the book says ${readIndependently(events.slice(0, i + 1))}`);
			if (view.board) for (const cell of cellsNow(view.scatters, view.pushes)) if (view.board[cell.reel][cell.row]?.name !== 'S') say(`${name}: after ${i} ${e.type} the scatter of reel ${cell.reel + 1} is not at row ${cell.row}`);
		});
		const pay = new Map();
		events.forEach((e, i) => {
			if (e.type === 'bidRead') pay.set(e.index, ['setWin', 'wincap'].includes(events[i + 1]?.type) ? events[i + 1].amount : undefined);
		});
		for (let k = 0; k <= events.length; k++) {
			count.cuts++;
			const list = [{ index: 0, type: 'createBonusSnapshot', view: foldEvents(events.slice(0, k)) }, ...events.slice(k)];
			let view = emptyView();
			list.forEach((e, at) => {
				view = applyEvent(view, e);
				count.tables++;
				if (JSON.stringify(view) !== JSON.stringify(straight[k + at])) say(`${name}: resumed at ${k}, after ${e.type} (${e.index}) the table is not the one of the straight round`);
				if (e.type === 'bidRead' && ++count.pays && settledAmount(list, e) !== pay.get(e.index)) say(`${name}: resumed at ${k}, bidRead ${e.index} shows ${settledAmount(list, e)}, the book pays ${pay.get(e.index)}`);
			});
		}
	}
	return { problems, count };
};
const badIndex = (source) =>
	source.split('\n').flatMap((line, i) => (/bookEvents\s*\[[^\]]*\bindex\b|bookEvents\.slice\([^)]*\bindex\b/.test(line) ? [`bookEventHandlerMap.ts:${i + 1} uses a book index as a list position: ${line.trim()}`] : []));

if (process.argv.includes('--prove')) {
	const view = readFileSync(SRC.view, 'utf8');
	const order = readFileSync(SRC.order, 'utf8');
	const swap = (source, from, to) => {
		if (!source.includes(from)) throw new Error(`mutation target not found: ${from}`);
		return source.replace(from, to);
	};
	const mutations = [
		['a PADDLE does not turn WILD', swap(view, "= { name: 'W', wild: true }", "= { name: 'P' }"), order],
		['the push drops the wrong row', swap(view, '...reel.slice(0, -1)]', '...reel.slice(1)]'), order],
		['a sale closes its two seats on the reveal', swap(view, "digits: view.feature === 'glove' ? view.digits : closed()", 'digits: closed()'), order],
		['the feature starts with the last spin\'s paddles up', swap(view, "digits: closed(), // the bidders", '// the bidders'), order],
		['the swan is forgotten', swap(view, "case 'swanCall':\n\t\t\treturn { ...view, digits: [...event.digits] };", "case 'swanCall':\n\t\t\treturn view;"), order],
		['index used as a position (an old bug)', view, swap(order, 'bookEvents.findIndex((other) => other.index === event.index && other.type === event.type)', 'event.index')],
	];
	let missed = 0;
	for (const [name, v, o] of mutations) {
		const dir = mkdtempSync(path.join(tmpdir(), 'swan-mut-'));
		writeFileSync(path.join(dir, 'view.ts'), v);
		writeFileSync(path.join(dir, 'order.ts'), o);
		const { problems } = await run({ view: path.join(dir, 'view.ts'), order: path.join(dir, 'order.ts') });
		rmSync(dir, { recursive: true, force: true });
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems.length} problem(s)${problems.length ? `, first: ${problems[0].slice(0, 170)}` : ''}`);
		if (!problems.length) missed++;
	}
	const line = badIndex('const reveal = bookEvents[bookEvent.index - 1];');
	console.log(`${line.length ? 'noticed' : 'MISSED '}  a handler that indexes by bookEvent.index`);
	process.exit(missed || !line.length ? 1 : 0);
}

const { problems, count } = await run(SRC);
problems.unshift(...badIndex(handlers));
if (problems.length) {
	console.error(`check_replay_order: ${problems.length} problem(s)`);
	for (const problem of problems.slice(0, 12)) console.error('  ' + problem);
	process.exit(1);
}
console.log(`OK: ${count.books} real books, cut at all ${count.cuts} places: ${count.tables} tables and ${count.pays} multiplied wins are those of the straight round`);
