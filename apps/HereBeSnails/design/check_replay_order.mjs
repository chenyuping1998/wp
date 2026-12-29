#!/usr/bin/env node
/**
 * Gate: a round that is resumed or replayed shows the same table as one played from its first event (self-check [171]).
 *
 * Property test over the real books in src/dev/devBooks.json (every scenario of every mode) with the code the game runs:
 * game/roundView.ts (the table) and game/bookOrder.ts (an event's place in the list being played).
 *
 *   1. for every cut k: fold([snapshot(k), ...events from k]) is the same table, after every single event, as fold(all);
 *   2. the table agrees with an independent reading of the book done here: the board, the six beasts, who owes a reward,
 *      the multiplier, the spin counter, the money;
 *   3. the reward promised over a fallen beast is the one it pays, in every list shape, and a paid SNAIL stays sealed;
 *   4. no handler uses a book index as a position in the list;
 *   5. a clearing's groups share out what the event says of a beast (game/volleyPlan.ts): their numbers add up to it, each
 *      takes the health on from where the one before left it, and a fall and every mark of a boss are played once, whether
 *      the groups land one after the other or together (turbo);
 *   6. what the groups say they pay is what goes into WIN: together never more than what is left under the cap;
 *   7. the card that closes a feature says what the round has come to, the number of the bar and of a replay.
 *
 *   node design/check_replay_order.mjs
 *   node design/check_replay_order.mjs --books file.jsonl   3 and 5 over other books: a line is [name, events]
 *   node design/check_replay_order.mjs --prove   breaks the code in several ways; every one has to be noticed
 */
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const SRC = { view: path.join(ROOT, 'src/game/roundView.ts'), order: path.join(ROOT, 'src/game/bookOrder.ts'), volley: path.join(ROOT, 'src/game/volleyPlan.ts') };
const HANDLERS = path.join(ROOT, 'src/game/handlers');
const handlers = readdirSync(HANDLERS).map((file) => [file, readFileSync(path.join(HANDLERS, file), 'utf8')]);
const devBooks = JSON.parse(readFileSync(path.join(ROOT, 'src/dev/devBooks.json'), 'utf8'));
const FULL = [60, 80, 100, 110, 200, 200];
const books = [...new Map(Object.entries(devBooks).filter(([key]) => key.includes('.')).map(([key, [book]]) => [key, book.state]))];
// made up: a HEAD COUNT that stands 100 below the cap when its LION pays 40 bets. No published book is that close
const cell = (name) => ({ name });
const heads = (hp) => FULL.map((full, slot) => ({ slot, hp: slot === 4 ? hp : full, maxHp: full }));
books.push(['made up.the LION reaches the cap', [
	{ type: 'freeSpinTrigger', totalFs: 1, feature: 'season', startMult: 6, perKill: 1 }, { type: 'beastSpawn', beasts: heads(200) }, { type: 'updateGlobalMult', globalMult: 6 },
	{ type: 'updateFreeSpin', amount: 1, total: 1 }, { type: 'reveal', gameType: 'freegame', board: Array.from({ length: 7 }, () => Array.from({ length: 5 }, () => cell('H1'))) },
	{ type: 'winInfo', totalWin: 2_499_900, wins: [{ symbol: 'H1', clusterSize: 10, meta: { globalMult: 6, winWithoutMult: 416_650 } }] }, { type: 'beastDamage', hits: [{ slot: 4, symbol: 'H1', damage: 100, hp: 100 }] },
	{ type: 'updateTumbleWin', amount: 2_499_900 }, { type: 'setWin', amount: 2_499_900 }, { type: 'setTotalWin', amount: 2_499_900 }, { type: 'bossPrize', slot: 4, prize: 400 },
	{ type: 'wincap', amount: 2_500_000 }, { type: 'setTotalWin', amount: 2_500_000 }, { type: 'freeSpinEnd', amount: 2_500_000 }, { type: 'finalWin', amount: 2_500_000 },
].map((event, index) => ({ index, ...event }))]);

