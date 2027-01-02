import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {fileURLToPath} from 'node:url';import {createRequire} from 'node:module';
import {core42} from '../../../tools/mascot-rig/lib/kit.ts';
import {COUNT_CLIPS,COUNT_RELEASE_TIME,COUNT_POINT_TIME,countFaceAt,stepCapeInertia,countSetupScaleY,sampleCountHand,countCapeOffset} from '../src/game/countPerformance.ts';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),dir=path.join(root,'static/assets/spines/fangCount'),source=path.join(root,'design/source/fang_delivery/character_v3'),req=createRequire('E:/stake/tools/gen/package.json'),{PNG}=req('pngjs');
assert.equal(countSetupScaleY(-1,true),1);assert.equal(countSetupScaleY(1,false),1);
const c=await core42(),atlas=new c.TextureAtlas(fs.readFileSync(path.join(dir,'fangCount.atlas'),'utf8')),json=JSON.parse(fs.readFileSync(path.join(dir,'fangCount.json'))),data=new c.SkeletonJson(new c.AtlasAttachmentLoader(atlas)).readSkeletonData(json),sk=new c.Skeleton(data);
const pages=new Map(atlas.pages.map(p=>[p.name,PNG.sync.read(fs.readFileSync(path.join(dir,p.name)))]));
const pose=(anim,t)=>{sk.setToSetupPose();anim?.apply(sk,0,t,false,[],1,c.MixBlend.setup,c.MixDirection.mixIn);sk.updateWorldTransform(c.Physics.none);};
pose(null,0);const rest=new Map(),ground=new Map(['footL','footR'].map(n=>{const b=sk.findBone(n);return[n,{x:b.worldX,y:b.worldY}];}));
const painted=(att,i)=>{const tex=pages.get(att.region.page.name),u=(att.uvs[att.triangles[i]*2]+att.uvs[att.triangles[i+1]*2]+att.uvs[att.triangles[i+2]*2])/3,v=(att.uvs[att.triangles[i]*2+1]+att.uvs[att.triangles[i+1]*2+1]+att.uvs[att.triangles[i+2]*2+1])/3;return tex.data[(Math.min(tex.height-1,Math.max(0,Math.floor(v*tex.height)))*tex.width+Math.min(tex.width-1,Math.max(0,Math.floor(u*tex.width))))*4+3]>80;};
const vertices=slot=>{const att=slot.getAttachment(),v=new Float32Array(att.worldVerticesLength);att.computeWorldVertices(slot,0,v.length,v,0,2);return v;};
const area=(v,a,b,d)=>(v[b*2]-v[a*2])*(v[d*2+1]-v[a*2+1])-(v[b*2+1]-v[a*2+1])*(v[d*2]-v[a*2]);
for(const slot of sk.slots){const att=slot.getAttachment();if(att?.triangles)rest.set(slot.data.name,vertices(slot));}
let frames=0,inversions=0,minArea=Infinity,footSlide=0,firstFold='',finite=true,loopSeam=0;const clips=[];
for(const [name,duration]of Object.entries(COUNT_CLIPS)){
 const a=data.findAnimation(name);assert.ok(a,`Missing clip ${name}`);assert.ok(Math.abs(a.duration-duration)<.001,`${name}: wrong duration ${a.duration}`);
 const count=Math.ceil(duration*60);let clipFold=0;
 for(let f=0;f<=count;f++){
  const t=f/count*duration;pose(a,t);frames++;
  for(const b of sk.bones)finite&&=Number.isFinite(b.worldX)&&Number.isFinite(b.worldY);
  for(const slot of sk.slots){const att=slot.getAttachment(),v0=rest.get(slot.data.name);if(!att?.triangles||!v0)continue;const v=vertices(slot);
   for(let i=0;i<att.triangles.length;i+=3){if(!painted(att,i))continue;const [u,w,z]=att.triangles.slice(i,i+3),base=area(v0,u,w,z);if(Math.abs(base)<.01)continue;const ratio=area(v,u,w,z)/base;minArea=Math.min(minArea,ratio);if(ratio<0){inversions++;clipFold++;firstFold||=(name+'@'+t.toFixed(3)+' '+slot.data.name);}}
  }
  if(name!=='cheer'||t<.27||t>1.09)for(const [n,target]of ground){const b=sk.findBone(n);footSlide=Math.max(footSlide,Math.hypot(b.worldX-target.x,b.worldY-target.y));}
  const face=countFaceAt(name,t);assert.ok(json.skins[0].attachments.head[face],`Missing face ${face}`);
 }
 if(['idle','dance','point_hold'].includes(name)){
  pose(a,0);const start=sk.bones.map(b=>[b.worldX,b.worldY]);pose(a,duration);for(let i=0;i<start.length;i++)loopSeam=Math.max(loopSeam,Math.hypot(start[i][0]-sk.bones[i].worldX,start[i][1]-sk.bones[i].worldY));
 }
 clips.push({name,duration,frames:count+1,inversions:clipFold});
}
assert.equal(json.animations.throw.events.find(e=>e.name==='release').time,COUNT_RELEASE_TIME);assert.equal(json.animations.point.events.find(e=>e.name==='point').time,COUNT_POINT_TIME);
for(const [name,expected]of [['throw',['release']],['point',['point']],['cheer',['takeoff','land']]]){
 const state=new c.AnimationState(new c.AnimationStateData(data)),events=[];state.addListener({event:(_entry,event)=>events.push(event.data.name)});state.setAnimation(0,name,false);
 for(let i=0;i<240;i++){state.update(1/60);state.apply(sk);sk.updateWorldTransform(c.Physics.none);}
 assert.deepEqual(events,expected,`${name}: duplicate or missing playback events`);
}
const releaseAt=sampleCountHand(sk,'throw',COUNT_RELEASE_TIME);
let eventOrigin;
for(const delta of [1/144,1/60,1/30,.7]){
 const state=new c.AnimationState(new c.AnimationStateData(data));let actual;
 state.addListener({event:(_entry,event)=>{if(event.data.name==='release')actual=sampleCountHand(sk,'throw',event.time);}});state.setAnimation(0,'throw',false);
 for(let t=0;t<2;t+=delta){state.update(delta);state.apply(sk);sk.updateWorldTransform(c.Physics.none);}
 assert.ok(Math.hypot(actual.x-releaseAt.x,actual.y-releaseAt.y)<.001,'Float32 event timestamp differs from authored pose');
 if(eventOrigin)assert.deepEqual(actual,eventOrigin,`Release origin drifts at timestep ${delta}`);else eventOrigin=actual;
}
let spring={x:0,y:0,vx:0,vy:0};for(let i=0;i<600;i++)spring=stepCapeInertia(spring,i<40?14:0,i<40?-10:0,1/60);assert.ok(Math.hypot(spring.x,spring.y)<.001,'Cape fails to settle');
assert.ok(json.slots.findIndex(s=>s.name==='pelvis')<json.slots.findIndex(s=>s.name==='leg_l'),'Hip crop covers the long trousers');
assert.ok(json.slots.findIndex(s=>s.name==='pelvis')<json.slots.findIndex(s=>s.name==='leg_r'),'Hip crop covers the long trousers');
// Exercise the same cloth field and shoulder binding used on screen across
// every clip, multiple wind phases, and moving-body inertia.
const savedYDown=c.Skeleton.yDown;c.Skeleton.yDown=true;
const clothSk=new c.Skeleton(data);clothSk.updateWorldTransform(c.Physics.none);
const chest=clothSk.findBone('chest'),clothRoot=clothSk.bones[0],bind={a:chest.a,b:chest.b,c:chest.c,d:chest.d,x:chest.worldX,y:chest.worldY,rx:clothRoot.worldX,ry:clothRoot.worldY},det=bind.a*bind.d-bind.b*bind.c;
let collarMax=0,clothInversions=0,clothFrames=0,idleHemMin=Infinity,idleHemMax=-Infinity,actionSweep=0;
for(const [name,duration]of Object.entries(COUNT_CLIPS))for(const phase of [0,2.4,5.2]){
 let last={x:bind.x,y:bind.y},lag={x:0,y:0,vx:0,vy:0};
 for(let f=0;f<=Math.ceil(duration*60);f++){
  const t=Math.min(duration,f/60);clothSk.setToSetupPose();data.findAnimation(name).apply(clothSk,0,t,false,[],1,c.MixBlend.setup,c.MixDirection.mixIn);clothSk.updateWorldTransform(c.Physics.none);
  lag=stepCapeInertia(lag,-(chest.worldX-last.x)*60*.17,-(chest.worldY-last.y)*60*.12,1/60);last={x:chest.worldX,y:chest.worldY};
  const vtx=[];
  for(let r=0;r<=32;r++)for(let col=0;col<=18;col++){
   const u=col/18,v=r/32,x=(u*1024-512)*.5,y=(v*1536-1450)*.5,dx=x-bind.x,dy=y-bind.y,lx=(bind.d*dx-bind.b*dy)/det,ly=(-bind.c*dx+bind.a*dy)/det;
   const tx=chest.a*lx+chest.b*ly+chest.worldX,ty=chest.c*lx+chest.d*ly+chest.worldY,rx=clothRoot.worldX-bind.rx,ry=clothRoot.worldY-bind.ry,follow=1-.74*Math.max(0,Math.min(1,(v-.42)/.58));
   const off=countCapeOffset(name,t,t+phase,u,v,lag);vtx.push(x+rx+(tx-x-rx)*follow+off.x,y+ry+(ty-y-ry)*follow+off.y);
   assert.ok(Number.isFinite(off.x)&&Number.isFinite(off.y));
   // the shoulders and the neck stay pinned; the collar beside the neck (rows 8-12, away from the centre) flutters, within limits
   if(r<8||(r<=12&&Math.abs(u-.5)<.04))assert.deepEqual(off,{x:0,y:0},'Cape shoulder drift');
   if(r<=12){collarMax=Math.max(collarMax,Math.hypot(off.x,off.y));assert.ok(Math.hypot(off.x,off.y)<26,'Cape collar flutters too far');}
   if(r===32&&col===0){if(name==='idle'){idleHemMin=Math.min(idleHemMin,off.x);idleHemMax=Math.max(idleHemMax,off.x);}else actionSweep=Math.max(actionSweep,Math.abs(off.x));}
  }
  for(let r=0;r<32;r++)for(let col=0;col<18;col++){const a=r*19+col,b=a+19;if(area(vtx,a,a+1,b+1)<=0||area(vtx,a,b+1,b)<=0)clothInversions++;}
  clothFrames++;
 }
}
c.Skeleton.yDown=savedYDown;
assert.equal(clothInversions,0,'Cloth folds over itself');assert.ok(idleHemMax-idleHemMin>30,'Idle cape has insufficient billow');assert.ok(actionSweep>35,'Acting cape has insufficient sweep');assert.ok(collarMax>6,'Cape collar does not move');
assert.deepEqual(countCapeOffset('cheer',.6,.6,0,1,{x:30,y:20,vx:0,vy:0},true),{x:0,y:0},'Reduced-motion cloth must stay still');
const clothReport={collarMax,clothFrames,clothInversions,idleHemTravel:idleHemMax-idleHemMin,actionSweep};
fs.writeFileSync(path.join(source,'cape-verification.json'),JSON.stringify(clothReport,null,2));console.log(JSON.stringify(clothReport));
const report={passed:finite&&inversions===0&&footSlide<2.5&&loopSeam<.03,frames,inversions,firstFold,minArea,footSlide,loopSeam,clips};fs.writeFileSync(path.join(source,'verification.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));assert.ok(report.passed,'Count performance failed deformation, grounding or loop checks');
