// 2026-12-20: Midnight Bloom's own pack (design/build_bloom_audio.py → static/assets/audio/bloom/).
// Every cue Sound.svelte can play must exist in bloom/ and nothing may point back at the Fang castle pack;
// the pack itself (provenance, mastering, loop seams, phone audibility, 6 MB budget) is checked by verify_bloom_audio.py.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const src=fs.readFileSync(path.join(root,'src/components/Sound.svelte'),'utf8');
const list=src.match(/const CUES = \[([\s\S]*?)\] as const;/);
if(!list)throw new Error('CUES not found');
const cues=new Set([...list[1].matchAll(/'([a-z0-9_]+)'/g)].map(m=>m[1]));
for(const c of cues)if(!fs.existsSync(path.join(root,'static/assets/audio/bloom',`${c}.ogg`)))throw new Error(`${c}: bloom/${c}.ogg missing`);
for(const m of src.matchAll(/'(bloom\/[a-z0-9_]+\.ogg)'/g))if(!fs.existsSync(path.join(root,'static/assets/audio',m[1])))throw new Error(`${m[1]} missing`);
for(const call of src.matchAll(/playCn(?:Sfx|Loop)\(\s*'([^']+)'/g))if(!cues.has(call[1]))throw new Error(`unknown cue ${call[1]}`);
for(let i=1;i<=5;i++)if(!cues.has(`reel_stop_${i}`))throw new Error('five independent reel stops required');
if(/fang3\/|jungle\//.test(src.replace(/\/\/.*$/gm,'')))throw new Error('Sound.svelte still points at an old pack');
const used=fs.readdirSync(path.join(root,'static/assets/audio')).filter(d=>d!=='bloom');
if(used.length)throw new Error(`old audio folders still shipped: ${used.join(', ')} (delete them, they are not played)`);
const py=spawnSync(process.env.PYTHON??'python',[path.join(root,'design/verify_bloom_audio.py'),'--assets-only'],{encoding:'utf8',cwd:path.join(root,'design')});
if(py.status!==0){process.stdout.write(py.stdout??'');process.stderr.write(py.stderr??'');process.exit(1);}
console.log(`check_audio: ${cues.size} bloom cues present; pack provenance, mastering, loops and budget passed`);
