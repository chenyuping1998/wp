/** Rebuild the current cast with the official spine-motion CLI.
 * Recipes live beside the installed source layers. Never regenerate from the
 * superseded 10-24 staging folder or silently substitute a different recipe.
 */
import {readFileSync,writeFileSync,copyFileSync,rmSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {skinShoulder} from './sumo_skin_shoulders.ts';
const design=dirname(fileURLToPath(import.meta.url));
const noGif=process.argv.includes('--no-gif');
const weights=spawnSync('/Applications/anaconda3/bin/python3',[join(design,'sumo_shoulder_weights.py')],{stdio:'inherit'});
if(weights.status!==0)throw new Error('Shoulder weight generation failed');
for(const cast of ['mg','fg']){
 const source=join(design,'sumo_cast',cast,'layers');
 const output=join(design,'sumo_cast',cast,`${cast}_spine`);
 const cli=spawnSync(process.execPath,[
  '/Users/stone/tools/spine-generator/bin/spine-motion.js','character',source,
  '--name',cast,'-o',output,'--joints',join(source,'joints.json'),
  '--params',join(source,'motion.params.json'),
  ...(noGif?['--no-gif']:[]),
 ],{stdio:'inherit'});
 if(cli.status!==0)throw new Error(`${cast}: spine-motion CLI failed`);
 copyFileSync(join(source,'motion.params.json'),join(output,'motion.params.json'));
 copyFileSync(join(source,'layers.json'),join(output,'layers.json'));
 // The superseded API wrapper emitted this with hard-coded recipes. The CLI
 // report above is authoritative; never ship the old parameter/check record.
 rmSync(join(output,'motion-check.json'),{force:true});
 rmSync(join(output,`${cast}.check.md`),{force:true});
 if(noGif)rmSync(join(output,'預覽.gif'),{force:true});
 const report=readFileSync(join(output,'報告.md'),'utf8');
 if(!report.includes('**結論：可以用。**'))
  throw new Error(`${cast}: inspect and repair art/rig warnings in ${output}/報告.md`);
 // 2026-11-18: shoulderF sits on the drawn deltoid centre (the old low pivot swung the
 // cap onto the chest). The kit derives throw targets from arm length, so the longer
 // upper arm would lengthen punch/hit and widen the envelope (= smaller cast in game).
 // Keep the approved v22 front-glove paths frame-identical; celebrate keeps the kit's
 // version (the old path would fold the elbow tighter than drawn).
 const keep=JSON.parse(readFileSync(join(design,'sumo_cast',cast,'approved-fist-tracks.json'),'utf8'));
 const rigPath=join(output,`${cast}.json`),rig=JSON.parse(readFileSync(rigPath,'utf8'));
 for(const [name,tracks] of Object.entries(keep.animations)){
  const bones=rig.animations[name]?.bones;
  if(!bones?.[keep.bone])throw new Error(`${cast}: ${name} has no ${keep.bone} track to restore`);
  bones[keep.bone]=tracks;
 }
 writeFileSync(rigPath,JSON.stringify(rig,null,2));
 skinShoulder(join(design,'sumo_cast',cast),output,cast);
 // 2026-11-26: the spin crouch ('ready') is not a kit preset; it is written onto the rig after the kit, so a
 // regeneration keeps it (design/sumo_add_ready.py, both casts, in place)
 // The official report checks the retained bones and motions. Mesh acceptance
 // is the actual runtime bake + shoulder QA; its rendering replaces this GIF.
 rmSync(join(output,'預覽.gif'),{force:true});
}
const ready=spawnSync('/Applications/anaconda3/bin/python3',[join(design,'sumo_add_ready.py')],{stdio:'inherit'});
if(ready.status!==0)throw new Error('ready clip failed');
// 2026-12-02: punch arm swap (hand-drawn punching arm shown while the elbow is open; design/sumo_add_punch_arm.py)
const punchArm=spawnSync('/Applications/anaconda3/bin/python3',[join(design,'sumo_add_punch_arm.py')],{stdio:'inherit'});
if(punchArm.status!==0)throw new Error('punch arm swap failed');
