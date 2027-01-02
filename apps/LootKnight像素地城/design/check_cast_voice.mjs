// The figures' lines (design/voice_lines.json, src/game/castVoice.ts, src/game/castVoices.ts).
//
//   node design/check_cast_voice.mjs
//
// - every cue the game asks for exists, has words for whoever can be asked, and every cue is asked for somewhere;
// - no restricted word (Stake's table, design/check_social_words.mjs) and nothing that urges to go on is spoken;
// - a recorded line has its file, a sane length and a mouth as long as the line;
// - an hour of play: nobody talks over a more important line, a remark keeps its distance, no line twice in a row,
//   turbo leaves the small ones out.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (file) => fs.readFileSync(path.join(app, file), 'utf8');
const { VOICE_CUES, VOICE_LINES, MOUTH_MS, createVoiceDirector } = await import(new URL('../src/game/castVoice.ts', import.meta.url));
const problems = [];
const fail = (message) => problems.push(message);
const lines = JSON.parse(read('design/voice_lines.json')).lines.map(([id, who, cue, text]) => ({ id, who, cue, text }));

// who can be asked for what: the free games have the boss beside the board, and no base-game cue
const BOTH = ['cut', 'leap', 'haul', 'dash', 'duel', 'tease', 'teaseLost', 'nothing', 'big', 'super', 'mega', 'max'];
const KNIGHT = ['enter', 'back', 'door', 'gate', 'gateLair', 'idle', 'duelWon'];
const BOSS = ['greetDeep', 'greetLair', 'more', 'slash', 'leave', 'duelLost'];
const needed = [...BOTH.flatMap((cue) => [`driver:${cue}`, `rival:${cue}`]), ...KNIGHT.map((cue) => `driver:${cue}`), ...BOSS.map((cue) => `rival:${cue}`)];
const have = new Set(lines.map((line) => `${line.who}:${line.cue}`));
for (const key of needed) if (!have.has(key)) fail(`no words for ${key}`);
for (const key of have) if (!needed.includes(key)) fail(`words for ${key}, which the game never asks for`);
if (new Set(lines.map((line) => line.id)).size !== lines.length) fail('two lines share an id');
if (new Set(lines.map((line) => line.text)).size !== lines.length) fail('two lines say the same');

const walk = (dir) => fs.readdirSync(path.join(app, dir), { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? walk(`${dir}/${entry.name}`) : /\.(ts|svelte)$/.test(entry.name) ? [`${dir}/${entry.name}`] : []));
const asked = new Set();
for (const file of walk('src'))
	for (const [, body] of read(file).matchAll(/type: 'soundVoice',\s*cue: ([^\n]*)/g)) for (const [, cue] of body.split(/, (?:who|at|delay):/)[0].matchAll(/'(\w+)'/g)) if (cue in VOICE_CUES) asked.add(cue);
for (const cue of Object.keys(VOICE_CUES)) if (!asked.has(cue)) fail(`cue ${cue} is never asked for`);

// words
const table = read('design/check_social_words.mjs').match(/const RESTRICTED = \{[\s\S]*?\n\};/)[0];
const restricted = [...table.matchAll(/^\t(?:'([^']+)'|(\w+)):/gm)].map((m) => m[1] ?? m[2]);
if (restricted.length < 30) fail('cannot read the restricted words');
const URGING = ['spin', 'again', 'almost', 'so close', 'one more', 'try', 'lucky', 'luck', 'jackpot', 'loser', 'lose', 'lost', 'kill', 'war'];
for (const line of lines)
	for (const word of [...restricted, ...URGING]) {
		if (line.id === 'k_duel_2' && word === 'again') continue; // "You again?", to the boss
		if (new RegExp(`\\b${word}\\b`, 'i').test(line.text)) fail(`${line.id} says "${word}": ${line.text}`);
	}

// recordings
const ids = new Map(lines.map((line) => [line.id, line]));
for (const [id, line] of Object.entries(VOICE_LINES)) {
	const word = ids.get(id);
	if (!word) fail(`${id} is recorded but not written`);
	else if (word.who !== line.who || word.cue !== line.cue) fail(`${id}: castVoices.ts is older than voice_lines.json`);
	const file = `static/assets/audio/loot_knight/voice/${id}.m4a`;
	if (!fs.existsSync(path.join(app, file))) fail(`${id}: no file`);
	if (!(line.s > 0.15 && line.s <= 3.4)) fail(`${id} lasts ${line.s} s`);
	if (Math.abs(line.mouth.length * MOUTH_MS - line.s * 1000) > 2 * MOUTH_MS) fail(`${id}: the mouth is not as long as the line`);
	if (!/[12]/.test(line.mouth)) fail(`${id}: the mouth never opens`);
}

// an hour of it, with every line recorded
const all = Object.fromEntries(lines.map((line) => [line.id, { who: line.who, cue: line.cue, s: 0.5 + line.text.length * 0.05, gain: 1, mouth: '' }]));
let seed = 7;
const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
for (const quick of [false, true]) {
	const director = createVoiceDirector(all, random);
	let last = null;
	const before = {};
	for (let t = 0; t < 3.6e6; t += quick ? 900 : 1600) {
		// (now and then the player puts the game down: that is when the knight talks to himself)
		const alone = !quick && t % 300000 < 1600;
		if (alone) t += 24000;
		const key = alone ? 'driver:idle' : needed[Math.floor(random() ** 2 * needed.length)];
		const [who, cue] = key.split(':');
		const spoken = director.ask(cue, who, t, quick);
		if (!spoken) continue;
		const { rank } = VOICE_CUES[cue];
		if (spoken.line.who !== who || spoken.line.cue !== cue) fail(`asked ${key}, got ${spoken.id}`);
		if (last && t < last.end && (rank < 3 || rank < last.rank)) fail(`${spoken.id} talks over ${last.id}`);
		if (last && rank === 1 && t - last.end < 4000) fail(`${spoken.id} comes ${Math.round(t - last.end)} ms after ${last.id}`);
		if (quick && rank === 1) fail(`${spoken.id} in turbo`);
		if (before[key] === spoken.id && lines.filter((line) => `${line.who}:${line.cue}` === key).length > 1) fail(`${spoken.id} twice in a row`);
		before[key] = spoken.id;
		last = { ...spoken, rank };
	}
	if (problems.length > 20) break;
}

// every line gets its turn when its cue comes round
const calm = createVoiceDirector(all, random);
const heard = new Set();
for (let round = 0; round < 40; round++) needed.forEach((key, i) => heard.add(calm.ask(key.split(':')[1], key.split(':')[0], (round * needed.length + i) * 10000)?.id));
for (const line of lines) if (!heard.has(line.id)) fail(`${line.id} never gets its turn`);

if (problems.length) {
	console.error(`check_cast_voice: ${problems.length} problem(s)`);
	for (const problem of problems.slice(0, 30)) console.error('  ' + problem);
	process.exit(1);
}
console.log(`check_cast_voice: ${lines.length} lines written, ${Object.keys(VOICE_LINES).length} recorded, ${Object.keys(VOICE_CUES).length} cues, all in order`);
