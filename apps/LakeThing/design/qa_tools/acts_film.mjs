#!/usr/bin/env node
/**
 * Every picture the game draws of a symbol that lands, wins, stands idle, bursts or is called, 60 a second, on one contact sheet each, with the
 * three largest steps from one picture to the next under it, at three times the size (film_sheet.py). The clock is stepped (stepped.mjs), the pictures are the
 * game's: they are taken off its canvas in the moment it has rendered. Needs `pnpm dev`.
 *
 *   node design/qa_tools/acts_film.mjs [--what win,turbo,super,short,land,idle,bag,call,scatter,numbers,many,board] [--symbols h1,h2,...] [--size 1440x900] [--dpr 2] [--out design/qa/acts]
 *
 * numbers: every number a part and a bag can carry, and larger ones, on every stage of the act. many: eight of one symbol win at once. board: a
 * whole board at rest, px for px (with --size 390x844 --dpr 1 the cells are as small as they get on a phone).
 * win, turbo, super: a round whose first clearing is this symbol, at that speed. short: the act for a light of 0.27 s, which no speed
 * asks for now (CLEAR.light). The books are dev books with two symbols changed round.
 */
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { arg, its, openPage, sizesOf, sleep } from './page.mjs';
import { stepped } from './stepped.mjs';

const out = path.resolve(arg('out', 'design/qa/acts'));
mkdirSync(out, { recursive: true });
const what = arg('what', 'win,turbo,super,short,land,idle,bag,call,scatter,numbers,many').split(',');
const symbols = arg('symbols', 'h1,h2,h3,h4,h5,b,s,j').split(',');
const [size] = sizesOf(arg('size', '1440x900'));
const books = JSON.parse(readFileSync(path.resolve(import.meta.dirname, '../../src/dev/devBooks.json'), 'utf8'));
/** a dev book with two symbols in each other's place */
const swapped = (name, a, b) => JSON.parse(JSON.stringify(books[name][0]), (key, value) => ((key === 'name' || key === 'symbol') && (value === a || value === b) ? (value === a ? b : a) : value));
/** how much of the board round a cell is on a picture, cells */
const VIEW = Number(arg('view', '1.7'));

const page = await openPage({ seconds: Number(arg('seconds', 1500)) });
await stepped(page);
await page.shape(size);
await page.cdp('Emulation.setDeviceMetricsOverride', { width: size[0], height: size[1], deviceScaleFactor: Number(arg('dpr', '2')), mobile: false });

