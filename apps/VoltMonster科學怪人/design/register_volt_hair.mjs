// Registers the separate hair attachment on its own bone and bakes its follow-through.
//
// The template rig has no hair: the hair is a region on the head. Riding the head rigidly it read as a helmet, so it
// gets a `hair` bone at the hairline and, for EVERY animation, a damped spring driven by how the head actually moves
// in that animation (lateral speed and turn rate tip it back, vertical speed squashes it). The result is baked into
// keys at 30 fps, so the game runs no physics and every playback is identical.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {core42} from '../../../tools/mascot-rig/lib/kit.ts';
const dir=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../static/assets/spines/voltMonster');
const c=await core42(),json=JSON.parse(fs.readFileSync(path.join(dir,'voltMonster.json'),'utf8'));
const atlas=new c.TextureAtlas(fs.readFileSync(path.join(dir,'voltMonster.atlas'),'utf8'));
const load=(j)=>new c.SkeletonJson(new c.AtlasAttachmentLoader(atlas)).readSkeletonData(j);
const data=load(json);
const skeleton=new c.Skeleton(data);skeleton.setToSetupPose();skeleton.updateWorldTransform(c.Physics.update);
const head=skeleton.findBone('head'),info=JSON.parse(fs.readFileSync(path.join(dir,'hair_region.json'),'utf8'));
const world=(x,y)=>new c.Vector2((x-info.ground[0])*info.scale,(info.ground[1]-y)*info.scale);
// The bone sits on the hairline (the lower third of the hair image), so the tips swing and the roots stay put.
const rootCanvas=[info.canvasCenter[0],info.canvasCenter[1]+info.size[1]/info.scale*.3];
const root=head.worldToLocal(world(...rootCanvas)),center=head.worldToLocal(world(...info.canvasCenter));
const headAngle=Math.atan2(head.c,head.a)*180/Math.PI;
json.bones.push({name:'hair',parent:'head',x:+root.x.toFixed(3),y:+root.y.toFixed(3)});
json.slots.push({name:'hair',bone:'hair',attachment:'hair'});
json.skins[0].attachments.hair=Object.fromEntries(['hair','hair_zap'].map(name=>[name,{type:'region',path:name,x:+(center.x-root.x).toFixed(3),y:+(center.y-root.y).toFixed(3),width:info.size[0],height:info.size[1],rotation:+(-headAngle).toFixed(3)}]));

