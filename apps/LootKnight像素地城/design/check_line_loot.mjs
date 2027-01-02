// What a paying line leaves on the board (src/game/lineLoot.ts), played in plain node on every payline, one by one and
// on crowded boards, in the time the real phrase (winPhrase.ts) gives it.
//
//   node design/check_line_loot.mjs
//
// - the board here is the game's (constants.ts), and a payline goes at most one row up or down from reel to reel:
//   level, up and down are the only cuts there are;
// - a cut begins behind the crescent, is whole and cold in the end, and is gone when the line has drained;
// - the first coin is on its plate as the amount is stamped, the last within three eighths of a beat; every plate gets
//   some, no more than MOST_LOOT pieces are in the air (one a plate besides), and none leaves the screen;
// - the plates lie on the board, on the seams between two rows (a symbol stands on none), and never on one another;
// - every drawing asked for is on the sheet (fx/line/line_cut.json), the crescent's in every direction as well.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const here = (file) => fileURLToPath(new URL(`../${file}`, import.meta.url));
const src = (file) => import(new URL(`../src/game/${file}`, import.meta.url));
const { CELL, CLEAR, DOT, MANY_LINES, MOST_LOOT, TAG, cappedTag, cutCel, cutsOf, drainMs, heapOf, lootAt, lootCel, lootOf, metalOf, tagsOf } = await src('lineLoot.ts');
const { comeIn, crescentAt, throwFrom, OUT_MS, WAKE_MS } = await src('lineFlight.ts');
const { lineGroups, planWinPhrase } = await src('winPhrase.ts');
const { PIXEL_GLYPHS } = await src('pixelGlyphs.ts');
const { default: config } = await src('config.ts');

const problems = new Map();
const fail = (what, where) => problems.set(what, [...(problems.get(what) ?? []), where]);
const sheet = new Set(Object.keys(JSON.parse(readFileSync(here('static/assets/sprites/lootKnight/fx/line/line_cut.json'), 'utf8')).frames));
const asked = new Set();
const drawn = (name, where) => {
	asked.add(name);
	if (!sheet.has(`lkCut${name}`)) fail('a drawing is not on the sheet', `lkCut${name} (${where})`);
};

const constants = readFileSync(here('src/game/constants.ts'), 'utf8');
const constant = (name) => Number(constants.match(new RegExp(`export const ${name} = ([\\d.]+);`))?.[1]);
if (CELL.w !== constant('SYMBOL_WIDTH') || CELL.h !== constant('SYMBOL_HEIGHT') || DOT !== constant('BOARD_ART_DOT')) fail('the cell or the dot is not the board\'s', 'constants.ts');

/** an amount's figures, board units (pixelText.ts dotsWide) */
const textWidth = (amount) => {
	const text = `$${(amount / 100).toLocaleString('en-US', { minimumFractionDigits: 2 })}`;
	return [...text].reduce((sum, letter) => sum + PIXEL_GLYPHS[letter].split('/')[0].length + 1, -1) * DOT;
};

let wall = 1000;
globalThis.performance = { now: () => wall };

const paylines = Object.entries(config.paylines);
for (const [name, rows] of paylines) {
	for (let i = 1; i < rows.length; i++) if (Math.abs(rows[i] - rows[i - 1]) > 1) fail('a payline jumps more than a row', `line ${name}`);
}

