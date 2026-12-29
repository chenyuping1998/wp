#!/usr/bin/env node
/**
 * Gate: a round that is resumed or replayed shows the same table as one played from its first event (self-check [171]).
 *
 * Over the real books in src/dev/devBooks.json (every scenario of every mode) with the code the game runs, game/roundView.ts:
 *
 *   1. for every cut k: fold([snapshot(k), ...events from k]) is the same table, after every single event, as fold(all);
 *   2. the table agrees with an independent reading of the book done here: the board with its numbers, the lake (added up from
 *      the bread, which the game never does), TALLER THAN THE DOOR's product, the spin counter, the money;
 *   3. what the groups say they pay is what goes into WIN: together never more than what is left under the cap. Where the lake
 *      makes more than that, the table knows it (the maximum win is named beside the total), and nowhere else; the round ends
 *      there, no board is dealt after it;
 *   4. the card that closes a feature says what the round has come to, the number of the bar and of a replay;
 *   5. no handler looks anything up in the list of events: a replay's and a resumed round's list has a snapshot in front, so a
 *      book's own index is not a place in it.
 *
 *   node design/check_replay_order.mjs [--books <books_*.jsonl.zst or a folder of them>]   (2, 3 and 4 over whole files)
 *   node design/check_replay_order.mjs --prove   breaks the code in several ways; every one has to be noticed
 */
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { booksToCheck, configOf, devBooks, ROOT } from './book_files.mjs';

const VIEW = path.join(ROOT, 'src/game/roundView.ts');
const HANDLERS = path.join(ROOT, 'src/game/handlers');
const CAP = configOf().betModes.base.max_win * 100;