// ── the book, read a second time by other means: a running state changed in place ────────────────────────────────────
const readIndependently = (events) => {
	const t = { board: null, hp: [...FULL], max: [...FULL], owes: [], mult: 1, start: 1, spin: 0, spins: 0, feature: 'none', raw: 0, win: 0, total: 0 };
	for (const e of events) {
		if (e.type === 'reveal') [t.board, t.win, t.raw] = [e.board.map((reel) => reel.map((cell) => cell.name)), 0, 0];
		if (e.type === 'beastSpawn') {
			if (e.beasts.length === 6) t.owes = [];
			for (const b of e.beasts) [t.hp[b.slot], t.max[b.slot]] = [b.hp, b.maxHp];
		}
		for (const hit of e.type === 'beastDamage' ? e.hits : e.type === 'strikeOut' ? [e] : []) {
			t.hp[hit.slot] -= Math.min(hit.damage, t.hp[hit.slot]);
			if (!t.hp[hit.slot] && hit.slot < 4) t.owes.push(hit.slot);
		}
		if (e.type === 'tumbleBoard') {
			for (const cell of e.explodingSymbols) t.board[cell.reel][cell.row] = null;
			t.board.forEach((reel, r) => t.board.splice(r, 1, e.newSymbols[r].map((cell) => cell.name).concat(reel.filter(Boolean))));
		}
		if (e.type === 'beastReward') {
			t.owes.splice(t.owes.indexOf(e.slot), 1);
			for (const cell of e.positions ?? []) t.board[cell.reel][cell.row] = e.toSymbol;
		}
		// the money comes from the wins themselves, not from updateTumbleWin
		t.win += e.type === 'winInfo' ? e.wins.reduce((sum, win) => sum + win.meta.winWithoutMult * win.meta.globalMult, 0) : e.type === 'beastReward' ? (e.prize ?? 0) : e.type === 'bossPrize' ? e.prize : 0;
		if (e.type === 'winInfo') for (const win of e.wins) t.raw += win.meta.winWithoutMult;
		if (e.type === 'updateGlobalMult') t.mult = e.globalMult;
		if (e.type === 'updateFreeSpin') [t.spin, t.spins] = [e.amount, e.total];
		if (e.type === 'freeSpinRetrigger') t.spins += e.added;
		if (e.type === 'freeSpinTrigger') Object.assign(t, { feature: e.feature, mult: e.startMult, start: e.startMult, raw: 0, spin: 0, spins: e.totalFs, hp: [...FULL], max: [...FULL], owes: [] });
		if (e.type === 'setTotalWin') [t.total, t.win, t.raw] = [e.amount, 0, 0];
		if (e.type === 'freeSpinEnd') Object.assign(t, { board: null, hp: [...FULL], max: [...FULL], mult: 1, start: 1, raw: 0, spin: 0, spins: 0, feature: 'none' });
	}
	return t;
};
const CAP = JSON.parse(readFileSync(path.join(ROOT, 'src/game/config.ts'), 'utf8').match(/export default\s*(\{[\s\S]*\})\s*(?:as const)?\s*;/)[1]).betModes.base.max_win * 100;
/** the money of a table is settled only after these: between winInfo and updateTumbleWin the book is ahead of the screen */
const MONEY_AT = new Set(['updateTumbleWin', 'bossPrize', 'setWin', 'setTotalWin', 'freeSpinEnd', 'finalWin']);
const compare = (view, t, type) => {
	const wrong = [];
	const same = (what, have, want) => JSON.stringify(have) !== JSON.stringify(want) && wrong.push(`${what} is ${JSON.stringify(have)}, the book says ${JSON.stringify(want)}`);
	same('board', view.board?.map((reel) => reel.map((cell) => cell.name)) ?? null, t.board);
	same('health', view.beasts.map((beast) => [beast.hp, beast.maxHp]), t.hp.map((hp, slot) => [hp, t.max[slot]]));
	same('boss damage', view.bossDamage, [t.max[4] - t.hp[4], t.max[5] - t.hp[5]]);
	same('rewards still owed', view.pendingRewards, t.owes);
	same('sum before the multiplier', view.raw, t.raw);
	same("feature's first multiplier", view.start, t.start);
	same('multiplier', view.mult, t.mult);
	same('spin', [view.feature, view.spin, view.spins], [t.feature, t.spin, t.spins]);
	if (MONEY_AT.has(type)) same('money', view.total + view.tumble, Math.min(CAP, t.total + t.win));
	return wrong;
};

