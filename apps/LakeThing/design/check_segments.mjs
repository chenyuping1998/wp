#!/usr/bin/env node
/**
 * Gate: the lake is read as the rules say (SPEC 4.2.5; src/game/segments.ts), and as the maths pays it.
 *
 *   1. written-out cases: what is one segment, what it pays, tail / back / head / log, where the lake moves;
 *   2. every `lakePay` of real books: same segments, same products, same amounts as segments.ts makes of the same table;
 *   3. every `lakeStir` of real books: the reels are the gaps on the table before it, and only plain symbols leave.
 *
 *   node design/check_segments.mjs [--books <books_*.jsonl.zst or a folder of them>]
 *   node design/check_segments.mjs --prove   breaks segments.ts in several ways; every one has to be noticed
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { booksToCheck, ROOT } from './book_files.mjs';

const SOURCE = path.join(ROOT, 'src/game/segments.ts');
const { applyEvent, emptyView } = await import(path.join(ROOT, 'src/game/roundView.ts'));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/** [what, numbers over the reels, reels with bread (left out: wherever there is a number), segments as [from, to, product, amount]] */
const PAYS = [
	['nothing up', [0, 0, 0, 0, 0, 0], , []],
	['a log pays a tenth of its number', [0, 2, 0, 0, 0, 0], , [[1, 1, 2, 20]]],
	['two logs with a gap between them: 0.2 + 0.2', [2, 0, 2, 0, 0, 0], , [[0, 0, 2, 20], [2, 2, 2, 20]]],
	['the gap has come up: 2 x 2 x 2', [2, 2, 2, 0, 0, 0], , [[0, 2, 8, 800]]],
	['two side by side', [0, 0, 0, 0, 3, 5], , [[4, 5, 15, 1500]]],
	['a creature and a log', [4, 3, 0, 0, 0, 10], , [[0, 1, 12, 1200], [5, 5, 10, 100]]],
	['all six', [2, 2, 2, 2, 2, 2], , [[0, 5, 64, 6400]]],
	['three logs', [2, 0, 3, 0, 4, 0], , [[0, 0, 2, 20], [2, 2, 3, 30], [4, 4, 4, 40]]],
	['LEAVE IT UP: up without bread counts 1 and joins', [3, 1, 4, 0, 0, 0], [true, false, true, false, false, false], [[0, 2, 12, 1200]]],
	['LEAVE IT UP: next to one without bread it pays the product, not a tenth', [5, 1, 0, 0, 0, 0], [true, false, false, false, false, false], [[0, 1, 5, 500]]],
	['LEAVE IT UP: a segment without any bread pays nothing', [1, 1, 0, 0, 2, 0], [false, false, false, false, true, false], [[0, 1, 1, 0], [4, 4, 2, 20]]],
	['LEAVE IT UP: a log without bread pays nothing', [0, 0, 1, 0, 0, 0], [false, false, false, false, false, false], [[2, 2, 1, 0]]],
];
const PARTS = [
	[[0, 2, 0, 0, 0, 0], ['none', 'log', 'none', 'none', 'none', 'none']],
	[[2, 2, 0, 3, 3, 3], ['tail', 'head', 'none', 'tail', 'back', 'head']],
	[[1, 1, 1, 1, 1, 1], ['tail', 'back', 'back', 'back', 'back', 'head']],
	[[2, 0, 2, 0, 2, 0], ['log', 'none', 'log', 'none', 'log', 'none']],
];
const GAPS = [
	[[2, 0, 2, 0, 0, 0], [1]],
	[[2, 0, 2, 0, 2, 0], [1, 3]],
	[[2, 0, 0, 2, 0, 0], []],
	[[0, 2, 0, 0, 0, 2], []],
	[[0, 2, 2, 0, 2, 2], [3]],
	[[2, 2, 2, 2, 2, 2], []],
];

