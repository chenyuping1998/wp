#!/usr/bin/env node
/**
 * Gate on the sounds (new-games/early-bid/audio/AUDIO_SLOTS.md):
 *
 *   files     every cue of game/soundCues.ts ships, nothing else does, and they are the delivered ones (design/sync_audio.py)
 *   played    every cue is asked for somewhere; the two that the cap replaces are named in SPARE
 *   loops     every loop has its two points inside the file, the player sets both, and nobody plays a file with <audio>
 *   sale      both layers of the sale start from one `at`
 *   no leak   before a number's face is round, no sound is chosen by the number (or by the swan's answer)
 *
 *   node design/check_sounds.mjs [--report] [--prove]
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const { CUES } = await import(path.join(ROOT, 'src/game/soundCues.ts'));
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const walk = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
/** at the cap max_win takes the place of the fifth fanfare and its bed (components/Win.svelte) */
const SPARE = ['bigwin_start_5', 'bigwin_loop_5'];
const strip = (code) => code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');

const check = ({ engine, seats, all }) => {
	const problems = [];
	const audio = path.join(ROOT, 'static/assets/audio');
	for (const [name, cue] of Object.entries(CUES)) {
		if (!existsSync(path.join(audio, 'swan', cue.file))) problems.push(`${name}: ${cue.file} does not exist`);
		const played = all.includes(`'${name}'`) || [...all.matchAll(/`([a-z_]+_)\$\{/g)].some((m) => name.startsWith(m[1]) && /^\d$/.test(name.slice(m[1].length)));
		if (!played && !SPARE.includes(name)) problems.push(`${name} is delivered and nothing plays it`);
		if (process.argv.includes('--report')) console.log(`${played ? 'played' : 'SPARE '} ${name.padEnd(20)} ${cue.file}`);
		if (cue.loop && !(cue.loop[0] >= 0 && cue.loop[1] > cue.loop[0] && Math.abs(cue.loop[1] - cue.loop[0] - cue.seconds) < 0.01)) problems.push(`${name}: its loop points are not ${cue.seconds} s apart`);
	}
	const wanted = new Set(Object.values(CUES).map((cue) => path.join(audio, 'swan', cue.file)));
	for (const file of walk(audio)) if (!wanted.has(file) && !file.endsWith('.DS_Store')) problems.push(`${path.relative(ROOT, file)} is in the package and not in the table`);

	const player = strip(engine);
	if (!/source\.loopStart = start;/.test(player) || !/source\.loopEnd = end;/.test(player)) problems.push('the player does not set both loop points');
	if (/new Audio\(|createMediaElementSource|<audio/.test(strip(all))) problems.push('something is played through an <audio> element: a loop file played whole loses the beat');
	if (!/startLooping\(cue, ready\[index\]!, lowPass, at\)/.test(player)) problems.push('the layers of a track do not start from one `at`');
	for (const [what, value] of [['threshold', '-3'], ['knee', '0'], ['ratio', '20'], ['attack', '0.002'], ['release', '0.08']])
		if (!player.includes(`limiter.${what}.value = ${value};`)) problems.push(`the limiter's ${what} is not ${value}`);

	const code = strip(seats);
	const body = (name) => {
		const from = code.search(new RegExp(`const ${name} = `));
		return code.slice(from, code.indexOf('\n};', from));
	};
	for (const name of ['openBeat', 'voidBeat', 'plusBeat']) {
		const source = body(name);
		const face = source.indexOf('await put(');
		if (face < 0) problems.push(`${name}: where the paddle turns has moved`);
		const before = source.slice(0, face);
		if (/faceSound|faceCue/.test(before)) problems.push(`${name} sounds like the number before it is on the screen`);
		if (/play\([^;]*seat\.digit|seat\.digit[^;]*play\(/.test(before)) problems.push(`${name} picks a sound by the number before it is on the screen`);
	}
	const flip = body('flip');
	if (/play\([^;]*digit|faceSound/.test(flip)) problems.push('the sound of the turning paddle depends on the number');
	const swan = body('swanBeat');
	if (/swan_wake|swan_sleep|faceSound/.test(swan.slice(0, swan.indexOf('onAnswer(woke)')))) problems.push('the swan is heard to wake or sleep on before she does');
	return problems;
};

const sources = {
	engine: read('src/game/audioEngine.ts'),
	seats: read('src/game/seatShow.svelte.ts'),
	all: walk(path.join(ROOT, 'src')).filter((f) => /\.(ts|svelte)$/.test(f) && !f.endsWith('soundCues.ts') && !f.includes('/vendor/')).map((f) => readFileSync(f, 'utf8')).join('\n'),
};
if (process.argv.includes('--prove')) {
	const swap = (key, from, to) => {
		if (!sources[key].includes(from)) throw new Error(`mutation target not found: ${from}`);
		return { ...sources, [key]: sources[key].replace(from, to) };
	};
	const mutations = [
		['a high number is heard as the paddle goes up', swap('seats', "	play(slow ? 'paddle_rise_slow' : 'paddle_rise');", "	faceSound(seat);\n	play(slow ? 'paddle_rise_slow' : 'paddle_rise');")],
		['the turn itself sounds like the number', swap('seats', "play(slow ? 'paddle_flip_slow' : 'paddle_flip', { hitIn: ms / 2000 });", "play(faceCue(digit), { hitIn: ms / 2000 });")],
		['the swan is heard before she answers', swap('seats', "	play('swan_stir');", "	play(woke ? 'swan_wake' : 'swan_sleep');")],
		['loops run over the whole file', swap('engine', 'source.loopEnd = end;', '')],
		['the second layer of the sale starts on its own', swap('engine', 'startLooping(cue, ready[index]!, lowPass, at)', 'startLooping(cue, ready[index]!, lowPass, ctx.currentTime + index)')],
		['a cue nobody plays', { ...sources, all: sources.all.replaceAll("'mult_end'", "'mult_roll'") }],
	];
	let missed = 0;
	for (const [name, files] of mutations) {
		const problems = check(files);
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems[0] ?? '-'}`);
		if (!problems.length) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const problems = check(sources);
try {
	console.log(execFileSync('python3', [path.join(ROOT, 'design/sync_audio.py'), '--check'], { encoding: 'utf8' }).trim());
} catch (error) {
	problems.push(String(error.stderr).trim());
}
if (problems.length) {
	console.error(`FAIL: ${problems.length} sound problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: ${Object.keys(CUES).length} sounds, all there, all played (${SPARE.length} spare); loops run between their points; nothing is heard before it is seen`);
