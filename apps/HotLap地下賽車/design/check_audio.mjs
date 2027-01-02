// 2026-12-27: HOT LAP's own pack (design/build_hotlap_audio.py -> design/source/hotlap_audio/out -> static/assets/audio/hotlap/).
// Every cue Sound.svelte can play must exist, match the manifest and be the file the generator wrote; nothing may point at an
// older game's pack. Peaks, loop seams and the 6 MB budget: verify_hotlap_audio.py. After a rebuild: node design/check_audio.mjs --install
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const at = (...p) => path.join(root, ...p);
const live = at('static/assets/audio/hotlap'), made = at('design/source/hotlap_audio/out');
const fail = (m) => { throw new Error(m); };
const src = fs.readFileSync(at('src/components/Sound.svelte'), 'utf8');
const M = JSON.parse(fs.readFileSync(at('design/source/hotlap_audio/manifest.json'), 'utf8'));
const cues = new Set([...(src.match(/const CUES = \[([\s\S]*?)\] as const;/) ?? fail('CUES not found'))[1].matchAll(/'([a-z0-9_]+)'/g)].map((m) => m[1]));
const music = [...src.matchAll(/'hotlap\/(bgm_[a-z_]+)\.ogg'/g)].map((m) => m[1]);
if (new Set(music).size !== 3) fail('three BGMs expected');
const lines = ['opening', 'pick', 'cast', 'moon', 'fg', 'fgexit', 'idle1', 'idle2', 'idle3',
	'spin1', 'spin2', 'spin3', 'inside1', 'inside2', 'inside3', 'inside4'];
const dialogue = lines.flatMap(line => ['roxy', 'jade'].map(role => `voice_${line}_${role}`));
const wanted = new Set([...cues, ...music, ...dialogue]);
if (process.argv.includes('--install')) {
	fs.mkdirSync(live, { recursive: true });
	for (const n of wanted) fs.copyFileSync(path.join(made, `${n}.ogg`), path.join(live, `${n}.ogg`));
}
for (const n of wanted) {
	if (!M[n]) fail(`${n}: not in the manifest`);
	if (!fs.existsSync(path.join(live, `${n}.ogg`))) fail(`${n}: hotlap/${n}.ogg missing`);
	if (!fs.readFileSync(path.join(live, `${n}.ogg`)).equals(fs.readFileSync(path.join(made, `${n}.ogg`)))) fail(`${n}: static copy is not the generated file (run --install)`);
}
for (const n of Object.keys(M)) if (!wanted.has(n)) fail(`${n}: made but never played`);
for (const f of fs.readdirSync(live)) if (!wanted.has(f.replace(/\.ogg$/, ''))) fail(`${f}: shipped but never played`);
const gains = src.match(/const GAIN[^=]*=\{([\s\S]*?)\};/)[1];
for (const n of cues) { const g = Number(gains.match(new RegExp(`\\b${n}:([.\\d]+)`))?.[1] ?? 0.8); if (g !== M[n].gain) fail(`${n}: gain ${g} but manifest ${M[n].gain}`); }
for (const call of src.matchAll(/playCn(?:Sfx|Loop)\(\s*'([^']+)'/g)) if (!cues.has(call[1])) fail(`unknown cue ${call[1]}`);
if (/fang3\/|bloom\/|jungle\//.test(src)) fail('Sound.svelte still points at an old pack');
const old = fs.readdirSync(at('static/assets/audio')).filter((d) => d !== 'hotlap');
if (old.length) fail(`old audio folders still shipped: ${old.join(', ')}`);
const py = spawnSync(process.env.PYTHON ?? 'python', [at('design/verify_hotlap_audio.py')], { encoding: 'utf8' });
if (py.status !== 0) { process.stdout.write(py.stdout ?? ''); process.stderr.write(py.stderr ?? ''); process.exit(1); }
console.log(`check_audio: ${wanted.size} files present, match the generator and the manifest; levels, loops and budget passed`);
