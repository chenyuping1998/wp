#!/usr/bin/env node
/**
 * Gate on the show's clock (src/game/timing/*.ts, src/game/handlers/{board,lake,features}.ts):
 *
 *   1. every suspense beat keeps at least 0.6x of its normal length in turbo and in super turbo (house rule A7), and no
 *      column of any beat is longer than the one before it;
 *      The same for a hand that is asked often (OFTEN): every beat of it keeps 0.6x of a first normal one;
 *   2. when the lake moves, nothing up to the landing of the last new symbol knows what they are: not a wait, a picture or a
 *      sound. When each of them falls goes by the number of holes alone, the last one falls last, and the view is asked for the
 *      first time after it. A mode's shorter beats go by the number of hands and nothing else;
 *   3. a reel that is waited for is waited for by what has landed before it, and just as long whatever it brings: for two
 *      scatters, and the last one when the five before it are open and it is not. Until it has landed nothing asks what comes.
 *      In a mode whose every round opens all six reels it is never waited for: there is nothing to be in doubt about;
 *   4. a chain gets faster by the number of the clearing alone;
 *   5. a creature is counted by its length: no wait knows the numbers. The blow falls at the same place of every step, and
 *      inside the shortest one;
 *   6. the cover never stays longer than FULL over the screen;
 *   7. a finished WIN is read: whatever comes after it, the end of the round, the next free spin or a feature, waits for it;
 *   8. a stool turns into a part of a cabinet in this order, in all three columns, whether a part has come for the gap or one has simply landed
 *      beside it: its tag goes, it is a section with a number, the dowel with its × comes out. Looked at frame by frame: none shows 0.2×
 *      next to a ×, and the numbers stand by themselves for two of them at the least;
 *   9. on an upright page the neighbour has put her board down before the first free spin begins, and nothing waits for her;
 *  10. a door that hangs wrongly is put in right: it is shut in every frame until its section stands, drops only then (one that has come up between two stools: when
 *      the three are level), and hangs as it does for good
 *      before the show goes on after a part in the gap. Nothing waits for it.
 *
 *   node design/check_show_timing.mjs [--report] [--prove]
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const TABLES = ['board', 'lake', 'features'];
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const strip = (code) => code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|\s)\/\/.*$/gm, '');
const MIN = 0.6;
/** s */
const FULL = 0.12;
const isBeat = (value) => Array.isArray(value) && value.length === 3 && value.every((n) => typeof n === 'number');
/** the text from `from` to the first `to` after it */
const part = (code, from, to) => {
	const at = code.indexOf(from);
	const end = code.indexOf(to, at);
	if (at < 0 || end < 0) throw new Error(`"${from}" ... "${to}" is not where it was: this check has to follow it`);
	return code.slice(at, end);
};

/** every deal of the dev books, with the table before it */
const { applyEvent, emptyView } = await import(path.join(ROOT, 'src/game/roundView.ts'));
const deals = Object.entries(JSON.parse(read('src/dev/devBooks.json'))).filter(([name]) => name.includes('.')).flatMap(([name, books]) => books.flatMap(({ state }) => {
	let view = emptyView();
	return state.flatMap((event) => {
		const before = view;
		view = applyEvent(view, event);
		return event.type === 'reveal' ? [{ name, before, event, view }] : [];
	});
}));
/** the key of the mode a scenario of the dev books belongs to, as the game has it */
const modeOf = (name) => name.split('.')[0].toUpperCase();
/** the same deal, bringing `value` in the last reel */
const bringing = ({ name, before, event, view }, value) => {
	const lake = [...event.lake.slice(0, -1), value];
	return { stateGame: { before, view: { ...view, lake }, mode: modeOf(name) }, bookEvent: { ...event, lake, board: [...event.board.slice(0, -1), event.board.at(-1).map((cell, row) => (row === 0 && value ? { name: 'B', value } : { ...cell, name: 'L1' }))] } };
};

/** the deals of the dev books in which a feature is open; one that was bought is no surprise, and nothing is waited for */
const reveals = Object.entries(JSON.parse(read('src/dev/devBooks.json'))).filter(([name]) => /^(base|tipoff|twologs)\./.test(name)).flatMap(([name, books]) => books.flatMap(({ state }) => state.filter(({ type, gameType }) => type === 'reveal' && gameType === 'basegame').map((event) => ({ name, ...event }))));

