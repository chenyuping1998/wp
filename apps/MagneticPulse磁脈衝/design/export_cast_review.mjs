import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { castPulseStages, createCastMotion, idleCast, isCastStrike } from '../src/game/castMotion.ts';
import { castRig, castTextureFile } from '../src/game/castRig.ts';
import { PULSE_RELEASE, PULSE_TIMING } from '../src/game/pulseMotion.ts';
import { SkeletonJson, Skeleton, Physics, MixFrom, AtlasAttachmentLoader, TextureRegion } from '@esotericsoftware/spine-core';

const project=resolve(import.meta.dirname,'..');
const output=resolve(import.meta.dirname,'rigging');
const roles=['operator','supervisor'];
const fps=30;
const radians=Math.PI/180;
const texture=(role,layer)=>castTextureFile(role,layer.name);
const toCoords=layer=>({x:layer.x,y:-layer.y});
const n=value=>Math.round(value*1e6)/1e6;

function sample(role, hits){
 const stages=castPulseStages(role,hits);
 const motion=[
  [stages.charge,PULSE_TIMING.charge],
  [stages.warm,PULSE_TIMING.shot],
  [stages.recharge,PULSE_TIMING.recharge],
  [stages.cold,PULSE_TIMING.shot],
  ['recover',280],['celebrate',1080],['recover',310],
 ];
 let elapsed=0,pose=idleCast(role,0);
 const points=[];
 function add(phase){
  const rig=castRig(role,pose);
  points.push({time:n(elapsed),phase,energy:pose.energy,flash:pose.flash,rig});
 }
 add('ready');
 for(const [move,durationMs] of motion){
  const start=elapsed;
  const frame=createCastMotion(move,role,pose);
  const seconds=durationMs/1000;
  const divisions=Math.ceil(seconds*60);
  const keyTimes=Array.from({length:divisions},(_,i)=>(i+1)/divisions);
  if(isCastStrike(move))keyTimes.push(PULSE_RELEASE);
  for(const fraction of [...new Set(keyTimes)].sort((a,b)=>a-b)){
   elapsed=start+seconds*fraction;
   pose=frame(fraction);
   add(move);
  }
 }
 return points;
}

