// The chords src/game/harmony.ts thinks are playing are the ones build_west_audio.py wrote into the music, and every note the
// board can be asked for lands on them, close to where it was and going up.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const H = await import(pathToFileURL(path.join(root, 'src/game/harmony.ts')).href);
const py = fs.readFileSync(path.join(root, 'design/scarlet/build_west_audio.py'), 'utf8');
const errors = new Set();
const must = (ok, what) => { if (!ok) errors.add(what); };
for (const [tune, name] of [['base', 'BASE'], ['fs_scarlett', 'S_CHORDS'], ['fs_delilah', 'D_CHORDS']]) {
	const bars = py.match(new RegExp(`^${name} = '([^']+)'\\.split\\(\\)`, 'm'))?.[1].split(/\s+/);
	must(bars?.length === 32 && bars.join() === H.BARS[tune].join(), `${tune}: harmony.ts and ${name} are not the same bars`);
	for (let beat = 0; beat < 128; beat += 0.25) {
		const chord = H.chordAt(tune, beat);
		must(chord === H.CHORDS[H.BARS[tune][Math.floor(beat / 4)]], `${tune}: beat ${beat} takes another bar's chord`);
		const at = (m) => chord.includes((m + 1200) % 12);
		for (const midi of [64, 67, 69, 71, 76]) must(at(midi + H.toChord(midi, chord)), `${tune}: note ${midi} misses the chord`);
		const run = [0, 1, 2, 3, 4].map((n) => H.climb(76, n, chord));
		must(run.every((d, i) => at(76 + d) && (!i || d > run[i - 1])) && run[4] <= 17, `${tune}: a climb does not go up the chord (${run})`);
	}
}
const notes = [...py.matchAll(/^\s+'(\w+)': \((\d+), \(([\d, ]+)\)\)/gm), ...py.matchAll(/'(\w+)': \((\d+), \((\d+, \d+, \d+, \d+)\)\)/g)];
for (const [, name, , tones] of notes) if (H.CHORDS[name]) for (const t of tones.split(',')) must(H.CHORDS[name].includes(Number(t) % 12), `${name}: ${t} is not in harmony.ts's chord`);
must(notes.length >= 7, 'the chord table in build_west_audio.py was not found');
if (errors.size) { console.error([...errors].slice(0, 20).join('\n')); process.exit(1); }
console.log('check_harmony: three progressions of 32 bars match the music; every note is in its chord');
