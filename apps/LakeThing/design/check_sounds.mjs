#!/usr/bin/env node
/**
 * Gate on the sounds (their list comes with the delivery, new-games/lake-thing/audio):
 *
 *   files     every cue of game/soundCues.ts ships, nothing else does, and they are the delivered ones (design/sync_audio.py)
 *   played    every cue is asked for somewhere; the two that the cap replaces are named in SPARE
 *   loops     every loop has its two points inside the file, the player sets both, and nobody plays a file with <audio>
 *   layers    all layers of a track start from one `at`
 *   no leak   nothing is heard of what the lake brings before the new symbols have landed, nor of a scatter before its reel
 *   fanfares  a round with a banner asks for all that its banners play before its first event, over every dev book; not a file
 *             more, and none of them is decoded with the page (an old phone has no room for them); and nothing is turned
 *             down for a fanfare that cannot be heard yet
 *   the cap   the pages stop in the sound of MAX WIN when they stop on the screen: at all three speeds, counted and not, wherever a tap brings the
 *             end nearer (game/pagesStop.ts), and when its file was decoded late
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

/** the names a line of code can ask for: written out, or put together (`chain_${n}`). Something has to be written out in it: `${what}_${side}` is no sound */
const askedFor = (code) => {
	const literal = new Set([...code.matchAll(/'([a-z][a-z0-9_]+)'/g)].map((m) => m[1]));
	const built = [...code.matchAll(/`([a-z0-9_]*(?:\$\{[^`}]*\}[a-z0-9_]*)+)`/g)].filter((m) => /[a-z]{2}/.test(m[1].replace(/\$\{[^}]*\}/g, ' '))).map((m) => new RegExp(`^${m[1].replace(/\$\{[^}]*\}/g, '[a-z0-9]+')}$`)).filter((rule) => /_/.test(rule.source));
	return (name) => literal.has(name) || built.some((rule) => rule.test(name));
};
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
/** seconds by which the pages may stop sooner or later in the sound than on the screen */
const TOGETHER = 0.06;
const { FOLD_ALL, BIG_WIN } = await import(path.join(ROOT, 'src/game/timing/board.ts'));
const checkCap = async ({ engine, win, pages }) => {
	const problems = [];
	const dir = mkdtempSync(path.join(tmpdir(), 'lake-pages-'));
	writeFileSync(path.join(dir, 'pagesStop.ts'), pages);
	const { createPagesSound, PAGES_STOP } = await import(path.join(dir, 'pagesStop.ts'));
	rmSync(dir, { recursive: true, force: true });
	// as components/Win.svelte tells it: in every frame, and once more as a tap ends it all in FOLD_ALL
	for (const span of [BIG_WIN.fold[0] * 5, 4.1, 6, 9]) for (let tap = 0.05; tap < span + 0.1; tap += 0.05) {
		let t = 0;
		let heard = null;
		const sound = createPagesSound((skip) => (heard = t + PAGES_STOP - skip), () => t);
		for (; t < Math.min(span, tap); t += 1 / 60) sound.runOut(span - t);
		const tapped = tap < span;
		if (tapped) sound.runOut(FOLD_ALL);
		const seen = tapped ? t + FOLD_ALL : span;
		if (heard === null || Math.abs(heard - seen) > TOGETHER) {
			problems.push(`MAX WIN over ${span.toFixed(1)} s, ${tapped ? `tapped ${(span - tap).toFixed(2)} s before its end` : 'not tapped'}: the pages stop ${heard === null ? 'unheard' : `${Math.abs(heard - seen).toFixed(2)} s ${heard > seen ? 'later' : 'sooner'} in the sound than on the screen`}`);
			break;
		}
	}
	const banner = strip(win);
	if (!/\n\t+pagesSound\.runOut\(\(1 - u\) \* span\);/.test(banner) || !/if \(cap\) pagesSound\.runOut\(FOLD_ALL\);/.test(banner) || !/pagesSound\.reset\(\);/.test(banner)) problems.push('the banner does not tell the sound of the pages when they stop, tapped or not');
	if (!/const asked = performance\.now\(\);/.test(strip(engine)) || !/skip: bed \? skip : skip \+ \(performance\.now\(\) - asked\) \/ 1000/.test(strip(engine))) problems.push('MAX WIN decoded late is played from its beginning: its pages stop that much later than on the screen');
	return problems;
};
const checkFanfares = async ({ engine, cues, start, win }) => {
	const problems = [];
	const dir = mkdtempSync(path.join(tmpdir(), 'lake-sound-'));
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

const check = async ({ engine, lake, board, all, ...more }) => {
	const problems = [...(await checkFanfares({ engine, ...more })), ...(await checkCap({ engine, ...more }))];
	const audio = path.join(ROOT, 'static/assets/audio');
	const asked = askedFor(strip(all));
	for (const [name, cue] of Object.entries(CUES)) {
		if (!existsSync(path.join(audio, 'lake', cue.file))) problems.push(`${name}: ${cue.file} does not exist`);
		const played = asked(name);
		if (!played && !SPARE.includes(name)) problems.push(`${name} is delivered and nothing plays it`);
		if (process.argv.includes('--report')) console.log(`${played ? 'played' : 'SPARE '} ${name.padEnd(20)} ${cue.file}`);
		if (cue.loop && !(cue.loop[0] >= 0 && cue.loop[1] > cue.loop[0] && Math.abs(cue.loop[1] - cue.loop[0] - cue.seconds) < 0.01)) problems.push(`${name}: its loop points are not ${cue.seconds} s apart`);
	}
	const wanted = new Set(Object.values(CUES).map((cue) => path.join(audio, 'lake', cue.file)));
	for (const file of walk(audio)) if (!wanted.has(file) && !/\.DS_Store$|GREYBOX$/.test(file)) problems.push(`${path.relative(ROOT, file)} is in the package and not in the table`);

	const player = strip(engine);
	if (!/source\.loopStart = start;/.test(player) || !/source\.loopEnd = end;/.test(player)) problems.push('the player does not set both loop points');
	if (/new Audio\(|createMediaElementSource|<audio/.test(strip(all))) problems.push('something is played through an <audio> element: a loop file played whole loses the beat');
	if (!/startLooping\(cue, ready\[index\]!, lowPass, at\)/.test(player)) problems.push('the layers of a track do not start from one `at`');
	for (const [what, value] of [['threshold', '-3'], ['knee', '0'], ['ratio', '20'], ['attack', '0.002'], ['release', '0.08']])
		if (!player.includes(`limiter.${what}.value = ${value};`)) problems.push(`the limiter's ${what} is not ${value}`);

	const between = (code, from, to) => {
		const [at, end] = [code.indexOf(from), code.indexOf(to, code.indexOf(from))];
		if (at < 0 || end < 0) throw new Error(`"${from}" ... "${to}" is not where it was: this check has to follow it`);
		return code.slice(at, end);
	};
	const sounds = (code) => [...code.matchAll(/\b(?:sound|loop|endLoop|music)\(([^;]*?)\)(?:;|\s)/g)].map((m) => m[1]);
	const blind = sounds(between(strip(lake), 'lakeStir: async', 'const came = '));
	for (const one of blind) if (!/^'lake_(hold_loop|sink)'(, 0\.05)?$/.test(one)) problems.push(`the lake is heard to bring something before it has landed: ${one}`);
	if (blind.length !== 2) problems.push(`${blind.length} sounds before the new symbols have landed, not the breath and the sinking`);
	const deal = between(strip(board), 'reveal: async', 'onReel: (reel) =>');
	for (const one of sounds(deal)) if (one !== 'musicOf(stateGame.view)') problems.push(`a deal is heard before a reel has landed: ${one}`);
	return problems;
};