const { feature: RULES } = JSON.parse(readFileSync(path.join(ROOT, 'src/game/config.ts'), 'utf8').match(/export default\s*(\{[\s\S]*\})\s*(?:as const)?\s*;/)[1]);
const FEARS = ['L2', 'L1', 'M2', 'M1', 'H1', 'H2'];
/** the blows of one clearing against its event */
const playVolley = ({ planBlows, oneBlow }, wins, hits, before) => {
	const wrong = [];
	const groups = [...wins].sort((a, b) => FEARS.indexOf(a.symbol) - FEARS.indexOf(b.symbol));
	const plan = planBlows(groups, hits, before, { perCell: RULES.damagePerSymbol, stages: RULES.bossStages });
	for (const slot of new Set(groups.map(({ symbol }) => FEARS.indexOf(symbol)))) {
		const mine = plan.filter((_, n) => groups[n].symbol === FEARS[slot]);
		const hit = hits.find((other) => other.slot === slot);
		if (!hit) {
			if (mine.some((blow) => blow)) wrong.push(`slot ${slot} is hit, the book says nothing of it`);
			continue;
		}
		if (mine.some((blow) => !blow)) {
			wrong.push(`slot ${slot}: a group of its symbol does nothing to it`);
			continue;
		}
		for (const [how, blows] of [['one by one', mine], ['together', [mine.reduce(oneBlow)]]]) {
			const { hp: start, maxHp } = before[slot];
			const say = (text) => wrong.push(`slot ${slot}, ${blows.length} blow(s) ${how}: ${text}`);
			const sum = blows.reduce((all, { damage }) => all + damage, 0);
			if (sum !== hit.damage) say(`the numbers come to ${sum}, the event takes ${hit.damage}`);
			if (how === 'one by one' && blows.some((blow, i) => blow.damage !== groups.filter(({ symbol }) => symbol === FEARS[slot])[i].clusterSize * RULES.damagePerSymbol)) say('a group does not show its own cells');
			let hp = start;
			for (const blow of blows) {
				if (blow.from !== hp) say(`a blow lands on ${blow.from} health, ${hp} is left`);
				hp = Math.max(0, hp - blow.damage);
				if (blow.hp !== hp) say(`a blow leaves ${blow.hp} health, it is ${hp}`);
			}
			if (hp !== hit.hp) say(`it ends on ${hp} health, the event says ${hit.hp}`);
			const falls = blows.filter((blow) => blow.falls).length;
			if (falls !== (slot < 4 && !hit.hp ? 1 : 0)) say(`it falls ${falls} times`);
			if (falls && !blows.at(-1).falls) say('it falls before the last group has landed');
			// the marks in between may be passed two at a time: what is played is the highest of a blow
			const passed = (left) => RULES.bossStages.filter((stage) => maxHp - left >= stage.damage).length;
			const marks = blows.map((blow) => blow.mark).filter(Boolean);
			const want = slot < 4 ? [] : blows.filter((blow) => passed(blow.hp) > passed(blow.from)).map((blow) => passed(blow.hp));
			if (JSON.stringify(marks) !== JSON.stringify(want)) say(`it comes past the marks ${marks}, not ${want}`);
		}
	}
	return wrong;
};
/** every clearing of a book, against the table it starts from */
const playVolleys = (volley, { applyEvent, emptyView, underCap }, name, events, count, say) => {
	let view = emptyView();
	events.forEach((e, i) => {
		if (e.type === 'winInfo') {
			const gold = view.feature === 'gold';
			const wins = e.wins.map((win) => (gold ? win.meta.winWithoutMult : (win.win ?? win.meta.winWithoutMult * win.meta.globalMult)));
			const says = underCap(wins, CAP - (gold ? view.raw : view.total + view.tumble));
			const told = says.reduce((sum, amount) => sum + amount, 0);
			if (says.some((amount) => amount < 0 || amount > CAP)) say(`${name}: ${e.type} (${e.index}) a group says it pays ${Math.max(...says)}`);
			if (told < wins.reduce((sum, amount) => sum + amount, 0)) count.capped++;
			if (!gold && events[i + 1]?.type !== 'winInfo') {
				const paid = events.slice(i + 1).find((other) => other.type === 'updateTumbleWin').amount;
				if (view.tumble + told !== paid) say(`${name}: ${e.type} (${e.index}) the groups say ${told}, WIN takes ${paid - view.tumble}`);
			}
		}
		if (e.type === 'freeSpinEnd') {
			const final = events.at(-1).amount;
			if (view.total !== final) say(`${name}: the feature closes on ${view.total}, the round pays ${final}`);
		}
		const wins = events[i - 1]?.wins;
		if (e.type === 'beastDamage' && wins) {
			count.volleys++;
			if (new Set(wins.map(({ symbol }) => symbol)).size < wins.length) count.shared++;
			playVolley(volley, wins, e.hits, view.beasts).forEach((wrong) => say(`${name}: ${e.type} (${e.index}) ${wrong}`));
		}
		view = applyEvent(view, e);
	});
};
/** the handler draws what the plan says, and not the event */
const handlerPlaysThePlan = (source) => {
	const code = source.replace(/\/\*[\s\S]*?\*\//g, '');
	const at = code.indexOf('const land = ');
	const land = code.slice(at, code.indexOf('\n};', at));
	return at < 0 || /\bhits?\b(?!')/.test(land.replace(/'[^']*'/g, "''")) || !land.includes('if (blow.mark) passMark(slot, blow.mark);') || !land.includes('else if (blow.falls) now.falls.push(fall(') ? ['handlers/beasts.ts: a group that lands does not go by its own blow (game/volleyPlan.ts)'] : [];
};

const run = async (files) => {
	const { applyEvent, emptyView, foldEvents, underCap, CAP_AMOUNT } = await import(files.view);
	const { promisedReward, positionOf } = await import(files.order);
	const volley = await import(files.volley);
	const problems = [];
	const count = { books: 0, cuts: 0, tables: 0, rewards: 0, volleys: 0, shared: 0, capped: 0 };
	const say = (text) => problems.length < 400 && problems.push(text);
	if (CAP_AMOUNT !== CAP) say(`CAP_AMOUNT is ${CAP_AMOUNT}, the maths config says ${CAP}`);
	for (const [name, events] of books) {
		count.books++;
		const straight = [emptyView()];
		for (const e of events) straight.push(applyEvent(straight.at(-1), e));
		events.forEach((e, i) => compare(straight[i + 1], readIndependently(events.slice(0, i + 1)), e.type).forEach((wrong) => say(`${name}: after ${i} ${e.type} the ${wrong}`)));
		if (straight.at(-1).total !== events.at(-1).amount) say(`${name}: ends on ${straight.at(-1).total}, the book pays ${events.at(-1).amount}`);
		playVolleys(volley, { applyEvent, emptyView, underCap }, name, events, count, say);
		for (let k = 0; k <= events.length; k++) {
			count.cuts++;
			const list = [{ index: 0, type: 'createBonusSnapshot', view: foldEvents(events.slice(0, k)) }, ...events.slice(k)];
			let view = emptyView();
			list.forEach((e, at) => {
				const { feature } = view;
				view = applyEvent(view, e);
				count.tables++;
				if (JSON.stringify(view) !== JSON.stringify(straight[k + at])) say(`${name}: resumed at ${k}, after ${e.type} (${e.index}) the table is not the one of the straight round`);
				if (at && positionOf(list, e) !== at) say(`${name}: resumed at ${k}, ${e.type} (${e.index}) is found at ${positionOf(list, e)}, not at ${at}`);
				const down = e.type === 'strikeOut' ? [e.slot] : e.type === 'beastDamage' ? e.hits.filter((hit) => !hit.hp && hit.slot < 4).map((hit) => hit.slot) : [];
				for (const slot of down) {
					count.rewards++;
					const next = list.slice(at + 1).find((other) => other.type === 'beastReward' && other.slot === slot);
					const want = slot === 3 && feature === 'none' ? 'sealed' : next.reward;
					const have = promisedReward(list, e, slot, feature).reward;
					if (have !== want) say(`${name}: resumed at ${k}, slot ${slot} goes down at ${e.index} and promises ${have}; it pays ${want}`);
				}
			});
		}
	}
	return { problems, count };
};
// two groups that nobody has in the books: the first one is enough already, for a small beast and for a boss
books.push(['made up.the first of two groups is enough', [
	{ type: 'beastSpawn', beasts: heads(120) }, { type: 'winInfo', totalWin: 0, wins: [['L2', 7], ['L2', 5], ['H1', 12], ['H1', 5]].map(([symbol, clusterSize]) => ({ symbol, clusterSize, win: 0, positions: [], meta: { globalMult: 1, winWithoutMult: 0 } })) },
	{ type: 'beastDamage', hits: [{ slot: 0, symbol: 'L2', damage: 120, hp: 0 }, { slot: 4, symbol: 'H1', damage: 170, hp: 0 }] }, { type: 'updateTumbleWin', amount: 0 }, { type: 'beastReward', slot: 0, reward: 'prize', prize: 0 }, { type: 'setTotalWin', amount: 0 }, { type: 'finalWin', amount: 0 },
].map((event, index) => ({ index, ...event }))]);
/** the numbers of 6 and 7 are the ones that are drawn */
const drawsTheMoney = ({ 'board.ts': board, 'features.ts': features }) => [
	...(/const amounts = underCap\(wins\.map\(\(win\) => \(gold \? win\.meta\.winWithoutMult : win\.win\)\), CAP_AMOUNT - \(gold \? before\.raw : before\.total \+ before\.tumble\)\);/.test(board) && /amount: amounts\[n\],/.test(board) ? [] : ['handlers/board.ts: a group says what it pays without looking at the cap']),
	...(/if \(stateGame\.view\.feature === 'gold'\) await multiplyPage\(null\);/.test(board) && /await wait\(GILT\.slam\);\s*if \(amount === null\) return;/.test(features) ? [] : ['a gilded page that reaches the cap writes down a product that is none']),
	...(/type: 'featureTotalCount',\s*amount: before\.total,/.test(features) && features.includes("noteShown('outro', before.total);") ? [] : ['handlers/features.ts: the card that closes a feature does not say what the bar says']),
];
const badIndex = (file, source) =>
	source.split('\n').flatMap((line, i) => (/bookEvents\s*\[[^\]]*\bindex\b|bookEvents\.slice\([^)]*\bindex\b/.test(line) ? [`${file}:${i + 1} uses a book index as a list position: ${line.trim()}`] : []));

if (process.argv.includes('--prove')) {
	const view = readFileSync(SRC.view, 'utf8');
	const order = readFileSync(SRC.order, 'utf8');
	const volley = readFileSync(SRC.volley, 'utf8');
	const swap = (source, from, to) => {
		if (!source.includes(from)) throw new Error(`mutation target not found: ${from}`);
		return source.replace(from, to);
	};
	const mutations = [
		['new symbols enter under the old ones', swap(view, "[...event.newSymbols[r].map((cell: Cell) => ({ ...cell })), ...reel.filter((_, row) => !gone.has(`${r},${row}`))]", "[...reel.filter((_, row) => !gone.has(`${r},${row}`)), ...event.newSymbols[r].map((cell: Cell) => ({ ...cell }))]"), order],
		['a new free spin heals the beasts', swap(view, "return { ...view, spin: event.amount, spins: event.total };", "return { ...withBeasts(view, healthy()), spin: event.amount, spins: event.total };"), order],
		['the spin counter is one ahead', swap(view, 'spin: event.amount,', 'spin: event.amount + 1,'), order],
		['a boss is paid but not added', swap(view, "return { ...view, tumble: Math.min(view.tumble + event.prize, CAP_AMOUNT - view.total) };", 'return view;'), order],
		['a boss prize goes over the cap', swap(view, 'Math.min(view.tumble + event.prize, CAP_AMOUNT - view.total)', 'view.tumble + event.prize'), order],
		['a beast that was struck out owes nothing', swap(view, "return hurt(view, [{ slot: event.slot, hp: 0 }]);", 'return view;'), order],
		['a boss owes a reward', swap(view, 'hit.hp === 0 && hit.slot < BOSS', 'hit.hp === 0'), order],
		['WILDs of a reward do not reach the board', swap(view, "if (board) board[reel][row] = event.toSymbol === 'W'", "if (board && event.toSymbol !== 'W') board[reel][row] = event.toSymbol === 'W'"), order],
		['a page keeps the sum of the one before', swap(view, 'gameType: event.gameType, raw: 0,', 'gameType: event.gameType,').replace('total: event.amount, raw: 0,', 'total: event.amount,'), order],
		['the multiplier stays after the feature', swap(view, 'return { ...emptyView(), total: view.total, capped: view.capped };', 'return { ...emptyView(), mult: view.mult, total: view.total, capped: view.capped };'), order],
		['index used as a position (an old bug)', view, swap(order, 'bookEvents.findIndex((other) => other.index === event.index && other.type === event.type)', 'event.index')],
		['the SNAIL gives its feature away', view, swap(order, "if (slot === 3 && feature === 'none') return { reward: 'sealed' };", '').replace("next.reward === 'season' || next.reward === 'gold'", 'false')],
		["another beast's reward is promised", view, swap(order, ' && (other as unknown as Reward).slot === slot', '')],
		// what the game did: every group had the whole event to itself
		['every group takes what the event takes', view, order, swap(volley, 'const damage = last ? hit.damage - told : group.clusterSize * perCell;', 'const damage = hit.damage;')],
		['every group brings the beast down', view, order, swap(volley, 'falls: !boss && last && hp === 0', 'falls: !boss && hit.hp === 0')],
		['every group brings a boss past the mark', view, order, swap(swap(volley, 'const from = Math.max(0, start - told);', 'const from = start;'), 'const hp = last ? hit.hp : Math.max(0, from - damage);', 'const hp = hit.hp;')],
		['the health jumps back for the second group', view, order, swap(volley, 'const from = Math.max(0, start - told);', 'const from = start;')],
		['in turbo a group of two is lost', view, order, swap(volley, 'damage: first.damage + next.damage', 'damage: next.damage')],
		['a group pays more than what is left under the cap', swap(view, 'Math.min(amount, room - amounts', 'Math.min(amount, room + 0 * amounts'), order],
		['a group after the cap says what it would have paid', swap(view, 'Math.max(0, Math.min(amount, ', 'Math.max(0, Math.max(amount, '), order],
		['in turbo a mark is lost', view, order, swap(volley, 'mark: next.mark ?? first.mark', 'mark: next.mark')],
	];
	let missed = 0;
	for (const [name, v, o, b = volley] of mutations) {
		const dir = mkdtempSync(path.join(tmpdir(), 'table-mut-'));
		writeFileSync(path.join(dir, 'view.ts'), v);
		writeFileSync(path.join(dir, 'order.ts'), o);
		writeFileSync(path.join(dir, 'volley.ts'), b);
		let problems;
		try {
			({ problems } = await run({ view: path.join(dir, 'view.ts'), order: path.join(dir, 'order.ts'), volley: path.join(dir, 'volley.ts') }));
		} catch (error) {
			problems = [`it throws: ${error.message}`];
		}
		rmSync(dir, { recursive: true, force: true });
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems.length} problem(s)${problems.length ? `, first: ${problems[0].slice(0, 170)}` : ''}`);
		if (!problems.length) missed++;
	}
	const line = badIndex('proof', 'const reveal = bookEvents[bookEvent.index - 1];');
	console.log(`${line.length ? 'noticed' : 'MISSED '}  a handler that indexes by bookEvent.index`);
	const beasts = Object.fromEntries(handlers)['beasts.ts'];
	const whole = handlerPlaysThePlan(swap(beasts, "noteShown('hit', blow.damage);\n\tsound(HIT_CUES", "noteShown('hit', hit.damage);\n\tsound(HIT_CUES"));
	console.log(`${whole.length ? 'noticed' : 'MISSED '}  a group that is drawn with the number of the event`);
	const by = Object.fromEntries(handlers);
	for (const [name, file, from, to] of [
		['the slips say what the maths says of a group', 'board.ts', 'amount: amounts[n],', 'amount: win.win,'],
		['a capped page is multiplied out', 'board.ts', 'await multiplyPage(null);', 'await multiplyPage(bookEvent.amount - stateGame.view.total);'],
		['the card says what the feature alone has won', 'features.ts', 'amount: before.total,', 'amount: bookEvent.amount,'],
	]) {
		const wrong = drawsTheMoney({ ...by, [file]: swap(by[file], from, to) });
		console.log(`${wrong.length ? 'noticed' : 'MISSED '}  ${name}: ${wrong[0] ?? '-'}`);
		if (!wrong.length) missed++;
	}
	process.exit(missed || !line.length || !whole.length ? 1 : 0);
}

const pool = process.argv[process.argv.indexOf('--books') + 1];
if (process.argv.includes('--books')) {
	const { createInterface } = await import('node:readline');
	const { createReadStream } = await import('node:fs');
	const [table, volley] = [await import(SRC.view), await import(SRC.volley)];
	const [problems, count, seen] = [[], { volleys: 0, shared: 0, capped: 0 }, { books: 0 }];
	for await (const line of createInterface({ input: pool === '-' ? process.stdin : createReadStream(pool) })) {
		const [name, events] = JSON.parse(line);
		seen.books++;
		playVolleys(volley, table, name, events, count, (text) => problems.length < 400 && problems.push(text));
	}
	problems.slice(0, 12).forEach((problem) => console.error('  ' + problem));
	console.log(`${problems.length ? 'WRONG' : 'OK'}: ${seen.books} books, ${count.volleys} clearings that hit a beast, ${count.shared} of them with two groups or more of one symbol, ${count.capped} clearings go over the cap: ${problems.length} problem(s)`);
	process.exit(problems.length || !seen.books ? 1 : 0);
}

const { problems, count } = await run(SRC);
problems.unshift(...handlers.flatMap(([file, source]) => badIndex(file, source)), ...handlerPlaysThePlan(Object.fromEntries(handlers)['beasts.ts']), ...drawsTheMoney(Object.fromEntries(handlers)));
if (problems.length) {
	console.error(`check_replay_order: ${problems.length} problem(s)`);
	for (const problem of problems.slice(0, 12)) console.error('  ' + problem);
	process.exit(1);
}
console.log(`OK: ${count.books} real books, cut at all ${count.cuts} places: ${count.tables} tables and ${count.rewards} promised rewards are those of the straight round; ${count.shared} of ${count.volleys} clearings throw two groups or more at one beast, which takes them one by one; ${count.capped} go over the cap and say no more than it`);
