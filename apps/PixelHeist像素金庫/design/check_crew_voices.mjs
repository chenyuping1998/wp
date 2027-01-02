// The crew's lines: each written one is recorded and heard, nobody talks over anybody, nothing is said twice running.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const need = createRequire(fs.realpathSync(path.join(app, 'node_modules/vite/package.json')));
const out = await need('esbuild').build({ stdin: { contents: "export * from './src/game/crewVoice'; export * from './src/game/crewLines';", resolveDir: app, loader: 'ts' }, bundle: true, write: false, format: 'esm', platform: 'node' });
const m = await import('data:text/javascript;base64,' + Buffer.from(out.outputFiles[0].text).toString('base64'));
const script = JSON.parse(fs.readFileSync(path.join(app, 'design/crew_lines.json'), 'utf8'));
const bad = [];
const words = Object.entries(script).flatMap(([hero, moments]) => typeof moments === 'string' ? [] : Object.entries(moments).flatMap(([moment, said]) => said.map((text, i) => [`${hero}_${moment}_${i + 1}`, text])));
for (const [id, text] of words) {
	if (!(m.CREW_LINES[id] > 0.25 && m.CREW_LINES[id] < 2.6)) bad.push(`${id}: ${m.CREW_LINES[id]} s`);
	if (!fs.existsSync(path.join(app, 'static/assets/audio/pixel_heist/voice', id + '.m4a'))) bad.push(`${id}: no recording`);
	// Stake's table, as far as a thief would use it
	if (/\b(bet|stake|cash|money|pay|paid|payout|buy|cost|credit|deposit|gamble|wager|fund|funds|currency|jackpot)s?\b/i.test(text)) bad.push(`${id}: restricted word in "${text}"`);
}
if (Object.keys(m.CREW_LINES).length !== words.length) bad.push('recordings and script differ');
let seed = 7;
const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const moments = ['hit', 'hit', 'hit', 'cheer', 'tease', 'sigh', 'sigh', 'open', 'big', 'pick'];
for (const turbo of [false, true]) for (const hero of ['hacker', 'locksmith', 'demolition']) {
	const ask = m.createCrewVoice(random), heard = new Set(), last = {};
	let t = 0, end = 0, rank = 0;
	const RANK = { hit: 1, sigh: 1, tease: 2, cheer: 3, big: 4, open: 4, pick: 4 };
	for (let i = 0; i < 4000; i++) {
		t += 300 + random() * 3000;
		const moment = moments[Math.floor(random() * moments.length)];
		const s = ask(hero, moment, t, turbo);
		if (!s) continue;
		if (!s.id.startsWith(`${hero}_${moment}_`)) bad.push(`${s.id} for ${hero} ${moment}`);
		if (t < end && RANK[moment] <= rank) bad.push(`${s.id} talks over an equal`);
		if (last[moment] === s.id) bad.push(`${s.id} twice running`);
		last[moment] = s.id; end = t + (s.lead + s.length) * 1000; rank = RANK[moment]; heard.add(s.id);
	}
	if (heard.size !== m.linesOf(hero).length) bad.push(`${hero}: only ${heard.size} of ${m.linesOf(hero).length} lines are ever heard`);
}
if (bad.length) { console.error([...new Set(bad)].join('\n')); process.exit(1); }
console.log(`OK: ${words.length} crew lines recorded, clean and all heard; nobody talks over an equal or repeats at once`);