function makeSpine(role,frames){
 const setup=frames[0].rig;
 const order=['body','head','sleeve','gauntlet'];
 const boneNames={body:'torso',head:'head',sleeve:'shoulder',gauntlet:'elbow'};
 const layerByName=(rig,name)=>rig.layers.find(item=>item.name===name);
 function castLocal(rig,name){
  const layer=layerByName(rig,name);
  const body=layerByName(rig,'body');
  const rest=layerByName(setup,name);
  const spriteAngle=-layer.angle/radians;
  const arm=name==='sleeve'||name==='gauntlet';
  const rotation=spriteAngle-(arm?90:0);
  const {x,y}=toCoords(layer);
  if(name==='body')return {x,y,rotation,scaleY:layer.height/rest.height,shearY:layer.skew/radians};
  if(name==='gauntlet'){
   const upper=layerByName(rig,'sleeve');
   const angle=-upper.angle-Math.PI/2;
   const dx=x-upper.x,dy=y+upper.y;
   return {x:dx*Math.cos(angle)+dy*Math.sin(angle),y:-dx*Math.sin(angle)+dy*Math.cos(angle),
    rotation:rotation-angle/radians,scaleY:1,shearY:0};
  }
  const bodyScale=body.height/layerByName(setup,'body').height;
  const localY=(y+body.y)/(Math.cos(body.skew)*bodyScale);
  return {x:x-body.x+Math.sin(body.skew)*bodyScale*localY,y:localY,rotation,scaleY:1,shearY:0};
 }
 const rest=Object.fromEntries(order.map(name=>[name,castLocal(setup,name)]));
 const bones=[{name:'root'},...order.map(name=>{
  const a=rest[name];
  const parent=name==='body'?'root':name==='gauntlet'?'shoulder':'torso';
  return {name:boneNames[name],parent,x:n(a.x),y:n(a.y),rotation:n(a.rotation),shearY:n(a.shearY),
   ...(parent==='torso'?{inherit:'onlyTranslation'}:{}),
   length:name==='sleeve'?n(Math.hypot(rest.gauntlet.x,rest.gauntlet.y)):name==='gauntlet'?80:name==='head'?56:110};
 })];
 const slots=setup.layers.map(layer=>({name:layer.name,bone:boneNames[layer.name],attachment:layer.name}));
 const attachments=Object.fromEntries(setup.layers.map(layer=>{
  const arm=layer.name==='sleeve'||layer.name==='gauntlet';
  const cx=(.5-layer.anchor.x)*layer.width,cy=(layer.anchor.y-.5)*layer.height;
  return [layer.name,{[layer.name]:{path:texture(role,layer),width:layer.width,height:layer.height,
   x:n(arm?-cy:cx),y:n(arm?cx:cy),rotation:arm?90:0}}];
 }));
 function bakeTimelines(sequence){
  const timelines={};
  for(const name of order){
   const a=rest[name];
   const nodes=sequence.map(frame=>({time:frame.time,value:castLocal(frame.rig,name)}));
   timelines[boneNames[name]]={
    translate:nodes.map(({time,value})=>({time,x:n(value.x-a.x),y:n(value.y-a.y)})),
    rotate:nodes.map(({time,value})=>({time,value:n(value.rotation-a.rotation)})),
    ...(name==='body'?{
     scale:nodes.map(({time,value})=>({time,x:1,y:n(value.scaleY)})),
     shear:nodes.map(({time,value})=>({time,x:0,y:n(value.shearY-a.shearY)})),
    }:{}),
   };
  }
  return timelines;
 }
 const breathe=Array.from({length:73},(_,i)=>({
  time:n(i/30),
  rig:castRig(role,idleCast(role,(1-Math.cos(i/72*Math.PI*2))*710)),
 }));
 const motions={double_pulse:frames,dense_pulse:sample(role,6),idle:breathe};
 if(role==='supervisor')delete motions.dense_pulse;
 const animations=Object.fromEntries(Object.entries(motions).map(([name,sequence])=>[name,{bones:bakeTimelines(sequence)}]));
 const data={skeleton:{spine:'4.3.13',fps,images:'./images/'},bones,slots,
  skins:[{name:'default',attachments}],animations,
 };
 const paths=new Set(setup.layers.map(layer=>texture(role,layer)));
 const loader=new AtlasAttachmentLoader({
  findRegion(path){
   if(!paths.has(path))return null;
   // Untrimmed PNG, so proportional geometry is independent of native texture resolution.
   return Object.assign(new TextureRegion(),{width:1,height:1,originalWidth:1,originalHeight:1,
    degrees:0,offsetX:0,offsetY:0,u:0,v:0,u2:1,v2:1});
  },
 });
 const parsed=new SkeletonJson(loader).readSkeletonData(data);
 const sk=new Skeleton(parsed);
 assert.equal(parsed.animations.length,Object.keys(motions).length);
 assert.equal(parsed.slots.length,4);
 let error=0;
 for(const [name,sequence] of Object.entries(motions)){
  const animation=parsed.findAnimation(name);
  for(const frame of sequence){
   sk.setupPose();
   animation.apply(sk,0,frame.time,false,[],1,MixFrom.setup,false,false,false);
   sk.updateWorldTransform(Physics.none);
   for(const layer of frame.rig.layers){
    const p=sk.findBone(boneNames[layer.name]).getAppliedPose();
    error=Math.max(error,Math.hypot(p.worldX-layer.x,p.worldY+layer.y));
    const slot=sk.findSlot(layer.name);
    const state=slot.getAppliedPose();
    const region=state.attachment;
    const verts=new Float32Array(8);
    region.computeWorldVertices(slot,region.getOffsets(state),verts,0,2);
    for(const [i,[u,v]] of [[0,1],[0,0],[1,0],[1,1]].entries()){
     const dx=(u-layer.anchor.x)*layer.width,dy=(v-layer.anchor.y)*layer.height;
     const x=layer.x+Math.cos(layer.angle)*dx-Math.sin(layer.angle-layer.skew)*dy;
     const y=layer.y+Math.sin(layer.angle)*dx+Math.cos(layer.angle-layer.skew)*dy;
     error=Math.max(error,Math.hypot(verts[i*2]-x,verts[i*2+1]+y));
    }
   }
  }
 }
 assert(error<.08,`${role} Spine attachment offset: ${error}`);
 console.log(role,'Spine 4.3 bones and image corners verified, maximum error',error.toFixed(4));
 return data;
}

const manifest={project,output,fps,characters:roles.map(role=>{
 const frames=sample(role,2);
 return {role,frames,alternate:role==='operator'?sample(role,6):[],
  files:Object.fromEntries(frames[0].rig.layers.map(layer=>[layer.name,texture(role,layer)]))};
})};
await mkdir(resolve(output,'images'),{recursive:true});
for(const {role,frames} of manifest.characters){
 await writeFile(resolve(output,role+'.spine.json'),JSON.stringify(makeSpine(role,frames)));
}
const destination=process.argv[2];
if(destination){
 await mkdir(dirname(resolve(destination)),{recursive:true});
 await writeFile(destination,JSON.stringify(manifest));
}