const sources = {
	engine: read('src/game/audioEngine.ts'),
	lake: read('src/game/handlers/lake.ts'),
	board: read('src/game/handlers/board.ts'),
	cues: read('src/game/sounds.ts'),
	start: read('src/game/utils.ts'),
	win: read('src/components/Win.svelte'),
	pages: read('src/game/pagesStop.ts'),
	all: walk(path.join(ROOT, 'src')).filter((f) => /\.(ts|svelte)$/.test(f) && !f.endsWith('soundCues.ts') && !f.includes('/vendor/')).map((f) => readFileSync(f, 'utf8')).join('\n'),
};
if (process.argv.includes('--prove')) {
	const swap = (key, from, to) => {
		if (!sources[key].includes(from)) throw new Error(`mutation target not found: ${from}`);
		return { ...sources, [key]: sources[key].replace(from, to) };
	};
	const mutations = [
		['bread is heard while the lake still holds its breath', swap('lake', "sound('lake_sink');", "sound(bookEvent.newSymbols[reels[0]][0].name === 'B' ? 'lake_join' : 'lake_sink');")],
		['a scatter is heard as the deal begins', swap('board', "cast('ready');", "cast('ready');\n\t\tif (bookEvent.anticipation.some(Boolean)) loop('tease_loop');")],
		['loops run over the whole file', swap('engine', 'source.loopEnd = end;', '')],
		['the second layer of a track starts on its own', swap('engine', 'startLooping(cue, ready[index]!, lowPass, at)', 'startLooping(cue, ready[index]!, lowPass, ctx.currentTime + index)')],
		// what the game did: nothing was decoded for a round without a feature, and the music was turned down all the same
		['a round without a feature asks for no fanfare', swap('start', "if (level) eventEmitter.broadcast({ type: 'soundFanfares', level });", '')],
		['the fanfares are asked for when the feature opens', swap('cues', "event.type === 'wincap' ? 6 : winLevel > 1 ? winLevel : 0", "event.type === 'freeSpinTrigger' ? 6 : 0")],
		['the last title is forgotten', swap('cues', 'Math.min(4, level - 1)', 'Math.min(4, level - 2)')],
		['the music stops before the fanfare is there', swap('engine', '\t\tif (cues.every((cue) => buffers.has(cue))) start();', '\t\tduck({ db: -80 });\n\t\tif (cues.every((cue) => buffers.has(cue))) start();')],
		['every fanfare is decoded with the page', swap('engine', " && !(HEAVY as CueName[]).includes(name)", '')],
		['the pages of MAX WIN are not told of a tap once they are heard', swap('pages', 'Math.abs(end - stops) < JITTER', 'stops < Infinity')],
		['... or of the tap at all', swap('win', 'if (cap) pagesSound.runOut(FOLD_ALL);', '')],
		['the file of MAX WIN from its beginning, however little is left', swap('pages', 'play(PAGES_STOP - left);', 'play(0);')],
		['... begun as the amount has come to its end', swap('pages', 'left > PAGES_STOP ||', 'left > 0.02 ||')],
		['... and decoded late, from its beginning', swap('engine', 'skip: bed ? skip : skip + (performance.now() - asked) / 1000', 'skip')],
		['a cue nobody plays', { ...sources, all: sources.all.replaceAll("'lake_miss'", "'lake_sink'") }],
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
console.log(`OK: ${Object.keys(CUES).length} sounds, all there, all played (${SPARE.length} spare); loops run between their points; nothing is heard before it is seen; every banner of the dev books has its fanfares decoded from the start of its round; the pages of MAX WIN stop together, tapped or not`);
