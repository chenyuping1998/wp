#!/usr/bin/env node
/**
 * Gate on the show's clock (src/game/timing/*.ts, src/game/handlers/beasts.ts and rewards.ts, src/game/marginClock.svelte.ts):
 *
 *   1. every suspense beat keeps at least 0.6x of its normal length in turbo and in super turbo (house rule A7), and no
 *      column of any beat is longer than the one before it;
 *   2. a beast that was hit just now and is left with 1 to 20 health brings the quill in, by its health alone and for the
 *      same time whether it strikes or not: nothing in that beat knows about a strike. One with 21 to 30 left can be struck
 *      too (the rules' 30): then the quill comes only for the stroke, and that is all it gives away;
 *   3. the paid SNAIL's shell is the same up to the crack whatever is inside: nothing before the crack reads the reward;
 *   4. the picture over a fallen beast is the only thing taken from a later event, and no wait depends on it;
 *   5. a chain gets faster by the number of the clearing alone, and the margin's own clock takes whole columns: it never
 *      shortens a beat by a factor;
 *   6. a boss that loses its crown is called on again no sooner than it can be, and what it does then waits no longer than
 *      MOST_WAIT for the crown: act() asks for that by itself;
 *   7. the line of ink behind a throw is over when it lands: whatever stops the clock then would leave it standing there;
 *   8. the page that turns is never one blank sheet: it stays for FULL at the most, and every time it is turned over a feature
 *      the feature is printed on it.
 *
 *   node design/check_show_timing.mjs [--report] [--prove]
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const TABLES = ['board', 'beasts', 'features'];
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const strip = (code) => code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
const MIN = 0.6;
/** s */
const MOST_WAIT = 0.34;
const FULL = 0.12;
const isBeat = (value) => Array.isArray(value) && value.length === 3 && value.every((n) => typeof n === 'number');

/** the text of a top-level `const name = ...` up to the line that closes it */
const body = (code, name) => {
	const at = code.search(new RegExp(`(export )?const ${name} = `));
	if (at < 0) throw new Error(`${name} is not where it was: this check has to follow it`);
	return code.slice(at, code.indexOf('\n};', at));
};