// ── the book, read a second time by other means: a running state changed in place ────────────────────────────────────
const NONE = [0, 0, 0, 0, 0, 0];
// made up: a spin that passes the cap in the middle of a clearing. No published book has one
const flat = (name) => NONE.map(() => [0, 1, 2, 3].map(() => ({ name })));
const madeUp = [['made up.two groups, the second one after the cap', [
	{ type: 'reveal', board: flat('H1'), gameType: 'basegame', anticipation: NONE, lake: NONE },
	{ type: 'winInfo', totalWin: 2_600_000, wins: [2_400_000, 200_000].map((win, n) => ({ symbol: `H${n + 1}`, kind: 6, ways: 1, win, positions: [] })) }, { type: 'updateTumbleWin', amount: 2_500_000 },
	{ type: 'tumbleBoard', explodingSymbols: [], newSymbols: NONE.map(() => []), lake: NONE }, { type: 'winInfo', totalWin: 100, wins: [{ symbol: 'L1', kind: 3, ways: 1, win: 100, positions: [] }] }, { type: 'updateTumbleWin', amount: 2_500_000 },
	{ type: 'wincap', amount: 2_500_000 }, { type: 'setWin', amount: 2_500_000, winLevel: 5 }, { type: 'setTotalWin', amount: 2_500_000 }, { type: 'finalWin', amount: 2_500_000 },
].map((event, index) => ({ index, ...event }))], ['made up.the wins before it leave less than the lake makes', [
	{ type: 'reveal', board: flat('H1'), gameType: 'basegame', anticipation: NONE, lake: NONE },
	{ type: 'winInfo', totalWin: 1_000_000, wins: [{ symbol: 'H1', kind: 6, ways: 1, win: 1_000_000, positions: [] }] }, { type: 'updateTumbleWin', amount: 1_000_000 },
	{ type: 'tumbleBoard', explodingSymbols: [], newSymbols: NONE.map(() => []), lake: NONE }, { type: 'lakePay', amount: 1_600_000, segments: [] }, { type: 'updateTumbleWin', amount: 2_500_000 },
	{ type: 'wincap', amount: 2_500_000 }, { type: 'setWin', amount: 2_500_000, winLevel: 5 }, { type: 'setTotalWin', amount: 2_500_000 }, { type: 'finalWin', amount: 2_500_000 },
].map((event, index) => ({ index, ...event }))]];
const newReading = () => ({ board: null, feature: 'none', up: [0, 0, 0, 0, 0, 0], big: null, product: 0, spin: 0, spins: 0, win: 0, total: 0, capped: false, over: false });
const read = (t, e) => {
	if (e.type === 'reveal') Object.assign(t, { board: e.board.map((reel) => reel.map((cell) => ({ ...cell }))), win: 0 });
	if (e.type === 'tumbleBoard' || e.type === 'lakeStir') {
		for (const cell of e.explodingSymbols) t.board[cell.reel][cell.row] = null;
		t.board.forEach((reel, r) => t.board.splice(r, 1, e.newSymbols[r].map((cell) => ({ ...cell })).concat(reel.filter(Boolean))));
	}
	// jam: every jar, one after the other, adds its own number to the bread round it
	if (e.type === 'jamBurst') t.board.forEach((reel, r) => reel.forEach((jar, row) => {
		if (jar.name !== 'J') return;
		for (const x of [r - 1, r, r + 1]) for (const y of [row - 1, row, row + 1]) if (t.board[x]?.[y]?.name === 'B') [t.board[x][y].value, jar.spent] = [t.board[x][y].value + jar.value, true];
	}));
	if (e.type === 'updateFreeSpin') [t.spin, t.spins] = [e.amount, e.total];
	if (e.type === 'freeSpinTrigger') Object.assign(t, { feature: e.feature, spins: e.totalFs, spin: 0, up: e.lake.map((n) => (n > 0 ? 1 : 0)), big: e.lake.map(() => 1), product: e.feature === 'big' ? 1 : 0, boardOld: true });
	if (e.type === 'updateFreeSpin') t.boardOld = true;
	if (e.type === 'reveal') t.boardOld = false;
	const bread = t.board && !t.boardOld ? t.board.map((reel) => reel.reduce((sum, cell) => sum + (cell.name === 'B' ? cell.value : 0), 0)) : [0, 0, 0, 0, 0, 0];
	if (e.type === 'backsGrow') {
		t.big = t.big.map((n, r) => n + bread[r]);
		t.product = t.big.reduce((all, n) => all * n, 1);
		t.boardOld = true;
	}
	if (t.feature === 'hold') t.up = t.up.map((n, r) => (n || bread[r] ? 1 : 0));
	t.lake = t.feature === 'big' ? t.big.map((n, r) => n + (t.boardOld ? 0 : bread[r])) : bread.map((n, r) => n || (t.feature === 'hold' ? t.up[r] : 0));
	// the money comes from the wins themselves, not from updateTumbleWin
	t.win += e.type === 'winInfo' ? e.wins.reduce((sum, win) => sum + win.win, 0) : e.type === 'lakePay' ? e.amount : 0;
	if (e.type === 'lakePay') t.over = t.total + t.win > CAP;
	if (e.type === 'backsGrow') t.over = t.total + t.win + t.product * 100 > CAP;
	if (e.type === 'setTotalWin') [t.total, t.win] = [e.amount, 0];
	if (e.type === 'freeSpinEnd') Object.assign(t, { ...newReading(), total: t.total, lake: [0, 0, 0, 0, 0, 0] });
	return t;
};
/** the money of a table is settled only after these: between winInfo and updateTumbleWin the book is ahead of the screen */
const MONEY_AT = new Set(['updateTumbleWin', 'setWin', 'setTotalWin', 'freeSpinEnd', 'finalWin']);
const compare = (view, t, type) => {
	const wrong = [];
	const same = (what, have, want) => JSON.stringify(have) !== JSON.stringify(want) && wrong.push(`${what} is ${JSON.stringify(have)}, the book says ${JSON.stringify(want)}`);
	const cells = (board) => board?.map((reel) => reel.map((cell) => cell.name + (cell.value ?? '') + (cell.spent ? ' (empty)' : ''))) ?? null;
	same('board', cells(view.board), cells(t.board));
	same('lake', view.lake, t.lake);
	same('product', view.product, t.product);
	same('"more than the round can pay"', view.over, t.over);
	same('spin', [view.feature, view.spin, view.spins], [t.feature, t.spin, t.spins]);
	if (MONEY_AT.has(type)) same('money', view.total + view.tumble, Math.min(CAP, t.total + t.win));
	return wrong;
};