// ---- follow-through
const STEP=1/120,FPS=30,W=2*Math.PI*6.5,Z=.5;             // 6.5 Hz: above the 4 Hz of a laugh or head shake, or the hair resonates with them
const LIMIT=8,SQUASH=.08;
const clamp=(v,m)=>Math.max(-m,Math.min(m,v));
function bake(animation){
 const sk=new c.Skeleton(data),h=sk.findBone('head'),D=animation.duration,loop=LOOPS.has(animation.name);
 const sample=t=>{sk.setToSetupPose();animation.apply(sk,0,loop?((t%D)+D)%D:Math.max(0,Math.min(D,t)),false,[],1,c.MixBlend.setup,c.MixDirection.mixIn);sk.updateWorldTransform(c.Physics.update);
  const top=h.localToWorld(new c.Vector2(root.x,root.y));return{x:top.x,y:top.y,r:Math.atan2(h.c,h.a)*180/Math.PI};};
 const warm=loop?D*Math.ceil(3/D):0,n=Math.round((warm+D)/STEP);
 let a=0,av=0,s=0,sv=0,prev=sample(-warm);const rot=[],scl=[];
 for(let i=1;i<=n;i++){
  const t=-warm+i*STEP,now=sample(t);
  let dr=now.r-prev.r;dr-=360*Math.round(dr/360);
  // Moving left tips the hair right; turning the head leaves the hair a little behind; rising squashes it.
  const targetA=clamp(.018*(now.x-prev.x)/STEP-.012*dr/STEP,LIMIT),targetS=clamp(-.00045*(now.y-prev.y)/STEP,SQUASH);
  av+=(W*W*(targetA-a)-2*Z*W*av)*STEP;a+=av*STEP;sv+=(W*W*(targetS-s)-2*Z*W*sv)*STEP;s+=sv*STEP;prev=now;
  if(t>=-1e-9&&Math.abs(t*FPS-Math.round(t*FPS))<STEP*FPS/2){rot.push({time:+(Math.round(t*FPS)/FPS).toFixed(4),value:clamp(a,LIMIT*1.25)});scl.push({time:rot.at(-1).time,value:1+clamp(s,SQUASH*1.3)});}
 }
 rot.unshift({time:0,value:loop?rot.at(-1).value:0});scl.unshift({time:0,value:loop?scl.at(-1).value:1});
 if(!loop){// a one-shot ends on the drawn pose: ease whatever swing is left out over the last five frames
  for(const list of [rot,scl]){const rest=list===rot?0:1;for(let k=0;k<list.length;k++){const u=Math.max(0,1-(D-list[k].time)*FPS/5);list[k].value=list[k].value+(rest-list[k].value)*u*u*(3-2*u);}}
 }
 // drop keys a straight line already covers
 const thin=(list,tol)=>{const out=[list[0]];for(let k=1;k<list.length-1;k++){const p=out.at(-1),q=list[k+1],u=(list[k].time-p.time)/(q.time-p.time);if(Math.abs(list[k].value-(p.value+(q.value-p.value)*u))>tol)out.push(list[k]);}out.push(list.at(-1));return out;};
 const r=thin(rot,.12),q=thin(scl,.0025);
 return{peak:Math.max(...rot.map(p=>Math.abs(p.value))),rotate:r.map(p=>({time:p.time,value:+p.value.toFixed(2)})),scale:q.map(p=>({time:p.time,x:+p.value.toFixed(4),y:+(2-p.value).toFixed(4)}))};
}
const LOOPS=new Set(['idle','dance','dance2','anticipate','pointLoop']);
const report={};
for(const animation of data.animations){
 const baked=bake(animation),target=json.animations[animation.name];target.bones??={};
 target.bones.hair={...(baked.rotate.length>2?{rotate:baked.rotate}:{}),...(baked.scale.length>2?{scale:baked.scale}:{})};
 if(!Object.keys(target.bones.hair).length)delete target.bones.hair;
 report[animation.name]={peakDegrees:+baked.peak.toFixed(2),rotateKeys:baked.rotate.length,scaleKeys:baked.scale.length};
}
fs.writeFileSync(path.join(dir,'voltMonster.json'),JSON.stringify(json));

// ---- replay the installed file on the game's runtime: every animation, every face and both hair attachments
const finalData=load(json);
const finalSk=new c.Skeleton(finalData),state=new c.AnimationState(new c.AnimationStateData(finalData));let frames=0;
const events=new Set();state.addListener({event:(_entry,event)=>events.add(event.data.name)});
for(const animation of finalData.animations){
 state.setAnimation(0,animation.name,false);
 for(let t=0;t<animation.duration;t+=1/60){
  state.update(1/60);state.apply(finalSk);
  finalSk.setAttachment('head',['head_idle','head_blink','head_laugh','head_zap'][frames%4]);
  finalSk.setAttachment('hair',frames%2?'hair':'hair_zap');finalSk.updateWorldTransform(c.Physics.update);
  for(const bone of finalSk.bones)if(!Number.isFinite(bone.worldX+bone.worldY))throw new Error(`Nonfinite bone ${bone.data.name}`);
  frames++;
 }
}
// each one-shot must hand back to idle on the drawn pose: hair included
for(const animation of finalData.animations){
 if(LOOPS.has(animation.name))continue;
 const sk=new c.Skeleton(finalData);sk.setToSetupPose();animation.apply(sk,0,animation.duration,false,[],1,c.MixBlend.setup,c.MixDirection.mixIn);
 const hair=sk.findBone('hair');if(Math.abs(hair.rotation)>.05||Math.abs(hair.scaleX-1)>.002)throw new Error(`${animation.name}: hair does not return to rest (${hair.rotation})`);
}
const result={passed:true,frames,animations:finalData.animations.map(a=>a.name),events:[...events].sort(),faces:4,hairAttachments:2,hairFollow:report,bytes:fs.statSync(path.join(dir,'voltMonster.json')).size};
fs.writeFileSync(path.resolve(dir,'../../../../design/source/volt_delivery/mascot_runtime_verification.json'),JSON.stringify(result,null,2));
console.log(JSON.stringify(result));
