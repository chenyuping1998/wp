// Actor-specific timing and overlap, baked against the game's actual Spine 4.2 runtime.
// The original template, mesh weights, IK constraints and art remain preserved.
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {core42} from '../../../tools/mascot-rig/lib/kit.ts';
import {actingTrack} from '../src/game/fangActing.ts';
import {COUNT_CLIPS,COUNT_POINT_TIME,COUNT_RELEASE_TIME} from '../src/game/countPerformance.ts';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),source=path.join(root,'design/source/fang_delivery/character_v3'),out=path.join(root,'static/assets/spines/fangCount');fs.mkdirSync(source,{recursive:true});
const original=JSON.parse(fs.readFileSync(path.join(root,'design/source/fang_delivery/mascot_built/game/fangCount.json'))),runtime=JSON.parse(fs.readFileSync(path.join(out,'fangCount.json')));
const core=await core42(),atlas=new core.TextureAtlas(fs.readFileSync(path.join(out,'fangCount.atlas'),'utf8')),data=new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(original),sk=new core.Skeleton(data);
const round=v=>Math.round(v*1e5)/1e5,clamp=p=>Math.max(0,Math.min(1,p)),curve=(p,keys)=>actingTrack(p,keys);
const sample=(name,time,bone,channel)=>{sk.setToSetupPose();data.findAnimation(name).apply(sk,0,time,false,[],1,core.MixBlend.setup,core.MixDirection.mixIn);const b=sk.findBone(bone),d=b.data;return channel==='rotate'?b.rotation-d.rotation:channel==='translatex'?b.x-d.x:channel==='translatey'?b.y-d.y:channel==='scalex'?b.scaleX/d.scaleX:b.scaleY/d.scaleY;};
const channels={rotate:0,translatex:0,translatey:0,scalex:1,scaley:1};
const delay=bone=>bone==='head'?-.035:bone==='neck'?-.018:bone.startsWith('hand')?.048:bone.startsWith('foreArm')?.028:bone.startsWith('upperArm')?.012:bone==='chest'?.006:0;
function sourcePhase(name,p,bone){
 const lag=delay(bone),event=name==='throw'?COUNT_RELEASE_TIME/COUNT_CLIPS.throw:name==='point'?COUNT_POINT_TIME/COUNT_CLIPS.point:0;
 const protect=event?((p-event)**2)/((p-event)**2+.0025):1;
 const staggered=clamp(p-lag*Math.sin(Math.PI*p)*protect);
 if(name==='throw')return curve(staggered,[[0,0],[.12,.11],[event,.42/1.3],[.47,.68],[.77,.92],[1,1]]);
 if(name==='point')return curve(staggered,[[0,0],[.12,.055],[event,.3/1.4],[.56,.52],[.81,.9],[1,1]]);
 if(name==='cheer')return curve(p,[[0,0],[.28/1.65,.18/1.2],[1.04/1.65,.8/1.2],[.86,.95],[1,1]]);
 if(name==='laugh')return curve(staggered,[[0,0],[.15,.1],[.38,.37],[.66,.75],[.86,.94],[1,1]]);
 if(name==='disappoint')return curve(staggered,[[0,0],[.09,.07],[.27,.31],[.63,.68],[.84,.94],[1,1]]);
 return name==='dance'?p:curve(staggered,[[0,0],[.11,.055],[.28,.27],[.62,.72],[.86,.95],[1,1]]);
}
function extra(name,bone,channel,p){
 const sin=Math.sin(p*Math.PI*2),rest=Math.sin(p*Math.PI)**2;
 if(name==='wave'){
  if(bone==='hip'&&channel==='translatex')return curve(p,[[0,0],[.15,-3],[.39,5],[.72,3],[1,0]]);
  if(bone==='head'&&channel==='rotate')return curve(p,[[0,0],[.13,3.5],[.34,-2.8],[.68,1.4],[.87,-.8],[1,0]]);
  if(bone==='handR'&&channel==='rotate')return p>.30&&p<.76?Math.sin((p-.30)/.46*Math.PI*5)*6*Math.sin((p-.30)/.46*Math.PI)**2:0;
  if(bone==='neck'&&channel==='rotate')return -1.2*rest;
 }
 if(name==='point'){
  if(bone==='head'&&channel==='rotate')return curve(p,[[0,0],[.12,4.5],[.30,5.5],[.52,2],[.83,1],[1,0]]);
  if(bone==='handL'&&channel==='rotate')return curve(p,[[0,0],[.22,5],[.39,-3],[.55,1.5],[1,0]]);
 }
 if(name==='throw'){
  if(bone==='head'&&channel==='rotate')return curve(p,[[0,0],[.11,-4],[.25,1],[.40,4.5],[.64,-1.8],[1,0]]);
  if(bone==='handR'&&channel==='rotate')return curve(p,[[0,0],[.20,7],[.48,-6],[.74,2],[1,0]]);
  if(bone==='chest'&&channel==='rotate')return curve(p,[[0,0],[.12,-1.8],[.32,2],[.57,-.8],[1,0]]);
 }
 if(name==='cheer'){
  if(bone==='head'&&channel==='rotate')return curve(p,[[0,0],[.12,-4],[.25,3],[.47,-3],[.64,2.5],[.77,-2],[1,0]]);
  if(bone==='handL'&&channel==='rotate')return curve(p,[[0,0],[.12,5],[.32,-9],[.62,6],[.82,-2],[1,0]]);
  if(bone==='handR'&&channel==='rotate')return -extra(name,'handL',channel,clamp(p-.025));
 }
 if(name==='laugh'){
  if(bone==='head'&&channel==='rotate')return curve(p,[[0,0],[.17,-3],[.30,4],[.43,-2.8],[.57,3],[.72,-1.3],[1,0]]);
  if(bone==='belly'&&channel==='rotate')return curve(p,[[0,0],[.22,2],[.39,-1.4],[.57,1.5],[.76,-.6],[1,0]]);
 }
 if(name==='disappoint'){
  if(bone==='head'&&channel==='rotate')return curve(p,[[0,0],[.12,-4],[.30,3],[.62,5],[.85,1],[1,0]]);
  if(bone==='handL'&&channel==='rotate')return curve(p,[[0,0],[.27,-7],[.55,5],[.77,-2],[1,0]]);
  if(bone==='handR'&&channel==='rotate')return -extra(name,'handL',channel,clamp(p-.045));
 }
 if(name==='dance'){
  if(bone==='hip'&&channel==='translatex')return sin*7;
  if(bone==='head'&&channel==='rotate')return 2*(Math.sin(p*Math.PI*2-.3)+Math.sin(.3));
  if(bone==='handL'&&channel==='rotate')return 7*Math.sin(p*Math.PI*4);
  if(bone==='handR'&&channel==='rotate')return -5*(Math.sin(p*Math.PI*4-.5)+Math.sin(.5));
 }
 return 0;
}
const animations={};
function bake(name,bone,channel,evaluate){
 const duration=COUNT_CLIPS[name],frames=Math.ceil(duration*60),keys=[];
 for(let i=0;i<=frames;i++){const p=i/frames;keys.push({...(i?{time:round(duration*p)}:{}),value:round(evaluate(p))});}
 ((animations[name].bones[bone]??={})[channel])=keys;
}
for(const name of Object.keys(COUNT_CLIPS)){
 if(name==='idle'||name==='point_hold')continue;
 const old=original.animations[name],duration=data.findAnimation(name).duration;animations[name]={bones:{},...(old.ik?{ik:structuredClone(old.ik)}:{})};
 const tracks=structuredClone(old.bones);
 for(const bone of ['head','neck','handL','handR','belly']){tracks[bone]??={};tracks[bone].rotate??=[];}
 if(name==='wave')((tracks.hip??={}).translatex??=[]);
 for(const [bone,track]of Object.entries(tracks))for(const channel of Object.keys(track)){
  if(!(channel in channels))continue;
  bake(name,bone,channel,p=>{
   if(name==='cheer'&&channel.startsWith('scale'))return 1;
   let value=sample(name,sourcePhase(name,p,bone)*duration,bone,channel)+extra(name,bone,channel,p);
   if(name!=='dance'&&p>.88){const end=sample(name,duration,bone,channel)-channels[channel];value-=end*curve(p,[[.88,0],[1,1]]);}
   return value;
  });
 }
 if(name==='point')animations[name].events=[{time:COUNT_POINT_TIME,name:'point'}];
 if(name==='throw')animations[name].events=[{time:COUNT_RELEASE_TIME,name:'release'}];
 if(name==='cheer')animations[name].events=[{time:.28,name:'takeoff'},{time:1.04,name:'land'}];
}
animations.idle={bones:{},ik:structuredClone(original.animations.idle.ik)};
for(const [bone,channel,fn]of [
 ['hip','translatex',p=>3.2*Math.sin(p*Math.PI*2)],['hip','translatey',p=>-.8*(1-Math.cos(p*Math.PI*2))],
 ['belly','rotate',p=>-.35*Math.sin(p*Math.PI*2)],['chest','rotate',p=>.7*Math.sin(p*Math.PI*2-.2)+.7*Math.sin(.2)],
 ['chest','translatex',p=>.8*(1-Math.cos(p*Math.PI*2))],['head','rotate',p=>-1.15*(Math.sin(p*Math.PI*2-.45)+Math.sin(.45))],
 ['foreArmL','rotate',p=>.8*Math.sin(p*Math.PI*2-.3)+.8*Math.sin(.3)],['foreArmR','rotate',p=>-.65*(Math.sin(p*Math.PI*2-.5)+Math.sin(.5))],
])bake('idle',bone,channel,fn);
// An actual living hold replaces freezing the entire rig midway through pointing.
const pointJson={...structuredClone(runtime),animations:{point:animations.point}},pointData=new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(pointJson),pointSk=new core.Skeleton(pointData);
pointData.findAnimation('point').apply(pointSk,0,COUNT_POINT_TIME,false,[],1,core.MixBlend.setup,core.MixDirection.mixIn);
animations.point_hold={bones:{},ik:structuredClone(animations.point.ik)};
for(const [bone,track]of Object.entries(animations.point.bones))for(const channel of Object.keys(track)){
 const b=pointSk.findBone(bone),d=b.data,base=channel==='rotate'?b.rotation-d.rotation:channel==='translatex'?b.x-d.x:channel==='translatey'?b.y-d.y:channel==='scalex'?b.scaleX/d.scaleX:b.scaleY/d.scaleY;
 bake('point_hold',bone,channel,p=>base+(channel==='rotate'?(bone==='head'?.6:bone==='handL'?1.2:bone==='chest'?.25:0)*Math.sin(p*Math.PI*2):0));
}
runtime.animations=animations;fs.writeFileSync(path.join(source,'animations.json'),JSON.stringify(animations));fs.writeFileSync(path.join(out,'fangCount.json'),JSON.stringify(runtime));
fs.writeFileSync(path.join(source,'direction.json'),JSON.stringify({clips:COUNT_CLIPS,events:{point:COUNT_POINT_TIME,release:COUNT_RELEASE_TIME,takeoff:.28,land:1.04},sampleRate:60,source:'mascot_built/game/fangCount.json',notes:'head leads, spine transfers weight, wrist follows, living pointing hold; mesh and IK preserved'},null,2));
console.log('Built 9 directed Count performances at 60 fps; release event preserved at 420ms.');
