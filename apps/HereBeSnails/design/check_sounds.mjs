#!/usr/bin/env node
/**
 * Gate on the sounds (their list comes with the delivery, new-games/marginalia/audio):
 *
 *   files     every cue of game/soundCues.ts ships, nothing else does, and they are the delivered ones (design/sync_audio.py)
 *   played    every cue is asked for somewhere; the two that the cap replaces are named in SPARE
 *   loops     every loop has its two points inside the file, the player sets both, and nobody plays a file with <audio>
 *   layers    both layers of GILT TRIP's music start from one `at`
 *   no leak   nothing is heard of what is in the shell before it cracks, or of a strike while the quill only looks in
 *   fanfares  a round with a banner asks for all that its banners play before its first event, over every dev book; not a file
 *             more, and none of them is decoded with the page (an old phone has no room for them); and nothing is turned
 *             down for a fanfare that cannot be heard yet
 *
 *   node design/check_sounds.mjs [--report] [--prove]
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const { CUES } = await import(path.join(ROOT, 'src/game/soundCues.ts'));
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const walk = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
/** at the cap max_win takes the place of the fifth fanfare and its bed (components/Win.svelte) */
const SPARE = ['bigwin_start_5', 'bigwin_loop_5'];
const strip = (code) => code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');

/** the names a line of code can ask for: written out, or put together (`chain_${n}`) */
const askedFor = (code) => {
	const literal = new Set([...code.matchAll(/'([a-z][a-z0-9_]+)'/g)].map((m) => m[1]));
	const built = [...code.matchAll(/`([a-z0-9_]*(?:\$\{[^`}]*\}[a-z0-9_]*)+)`/g)].map((m) => new RegExp(`^${m[1].replace(/\$\{[^}]*\}/g, '[a-z0-9]+')}$`)).filter((rule) => /_/.test(rule.source));
	return (name) => literal.has(name) || built.some((rule) => rule.test(name));
};
const LEAK = /badge|season|gold|wild|prize|spins|swap/;

/** what the banners of a book play, read from the book itself: a title for 25x, 50x, 100x and 200x, the cap instead of the fifth */
const TITLES = [0, 0, 1, 2, 3, 4];
const fanfaresOf = (events) => {
	const wants = new Set();
	const climb = (level, end = true) => {
		for (let n = 1; n <= TITLES[level]; n++) wants.add(`bigwin_start_${n}`).add(`bigwin_loop_${n}`);
		if (end && level > 1) wants.add(level > 4 ? 'bigwin_end_top' : 'bigwin_end');
	};
	let capped = false;
	for (const e of events) {
		if (e.type === 'wincap') capped = !!climb(5, false) || !!wants.add('max_win');
		if (e.type === 'setWin' && !capped) climb(e.winLevel);
		// the feature's total has a count of its own and ends on the banner's last sound
		if (e.type === 'freeSpinEnd' && !capped && e.winLevel > 1) wants.add(e.winLevel > 4 ? 'bigwin_end_top' : 'bigwin_end');
	}
	return wants;
};
const devBooks = JSON.parse(read('src/dev/devBooks.json'));
const checkFanfares = async ({ engine, cues, start, win }) => {
	const problems = [];
	const dir = mkdtempSync(path.join(tmpdir(), 'snails-sound-'));
	writeFileSync(path.join(dir, 'soundCues.ts'), read('src/game/soundCues.ts'));
	writeFileSync(path.join(dir, 'sounds.ts'), cues.replace("'./soundCues'", "'./soundCues.ts'"));
	const { bannerOf, fanfaresFor, HEAVY } = await import(path.join(dir, 'sounds.ts'));
	rmSync(dir, { recursive: true, force: true });
	let rounds = 0;
	for (const [key, [book]] of Object.entries(devBooks)) {
		if (!key.includes('.')) continue;
		const wants = fanfaresOf(book.state);
		const loads = new Set(fanfaresFor(bannerOf(book.state)));
		if (wants.size) rounds++;
		for (const name of wants) if (!loads.has(name)) problems.push(`${key}: ${name} is not asked for before its banner`);
		if (!wants.size && loads.size) problems.push(`${key} has no banner and decodes ${loads.size} sounds for one`);
		for (const name of loads) if (SPARE.includes(name)) problems.push(`${key}: ${name} is decoded and never played`);
	}
	if (!rounds) problems.push('no dev book has a banner');
	const bet = strip(start).slice(strip(start).indexOf('const playBet = '));
	const [asks, plays] = [bet.search(/bannerOf\(bet\.state\)/), bet.search(/await playBookEvents\(/)];
	if (asks < 0 || !/type: 'soundFanfares', level/.test(bet.slice(0, plays))) problems.push('a round starts to play before its fanfares are asked for');
	const player = strip(engine);
	if (!/!\(HEAVY as CueName\[\]\)\.includes\(name\)\)\.map\(getBuffer\)/.test(player) || /HEAVY\.map\(getBuffer\)/.test(player)) problems.push('the fanfares are decoded with the page, whether a round needs them or not');
	const at = player.indexOf('const title = ');
	const title = player.slice(at, player.indexOf('\n\t};', at));
	const begin = title.slice(title.indexOf('const start = '), title.indexOf('\n\t\t};'));
	const quiet = /\bduck\(|\bsilence\(/;
	if (at < 0 || !quiet.test(begin) || quiet.test(title.replace(begin, '')) || !/if \(cues\.every\(\(cue\) => buffers\.has\(cue\)\)\) start\(\);\s*else void/.test(title)) problems.push('the music steps back for a fanfare that is not there yet');
	if (/soundDuck'|soundOnce', name: [`']bigwin_start/.test(strip(win))) problems.push('the banner turns the music down by itself, whether its fanfare can be heard or not');
	if (HEAVY.length !== Object.keys(CUES).filter((name) => /^(bigwin_|max_win)/.test(name)).length) problems.push('a sound of the banner is decoded with the page');
	return problems;
};

