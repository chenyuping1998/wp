// Sumo Monkey sound wiring cross-check (2026-11-19).
//
// design/check_audio.mjs only sees CN_SFX_FILES and literal playCnSfx('…')
// calls. This walks everything else the new Sound.svelte depends on, all of
// which would fail silently at runtime (a missing take, a stem path, a cue
// name raised in src that nothing maps):
//
//   1. CnSfxName union  ==  CN_SFX_FILES keys, and every file is on disk
//   2. every file in static/assets/audio/sumo is referenced (no orphans)
//   3. SFX_FIRST, TAKES (and the _b/_c takes they imply), COALESCE_MS,
//      MASCOT_VOICE_CUE and SPRITE_TO_CN targets are all CN_SFX_FILES keys
//   4. MUSIC stems exist; loop lengths equal generate_sumo_music.py LOOPS
//   5. every SoundEffectName in sound.ts has a SPRITE_TO_CN entry
//   6. every sound name src/ raises (soundOnce/soundLoop/soundStop/soundMusic
//      names, plus every 'sound…' event type) is a known name / handled event
//   7. sounds.json (the sprite stub assets.ts preloads) has every SoundName
//   8. nothing in src/ still points at assets/audio/sushi
//
// Usage: node design/check_sumo_audio_wiring.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => fs.readFileSync(path.join(app, p), 'utf8');
const sound = read('src/components/Sound.svelte');
const soundTs = read('src/game/sound.ts');
const music = read('design/generate_sumo_music.py');
const AUDIO = path.join(app, 'static/assets/audio');
let fails = 0;
const fail = (m) => {
	console.error('FAIL', m);
	fails++;
};

const block = (re, label) => {
	const m = sound.match(re);
	if (!m) {
		fail(`could not find ${label} in Sound.svelte`);
		return '';
	}
	return m[1];
};

// 1. union == map, files on disk
const union = new Set([...block(/type CnSfxName =([\s\S]*?);/, 'CnSfxName').matchAll(/'([a-z0-9_]+)'/g)].map((m) => m[1]));
const files = new Map(
	[...block(/const CN_SFX_FILES: Record<CnSfxName, string> = \{([\s\S]*?)\n\t\};/, 'CN_SFX_FILES').matchAll(/^\s*(\w+):\s*'([^']+)'/gm)].map((m) => [m[1], m[2]]),
);
for (const n of union) if (!files.has(n)) fail(`CnSfxName '${n}' has no CN_SFX_FILES entry`);
for (const n of files.keys()) if (!union.has(n)) fail(`CN_SFX_FILES '${n}' is not in CnSfxName`);
for (const [n, f] of files) {
	if (!fs.existsSync(path.join(AUDIO, f))) fail(`${n} -> assets/audio/${f} is missing`);
	if (!f.startsWith('sumo/')) fail(`${n} -> ${f} is outside the sumo set`);
}

