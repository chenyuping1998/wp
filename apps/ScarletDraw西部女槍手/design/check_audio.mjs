// 2027-01-02: Scarlet Draw's own pack (design/scarlet/build_west_audio.py, build_west_voices.py → static/assets/audio/west/).
// Every cue Sound.svelte can play must exist in west/ and nothing may point back at Midnight Bloom's or an older pack;
// the pack itself (provenance, mastering, loop seams, phone audibility, 7 MB budget) is checked by scarlet/verify_west_audio.py.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const src=fs.readFileSync(path.join(root,'src/components/Sound.svelte'),'utf8');
const list=src.match(/const CUES = \[([\s\S]*?)\] as const;/);
if(!list)throw new Error('CUES not found');
const cues=new Set([...list[1].matchAll(/'([a-z0-9_]+)'/g)].map(m=>m[1]));
for(const c of cues)if(!fs.existsSync(path.join(root,'static/assets/audio/west',`${c}.ogg`)))throw new Error(`${c}: west/${c}.ogg missing`);
for(const m of src.matchAll(/'(west\/[a-z0-9_]+\.ogg)'/g))if(!fs.existsSync(path.join(root,'static/assets/audio',m[1])))throw new Error(`${m[1]} missing`);
for(const call of src.matchAll(/playCn(?:Sfx|Loop)\(\s*'([^']+)'/g))if(!cues.has(call[1]))throw new Error(`unknown cue ${call[1]}`);
for(let i=1;i<=5;i++)if(!cues.has(`reel_stop_${i}`))throw new Error('five independent reel stops required');
if(/fang3\/|jungle\/|bloom\//.test(src.replace(/\/\/.*$/gm,'')))throw new Error('Sound.svelte still points at an old pack');
const used=fs.readdirSync(path.join(root,'static/assets/audio')).filter(d=>d!=='west');
if(used.length)throw new Error(`old audio folders still shipped: ${used.join(', ')} (delete them, they are not played)`);
const py=spawnSync(process.env.PYTHON??'python',['-X','utf8',path.join(root,'design/scarlet/verify_west_audio.py')],{encoding:'utf8',cwd:path.join(root,'design/scarlet')});
if(py.status!==0){process.stdout.write(py.stdout??'');process.stderr.write(py.stderr??'');process.exit(1);}
console.log(`check_audio: ${cues.size} west cues present; pack provenance, mastering, loops and budget passed`);