const run = async (file, books, cuts) => {
	const { applyEvent, emptyView, foldEvents, underCap, CAP_AMOUNT } = await import(file);
	const problems = [];
	const count = { books: 0, cuts: 0, tables: 0, capped: 0 };
	const say = (text) => problems.length < 400 && problems.push(text);
	if (CAP_AMOUNT !== CAP) say(`CAP_AMOUNT is ${CAP_AMOUNT}, the maths config says ${CAP}`);
	for await (const [name, events] of books) {
		count.books++;
		const straight = [emptyView()];
		const t = newReading();
		events.forEach((e, i) => {
			const view = straight.at(-1);
			if (e.type === 'winInfo') {
				const wins = e.wins.map((win) => win.win);
				const says = underCap(wins, CAP - view.total - view.tumble);
				const told = says.reduce((sum, amount) => sum + amount, 0);
				if (told < wins.reduce((sum, amount) => sum + amount, 0)) count.capped++;
				const paid = events.slice(i + 1).find((other) => other.type === 'updateTumbleWin').amount;
				if (says.some((amount) => amount < 0) || view.tumble + told !== paid) say(`${name}: ${e.type} (${e.index}) the groups say ${says}, WIN takes ${paid - view.tumble}`);
			}
			if (e.type === 'reveal' && view.over) say(`${name}: ${e.type} (${e.index}) deals another board after a total that was cut at the cap`);
			if (e.type === 'freeSpinEnd' && view.total !== events.at(-1).amount) say(`${name}: the feature closes on ${view.total}, the round pays ${events.at(-1).amount}`);
			straight.push(applyEvent(view, e));
			compare(straight.at(-1), read(t, e), e.type).forEach((wrong) => say(`${name}: after ${i} ${e.type} the ${wrong}`));
		});
		if (straight.at(-1).total !== events.at(-1).amount) say(`${name}: ends on ${straight.at(-1).total}, the book pays ${events.at(-1).amount}`);
		for (let k = 0; cuts && k <= events.length; k++) {
			count.cuts++;
			let view = emptyView();
			[{ index: 0, type: 'createBonusSnapshot', view: foldEvents(events.slice(0, k)) }, ...events.slice(k)].forEach((e, at) => {
				view = applyEvent(view, e);
				count.tables++;
				if (JSON.stringify(view) !== JSON.stringify(straight[k + at])) say(`${name}: resumed at ${k}, after ${e.type} (${e.index}) the table is not the one of the straight round`);
			});
		}
		if (problems.length >= 400) break;
	}
	return { problems, count };
};
/** handlers get the table, never a place in the list: the list itself is used for one thing, "is there more than one spin in it" */
const looksUp = (file, source) =>
	source.replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, (text) => text.replace(/[^\n]/g, ' ')).split('\n').flatMap((line, i) => (/bookEvents/.test(line) && !/checkIsMultipleRevealEvents\(\{ bookEvents \}\)|\{ bookEvents \}\) =>/.test(line) ? [`${file}:${i + 1} looks something up in the list of events: ${line.trim()}`] : []));
const handlers = readdirSync(HANDLERS).map((file) => [file, readFileSync(path.join(HANDLERS, file), 'utf8')]);
const drawsTheMoney = ({ 'board.ts': board, 'features.ts': features }) => [
	...(/const amounts = underCap\(bookEvent\.wins\.map\(\(win\) => win\.win\), CAP_AMOUNT - before\.total - before\.tumble\);/.test(board) && /amount: amounts\[n\],/.test(board) ? [] : ['handlers/board.ts: a group says what it pays without looking at the cap']),
	...(/type: 'featureTotalCount',\s*amount: before\.total,/.test(features) && features.includes("noteShown('outro', before.total);") ? [] : ['handlers/features.ts: the card that closes a feature does not say what the bar says']),
];

