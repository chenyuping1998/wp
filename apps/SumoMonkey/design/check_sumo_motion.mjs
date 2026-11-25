/** Runtime acceptance: render the actual 4.3 solver and event director, not a
 * separate imitation. Outputs are also consumed by the visual comparison. */
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
const { build } = createRequire(import.meta.resolve('vite'))('esbuild');
import assert from 'node:assert/strict';
const directory=process.argv[2] ? resolve(process.argv[2]) : mkdtempSync(join(tmpdir(),'sumo-motion-check-'));
mkdirSync(directory,{recursive:true});
const out = pathToFileURL(directory+'/');
await build({entryPoints:[new URL('../src/game/sumoMotionScene.ts',import.meta.url).pathname],bundle:true,platform:'node',format:'esm',outfile:new URL('scene.mjs',out).pathname});
const {createSumoMotionScene}=await import(new URL('scene.mjs',out));
const {createSumoMotionDirector}=await import('../src/game/sumoMotionDirector.ts');
const performances=[];const director=createSumoMotionDirector(p=>performances.push(p));
director.reset();director.request('punch');const punch=performances.at(-1);
for(const a of ['punch','acknowledge','celebrate','tease','celebrate'])director.request(a);
assert.equal(performances.length,2,'Rewards restarted/interrupted punch');
// review 2026-11-19 round 4: celebrate is the hand-drawn win pump (CastFrames), queued behind the punch
director.complete(punch.serial);assert.equal(performances.at(-1).frames,'pump','Queued reward did not follow the punch');
const celebration=performances.at(-1);director.request('celebrate');director.request('acknowledge');assert.equal(performances.at(-1),celebration);
director.complete(punch.serial);assert.equal(performances.at(-1),celebration,'Stale completion finished new action');
director.complete(celebration.serial);assert.equal(performances.at(-1).animation,'idle');
director.request('acknowledge');assert.equal(performances.at(-1).animation,'idle_weave');assert.equal(performances.at(-1).duration,1);
director.request('punch');assert.equal(performances.at(-1).animation,'punch','Timed throw did not preempt soft reaction');
director.request('celebrate');director.reset();director.complete(punch.serial);assert.equal(performances.at(-1).animation,'idle','Cast switch retained stale action');
// 11-24: a second sway asked for right after the first ends is let go (the reveal + collection double sway)
{director.reset();director.request('acknowledge');const ack=performances.at(-1);assert.equal(ack.animation,'idle_weave');director.complete(ack.serial);assert.equal(performances.at(-1).animation,'idle');director.request('acknowledge');assert.equal(performances.at(-1).animation,'idle','A sway right after a sway restarted the weave');director.reset();}
const report={director:'passed',casts:{}};
for(const cast of ['mg','fg']){
 const before=JSON.parse(readFileSync(new URL(`../src/game/sumoMotion_${cast}.json`,import.meta.url)));
 const scene=createSumoMotionScene(cast);
 const sample=()=>({frame:scene.parts.map(p=>Array.from(p.matrix)),mesh:Array.from(scene.parts.find(p=>p.mesh).vertices)});
 const native={...before,clips:{}};let maxDelta=0;
 for(const [name,clip] of Object.entries(before.clips)){
  const frames=[],meshFrames={arm_front_upper:[]};
  for(let i=0;i<clip.frames.length;i++){
   scene.seek(name,Math.min(i/30,clip.duration),false);const pose=sample();frames.push(pose.frame);meshFrames.arm_front_upper.push(pose.mesh);
   maxDelta=Math.max(maxDelta,...pose.frame.flatMap((v,j)=>v.map((x,k)=>Math.abs(x-clip.frames[i][j][k]))),...pose.mesh.map((x,j)=>Math.abs(x-clip.meshFrames.arm_front_upper[i][j])));
  }
  native.clips[name]={...clip,frames,meshFrames};
 }
 assert.ok(maxDelta<.08,`${cast}: authored poses changed ${maxDelta}`);
 const scenarios={
  rewards:[['idle',1.3],['idle_weave',.8],['idle',.4],['punch',.9],['celebrate',1.2],['idle',.7]],
  feature:[['idle',.8],['celebrate',.24],['punch',.9],['idle',.5]],
 };
 const sequences={...before,clips:{}};
 for(const [name,steps] of Object.entries(scenarios)){
  const s=createSumoMotionScene(cast),frames=[],meshFrames={arm_front_upper:[]},labels=[];
  for(const [action,seconds] of steps){s.play(action,action==='idle');for(let i=0;i<Math.ceil(seconds*60);i++){s.update(1/60);frames.push(s.parts.map(p=>Array.from(p.matrix)));meshFrames.arm_front_upper.push(Array.from(s.parts.find(p=>p.mesh).vertices));labels.push({action,time:s.time});}}
  sequences.clips[name]={duration:frames.length/60,fps:60,frames,meshFrames,labels};
 }
 writeFileSync(new URL(`${cast}-native.json`,out),JSON.stringify(native));
 writeFileSync(new URL(`${cast}-sequences.json`,out),JSON.stringify(sequences));
 report.casts[cast]={authored_pose_max_delta:maxDelta,frames:Object.values(sequences.clips).reduce((n,c)=>n+c.frames.length,0)};
}
writeFileSync(new URL('runtime-check.json',out),JSON.stringify(report,null,2));console.log(report);
const geometry=spawnSync('/Applications/anaconda3/bin/python3',[new URL('./check_sumo_shoulders.py',import.meta.url).pathname,'--runtime',directory,'--report',join(directory,'native-geometry.json')],{stdio:'inherit'});
if(!process.argv[2])rmSync(directory,{recursive:true,force:true});
assert.equal(geometry.status,0,'Native runtime shoulder geometry failed');
