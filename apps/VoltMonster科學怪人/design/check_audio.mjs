import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const src=fs.readFileSync(path.join(root,'src/components/Sound.svelte'),'utf8');
const registry=fs.readFileSync(path.join(root,'src/game/voltAudio.ts'),'utf8');
const files=new Map([...registry.matchAll(/"(\w+)":\s*"(volt\/[^"\n]+)"/g)].map(m=>[m[1],m[2]]));
if(files.size!==70||!src.includes('VOLT_MUSIC_FILES[which]'))throw new Error('Volt registry must wire 67 SFX and three scores');
for(const [name,file] of files)if(!fs.existsSync(path.join(root,'static/assets/audio',file)))throw new Error(`${name}: ${file} missing`);
for(const call of src.matchAll(/(?:playVoltSfx|playVoltLoop|stopVoltLoop)\(\s*'([^']+)'/g))if(!files.has(call[1]))throw new Error(`unknown cue ${call[1]}`);
if(/mummy\/|jungle\//.test(src+registry))throw new Error('inherited runtime audio reference');
if(fs.existsSync(path.join(root,'static/assets/audio/mummy')))throw new Error('retired mummy audio must stay outside runtime assets');
for(let i=1;i<=5;i++)if(!files.has(`reel_stop_${i}`))throw new Error('five independent reel stops required');
const check=spawnSync(process.env.PYTHON??'python',[path.join(root,'design/verify_volt_audio.py')],{encoding:'utf8'});
process.stdout.write(check.stdout??'');if(check.status!==0){process.stderr.write(check.stderr??'');process.exit(1);}
console.log(`check_audio: ${files.size} original Volt files, mastering, provenance and budget passed`);