// 4. music
const loops = Object.fromEntries([...music.matchAll(/'(bgm_\w+)': ([0-9.]+)/g)].map((m) => [m[1], Number(m[2])]));
const musicBlock = block(/const MUSIC = \{([\s\S]*?)\} as const;/, 'MUSIC');
const stems = [...musicBlock.matchAll(/'(sumo\/bgm_[a-z0-9_]+\.m4a)'/g)].map((m) => m[1]);
if (stems.length !== 6) fail(`expected 6 MUSIC stems, found ${stems.length}`);
for (const s of stems) if (!fs.existsSync(path.join(AUDIO, s))) fail(`MUSIC stem ${s} is missing`);
const base = musicBlock.match(/base:\s*\{\s*loop:\s*([0-9.]+)/);
const free = musicBlock.match(/freespin:\s*\{\s*loop:\s*([0-9.]+)/);
if (!base || Number(base[1]) !== loops.bgm_main) fail(`MUSIC.base.loop ${base?.[1]} != LOOPS.bgm_main ${loops.bgm_main}`);
if (!free || Number(free[1]) !== loops.bgm_fs) fail(`MUSIC.freespin.loop ${free?.[1]} != LOOPS.bgm_fs ${loops.bgm_fs}`);

// 2. orphans
const referenced = new Set([...files.values(), ...stems]);
for (const f of fs.readdirSync(path.join(AUDIO, 'sumo'))) {
	if (!/\.(wav|m4a)$/.test(f)) continue;
	if (!referenced.has(`sumo/${f}`)) fail(`static/assets/audio/sumo/${f} is not referenced by Sound.svelte`);
}

// 3. every other name Sound.svelte uses
const keysOf = (src) => [...src.matchAll(/(\w+):/g)].map((m) => m[1]);
const first = [...block(/const SFX_FIRST: CnSfxName\[\] = \[([\s\S]*?)\];/, 'SFX_FIRST').matchAll(/'([a-z0-9_]+)'/g)].map((m) => m[1]);
for (const n of first) if (!files.has(n)) fail(`SFX_FIRST '${n}' is not a cue`);
const takesSrc = block(/const TAKES: Partial<Record<CnSfxName, number>> = \{([\s\S]*?)\};/, 'TAKES');
for (const [, n, k] of takesSrc.matchAll(/(\w+): (\d)/g)) {
	for (const suf of ['', '_b', '_c'].slice(0, Number(k))) if (!files.has(n + suf)) fail(`TAKES ${n} x${k} needs '${n + suf}'`);
}
for (const n of keysOf(block(/const COALESCE_MS: Partial<Record<CnSfxName, number>> = \{([\s\S]*?)\};/, 'COALESCE_MS')))
	if (!files.has(n)) fail(`COALESCE_MS '${n}' is not a cue`);
for (const m of block(/const MASCOT_VOICE_CUE: Record<MascotVoice, CnSfxName> = \{([^}]*)\}/, 'MASCOT_VOICE_CUE').matchAll(/'([a-z0-9_]+)'/g))
	if (!files.has(m[1])) fail(`MASCOT_VOICE_CUE -> '${m[1]}' is not a cue`);
const spriteSrc = block(/\| null\n\t> = \{([\s\S]*?)\n\t\};/, 'SPRITE_TO_CN');
const spriteMap = new Map([...spriteSrc.matchAll(/^\s*(\w+): (null|\{ name: '([a-z0-9_]+)')/gm)].map((m) => [m[1], m[3] ?? null]));
for (const [k, v] of spriteMap) if (v && !files.has(v)) fail(`SPRITE_TO_CN ${k} -> '${v}' is not a cue`);
const played = [...sound.matchAll(/play(?:CnSfx|CnSfxLayered|CnLoop)\(\s*'([a-z0-9_]+)'/g)].map((m) => m[1]);
for (const n of played) if (!files.has(n)) fail(`play…('${n}') is not a cue`);
for (const n of [...sound.matchAll(/(?:stopCnLoop|stopCnSfx)\(\s*'([a-z0-9_]+)'/g)].map((m) => m[1]))
	if (!files.has(n)) fail(`stop…('${n}') is not a cue`);

// 5. every SoundEffectName mapped
const tsUnion = (name) => {
	const m = soundTs.match(new RegExp(`export type ${name} =([\\s\\S]*?);`));
	return m ? [...m[1].matchAll(/'([a-z0-9_]+)'/g)].map((x) => x[1]) : [];
};
const sfxNames = tsUnion('SoundEffectName');
const musicNames = tsUnion('MusicName');
for (const n of sfxNames) if (!spriteMap.has(n)) fail(`SoundEffectName '${n}' has no SPRITE_TO_CN entry`);
for (const n of ['sfx_shiko_stomp', 'sfx_salt_throw', 'sfx_crowd_cheer', 'sfx_win_pop'])
	if (!sfxNames.includes(n) || !spriteMap.get(n)) fail(`new cue ${n} is not wired`);

// 6. what src/ raises
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
const srcFiles = walk(path.join(app, 'src')).filter((f) => /\.(ts|svelte)$/.test(f) && !f.endsWith('components/Sound.svelte'));
const handled = new Set([...sound.matchAll(/^\t\t(\w+): /gm)].map((m) => m[1]));
const raisedEvents = new Set();
const raisedNames = new Set();
for (const f of srcFiles) {
	const t = fs.readFileSync(f, 'utf8');
	for (const m of t.matchAll(/type:\s*'(sound[A-Z]\w*)'/g)) raisedEvents.add(m[1]);
	for (const m of t.matchAll(/'((?:sfx|bgm|jng|tumble)_[a-z0-9_]+)'/g)) raisedNames.add(m[1]);
}
// shared packages raise these three
for (const e of ['soundPressGeneral', 'soundPressBet', 'soundBetMode']) raisedEvents.add(e);
for (const e of raisedEvents) if (!handled.has(e)) fail(`src raises '${e}' but Sound.svelte does not handle it`);
for (const n of raisedNames) {
	if (sfxNames.includes(n)) {
		if (!spriteMap.get(n) && !['sfx_anticipation', 'sfx_bigwin_coinloop'].includes(n)) fail(`src uses '${n}', which plays nothing`);
	} else if (!musicNames.includes(n)) fail(`src uses '${n}', which is not a SoundName`);
}

// 7. sprite stub
const spriteJson = JSON.parse(fs.readFileSync(path.join(AUDIO, 'sounds.json'), 'utf8'));
for (const n of [...sfxNames, ...musicNames]) if (!(n in spriteJson.sprite)) fail(`sounds.json has no '${n}'`);

// 8. stale references
for (const f of walk(path.join(app, 'src'))) if (/assets\/audio\/sushi|'sushi\/[a-z_]+\.(wav|m4a)'/.test(fs.readFileSync(f, 'utf8'))) fail(`${path.relative(app, f)} still references the Sushi audio`);
if (fs.existsSync(path.join(AUDIO, 'sushi'))) fail('static/assets/audio/sushi still exists');

if (fails) {
	console.error(`check_sumo_audio_wiring: ${fails} problem(s)`);
	process.exit(1);
}
console.log(
	`OK: ${files.size} cues on disk and in sync, ${stems.length} stems (loops ${loops.bgm_main}/${loops.bgm_fs} s), ` +
		`${spriteMap.size} SoundEffectNames mapped, ${raisedEvents.size} events + ${raisedNames.size} names raised in src all handled, no orphans`,
);