/** what the page is given to take pictures with */
const camera = () => {
	const app = window.__ef.stateApp.pixiApplication;
	const film = { cells: [], frames: [], tag: () => '' };
	const VIEW = window.__VIEW__;
	app.ticker.add(() => {
		if (!film.cells.length) return;
		const { reels, cell } = window.__LAKE_PAGE__();
		const ratio = app.canvas.width / app.screen.width;
		film.cells.forEach(({ reel, row, wide = VIEW, high = VIEW, off }, n) => {
			if (off) return;
			const [w, h] = [wide, high].map((cells) => Math.round(cells * cell * ratio));
			const paper = Object.assign(document.createElement('canvas'), { width: w, height: h });
			paper.getContext('2d', { willReadFrequently: true }).drawImage(app.canvas, Math.round((reels.x + (reel + 0.5) * cell) * ratio - w / 2), Math.round((reels.y + (row + 0.5) * cell) * ratio - h / 2), w, h, 0, 0, w, h);
			// written out now: until it is, every picture keeps the whole canvas it was cut from
			const picture = paper.toDataURL('image/png');
			film.frames.push({ n, picture, tag: film.tag(film.cells[n]) });
		});
	}, undefined, -50);
	window.__FILM__ = film;
	const send = window.fetch;
	window.fetch = async (url, how) => {
		const answer = await send(url, how);
		if (!window.__BOOK__ || !String(url.url ?? url).endsWith('/wallet/play')) return answer;
		const body = await answer.json();
		const { state, payoutMultiplier } = window.__BOOK__;
		return new Response(JSON.stringify({ ...body, round: { ...body.round, state, payoutMultiplier: payoutMultiplier / 100, payout: payoutMultiplier * 10000 } }), { status: 200, headers: { 'content-type': 'application/json' } });
	};
	return true;
};
const start = async () => {
	await page.boot('en', { book: 'base.smallWin' });
	await page.run(`(window.__VIEW__ = ${VIEW}, 1)`);
	await page.run(`(${camera})()`);
	await sleep(1500);
	await page.run(`(window.__STEP__.hold(), 1)`);
};
const cut = path.join(out, '.cut');
/** 1 when a stretch gave no pictures */
let missing = 0;
/** the pictures `pick` leaves, on one sheet (film_sheet.py) */
const save = async (name, title, pick, tile = 192, across = 8, close = 3) => {
	const { tags, cell } = await page.run(`(window.__SHEET__ = (${pick})(window.__FILM__.frames), { tags: window.__SHEET__.map(({ tag }) => tag), cell: window.__LAKE_PAGE__().cell })`);
	if (tags.length < 2) return console.log(`NOTHING for ${name}`), (missing = 1);
	rmSync(cut, { recursive: true, force: true });
	mkdirSync(cut, { recursive: true });
	// one by one: an answer of more than 4 MB never gets here, and nothing after it does
	for (const i of tags.keys()) writeFileSync(path.join(cut, `${i}.png`), Buffer.from((await page.run(`window.__SHEET__[${i}].picture`)).split(',')[1], 'base64'));
	writeFileSync(path.join(cut, 'sheet.json'), JSON.stringify({ title, tags, tile, across, close, near: Math.round(cell * VIEW * 3) }));
	const steps = JSON.parse(execFileSync('/Applications/anaconda3/bin/python3', ['-B', path.join(import.meta.dirname, 'film_sheet.py'), cut, path.join(out, `${name}.png`)], { encoding: 'utf8' }));
	rmSync(cut, { recursive: true, force: true });
	console.log(`${name}: ${tags.length} pictures, largest steps ${[...steps].sort((a, b) => b - a).slice(0, 3).join(' / ')}`);
};
/** a round from its bet to its end, or until `until` (js, of the page) is true; pictures of `cells` while `when` is */
const round = async (book, cells, { tier = 0, when = 'true', until = 'false', most = 4000 } = {}) => {
	await page.run(`(async () => {
		window.__BOOK__ = ${JSON.stringify(book)};
		window.__FILM__.frames = [];
		window.__FILM__.cells = [];
		window.__LAKE_TURBO__(${tier});
		window.__LAKE_TRACE__ = [];
		const stateOf = ({ reel, row }) => window.__ef.board.cellAt({ reel, row })?.symbolState ?? '';
		const entered = (type, n = 1) => window.__LAKE_TRACE__.filter((row) => row.type === type && row.phase === 'enter').length >= n;
		const left = (type, n = 1) => window.__LAKE_TRACE__.filter((row) => row.type === type && row.phase === 'exit').length >= n;
		window.__FILM__.tag = stateOf;
		window.__LAKE_EMIT__({ type: 'bet' });
		const cells = ${JSON.stringify(cells)};
		await window.__STEP__.on(${most}, () => {
			window.__FILM__.cells = (${when}) ? cells : [];
			return !(left('finalWin') || (${until}));
		});
		window.__FILM__.cells = [];
		// ... and to its end without a picture
		await window.__STEP__.on(4000, () => !(window.__LAKE_IDLE__()));
		return 1;
	})()`);
};
const X = (name) => name.toUpperCase();
/** the pictures of cell `n` in the states given, with `lead` before the first and `tail` after the last of them */
const during = (n, states, lead = 2, tail = 4) => `(frames) => {
	const mine = frames.filter((one) => one.n === ${n});
	const on = mine.map(({ tag }) => ${JSON.stringify(states)}.includes(tag));
	const first = on.indexOf(true);
	let last = first; while (last + 1 < on.length && on[last + 1]) last++;
	return first < 0 ? [] : mine.slice(Math.max(0, first - ${lead}), last + 1 + ${tail});
}`;