const check = async ({ engine, beasts, rewards, all, ...more }) => {
	const problems = await checkFanfares({ engine, ...more });
	const audio = path.join(ROOT, 'static/assets/audio');
	const asked = askedFor(strip(all));
	for (const [name, cue] of Object.entries(CUES)) {
		if (!existsSync(path.join(audio, 'marg', cue.file))) problems.push(`${name}: ${cue.file} does not exist`);
		const played = asked(name);
		if (!played && !SPARE.includes(name)) problems.push(`${name} is delivered and nothing plays it`);
		if (process.argv.includes('--report')) console.log(`${played ? 'played' : 'SPARE '} ${name.padEnd(20)} ${cue.file}`);
		if (cue.loop && !(cue.loop[0] >= 0 && cue.loop[1] > cue.loop[0] && Math.abs(cue.loop[1] - cue.loop[0] - cue.seconds) < 0.01)) problems.push(`${name}: its loop points are not ${cue.seconds} s apart`);
	}
	const wanted = new Set(Object.values(CUES).map((cue) => path.join(audio, 'marg', cue.file)));
	for (const file of walk(audio)) if (!wanted.has(file) && !/\.DS_Store$|GREYBOX$/.test(file)) problems.push(`${path.relative(ROOT, file)} is in the package and not in the table`);

	const player = strip(engine);
	if (!/source\.loopStart = start;/.test(player) || !/source\.loopEnd = end;/.test(player)) problems.push('the player does not set both loop points');
	if (/new Audio\(|createMediaElementSource|<audio/.test(strip(all))) problems.push('something is played through an <audio> element: a loop file played whole loses the beat');
	if (!/startLooping\(cue, ready\[index\]!, lowPass, at\)/.test(player)) problems.push('the layers of a track do not start from one `at`');
	for (const [what, value] of [['threshold', '-3'], ['knee', '0'], ['ratio', '20'], ['attack', '0.002'], ['release', '0.08']])
		if (!player.includes(`limiter.${what}.value = ${value};`)) problems.push(`the limiter's ${what} is not ${value}`);

	const code = strip(`${beasts}\n${rewards}`);
	const body = (name) => {
		const from = code.search(new RegExp(`const ${name} = `));
		if (from < 0) throw new Error(`${name} is not in handlers/beasts.ts or rewards.ts any more: this check has to follow it`);
		return code.slice(from, code.indexOf('\n};', from));
	};
	const sounds = (source) => [...source.matchAll(/\bsound\(([^;]*?)\)(?:;|\s)/g)].map((m) => m[1]);
	const shell = body('openShell');
	for (const one of sounds(shell)) if (!/^'snail_(shell|shake|crack)'$/.test(one)) problems.push(`the shell sounds like what is in it: ${one}`);
	const handler = code.slice(code.indexOf('beastReward: async'));
	for (const one of sounds(handler.slice(0, handler.indexOf('switch (bookEvent.reward)')))) if (LEAK.test(one) || /bookEvent/.test(one)) problems.push(`a reward is heard before it is seen: ${one}`);
	for (const one of sounds(body('volleyRest') + body('lookIn'))) if (one !== "'quill_peek'") problems.push(`the quill is heard to strike while it looks in: ${one}`);
	for (const one of sounds(body('fall'))) if (/promised/.test(one)) problems.push(`a falling beast sounds like what it will pay: ${one}`);
	return problems;
};

const sources = {
	engine: read('src/game/audioEngine.ts'),
	beasts: read('src/game/handlers/beasts.ts'),
	rewards: read('src/game/handlers/rewards.ts'),
	cues: read('src/game/sounds.ts'),
	start: read('src/game/utils.ts'),
	win: read('src/components/Win.svelte'),
	all: walk(path.join(ROOT, 'src')).filter((f) => /\.(ts|svelte)$/.test(f) && !f.endsWith('soundCues.ts') && !f.includes('/vendor/')).map((f) => readFileSync(f, 'utf8')).join('\n'),
};
if (process.argv.includes('--prove')) {
	const swap = (key, from, to) => {
		if (!sources[key].includes(from)) throw new Error(`mutation target not found: ${from}`);
		return { ...sources, [key]: sources[key].replace(from, to) };
	};
	const mutations = [
		['a feature is heard in the shell', swap('rewards', "	sound('snail_crack');", "	sound(sealed ? 'badge_gold' : 'snail_crack');")],
		['the reward is heard with its call', swap('rewards', "sound('reward_call');", "sound(bookEvent.reward === 'prize' ? 'prize_show' : 'reward_call');")],
		['the quill is heard to strike as it looks in', swap('beasts', "sound('quill_peek');", "sound('strike_hush');")],
		['loops run over the whole file', swap('engine', 'source.loopEnd = end;', '')],
		['the second layer of GILT TRIP starts on its own', swap('engine', 'startLooping(cue, ready[index]!, lowPass, at)', 'startLooping(cue, ready[index]!, lowPass, ctx.currentTime + index)')],
		// what the game did: nothing was decoded for a round without a feature, and the music was turned down all the same
		['a round without a feature asks for no fanfare', swap('start', "if (level) eventEmitter.broadcast({ type: 'soundFanfares', level });", '')],
		['the fanfares are asked for when the feature opens', swap('cues', "event.type === 'wincap' ? 6 : winLevel > 1 ? winLevel : 0", "event.type === 'freeSpinTrigger' ? 6 : 0")],
		['the last title is forgotten', swap('cues', 'Math.min(4, level - 1)', 'Math.min(4, level - 2)')],
		['the music stops before the fanfare is there', swap('engine', '\t\tif (cues.every((cue) => buffers.has(cue))) start();', '\t\tduck({ db: -80 });\n\t\tif (cues.every((cue) => buffers.has(cue))) start();')],
		['every fanfare is decoded with the page', swap('engine', " && !(HEAVY as CueName[]).includes(name)", '')],
		['a cue nobody plays', { ...sources, all: sources.all.replaceAll("'mult_stamp'", "'fs_count'") }],
	];
	let missed = 0;
	for (const [name, files] of mutations) {
		const problems = await check(files);
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems[0] ?? '-'}`);
		if (!problems.length) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const problems = await check(sources);
try {
	console.log(execFileSync('python3', [path.join(ROOT, 'design/sync_audio.py'), '--check'], { encoding: 'utf8' }).trim());
} catch (error) {
	problems.push(String(error.stderr).trim());
}
if (problems.length) {
	console.error(`FAIL: ${problems.length} sound problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: ${Object.keys(CUES).length} sounds, all there, all played (${SPARE.length} spare); loops run between their points; nothing is heard before it is seen; every banner of the dev books has its fanfares decoded from the start of its round`);