const check = async ({ timing, beasts, rewards, clock, show, acts, throws, pages }) => {
	const dir = mkdtempSync(path.join(tmpdir(), 'snails-time-'));
	const tables = {};
	for (const [name, code] of Object.entries(timing)) {
		writeFileSync(path.join(dir, `${name}.ts`), code);
		Object.assign(tables, await import(path.join(dir, `${name}.ts`)));
	}
	rmSync(dir, { recursive: true, force: true });
	const problems = [];
	const suspense = { ...tables.BOARD_SUSPENSE, ...tables.BEAST_SUSPENSE, ...tables.FEATURE_SUSPENSE };
	for (const [name, beat] of Object.entries(suspense))
		for (const tier of [1, 2]) if (beat[tier] < beat[0] * MIN - 1e-9) problems.push(`${name}: ${beat[tier]} s in ${tier === 1 ? 'turbo' : 'super turbo'} is ${(beat[tier] / beat[0]).toFixed(2)}x of ${beat[0]} s, under ${MIN}x`);
	for (const [group, beats] of Object.entries(tables))
		for (const [name, beat] of isBeat(beats) ? [['', beats]] : Object.entries(beats)) if (isBeat(beat) && (beat[1] > beat[0] || beat[2] > beat[1])) problems.push(`${group}.${name}: a faster column takes longer (${beat.join(' / ')})`);
	if (!/export const chainPace = \(clearing: number, tier: 0 \| 1 \| 2\)/.test(timing.board)) problems.push('chainPace is given more than the number of the clearing');

	// from the blow to the first thing a boss may be asked for: the board has fallen and is read again, at the pace of the chain
	const crown = Number(strip(acts).match(/export const CROWN_DOWN = ([\d.]+);/)?.[1]);
	const { CLEAR, BOSS, chainPace } = tables;
	const waits = [0, 1, 2].flatMap((tier) => [1, 2, 4, 6].map((clearing) => {
		const [column, factor] = chainPace(clearing, tier);
		const free = [CLEAR.hitLead, CLEAR.fall, CLEAR.bounce, CLEAR.reread].reduce((sum, beat) => sum + beat[column] * factor, 0);
		return BOSS.mark[tier] * crown - free;
	}));
	const longest = Math.max(...waits);
	if (!(longest <= MOST_WAIT)) problems.push(`a boss waits ${longest.toFixed(2)} s for its crown before it does what the board asks of it, ${MOST_WAIT} at the most`);
	if (!/const wait = clip === 'enter' \? after : Math\.max\(after, crownFor\(slot\)\);\s*beastShow\.seats\[slot\]\.act = \{ clip, at: marginTime\.t \+ wait,/.test(strip(show))) problems.push('act() does not wait for a crown that is in the air');
	if (!/if \(blow\.lying \|\| losesCrown\(slot\)\) knock\(/.test(strip(beasts))) problems.push('a blow that lands while the crown is in the air takes it away');

	if (!/inked: fly > 0 && fly < 1,/.test(strip(throws))) problems.push('a line of ink outlives the throw that drew it');

	if (tables.FEATURE.hold[0] > FULL) problems.push(`the page that turns stays for ${tables.FEATURE.hold[0]} s, ${FULL} at the most`);
	const turns = [...strip(pages).matchAll(/type: 'pageShut'([^}]*)\}/g)].map(([, with_]) => with_);
	if (turns.length !== 3) throw new Error(`features.ts turns ${turns.length} pages, not 3: this check has to follow it`);
	// into the feature, to its total, home
	if (!/print: bookEvent\.feature/.test(turns[0]) || !/print: .*before\.feature/.test(turns[1])) problems.push('a page is turned over a feature without its name');

	const lasts = strip(clock).match(/export const lasts = [^;]*;/)?.[0];
	if (!lasts) throw new Error('marginClock.svelte.ts has no `lasts`: this check has to follow it');
	if (/[*/]/.test(lasts)) problems.push('the margin cuts a beat by a factor of its own');
	const code = strip(beasts);
	const peek = Number(code.match(/const PEEK_HP = (\d+);/)?.[1]);
	if (peek !== 20) problems.push(`the quill looks in at ${Number.isNaN(peek) ? 'a number that is not written here' : peek} health and less, not at 20`);
	if ((code.match(/\bpeek\b/g) ?? []).length !== (code.match(/peek: boolean;|peek: false|now\.peek \|\|= blow\.hp <= PEEK_HP;|now\.peek \? lookIn\(now\.worn\)|STRIKE\.peek|setQuill\('peek'|phase !== 'peek'/g) ?? []).length)
		problems.push('something else than the health decides whether the quill looks in');
	const rest = body(code, 'volleyRest') + body(code, 'lookIn');
	if (/strikeOut|bookEvent|promised/.test(rest)) problems.push('the quill knows whether it is going to strike while it looks in');
	const struck = code.slice(code.indexOf('strikeOut: async'), code.indexOf("setQuill('stroke'"));
	if (!struck || /slot: slot|bookEvent\.slot/.test(struck)) problems.push('the raised quill gives away which one it means before the stroke');
	const pay = strip(rewards);
	const shell = body(pay, 'openShell');
	if (/reward|season|gold|bookEvent/.test(shell)) problems.push('the shell knows what is in it before it cracks');
	const call = pay.match(/if \(slot === SNAIL_SLOT\) await openShell\(([^;]*)\);/);
	if (!call) throw new Error('beastReward does not open the shell where this check looks');
	if (/bookEvent/.test(call[1])) problems.push('the shell is told what is in it');
	const reward = pay.slice(pay.indexOf('beastReward: async'), pay.indexOf('openShell(stateGame'));
	if (/bookEvent\.(reward|prize|spins|positions)/.test(reward)) problems.push('beastReward looks at the reward before the shell is open');
	const drop = body(code, 'fall');
	for (const [wait] of drop.matchAll(/(play|lasts|waitSeconds|countBeat|sound)\([^;]*/g)) if (/promised/.test(wait)) problems.push('how a beast falls depends on what it will pay');
	if ((drop.match(/\bpromised\b/g) ?? []).length !== 2) problems.push('fall() uses the promised reward for more than its picture');
	return { problems, suspense };
};

const sources = { timing: Object.fromEntries(TABLES.map((name) => [name, read(`src/game/timing/${name}.ts`)])), beasts: read('src/game/handlers/beasts.ts'), rewards: read('src/game/handlers/rewards.ts'), clock: read('src/game/marginClock.svelte.ts'), show: read('src/game/beastShow.svelte.ts'), acts: read('src/game/beastActs.ts'), throws: read('src/components/Projectiles.svelte'), pages: read('src/game/handlers/features.ts') };
if (process.argv.includes('--prove')) {
	const swap = (source, from, to) => {
		if (!source.includes(from)) throw new Error(`mutation target not found: ${from}`);
		return source.replace(from, to);
	};
	const table = (name, from, to) => ({ ...sources, timing: { ...sources.timing, [name]: swap(sources.timing[name], from, to) } });
	const show = (from, to) => ({ ...sources, beasts: swap(sources.beasts, from, to) });
	const pay = (from, to) => ({ ...sources, rewards: swap(sources.rewards, from, to) });
	const mutations = [
		["the quill's hold cut to half in super turbo", table('beasts', 'hold: [0.3, 0.24, 0.21]', 'hold: [0.3, 0.24, 0.15]')],
		['turbo longer than normal', table('board', 'reread: [0.1, 0.04, 0.035]', 'reread: [0.1, 0.14, 0.035]')],
		['a chain slows down for a wild', table('board', 'chainPace = (clearing: number, tier: 0 | 1 | 2)', 'chainPace = (clearing: number, tier: 0 | 1 | 2, wild = false)')],
		["the quill looks in at the rules' 30", show('const PEEK_HP = 20;', 'const PEEK_HP = config.feature.strikeOutMaxHp;')],
		['the quill looks in at a beast it will not strike less often', show('now.peek ||= blow.hp <= PEEK_HP;', 'now.peek ||= blow.hp <= PEEK_HP && slot !== spared;')],
		['the quill stays longer when it strikes', show('return play(STRIKE.peek);', 'return play(promised ? STRIKE.hush : STRIKE.peek);')],
		['the shell shakes longer with a feature in it', pay('await openShell(stateGame.view.feature === \'none\');', 'await openShell(bookEvent.reward !== \'wild\');')],
		['a beast with a prize falls slower', show('const length = lasts(KILL.fall);', "const length = lasts(KILL.fall) * (promised.reward === 'prize' ? 1.4 : 1);")],
		['the quill leans to the one it means before the stroke', show("setQuill('raised', lasts(STRIKE.hush), { slots, slot: null });", "setQuill('raised', lasts(STRIKE.hush), { slots, slot: slot });")],
		['a boss takes a whole second to lose its crown', table('beasts', 'mark: [0.7, 0.55, 0.48]', 'mark: [1, 0.7, 0.6]')],
		['what a boss does next begins at once', { ...sources, show: swap(sources.show, 'Math.max(after, crownFor(slot))', 'after') }],
		['the ink dries 0.06 s after the hit', { ...sources, throws: swap(sources.throws, 'inked: fly > 0 && fly < 1,', 'inked: fly > 0 && tail < 1,') }],
		['the page that turns stays as long as it did', table('features', 'hold: [0.1, 0.08, 0.07]', 'hold: [0.35, 0.28, 0.23]')],
		['a page over the total with nothing on it', { ...sources, pages: swap(sources.pages, ", print: before.feature === 'none' ? 'shell' : before.feature", '') }],
		['a long clearing cuts its beats by a factor', { ...sources, clock: swap(sources.clock, 'export const lasts = (beat: Beat) => ', 'export const lasts = (beat: Beat) => 0.5 * ') }],
	];
	let missed = 0;
	for (const [name, files] of mutations) {
		const { problems } = await check(files);
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems[0] ?? '-'}`);
		if (!problems.length) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const { problems, suspense } = await check(sources);
if (process.argv.includes('--report')) for (const [name, beat] of Object.entries(suspense)) console.log(`${name.padEnd(30)} ${beat.map((s) => s.toFixed(3)).join(' / ')} s   turbo ${(beat[1] / beat[0]).toFixed(2)}x, super ${(beat[2] / beat[0]).toFixed(2)}x`);
if (problems.length) {
	console.error(`check_show_timing: ${problems.length} problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: ${Object.keys(suspense).length} suspense beats keep ${MIN}x or more in both turbo columns; the quill, the shell and a falling beast give nothing away; no crown is lost in the air`);
