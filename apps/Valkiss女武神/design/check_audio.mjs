// 2026-12-28: VALKISS's own pack (design/build_valkiss_audio.py -> design/source/valkiss_audio/out -> static/assets/audio/valkiss/).
// Every cue Sound.svelte can play must exist, match the manifest and be the file the generator wrote; nothing may point at an
// older game's pack. Peaks, loop seams and the 6 MB budget: verify_valkiss_audio.py. After a rebuild: node design/check_audio.mjs --install
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const at = (...p) => path.join(root, ...p);
const live = at('static/assets/audio/valkiss'), made = at('design/source/valkiss_audio/out');
const fail = (m) => { throw new Error(m); };
const src = fs.readFileSync(at('src/components/Sound.svelte'), 'utf8');
const doc = JSON.parse(fs.readFileSync(at('design/source/valkiss_audio/manifest.json'), 'utf8'));
const M = { ...doc.music, ...doc.sfx };
const cues = new Set([...(src.match(/const CUES = \[([\s\S]*?)\] as const;/) ?? fail('CUES not found'))[1].matchAll(/'([a-z0-9_]+)'/g)].map((m) => m[1]));
const music = [...src.matchAll(/'valkiss\/(bgm_[a-z_]+)\.ogg'/g)].map((m) => m[1]);
if (new Set(music).size !== 3) fail('three BGMs expected');
const wanted = new Set([...cues, ...music]);
// the valkyries' lines: delivered in voice/out, levelled by VOICE_GAIN
const V = JSON.parse(fs.readFileSync(at('design/source/valkiss_audio/voice/voice_manifest.json'), 'utf8')).voice;
const said = new Set([...src.match(/const VOICE_GAIN[^=]*=\{([^}]*)\}/)[1].matchAll(/(\w+):/g)].map((m) => `voice_${m[1]}`));
const voiceFile = (n) => at('design/source/valkiss_audio/voice/out', `${n}.ogg`);
if (process.argv.includes('--install')) {
	fs.mkdirSync(live, { recursive: true });
	for (const n of wanted) fs.copyFileSync(path.join(made, `${n}.ogg`), path.join(live, `${n}.ogg`));
	for (const n of said) fs.copyFileSync(voiceFile(n), path.join(live, `${n}.ogg`));
}
for (const n of Object.keys(V)) if (!said.has(n)) fail(`${n}: delivered but has no gain in Sound.svelte`);
for (const n of said) if (!V[n] || !fs.existsSync(path.join(live, `${n}.ogg`)) || !fs.readFileSync(path.join(live, `${n}.ogg`)).equals(fs.readFileSync(voiceFile(n)))) fail(`${n}: static copy missing or not the delivered line`);
for (const n of wanted) {
	if (!M[n]) fail(`${n}: not in the manifest`);
	if (!fs.existsSync(path.join(live, `${n}.ogg`))) fail(`${n}: valkiss/${n}.ogg missing`);
	if (!fs.readFileSync(path.join(live, `${n}.ogg`)).equals(fs.readFileSync(path.join(made, `${n}.ogg`)))) fail(`${n}: static copy is not the generated file (run --install)`);
}
for (const n of Object.keys(M)) if (!wanted.has(n)) fail(`${n}: made but never played`);
for (const f of fs.readdirSync(live)) if (!wanted.has(f.replace(/\.ogg$/, '')) && !said.has(f.replace(/\.ogg$/, ''))) fail(`${f}: shipped but never played`);
const gains = src.match(/const GAIN[^=]*=\{([\s\S]*?)\};/)[1];
for (const n of cues) { const g = Number(gains.match(new RegExp(`\\b${n}:([.\\d]+)`))?.[1] ?? 0.8); if (Math.abs(g - M[n].gain) > 1e-4) fail(`${n}: gain ${g} but manifest ${M[n].gain}`); }
for (const call of src.matchAll(/playCn(?:Sfx|Loop)\(\s*'([^']+)'/g)) if (!cues.has(call[1])) fail(`unknown cue ${call[1]}`);
const clock = fs.readFileSync(at('src/game/musicClock.ts'), 'utf8');
for (const [k, n] of [['base', 'bgm_main'], ['freespin', 'bgm_fs_sigrun'], ['freespin', 'bgm_fs_freya']]) if (!clock.includes(`${k}: 60 / ${M[n].bpm}`)) fail(`musicClock ${k}: not ${M[n].bpm} BPM`);
if (/fang3\/|bloom\/|jungle\//.test(src)) fail('Sound.svelte still points at an old pack');
const old = fs.readdirSync(at('static/assets/audio')).filter((d) => d !== 'valkiss');
if (old.length) fail(`old audio folders still shipped: ${old.join(', ')}`);
const py = spawnSync(process.env.PYTHON ?? 'python', [at('design/verify_valkiss_audio.py')], { encoding: 'utf8' });
if (py.status !== 0) { process.stdout.write(py.stdout ?? ''); process.stderr.write(py.stderr ?? ''); process.exit(1); }
console.log(`check_audio: ${wanted.size} files and ${said.size} spoken lines present, match the generator and the manifest; levels, loops and budget passed`);
