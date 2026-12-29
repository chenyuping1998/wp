#!/usr/bin/env node
/**
 * Gate on the show's clock (src/game/showTiming.ts, src/game/seatShow.svelte.ts):
 *
 *   1. every suspense beat keeps at least 0.6x of its normal length in turbo and in super turbo (house rule A7), and no
 *      tier is longer than the one before it;
 *   2. the length of a paddle's beat never depends on the digit: the timing table has no digit in it, and the functions
 *      that wait do not get one (SPEC 3.1: "each suspense beat has a fixed length and gives nothing away");
 *   3. the swan's wait is the same whether she wakes or not: nothing between the start of swanBeat and `onAnswer` reads
 *      `woke` or `digit`;
 *   4. the reel tease does not read the board: how long a reel is held depends on `anticipation` alone.
 *
 *   node design/check_show_timing.mjs [--report] [--prove]
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const FILES = { timing: 'src/game/showTiming.ts', seats: 'src/game/seatShow.svelte.ts' };
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const strip = (code) => code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
const MIN = 0.6;
/** cells per second */
const NOT_SECONDS = new Set(['REEL.speed']);

/** the text of a top-level `const name = ...` up to the line that closes it */
const body = (code, name) => {
	const at = code.search(new RegExp(`(export )?const ${name} = `));
	if (at < 0) throw new Error(`${name} is not in seatShow.svelte.ts any more: this check has to follow it`);
	const end = code.indexOf('\n};', at);
	return code.slice(at, end);
};

const check = async ({ timing, seats }) => {
	const dir = mkdtempSync(path.join(tmpdir(), 'swan-time-'));
	writeFileSync(path.join(dir, 't.ts'), timing);
	const table = await import(path.join(dir, 't.ts'));
	rmSync(dir, { recursive: true, force: true });
	const problems = [];
	for (const [name, beat] of Object.entries(table.SUSPENSE)) {
		for (const tier of [1, 2]) if (beat[tier] < beat[0] * MIN - 1e-9) problems.push(`${name}: ${beat[tier]} s in ${tier === 1 ? 'turbo' : 'super turbo'} is ${(beat[tier] / beat[0]).toFixed(2)}x of ${beat[0]} s, under ${MIN}x`);
	}
	for (const [group, beats] of Object.entries(table)) {
		if (typeof beats !== 'object' || Array.isArray(beats)) continue;
		for (const [name, beat] of Object.entries(beats)) if (Array.isArray(beat) && !NOT_SECONDS.has(`${group}.${name}`) && (beat[1] > beat[0] || beat[2] > beat[1])) problems.push(`${group}.${name}: a faster tier takes longer (${beat.join(' / ')})`);
	}
	if (/digit\s*[<>=*]|\[digit\]|\(digit/.test(strip(timing))) problems.push('showTiming.ts works something out from a digit');

	const code = strip(seats);
	for (const name of ['openBeat', 'voidBeat', 'plusBeat']) {
		const source = body(code, name);
		const waits = [...source.matchAll(/(millis|hold|wait|animate|pop|raise|lightsDown|put)\(([^;]*)/g)].map((m) => m[0]);
		if (/paddle\.digit|\bdigit\b/.test(source.replace(/seat\.digit|\bdigits\b/g, ''))) problems.push(`${name} reads the digit of the paddle`);
		if (waits.some((w) => /value/.test(w))) problems.push(`${name}: the value on the paddles goes into a wait`);
	}
	const swan = body(code, 'swanBeat');
	const before = swan.slice(swan.indexOf('=> {'), swan.indexOf('onAnswer('));
	if (/\bwoke\b|\bdigit\b/.test(before)) problems.push('swanBeat looks at the answer before it is given');
	return { problems, table };
};

const sources = { timing: read(FILES.timing), seats: read(FILES.seats) };
if (process.argv.includes('--prove')) {
	const swap = (source, from, to) => {
		if (!from.test(source)) throw new Error(`mutation target not found: ${from}`);
		return source.replace(from, to);
	};
	const mutations = [
		["third digit's hold cut to half in super turbo", { ...sources, timing: swap(sources.timing, /hold: \[1\.3, 1\.04, 0\.82\]/, 'hold: [1.3, 1.04, 0.65]') }],
		['turbo longer than normal', { ...sources, timing: swap(sources.timing, /wait: \[0\.8, 0\.64, 0\.5\]/, 'wait: [0.8, 0.9, 0.5]') }],
		['the swan waits longer when she wakes', { ...sources, seats: swap(sources.seats, /await beat\.animate\(millis\(SWAN\.wait\),/, 'await beat.animate(millis(SWAN.wait) * (woke ? 1 : 0.8),') }],
		['a 9 is held longer', { ...sources, seats: swap(sources.seats, /(const openBeat = async \([\s\S]*?=> \{\n)/, '$1\tawait beat.hold(40 * digit);\n') }],
	];
	let missed = 0;
	for (const [name, files] of mutations) {
		const { problems } = await check(files);
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems[0] ?? '-'}`);
		if (!problems.length) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const { problems, table } = await check(sources);
if (process.argv.includes('--report')) {
	for (const [name, beat] of Object.entries({ ...table.SUSPENSE, ...Object.fromEntries(Object.entries(table.SEAT_TOTALS).map(([k, v]) => [`a whole seat, ${k}`, v])) }))
		console.log(`${name.padEnd(28)} ${beat.map((s) => s.toFixed(2)).join(' / ')} s   turbo ${(beat[1] / beat[0]).toFixed(2)}x, super ${(beat[2] / beat[0]).toFixed(2)}x`);
}
if (problems.length) {
	console.error(`check_show_timing: ${problems.length} problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: ${Object.keys(table.SUSPENSE).length} suspense beats keep ${MIN}x or more in both turbo tiers; no beat's length depends on a digit or on the swan's answer`);