const check = async ({ timing, lake, board, features, rest, actor, start, row, show, wall }) => {
	const dir = mkdtempSync(path.join(tmpdir(), 'lake-time-'));
	const tables = {};
	for (const [name, code] of Object.entries(timing)) {
		writeFileSync(path.join(dir, `${name}.ts`), code);
		Object.assign(tables, await import(path.join(dir, `${name}.ts`)));
	}
	rmSync(dir, { recursive: true, force: true });
	const problems = [];
	const want = (ok, what) => ok || problems.push(what);

	// 1
	const suspense = { ...tables.BOARD_SUSPENSE, ...tables.LAKE_SUSPENSE };
	for (const [name, beat] of Object.entries(suspense))
		for (const tier of [1, 2]) want(beat[tier] >= beat[0] * MIN - 1e-9, `${name}: ${beat[tier]} s in ${tier === 1 ? 'turbo' : 'super turbo'} is ${(beat[tier] / beat[0]).toFixed(2)}x of ${beat[0]} s, under ${MIN}x`);
	for (const [group, beats] of Object.entries(tables))
		for (const [name, beat] of isBeat(beats) ? [['', beats]] : Object.entries(beats)) want(!isBeat(beat) || (beat[1] <= beat[0] && beat[2] <= beat[1]), `${group}.${name}: a faster column takes longer (${isBeat(beat) ? beat.join(' / ') : ''})`);

	// ... from the second hand on
	want(tables.OFTEN_MODES.join() === 'TWOLOGS', `asked often: ${tables.OFTEN_MODES.join()}; every round of TWOLOGS alone looks into a gap`);
	for (const name of ['hold', 'empty', 'last'])
		for (const tier of [0, 1, 2]) {
			const beat = tables.GAP[name];
			const often = beat[tier] * tables.askedOften(2, tier);
			want(often >= beat[0] * MIN - 1e-9, `the lake, GAP.${name}: ${often.toFixed(3)} s from the second hand on is under ${MIN}x of ${beat[0]} s (column ${tier})`);
		}
	want(tables.askedOften(1, 0) === 1 && tables.askedOften(1, 1) === 1, 'the first hand is shorter already');
	want(/\n\tstateGame\.hand = OFTEN_MODES\.includes\(stateGame\.mode\) && stateBetDerived\.hasAutoBetCounter\(\) \? \(stateGame\.mode === last \? stateGame\.hand : 0\) \+ 1 : 0;\n[\s\S]*?await playBookEvents\(/.test(strip(start)), 'the hands in a row are counted by something else than the mode and whether it plays by itself');
	want(/^export const askedOften = \(hand: number, tier: Tier\) =>/m.test(timing.lake), 'askedOften is told more than the number of the hand');

	// 2: from the first beat of the move to the landing
	const stir = part(strip(lake), 'lakeStir: async', 'jamBurst: async');
	const blind = part(stir, 'lakeStir: async', 'const came = ');
	for (const line of blind.split('\n')) {
		const names = [...line.matchAll(/bookEvent\.(\w+)|\bview\.(\w+)/g)].map(([, a, b]) => a ?? b);
		const may = /await board\.refill\(reel, bookEvent\.newSymbols\[reel\], \{ beats: \(holes\) => fillWith\(reel, refillBeats\(holes, showTier\(\), often\)\), bounce: seconds\(GAP\.bounce\) \}\);/.test(line) ? ['newSymbols'] : /await board\.sink\(bookEvent\.explodingSymbols, seconds\(GAP\.sink\)\);/.test(line) ? ['explodingSymbols'] : /const \{ reels \} = bookEvent;/.test(line) ? [] : [];
		for (const name of names) want(may.includes(name), `the lake knows what comes before it has landed: ${line.trim()}`);
	}
	want(/beats: \(holes\) => fillWith\(reel, refillBeats\(holes, showTier\(\), often\)\), /.test(blind), 'when the new symbols fall is not the number of the holes alone');
	want(/const often = askedOften\(stateGame\.hand, showTier\(\)\);/.test(blind), 'the shorter beats go by something else than the number of hands');
	want(/^export const refillBeats = \(holes: number, tier: Tier, often = 1\) =>/m.test(timing.lake), 'refillBeats is told more than the number of the holes');
	const filled = part(`${strip(lake)}\n};`, 'const fillWith = ', '\n};');
	want(/^const fillWith = \(reel: number, beats: ReturnType<typeof refillBeats>\) => \{/.test(filled) && !/bookEvent|stateGame|view|lake\b/.test(filled), 'what leans over while the reel fills knows more than when the cells fall');
	for (const tier of [0, 1, 2])
		for (const holes of [1, 2, 3, 4]) {
			const line = tables.refillBeats(holes, tier);
			const last = line.at(-1);
			want(line.length === holes, `${line.length} beats for ${holes} holes`);
			want(line.slice(0, -1).every(({ at, fall }) => at + fall <= last.at + last.fall && fall <= last.fall && at < last.at), `with ${holes} holes the last cell is not the last one to land (column ${tier})`);
			// the hole over the last but one can be looked at for a moment
			const before = line.at(-2);
			const later = before ? last.at + last.fall - before.at - before.fall : 1;
			want(later >= 0.15, `the last of ${holes} cells lands ${later.toFixed(2)} s after the one before it (column ${tier})`);
		}
	want((stir.match(/newSymbols/g) ?? []).length === 1, 'the new symbols are looked at more than once in a move of the lake');
	want(/const came = view\.lake\[reel\] > 0;/.test(stir), 'whether something came is not read off the lake after the landing');

	// 3
	const tease = part(strip(board), 'export const teaseHolds = ', '\n};');
	want(/^export const teaseHolds = \(anticipation: readonly number\[\]\) => \{/.test(tease) && !/bookEvent|board|stateGame|view/.test(tease), 'how long a reel is waited for goes by something else than the reels that are waited for');
	for (const { name, board: reels, anticipation } of reveals) {
		let [down, step] = [0, 0];
		const right = reels.map((reel) => {
			const now = down >= 2 ? ++step : 0;
			down += reel.filter((symbol) => symbol.name === 'S').length;
			return now;
		});
		want(right.join() === anticipation.join(), `${name}: the book waits for reels ${anticipation.join()}, two scatters are down for ${right.join()}`);
	}

	// ... the last reel. What the deal asks is taken out of the handler and run, with nothing and with something in that reel
	const deal = part(strip(board), 'reveal: async', 'winInfo: async');
	const asks = deal.match(/const waits = (lastReelWaits\(.*\).*);/)?.[1];
	const holds = strip(board).match(/export const lastHeld = \(held: readonly number\[\], waits: boolean\) => (.*);/)?.[1];
	want(asks && holds, 'whether the last reel is waited for is not asked of lastReelWaits() and lastHeld() any more');
	const count = { waited: 0, came: 0, nothing: 0, sure: 0 };
	want(tables.SURE_MODES.join() === 'ENDTOEND', `never in doubt: ${tables.SURE_MODES.join()}; the maths fills all six reels in every round of ENDTOEND alone`);
	want(/export const playBet = async[\s\S]*?\n\tstateGame\.mode = `\$\{stateBet\.activeBetModeKey \|\| 'BASE'\}`\.toUpperCase\(\);[\s\S]*?await playBookEvents\(/.test(strip(start)), 'the mode is not taken down where a round begins, before its first event');
	if (asks && holds) {
		const waitsFor = ({ bookEvent, stateGame }) => new Function('lastReelWaits', 'bookEvent', 'stateGame', 'LAST', `return ${asks};`)(tables.lastReelWaits, bookEvent, stateGame, 5);
		for (const one of deals) {
			const { name, before, event } = one;
			const five = before.lake[5] === 0 && event.lake.slice(0, 5).every((n) => n > 0);
			const sure = tables.SURE_MODES.includes(modeOf(name));
			const should = five && !sure;
			for (const value of [0, 1, 9]) want(waitsFor(bringing(one, value)) === should, `${name}: with ${value} in the last reel it is ${should ? 'not ' : ''}waited for; ${event.lake.slice(0, 5).join(' ')} are up, before it ${before.lake[5]}`);
			if (sure && event.gameType === 'basegame') {
				count.sure += five;
				want(event.lake.every((n) => n > 0), `${name}: a mode that is never in doubt deals ${event.lake.join(' ')}`);
			}
			if (should) {
				count.waited++;
				count[event.lake[5] ? 'came' : 'nothing']++;
			}
		}
		want(count.sure, 'no deal of the dev books shows a mode that is never in doubt: too few to check');
		want(count.came && count.nothing, `the dev books have ${count.came} deals that wait for the last reel and get something, ${count.nothing} that get nothing: too few to check`);
		const heldFor = (held, tier) => new Function('held', 'waits', 'LAST', 'seconds', 'LAST_REEL', `return ${holds};`)(held, true, 5, (beat) => beat[tier], tables.LAST_REEL);
		for (const tier of [0, 1, 2]) {
			const own = tables.LAST_REEL.hold[tier];
			for (const [held, last] of [[[0, 0, 0, 0, 0, 0], own], [[0, 0, 0, 0, 2, 4], Math.max(4, 2 + own)], [[0, 0, 0, 0, 0, 0.5], Math.max(0.5, own)]]) want(heldFor(held, tier).join() === [...held.slice(0, 5), last].join(), `held for ${held}, the last reel is held for ${heldFor(held, tier)} when it is waited for`);
			// from the fifth reel's rest to the first cell of the last one: what has come up can be read, and a breath more
			const { inGap, inRow, inFall, inBounce } = tables.SPIN;
			const seen = own + inGap[tier] - 3 * inRow[tier] - inFall[tier] - inBounce[tier];
			const least = tables.RISE.up[tier] + tables.GAP.hold[tier];
			want(seen >= least - 1e-9, `the last reel falls ${seen.toFixed(2)} s after the fifth has landed: ${least.toFixed(2)} until it is up and a breath has gone by (column ${tier})`);
		}
	}
	want(/held: lastHeld\(teaseHolds\(anticipation\), waits\),/.test(deal), 'the deal does not ask teaseHolds() and lastHeld() how long it waits');
	const [unseen, seen] = deal.split('if (waits && reel === LAST) letGo(');
	want(seen, 'the wait for the last reel does not end when it has landed');
	want((deal.match(/bookEvent\.lake/g) ?? []).length === 1 && !/view\.lake/.test(unseen), 'before the last reel has landed the deal looks at what comes up over it');
	want(/if \(waits && reel === LAST - 1\) holdBreath\(anticipation\[LAST\] > 0\);/.test(unseen), 'the wait for the last reel begins with something else than the fifth one, or is told more');
	const breath = part(strip(board), 'const holdBreath = ', '\n};');
	want(/^const holdBreath = \(teased: boolean\) => \{/.test(breath) && !/bookEvent|stateGame|view|lake\b/.test(breath), 'the wait for the last reel looks or sounds by something else than the scatters');

	// 4
	want(/export const chainPace = \(clearing: number, tier: 0 \| 1 \| 2\)/.test(timing.board), 'chainPace is given more than the number of the clearing');

	// 5
	const pay = part(strip(lake), 'lakePay: async', '\n};');
	want(/await line\.wait\(next \* STRIKE\);/.test(pay) && /await line\.wait\(next \* \(stepFactor\(n\) - STRIKE - early\)\);/.test(pay) && /const next = seconds\(beat\);/.test(pay), 'a step of the count lasts by something else than its place');
	want(tables.STRIKE + tables.PAY_OVERLAP < tables.STEP_FACTOR[0], 'the blow falls after the shortest step is over');
	want(tables.STEP_FACTOR.every((factor, n) => !n || factor >= tables.STEP_FACTOR[n - 1]), 'a later step of the count is shorter than the one before it');
	for (const [call] of pay.matchAll(/(?:wait|waitSeconds)\([^;]*;/g)) want(!/value|amount|product|running/.test(call), `a wait of the count knows the numbers: ${call}`);

	// 6
	want(tables.FEATURE.hold[0] <= FULL, `the cover stays for ${tables.FEATURE.hold[0]} s, ${FULL} at the most`);

	// 7
	const total = part(strip(board), 'setTotalWin: async', '\n	},');
	want(/if \(paid && !banner\.seen\) holdFor\(/.test(total) && /if \(stateGame\.view\.feature !== 'none' && !banner\.seen\) await rested\(\);/.test(total), 'a finished WIN is not held, or the next free spin does not wait for it');
	const trigger = part(strip(features), 'freeSpinTrigger: async', '\n	},');
	want(trigger.includes('await held();') && trigger.indexOf('await held();') < trigger.indexOf('clearMarks();'), 'a feature takes the table away before what the spin has paid was read');
	want(/onRoundEndHold: async \(\) => \{\s*await rested\(\);/.test(strip(actor)) && /Math\.max\([^;]*, heldTill\)/.test(rest), 'the end of the round does not wait for a finished WIN');

	// 8: what is drawn asks the table when, and the table is played through
	want(/const left = alone \? 1 : tagLeft\(seat, now\);/.test(row) && /shown: left > 0 && !seat\.quiet,/.test(row) && /const alone = seat\.part === 'log' && seat\.value > 0;/.test(row), "components/LakeRow.svelte: a stool's tag does not go when tagLeft() says so");
	want(/const cross = crossAt\(left, right, showTier\(\)\);/.test(row) && /up: joined && now >= cross,/.test(row), 'components/LakeRow.svelte: a × does not come out when crossAt() says so');
	const turns = show.match(/const \[open, reach\] = (joined \? \[.*?\] : \[.*?\]);/)?.[1];
	want(turns && /place\.turned = \{ at, open, reach \};/.test(show), 'how long a stool takes to become a part of a cabinet is not where it was');
	if (turns) for (const tier of [0, 1, 2]) for (const joined of [true, false]) {
		const [open, reach] = new Function('joined', 'seconds', 'JOIN', 'RISE', `return ${turns};`)(joined, (beat) => beat[tier], tables.JOIN, tables.RISE);
		const stool = { upAt: -2, turned: { at: 0, open, reach } };
		// what has come beside it goes up at the same moment
		const came = { upAt: 0, turned: null };
		const name = `${joined ? 'a part in the gap' : 'a part beside a stool'} (column ${tier})`;
		for (const [left, right] of [[stool, came], [came, stool]]) {
			const cross = tables.crossAt(left, right, tier);
			const both = [];
			let gone = null;
			for (let at = 0; at < 2; at += 1 / 120) {
				if (tables.tagLeft(stool, at) > 0) gone = at;
				if (tables.tagLeft(stool, at) > 0 && at >= cross) both.push(at);
			}
			want(!both.length, `${name}: ${both.length} frames show 0.2× next to a ×, from ${both[0]?.toFixed(2)} s on`);
			const stands = Math.max(...[left, right].map((one) => tables.standsAt(one, tables.RISE.up[tier])));
			want(gone !== null && gone < stands - 1 / 30, `${name}: the tag is still there ${gone?.toFixed(2)} s after it came, the section stands at ${stands.toFixed(2)} s`);
			want(cross >= stands + 2 / 60 - 1e-9, `${name}: the × is out ${(cross - stands).toFixed(3)} s after the numbers stand: they are never seen without it`);
			if (joined) want(cross <= tables.JOIN.open[tier] + tables.JOIN.reach[tier] + tables.JOIN.flip[tier] + tables.JOIN.read[tier], `${name}: the show is over before the × is out`);
		}
	}

	// 9
	for (const tier of [0, 1, 2]) {
		const down = tables.COMES_IN.walk[tier] + tables.COMES_IN.down[tier];
		want(down <= tables.FEATURE.firstSpin[tier], `the neighbour puts her board down ${down.toFixed(2)} s after the card has gone, the first spin begins after ${tables.FEATURE.firstSpin[tier]} s (column ${tier})`);
	}
	want(!/COMES_IN|comesIn/.test([features, board, lake].join()) && /comesIn\(showTime\.t - came\.at, came\.tier\)/.test(wall), 'the round waits for the neighbour, or she comes in by another clock');
	want(/if \(!came \|\| told === came\.at \|\| way\.knock <= 0 [^)]*\) return;\s*told = came\.at;\s*untrack\(\(\) => cast\('nod'\)\);/.test(wall) && (wall.match(/\bcast\(/g) ?? []).length === 1, 'the neighbour is not told once, in the frame her board touches the rail (components/LowWall.svelte)');
	for (const tier of [0, 1, 2]) {
		const touches = tables.COMES_IN.walk[tier] + tables.COMES_IN.down[tier];
		want(tables.comesIn(touches - 0.005, tier).knock === 0 && tables.comesIn(touches + 0.005, tier).knock > 0.9, `the knock does not begin when the board is down (column ${tier})`);
	}

	// 10
	const falls = row.match(/const off = (.*);/)?.[1] ?? '';
	want(/^wrong === 'shut' \? 0 : seat\.value > 0 \? offAt\(now - dropsAt\(seat, showTier\(\)\), showTier\(\), /.test(falls), "components/LakeRow.svelte: a door that hangs wrongly does not drop when its section stands");
	for (const tier of [0, 1, 2]) {
		const long = tables.DROP.fall[tier] + tables.DROP.jolt[tier];
		for (const back of [0.05, 0.14, 0.2]) {
			for (let at = -0.5; at <= 0; at += 1 / 120) want(tables.offAt(at, tier, back) === 0, `a door hangs wrongly ${(-at).toFixed(2)} s before its section stands (column ${tier})`);
			for (let at = 0; at < 0.6; at += 1 / 120) {
				const off = tables.offAt(at, tier, back);
				want(off >= 0 && off <= 1 && (at < tables.DROP.fall[tier] || off >= 1 - back - 1e-9) && (at < long || off === 1), `a door is ${off.toFixed(2)} of the way off ${at.toFixed(2)} s after its section stands (column ${tier})`);
			}
		}
		const level = tables.JOIN.open[tier] + tables.JOIN.reach[tier];
		want(tables.dropsAt({ upAt: 0, turned: null, levelAt: level }, tier) === level && tables.dropsAt({ upAt: -2, turned: { at: 0, open: tables.JOIN.open[tier], reach: tables.JOIN.reach[tier] }, levelAt: level }, tier) === level, `a door drops before the parts of the cabinet are level (column ${tier})`);
		want(tables.dropsAt({ upAt: -2, turned: null, levelAt: level }, tier) < 0 && tables.dropsAt({ upAt: null, turned: null, levelAt: level }, tier) === -Infinity && tables.dropsAt({ upAt: 0, turned: null, levelAt: null }, tier) === tables.RISE.up[tier], `a door that has long hung wrongly is put in once more (column ${tier})`);
		want(long <= tables.JOIN.flip[tier] + tables.JOIN.read[tier], `a door still swings when the show goes on, ${long.toFixed(2)} s after its section stands (column ${tier})`);
	}
	want(!/\bDROP\b|\boffAt\b|\bdropsAt\b/.test([features, board, lake].join()), 'the round waits for a door that drops');
	return { problems: [...new Set(problems)], suspense, count };
};

const sources = { timing: Object.fromEntries(TABLES.map((name) => [name, read(`src/game/timing/${name}.ts`)])), lake: read('src/game/handlers/lake.ts'), board: read('src/game/handlers/board.ts'), features: read('src/game/handlers/features.ts'), rest: read('src/game/restClock.ts'), actor: read('src/game/actor.ts'), row: read('src/components/LakeRow.svelte'), show: read('src/game/lakeShow.svelte.ts'), wall: read('src/components/LowWall.svelte'), start: read('src/game/utils.ts') };
if (process.argv.includes('--prove')) {
	const swap = (source, from, to) => {
		if (!source.includes(from)) throw new Error(`mutation target not found: ${from}`);
		return source.replace(from, () => to);
	};
	const table = (name, from, to) => ({ ...sources, timing: { ...sources.timing, [name]: swap(sources.timing[name], from, to) } });
	const lake = (from, to) => ({ ...sources, lake: swap(sources.lake, from, to) });
	const deal = (from, to) => ({ ...sources, board: swap(sources.board, from, to) });
	const mutations = [
		['the lake holds its breath for half as long in super turbo', table('lake', 'hold: [0.3, 0.24, 0.2]', 'hold: [0.3, 0.24, 0.15]')],
		['the empty reel is over in no time in turbo', table('lake', 'empty: [0.22, 0.17, 0.14]', 'empty: [0.22, 0.12, 0.12]')],
		['super turbo is shortened once more when it is asked often', table('lake', 'hand >= 2 && tier < 2', 'hand >= 2')],
		['the first hand is hurried as well', table('lake', 'hand >= 2 && tier < 2', 'hand >= 1 && tier < 2')],
		['a hand that is started by itself is hurried', { ...sources, start: swap(sources.start, 'OFTEN_MODES.includes(stateGame.mode) && stateBetDerived.hasAutoBetCounter()', 'OFTEN_MODES.includes(stateGame.mode)') }],
		['another mode is hurried', table('lake', "['TWOLOGS']", "['TWOLOGS', 'BASE']")],
		['the last cell lands with the others', table('lake', 'at: n * GAP.row[tier] + GAP.last[tier] * often, fall: GAP.lastFall[tier]', 'at: n * GAP.row[tier], fall: GAP.fall[tier]')],
		['the hands that bring something are hurried less', lake('askedOften(stateGame.hand, showTier());', 'askedOften(view.lake[reels[0]] ? 0 : stateGame.hand, showTier());')],
		['turbo longer than normal', table('board', 'reread: [0.1, 0.04, 0.035]', 'reread: [0.1, 0.14, 0.035]')],
		['a chain slows down for bread', table('board', 'chainPace = (clearing: number, tier: 0 | 1 | 2)', 'chainPace = (clearing: number, tier: 0 | 1 | 2, bread = false)')],
		['the lake waits longer when bread is on its way', lake('await line.wait(seconds(GAP.hold) * often);', 'await line.wait(seconds(GAP.hold) * often * (view.lake[reels[0]] ? 1.5 : 1));')],
		['another sound when bread is on its way', lake("sound('lake_sink');", "sound(bookEvent.newSymbols.flat().some(({ name }) => name === 'B') ? 'lake_join' : 'lake_sink');")],
		['bread falls slower than the rest', lake('refillBeats(holes, showTier(), often)', "refillBeats(holes + (bookEvent.newSymbols[reel][0].name === 'B' ? 1 : 0), showTier(), often)")],
		['the stools lean further when bread is on its way', lake('leanTo(reel, { by: LEAN.last, over: last.fall', 'leanTo(reel, { by: stateGame.view.lake[reel] ? 1.2 : LEAN.last, over: last.fall')],
		['a large number is counted slower', lake('await line.wait(next * STRIKE);', 'await line.wait(next * STRIKE * (tag.values[place] > 5 ? 1.5 : 1));')],
		['the blow of the first step falls after it', table('lake', 'export const STRIKE = 0.37;', 'export const STRIKE = 0.5;')],
		['the cover stays as long as it closes', table('features', 'hold: [0.1, 0.08, 0.07]', 'hold: [0.35, 0.28, 0.23]')],
		['the last reel is waited for only when it brings something', deal('stateGame.before.lake[LAST] > 0, stateGame.mode);', 'stateGame.before.lake[LAST] > 0, stateGame.mode) && stateGame.view.lake[LAST] > 0;')],
		['the last reel is asked for its own number', deal('bookEvent.lake.slice(0, LAST)', 'bookEvent.lake')],
		['the last reel is held longer when it brings something', deal('held: lastHeld(teaseHolds(anticipation), waits),', 'held: lastHeld(teaseHolds(anticipation), waits).map((s, reel) => s * (reel === LAST && bookEvent.lake[reel] ? 1.4 : 1)),')],
		['another sound while the last reel is waited for', deal('holdBreath(anticipation[LAST] > 0);', 'holdBreath(bookEvent.board[LAST].some(({ name }) => name === \'B\'));')],
		['the wait for the last reel sounds by the table', deal("if (!teased) loop('lake_hold_loop', 0.05);", "if (!teased) loop(stateGame.view.lake[LAST] ? 'tease_loop' : 'lake_hold_loop', 0.05);")],
		['LEAVE IT UP waits for a last reel that is open', deal('stateGame.before.lake[LAST] > 0, stateGame.mode);', 'false, stateGame.mode);')],
		['a mode that always fills the last reel waits for it', table('board', '!SURE_MODES.includes(mode) && ', '')],
		['... because the deal does not say what is played', deal('stateGame.before.lake[LAST] > 0, stateGame.mode);', "stateGame.before.lake[LAST] > 0, 'BASE');")],
		['... because nobody has taken it down', { ...sources, start: swap(sources.start, "stateGame.mode = `${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase();", '') }],
		['the base game never waits for its last reel', table('board', "['ENDTOEND']", "['ENDTOEND', 'BASE']")],
		['four open reels are enough', table('board', 'five.every((number) => number > 0)', 'five.slice(1).every((number) => number > 0)')],
		['the scatters\' wait and the last reel\'s one after the other', deal('Math.max(held[LAST], held[LAST - 1] + seconds(LAST_REEL.hold))', 'held[LAST] + seconds(LAST_REEL.hold)')],
		['the last reel in super turbo at half its wait', table('board', 'hold: [1.04, 0.8, 0.7]', 'hold: [1.04, 0.8, 0.52]')],
		['the last reel falls before the fifth number can be read', table('board', 'hold: [1.04, 0.8, 0.7]', 'hold: [0.8, 0.8, 0.7]')],
		['a reel that brings the scatter is waited for longer', { ...sources, board: swap(sources.board, 'export const teaseHolds = (anticipation: readonly number[]) => {', 'export const teaseHolds = (anticipation: readonly number[], brings = 0) => {') }],
		['a feature that was won with a win takes it away at once', { ...sources, features: swap(sources.features, 'await held();', '') }],
		['a finished win is not held', deal('if (paid && !banner.seen) holdFor(', 'if (paid && banner.seen) holdFor(')],
		['the end of the round does not wait for it', { ...sources, rest: swap(sources.rest, ', heldTill)', ')') }],
		["a stool keeps its tag until its section stands", table('lake', 'const TAG_OFF = 0.6;', 'const TAG_OFF = 2.4;')],
		['a × comes out while its two doors are still on their way', table('lake', '=> Math.max(standsAt(left, RISE.up[tier]), standsAt(right, RISE.up[tier])) + CROSS.after[tier];', '=> Math.max(left.upAt ?? 0, right.upAt ?? 0);')],
		['... and is there as soon as the number is, in super turbo', table('lake', 'after: [0.06, 0.05, 0.04]', 'after: [0.02, 0.02, 0.02]')],
		['the wall draws a × as soon as there are two of them', { ...sources, row: swap(sources.row, 'up: joined && now >= cross,', 'up: joined,') }],
		["the wall leaves a stool's tag where it is", { ...sources, row: swap(sources.row, 'const left = alone ? 1 : tagLeft(seat, now);', 'const left = 1;') }],
		['the doors hang wrongly from the start', { ...sources, row: swap(sources.row, 'offAt(now - dropsAt(seat, showTier()), showTier(), HUNG[wrong].jolts)', '1') }],
		['a door drops while its section goes up', { ...sources, row: swap(sources.row, 'offAt(now - dropsAt(seat, showTier()),', 'offAt(now - (seat.upAt ?? 0),') }],
		['... or before the stools beside it are level', table('lake', 'return joins ? Math.max(stands, place.levelAt!) : stands;', 'return stands;')],
		['... and those that have long been there once more', table('lake', 'place.levelAt - place.upAt <= JOIN.open[tier] + JOIN.reach[tier] + 0.05', 'true')],
		['... and so slowly that the count finds it swinging', table('lake', 'fall: [0.12, 0.09, 0.08]', 'fall: [0.4, 0.3, 0.26]')],
		['the round waits for it', lake('await line.wait(seconds(JOIN.flip) + seconds(JOIN.read));', 'await line.wait(seconds(JOIN.flip) + seconds(JOIN.read) + seconds(DROP.fall));')],
		['the neighbour takes her time', table('features', 'walk: [0.34, 0.27, 0.2]', 'walk: [0.5, 0.4, 0.34]')],
		['nobody tells her that the board is down', { ...sources, wall: swap(sources.wall, "untrack(() => cast('nod'));", '') }],
		['she nods as she sets out', { ...sources, wall: swap(sources.wall, 'way.knock <= 0 ||', '') }],
		['she nods in every frame of the knock', { ...sources, wall: swap(sources.wall, 'told = came.at;', '') }],
	];
	let missed = 0;
	for (const [name, files] of mutations) {
		const { problems } = await check(files);
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems[0] ?? '-'}`);
		if (!problems.length) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const { problems, suspense, count } = await check(sources);
if (process.argv.includes('--report')) for (const [name, beat] of Object.entries(suspense)) console.log(`${name.padEnd(42)} ${beat.map((s) => s.toFixed(3)).join(' / ')} s   turbo ${(beat[1] / beat[0]).toFixed(2)}x, super ${(beat[2] / beat[0]).toFixed(2)}x`);
if (problems.length) {
	console.error(`check_show_timing: ${problems.length} problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`check_show_timing: ${Object.keys(suspense).length} suspense beats keep ${MIN}x or more in both turbo columns; the lake gives nothing away before the new symbols have landed; the last reel is waited for in ${count.waited} of ${deals.length} deals, ${count.came} bring something, and in none of the ${count.sure} of a mode that always fills it. OK`);