const cases = ({ segmentsOf, partsOf, gapsOf }) => {
	const wrong = [];
	for (const [what, numbers, bread, want] of PAYS) {
		const have = segmentsOf(numbers, bread).map(({ from, to, product, amount, values }) => (same(values, numbers.slice(from, to + 1)) ? [from, to, product, amount] : ['values', values]));
		if (!same(have, want)) wrong.push(`${what}: ${JSON.stringify(have)}, not ${JSON.stringify(want)}`);
	}
	for (const [numbers, want] of PARTS) if (!same(partsOf(numbers), want)) wrong.push(`parts of ${numbers}: ${partsOf(numbers)}`);
	for (const [numbers, want] of GAPS) if (!same(gapsOf(numbers), want)) wrong.push(`gaps of ${numbers}: ${gapsOf(numbers)}`);
	return wrong;
};
const inBooks = async ({ segmentsOf, gapsOf }, books) => {
	const wrong = [];
	const count = { books: 0, pays: 0, segments: 0, unpaid: 0, stirs: 0 };
	for await (const [name, events] of books) {
		count.books++;
		let view = emptyView();
		for (const event of events) {
			if (event.type === 'lakePay') {
				const bread = view.feature === 'hold' ? view.board.map((reel) => reel.some((cell) => cell.name === 'B')) : undefined;
				const have = segmentsOf(view.lake, bread);
				count.pays++;
				count.segments += have.length;
				count.unpaid += have.filter(({ amount }) => !amount).length;
				if (!same(have, event.segments.map(({ from, to, values, product, amount }) => ({ from, to, values, product, amount })))) wrong.push(`${name} (${event.index}): ${JSON.stringify(have)}, the book pays ${JSON.stringify(event.segments)}`);
				if (event.amount !== event.segments.reduce((sum, { amount }) => sum + amount, 0)) wrong.push(`${name} (${event.index}): the segments do not add up to ${event.amount}`);
			}
			if (event.type === 'lakeStir') {
				count.stirs++;
				if (!same(gapsOf(view.lake), event.reels)) wrong.push(`${name} (${event.index}): reels ${event.reels} are stirred, the gaps are ${gapsOf(view.lake)}`);
				const plain = event.reels.flatMap((reel) => view.board[reel].flatMap((cell, row) => ('BJS'.includes(cell.name) ? [] : [{ reel, row }])));
				if (!same(plain, event.explodingSymbols)) wrong.push(`${name} (${event.index}): not just the plain symbols of ${event.reels} leave`);
			}
			view = applyEvent(view, event);
		}
		if (wrong.length > 50) break;
	}
	return { wrong, count };
};

if (process.argv.includes('--prove')) {
	const source = readFileSync(SOURCE, 'utf8');
	const swap = (from, to) => {
		if (!source.includes(from)) throw new Error(`mutation target not found: ${from}`);
		return source.replace(from, to);
	};
	const mutations = [
		['a gap does not cut', swap('last && last.to === reel - 1', 'last')],
		['a log pays its number', swap('LOG_UNIT = 10', 'LOG_UNIT = 100')],
		['numbers are added', swap('all * value, 1', 'all + value, 0')],
		['no bread still pays', swap('!fed ? 0 : ', '')],
		['one slice missing and nothing is paid', swap('.some(Boolean)', '.every(Boolean)')],
		['head and tail the wrong way round', swap("reel === from ? 'tail' : reel === to ? 'head'", "reel === from ? 'head' : reel === to ? 'tail'")],
		['a gap at the edge moves', swap('reel > 0 && reel < numbers.length - 1 && numbers[reel - 1] > 0 && numbers[reel + 1] > 0', 'numbers[reel - 1] > 0')],
	];
	const dir = mkdtempSync(path.join(tmpdir(), 'lake-segments-'));
	let missed = 0;
	for (const [n, [what, text]] of mutations.entries()) {
		const file = path.join(dir, `m${n}.ts`);
		writeFileSync(file, text);
		const broken = await import(file);
		const found = cases(broken).length;
		console.log(`${found ? 'noticed' : 'MISSED '}  ${what}`);
		missed += !found;
	}
	rmSync(dir, { recursive: true });
	process.exit(missed ? 1 : 0);
}

const segments = await import(SOURCE);
const wrong = cases(segments);
const books = await inBooks(segments, booksToCheck());
const problems = [...wrong, ...books.wrong];
problems.slice(0, 30).forEach((line) => console.error('  FAIL', line));
console.log(`check_segments: ${PAYS.length + PARTS.length + GAPS.length} cases; ${books.count.books} books: ${books.count.pays} payments of ${books.count.segments} segments (${books.count.unpaid} without bread), the lake moved ${books.count.stirs} times. ${problems.length ? `${problems.length} problems` : 'OK'}`);
process.exit(problems.length ? 1 : 0);