if (process.argv.includes('--prove')) {
	const view = readFileSync(VIEW, 'utf8');
	const swap = (from, to) => {
		if (!view.includes(from)) throw new Error(`mutation target not found: ${from}`);
		return view.replace(from, to);
	};
	const mutations = [
		['new symbols enter under the old ones', swap('[...event.newSymbols[r].map((cell: Cell) => ({ ...cell })), ...reel.filter((_, row) => !gone.has(`${r},${row}`))]', '[...reel.filter((_, row) => !gone.has(`${r},${row}`)), ...event.newSymbols[r].map((cell: Cell) => ({ ...cell }))]')],
		['jam does not reach the bread on the board', swap('board[reel][row].value = value', 'void value')],
		['a bag is full again once it has burst', swap('board[jar.reel][jar.row].spent = true', 'void jar')],
		['a bag that reached nothing has burst too', swap('if (board && jar.hits.length) board[jar', 'if (board) board[jar')],
		['LEAVE IT UP: a new spin closes the lake', swap("view.lake.map((value) => Math.min(1, value))", 'stillLake()')],
		['LEAVE IT UP: last spin keeps its numbers', swap("view.lake.map((value) => Math.min(1, value))", 'view.lake')],
		['TALLER THAN THE DOOR starts at nothing', swap("product: event.feature === 'big' ? 1 : 0", 'product: 0')],
		['the lake is not moved on by a tumble', swap("return { ...view, board: refill(view, event), lake: [...event.lake] };", 'return { ...view, board: refill(view, event) };')],
		['the spin counter is one ahead', swap('spin: event.amount,', 'spin: event.amount + 1,')],
		['the feature stays after its end', swap('return { ...emptyView(), total: view.total, capped: view.capped };', 'return { ...view };')],
		['a group pays more than what is left under the cap', swap('Math.min(amount, room - amounts', 'Math.min(amount, room + 0 * amounts')],
		['the cap is not named beside a total that is cut', swap('over: cut(view, event.amount)', 'over: false')],
		['... only beside one that is over it by itself', swap('over: cut(view, event.amount)', 'over: event.amount > CAP_AMOUNT')],
		['... and not beside the product of TALLER THAN THE DOOR', swap(', over: cut(view, event.product * PRODUCT_UNIT)', '')],
		['a resumed round loses its snapshot', swap('return event.view;', 'return view;')],
		['a spin keeps the win of the one before', swap('stirred: false, tumble: 0 };', 'stirred: false };').replace('total: event.amount, tumble: 0 };', 'total: event.amount };')],
	];
	const dir = mkdtempSync(path.join(tmpdir(), 'lake-order-'));
	let missed = 0;
	for (const [n, [what, text]] of mutations.entries()) {
		const file = path.join(dir, `m${n}.ts`);
		writeFileSync(file, text);
		const found = (await run(file, [...devBooks(), ...madeUp], true)).problems.length;
		console.log(`${found ? 'noticed' : 'MISSED '}  ${what}`);
		missed += !found;
	}
	const dealtAgain = [['made up.a board after the cap', [...madeUp[1][1].slice(0, 5), madeUp[1][1][0], ...madeUp[1][1].slice(5)]]];
	for (const [what, found] of [
		['a book that deals on after a total was cut', (await run(VIEW, dealtAgain, false)).problems.filter((problem) => problem.includes('deals another board')).length],
		['a handler that uses a book index as a place', looksUp('x.ts', 'const next = bookEvents[bookEvent.index + 1];').length],
		['a handler that looks for the next event', looksUp('x.ts', 'const next = bookEvents.find((e) => e.type === "lakePay");').length],
	]) {
		console.log(`${found ? 'noticed' : 'MISSED '}  ${what}`);
		missed += !found;
	}
	rmSync(dir, { recursive: true });
	process.exit(missed ? 1 : 0);
}

const whole = process.argv.includes('--books');
const { problems, count } = await run(VIEW, whole ? booksToCheck() : [...devBooks(), ...madeUp], !whole);
handlers.forEach(([file, source]) => problems.push(...looksUp(`handlers/${file}`, source)));
problems.push(...drawsTheMoney(Object.fromEntries(handlers)));
problems.slice(0, 30).forEach((line) => console.error('  FAIL', line));
console.log(`check_replay_order: ${count.books} books, ${count.cuts} cuts, ${count.tables} tables after a cut, ${count.capped} clearings over the cap. ${problems.length ? `${problems.length} problems` : 'OK'}`);
process.exit(problems.length ? 1 : 0);