await start();
// ── a win at every speed, and the landing before it. base.smallWin: H2 at 0/1, 1/3, 2/0
for (const [kind, tier] of [['win', 0], ['turbo', 1], ['super', 2]]) {
	if (!what.includes(kind) && !(kind === 'win' && what.includes('land'))) continue;
	for (const symbol of symbols.filter((name) => /^[hl]\d$/.test(name))) {
		await round(swapped('base.smallWin', 'H2', X(symbol)), [{ reel: 1, row: 3 }, { reel: 2, row: 0 }], { tier, when: `entered('reveal')`, until: `left('tumbleBoard')` });
		if (kind === 'win' && what.includes('land')) await save(`${symbol}-land`, `${X(symbol)} lands in the lowest row`, during(0, ['land'], 6, 3));
		if (kind === 'win' && what.includes('land')) await save(`${symbol}-land-top`, `${X(symbol)} lands in the top row`, during(1, ['land'], 6, 3));
		if (what.includes(kind)) await save(`${symbol}-${kind}`, `${X(symbol)} wins, speed ${tier}`, during(0, ['win'], 2, 5));
	}
}
if (what.includes('land')) for (const [symbol, book, cell] of [['b', 'base.jam', { reel: 3, row: 1 }], ['j', 'base.jam', { reel: 4, row: 2 }], ['s', 'base.trigHold', null]]) {
	if (!symbols.includes(symbol)) continue;
	const at = cell ?? placeOf(books[book][0].state[0].board, 'S')[0];
	await round(books[book][0], [at], { when: `entered('reveal')`, until: `left('reveal') && stateOf(cells[0]) !== 'land'` });
	await save(`${symbol}-land`, `${X(symbol)} lands`, during(0, ['land'], 6, 3));
}
function placeOf(board, name) {
	return board.flatMap((column, reel) => column.flatMap((cell, row) => (cell.name === name ? [{ reel, row }] : [])));
}
// ── the instructions at the trigger
if (what.includes('scatter') && symbols.includes('s')) for (const [name, tier] of [['win', 0], ['turbo', 1], ['super', 2]]) {
	const book = books['base.trigHold'][0];
	await round(book, [placeOf(book.state[0].board, 'S')[0]], { tier, when: `entered('freeSpinTrigger')`, until: `left('freeSpinTrigger')` });
	await save(`s-${name}`, `S wins (the trigger), speed ${tier}`, during(0, ['win'], 2, 3));
	await page.run(`(window.__STEP__.free(), 1)`);
	await start();
}
// ── the bag: +1, and larger numbers than the maths deals
if (what.includes('bag') && symbols.includes('j')) for (const [name, tier, jar, part] of [['swell', 0, 1, 3], ['turbo', 1, 6, 8], ['super', 2, 12, 25]]) {
	const book = JSON.parse(JSON.stringify(books['base.jam'][0]));
	const [reveal, burst] = book.state;
	reveal.board[4][2].value = jar;
	reveal.board[3][1].value = part;
	reveal.lake[3] = part;
	burst.jars[0].value = jar;
	burst.jars[0].hits[0].value = burst.lake[3] = part + jar;
	Object.assign(book.state[2], { segments: [{ from: 3, to: 3, values: [part + jar], product: part + jar, amount: (part + jar) * 10 }] });
	await round(book, [{ reel: 4, row: 2 }, { reel: 3, row: 1 }], { tier, when: `entered('jamBurst')`, until: `left('jamBurst')` });
	await save(`j-${name}`, `J +${jar} bursts, speed ${tier}`, `(frames) => frames.filter(({ n }) => n === 0)`);
	if (tier === 0) await save('b-raised', `B ${part} becomes ${part + jar}`, `(frames) => frames.filter(({ n }) => n === 1)`);
}
// ── at rest: every symbol's own act, off one board
if (what.includes('idle')) {
	const cells = [];
	const names = ['H1', 'H2', 'H3', 'H4', 'H5', 'B', 'S', 'J', 'L1', 'L2', 'L3', 'L4', 'L5'];
	const boardOf = Array.from({ length: 6 }, (_, reel) => Array.from({ length: 4 }, (__, row) => {
		const name = names[(reel * 4 + row) % names.length];
		if (cells.length < names.length) cells.push({ name, reel, row });
		return { name, ...(name === 'B' ? { value: 10 } : name === 'J' ? { value: 4 } : {}) };
	}));
	const wanted = cells.filter(({ name }) => symbols.includes(name.toLowerCase()));
	const done = await page.run(`(async () => {
		const [{ symbolIdleFrame, IDLE_SPECS }, { idlePhase }, { IDLE_WRAP_MS }] = await Promise.all(['/src/game/symbolIdleMotion.ts', '/src/game/idleBreathe.ts', '/src/game/idleClock.svelte.ts'].map((file) => import(file)));
		window.__ef.board.settle(${JSON.stringify(boardOf)});
		window.__FILM__.frames = [];
		const cells = ${JSON.stringify(wanted)};
		const got = new Map(cells.map(({ name }) => [name, { frames: [], state: 0 }]));
		const actU = ({ name, reel, row }, later) => symbolIdleFrame(name, (performance.now() + later) % IDLE_WRAP_MS, idlePhase(reel, row)).actU;
		const STEP = 1000 / 60;
		await window.__STEP__.on(1300, () => {
			for (const { n, picture } of window.__FILM__.frames.splice(0)) got.get(cells[n].name).frames.push({ n, picture, tag: actU(cells[n], 0) < 0 ? '' : actU(cells[n], 0).toFixed(2) });
			// from three pictures before its act to two after it, once
			for (const cell of cells) {
				const one = got.get(cell.name);
				const [soon, just] = [actU(cell, 4 * STEP), actU(cell, -2 * STEP)];
				if (one.state === 0 && soon >= 0 && actU(cell, 0) < 0 && just < 0) one.state = 1;
				if (one.state === 1 && actU(cell, STEP) >= 0) one.state = 2;
				if (one.state === 2 && soon < 0 && actU(cell, STEP) < 0 && just < 0) one.state = 3;
			}
			window.__FILM__.cells = cells.map((cell) => ({ ...cell, off: ![1, 2].includes(got.get(cell.name).state) }));
			return [...got.values()].some(({ state }) => state < 3);
		});
		window.__FILM__.cells = [];
		window.__FILM__.frames = [...got.values()].flatMap(({ frames }) => frames);
		return [...got].map(([name, { state, frames }]) => name + ':' + state + ':' + frames.length).join(' ');
	})()`);
	console.log(`idle: ${done}`);
	for (const [n, { name }] of wanted.entries()) await save(`${name.toLowerCase()}-idle`, `${name} stands idle, its act`, `(frames) => frames.filter((one) => one.n === ${n})`);
}
// ── the part answers the blow on the wall
if (what.includes('call') && symbols.includes('b')) {
	await page.run(`(async () => {
		window.__ef.board.settle(${JSON.stringify(Array.from({ length: 6 }, () => ['H1', 'B', 'L2', 'L3'].map((name) => (name === 'B' ? { name, value: 25 } : { name }))))});
		const { callParts } = await import(${its('/src/game/partCall.svelte.ts')});
		window.__FILM__.frames = [];
		await window.__STEP__.on(4);
		window.__FILM__.tag = () => '';
		window.__FILM__.cells = [{ reel: 2, row: 1 }];
		await window.__STEP__.on(2);
		callParts(2);
		await window.__STEP__.on(62);
		window.__FILM__.cells = [];
		return 1;
	})()`);
	await save('b-call', 'B answers the blow on the wall', '(frames) => frames');
}
// ── the act for a light of 0.27 s
if (what.includes('short')) for (const symbol of symbols.filter((name) => name !== 'b' && name !== 'j')) {
	await page.run(`(async () => {
		const name = ${JSON.stringify(X(symbol))};
		window.__ef.board.settle(${JSON.stringify(Array.from({ length: 6 }, () => ['L1', 'X', 'L2', 'L3']))}.map((column) => column.map((one) => ({ name: one === 'X' ? name : one }))));
		window.__FILM__.frames = [];
		await window.__STEP__.on(4);
		window.__FILM__.tag = ({ reel, row }) => window.__ef.board.cellAt({ reel, row })?.symbolState ?? '';
		window.__FILM__.cells = [{ reel: 2, row: 1 }];
		window.__ef.stateGame.lightMs = 270;
		await window.__STEP__.on(2);
		window.__LAKE_EMIT__({ type: 'boardWithAnimateSymbols', symbolPositions: [{ reel: 1, row: 1 }, { reel: 2, row: 1 }, { reel: 3, row: 1 }] });
		await window.__STEP__.on(26);
		window.__FILM__.cells = [];
		return 1;
	})()`);
	await save(`${symbol}-short`, `${X(symbol)} wins, a light of 0.27 s`, '(frames) => frames');
}
/** a board as it is told, and nothing on it moves yet */
const lay = (columns) => page.run(`(async () => {
	window.__ef.board.settle(${JSON.stringify(columns)});
	window.__ef.stateGame.winningCells = [];
	window.__FILM__.frames = [];
	window.__FILM__.cells = [];
	window.__FILM__.tag = () => '';
	await window.__STEP__.on(4);
	return 1;
})()`);
if (what.includes('numbers')) {
	const NUMBERS = { b: [1, 4, 8, 10, 25, 40], j: [1, 4, 6, 10, 12, 24] };
	for (const symbol of symbols.filter((name) => NUMBERS[name])) {
		await lay(NUMBERS[symbol].map((value) => ['L1', X(symbol), 'L2', 'L3'].map((name) => (name === X(symbol) ? { name, value } : { name }))));
		await page.run(`(async () => {
			const cells = [0, 1, 2, 3, 4, 5].map((reel) => ({ reel, row: 1, wide: 1.3, high: 1.3 }));
			if (${symbol === 'b'}) {
				const { callParts } = await import(${its('/src/game/partCall.svelte.ts')});
				for (const { reel } of cells) (callParts(reel), await window.__STEP__.on(1));
			} else {
				const { jamShow } = await import(${its('/src/game/jamShow.svelte.ts')});
				Object.assign(jamShow, { jars: ${JSON.stringify(NUMBERS.j)}.map((value, reel) => ({ reel, row: 1, value, hits: [] })), phase: 'swell', at: performance.now() / 1000, seconds: 0.42 });
			}
			for (let n = 0; n < ${symbol === 'b' ? 14 : 9}; n++) {
				window.__FILM__.cells = cells;
				await window.__STEP__.on(1);
				window.__FILM__.cells = [];
				await window.__STEP__.on(${symbol === 'b' ? 3 : 2});
			}
			const { jamShow } = await import(${its('/src/game/jamShow.svelte.ts')});
			Object.assign(jamShow, { jars: [], phase: 'off' });
			return 1;
		})()`);
		await save(`${symbol}-numbers`, `${X(symbol)} with its numbers, through the act`, '(frames) => frames', 220, 6, 0);
	}
}
if (what.includes('many')) for (const symbol of symbols.filter((name) => /^h\d$/.test(name))) {
	const rows = [[1, 2], [0, 3], [1], [2, 0], [3], [1]];
	await lay(rows.map((mine, reel) => [0, 1, 2, 3].map((row) => ({ name: mine.includes(row) ? X(symbol) : ['L1', 'L2', 'H1', 'L4', 'L5', 'H3', 'L3'].filter((name) => name !== X(symbol))[(reel * 2 + row) % 6] }))));
	await page.run(`(async () => {
		window.__ef.stateGame.lightMs = 700;
		window.__LAKE_EMIT__({ type: 'boardWithAnimateSymbols', symbolPositions: ${JSON.stringify(rows.flatMap((mine, reel) => mine.map((row) => ({ reel, row }))))} });
		for (let n = 0; n < 9; n++) {
			window.__FILM__.cells = [{ reel: 2.5, row: 1.5, wide: 6.3, high: 4.4 }];
			await window.__STEP__.on(1);
			window.__FILM__.cells = [];
			await window.__STEP__.on(4);
		}
		return 1;
	})()`);
	await save(`${symbol}-many`, `${rows.flat().length} times ${X(symbol)} at once, every fifth picture`, '(frames) => frames', 620, 3, 0);
}
if (what.includes('board')) {
	const table = ['H1 L2 B:4 H5', 'L1 H2 J:2 L4', 'S L3 H4 H1', 'H3 J:1x L5 B:10', 'L2 S H2 J:12', 'H5 B:25 L1 H3'].map((column) => column.split(' ').map((cell) => {
		const [name, value] = cell.split(':');
		return { name, ...(value ? { value: parseInt(value, 10) } : {}), ...(value?.endsWith('x') ? { spent: true } : {}) };
	}));
	await lay(table);
	const cell = await page.run(`(window.__FILM__.cells = [{ reel: 2.5, row: 1.5, wide: 6.2, high: 4.2 }], window.__STEP__.on(2).then(() => (window.__FILM__.cells = [], window.__LAKE_PAGE__().cell)))`);
	await save(`board-${size[0]}`, `a cell is ${cell.toFixed(1)} px`, '(frames) => frames', Math.round(cell * 6.2 * Number(arg('dpr', '2'))), 1, 0);
}
process.exit(missing);