/** a board's wins as WinLines.svelte builds them */
const play = (wins, { turbo = false, quiet = false, thrown = false, capped = false }, where) => {
	const { order, cells } = lineGroups(wins);
	const plan = planWinPhrase({ cells, turbo, strikeMs: thrown ? 500 : undefined });
	const lines = wins.map((win) => {
		const group = order.indexOf(win.symbol);
		const points = win.positions.map((p) => ({ x: (p.reel + 0.5) * CELL.w, y: (p.row - 0.5) * CELL.h }));
		const line = { ...win, group, points, hits: plan.groups[group].hits.slice(0, points.length), stamp: plan.groups[group].stamp };
		return { ...line, way: thrown && group === 0 ? throwFrom({ x: 1380, y: 610 }, line, plan.cut, CELL.h) : comeIn(line) };
	});
	const total = wins.reduce((sum, win) => sum + win.win, 0);
	const tags = capped ? [cappedTag(total, plan.end, textWidth)] : tagsOf(lines, textWidth);
	const cuts = cutsOf(lines);
	const loot = lootOf(lines, tags, { beat: plan.beat, quiet });

	// ── the plates ──
	const size = capped ? 2 : 1;
	if (tags.reduce((sum, tag) => sum + tag.amount, 0) !== total) fail('the plates do not add up to the win', where);
	if (lines.length >= MANY_LINES && tags.length > order.length) fail('more than one plate a symbol on a crowded board', where);
	for (const tag of tags) {
		if (tag.x - size * tag.half < -DOT || tag.x + size * tag.half > CELL.w * CELL.reels + DOT) fail('a plate hangs over the side of the board', `${where}: ${tag.x} ± ${tag.half}`);
		if (!capped && Math.abs((tag.y - DOT / 2) / CELL.h - Math.round((tag.y - DOT / 2) / CELL.h)) > 1e-6) fail('a plate is not on a seam', `${where}: ${tag.y}`);
		if (textWidth(tag.amount) + (TAG.text + 1) * DOT > 2 * tag.half) fail('a plate is too short for its figures', `${where}: ${tag.amount}`);
		for (const other of tags) if (other !== tag && Math.abs(other.y - tag.y) < TAG.h * DOT && Math.abs(other.x - tag.x) < other.half + tag.half) fail('two plates lie on one another', where);
		for (const end of ['l', 'm', 'r']) drawn(`T${tag.metal}${end}`, where);
	}

	// ── the loot ──
	if (loot.length > (quiet ? MOST_LOOT / 3 : MOST_LOOT) + tags.length - 1) fail('too many pieces', `${where}: ${loot.length}`);
	for (const tag of tags) {
		const landings = loot.filter((piece) => piece.tag === tag).map((piece) => piece.at.at(-1));
		if (!landings.length) {
			fail('a plate gets no loot', where);
			continue;
		}
		if (Math.abs(Math.min(...landings) - tag.stamp) > 0.5) fail('the first coin is not down on the stamp', `${where}: ${(Math.min(...landings) - tag.stamp).toFixed(1)} ms`);
		if (Math.max(...landings) - tag.stamp > 0.375 * plan.beat + 0.5) fail('loot is late', `${where}: ${(Math.max(...landings) - tag.stamp).toFixed(0)} ms`);
		if (heapOf(tag, loot, tag.stamp - 1) !== 0) fail('there is a heap before anything has come down', where);
		const heap = heapOf(tag, loot, tag.stamp + plan.beat);
		if (heap < 1 || heap > 3) fail('no heap in the end', where);
		for (let n = 1; n <= heap; n++) drawn(`P${tag.metal}${n}`, where);
	}
	for (const piece of loot) {
		if (piece.at.some((at, i) => i && at <= piece.at[i - 1])) fail('a piece goes back in time', where);
		if (!capped && piece.stops.some((stop, i) => i && stop.x < piece.stops[i - 1].x - CELL.w)) fail('a piece leaps a whole cell back', where);
		for (let t = piece.at[0]; t < piece.at.at(-1); t += 1000 / 60) {
			const at = lootAt(piece, t);
			if (!at) fail('a piece is gone in mid-air', where);
			// (over the board there is room for half a cell: the frame and the top of the screen)
			else if (at.y < -1.05 * CELL.h) fail('a piece leaves the screen', `${where}: ${at.y.toFixed(0)}`);
			drawn(lootCel(piece, t), where);
		}
	}

	// ── the cuts ──
	const ways = new Set(lines.flatMap((line) => line.positions.slice(1).map((p, i) => `${line.group}:${line.positions[i].reel},${line.positions[i].row},${p.row}`)));
	if (cuts.length !== ways.size) fail('a stretch is cut twice or not at all', where);
	for (const tone of ['K', 'B']) {
		for (const cut of cuts) {
			if (cutCel(cut, cut.from + (cut.to - cut.from) * CLEAR * 0.9, tone)) fail('a cut is there before the crescent has left the symbol', where);
			for (let t = cut.from; t < cut.stamp + 1200; t += 8) {
				const cel = cutCel(cut, t, tone);
				if (cel) drawn(cel, where);
				else if (t > cut.from + (cut.to - cut.from) * CLEAR) fail('a cut goes out by itself', where);
			}
			if (cutCel(cut, cut.stamp + 1200, tone) !== `${cut.way}${cut.metal}h`) fail('a cut does not come to rest', where);
			const drain = cut.stamp + 1200;
			const gone = drain + drainMs(Math.max(...lines.map((line) => line.points.length - 1)));
			for (let t = drain; t < gone + 40; t += 8) {
				const cel = cutCel(cut, t, tone, drain);
				if (cel) drawn(cel, where);
			}
			if (cutCel(cut, gone + 1, tone, drain)) fail('a cut is still there when the line has drained', where);
		}
	}

	// ── the crescents, as they are drawn ──
	for (const line of lines) {
		for (let t = line.way.from; t < line.hits.at(-1) + OUT_MS; t += 1000 / 60) {
			for (let wake = 0; wake < 4; wake++) {
				const cel = crescentAt(line, t - wake * WAKE_MS, wake);
				if (cel) for (const tone of ['K', 'B']) drawn(`${tone}${cel.cel}`, where);
			}
		}
	}
	return { plates: tags.length, pieces: loot.length, cuts: cuts.length };
};

let boards = 0;
const on = (name, cells) => config.paylines[name].slice(0, cells).map((row, reel) => ({ reel, row: row + 1 }));
for (const turbo of [false, true]) {
	for (const thrown of [true, false]) {
		for (const quiet of [false, true]) {
			if (thrown && quiet) continue;
			const how = { turbo, thrown, quiet };
			const label = `${turbo ? 'turbo ' : ''}${quiet ? 'replay ' : ''}${thrown ? '' : 'nobody throwing '}`;
			// every line alone, each length, small and large amounts
			for (const [name] of paylines) for (const cells of [3, 4, 5]) for (const [symbol, win] of [['H1', 30], ['L2', 1000000]]) {
				play([{ symbol, win, positions: on(name, cells) }], how, `${label}line ${name}, ${cells} cells`);
				boards += 1;
			}
			// every two lines, of one symbol and of two
			for (const [a] of paylines) for (const [b] of paylines) if (+a < +b) for (const symbols of [['H2', 'H2'], ['L1', 'L4']]) {
				play([{ symbol: symbols[0], win: 250, positions: on(a, 5) }, { symbol: symbols[1], win: 123400, positions: on(b, 3) }], how, `${label}lines ${a} and ${b} ${symbols.join('/')}`);
				boards += 1;
			}
			// crowds: three to nineteen lines of one to five symbols
			for (let n = 3; n <= paylines.length; n++) for (let kinds = 1; kinds <= 5; kinds++) {
				const wins = paylines.slice(0, n).map(([name], i) => ({ symbol: ['H1', 'L1', 'H4', 'L3', 'L2'][i % kinds], win: 40 * (i + 1) ** 2, positions: on(name, 3 + ((i * kinds) % 3)) }));
				play(wins, how, `${label}${n} lines, ${kinds} symbols`);
				play(wins, { ...how, capped: true }, `${label}${n} lines, ${kinds} symbols, capped`);
				boards += 2;
			}
		}
	}
}
// ── nothing on the sheet that is never asked for (S: the blow on a cell; the plate's heaps and the metals are asked above) ──
const idle = [...sheet].map((name) => name.slice(5)).filter((name) => !asked.has(name) && !/^[KB]S[01]\d$/.test(name));
for (const metal of [0, 1, 2].map(metalOf)) if (!asked.has(metal + '0')) fail('a metal is never paid in', metal);

if (problems.size) {
	console.error(`FAIL: ${problems.size} kind(s) of problem in what the lines leave on the board`);
	for (const [what, where] of problems) console.error(`  - ${what}: ${where.length} times, first ${where.slice(0, 3).join(' | ')}`);
	process.exit(1);
}
console.log(`OK: ${boards} boards on ${paylines.length} paylines; ${asked.size} drawings asked for, all on the sheet${idle.length ? ` (${idle.length} never asked for: ${idle.slice(0, 8).join(' ')}${idle.length > 8 ? ' …' : ''})` : ''}`);
