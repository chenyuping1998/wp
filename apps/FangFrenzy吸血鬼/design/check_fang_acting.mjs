import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import {createRequire} from 'node:module';
import {FANG_WIN_MS,symbolAct,batAct,rigidPartVertex,capeClothVertex,actingTrack} from '../src/game/fangActing.ts';
import {fangWinHoldMs} from '../src/game/fangPresentation.ts';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),req=createRequire('E:/stake/tools/gen/package.json'),{PNG}=req('pngjs');
const rig=JSON.parse(fs.readFileSync(path.join(root,'design/source/fang_delivery/symbols/acting_v2/rig.json'))),dir=path.join(root,'static/assets/sprites/fangActingV2');
const read=n=>PNG.sync.read(fs.readFileSync(path.join(dir,n+'.png')));
const passing=[[0,0],[.35,1],[.7,2],[1,2]],epsilon=.00001;
const velocityBefore=(actingTrack(.35,passing)-actingTrack(.35-epsilon,passing))/epsilon,velocityAfter=(actingTrack(.35+epsilon,passing)-actingTrack(.35,passing))/epsilon;
assert.ok(velocityBefore>1&&Math.abs(velocityBefore-velocityAfter)<.01,'Passing pose loses momentum or changes velocity abruptly');
const fabric=read('cape_cloth');assert.ok(fabric.width>=1280&&fabric.height>=720,'Transition cloth lacks full-screen resolution');
for(let i=3;i<fabric.data.length;i+=4)assert.equal(fabric.data[i],255,'Transition fabric has a transparent hole');
for(const [name,layers]of Object.entries(rig.staticParts)){
 const result=new Uint8Array(256*256*4);
 for(const name of layers){const p=read(name);assert.equal(p.width,256);assert.equal(p.height,256);
  for(let i=0;i<result.length;i+=4){const a=p.data[i+3]/255,da=result[i+3]/255,oa=a+da*(1-a);if(a<.005)continue;for(let c=0;c<3;c++)result[i+c]=(p.data[i+c]*a+result[i+c]*da*(1-a))/oa;result[i+3]=oa*255;}
 }
 assert.deepEqual(Buffer.from(result),read(name).data,`${name}: static art does not match assembled rest pose`);
}
for(const endpoint of [0,1]){const pose=symbolAct(endpoint);for(const [key,value]of Object.entries(pose))assert.equal(value,typeof value==='boolean'?false:0,`${key}: acting endpoint drifts`);}
for(const speed of [1,1.35,2])for(const stagger of [40,90])assert.ok(stagger+fangWinHoldMs(FANG_WIN_MS,speed,stagger)>=FANG_WIN_MS/speed);
let minRigid=Infinity,minCloth=Infinity,maxStep=0,previous;
const area=(a,b,c,n)=>((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*n*n;
for(let frame=0;frame<=240;frame++){
 const p=frame/240,a=symbolAct(p),b=batAct(p*FANG_WIN_MS/1000,a.energy);
 if(previous)for(const k of Object.keys(a))if(typeof a[k]==='number')maxStep=Math.max(maxStep,Math.abs(a[k]-previous[k]));previous=a;
 const joints=[[50,128,{yaw:a.coffin}],[163,87,{roll:a.umbrella,yaw:a.slosh}],[79,84,{roll:a.straw}],[104,228,{roll:-a.clove}],[152,228,{roll:a.clove}],[124,92,{roll:a.sprout}],[103,146,b.left],[153,146,b.right],[128,148,{yaw:a.yaw*1.2,pitch:a.nod*.4,roll:a.nod}],[128,185,{yaw:a.letter,roll:a.nod*.45}]];
 for(const [px,py,pose]of joints){
  const hinge=rigidPartVertex(px/256,py/256,px/256,py/256,pose);assert.ok(Math.abs(hinge[0]-px/256)<1e-10&&Math.abs(hinge[1]-py/256)<1e-10,'Detached hinge');
  const vertices=[];for(let y=0;y<=8;y++)for(let x=0;x<=8;x++){const v=rigidPartVertex(x/8,y/8,px/256,py/256,pose);assert.ok(v.every(Number.isFinite));vertices.push(v);}
  for(let y=0;y<8;y++)for(let x=0;x<8;x++){const i=y*9+x,j=i+9;minRigid=Math.min(minRigid,area(vertices[i],vertices[i+1],vertices[j+1],8),area(vertices[i],vertices[j+1],vertices[j],8));}
 }
 const verts=[];for(let y=0;y<=28;y++)for(let x=0;x<=14;x++)verts.push(capeClothVertex(x/14,y/28,p*1.4,p));
 for(let y=0;y<28;y++)for(let x=0;x<14;x++){const i=y*15+x,j=i+15;minCloth=Math.min(minCloth,area(verts[i],verts[i+1],verts[j+1],Math.sqrt(14*28)),area(verts[i],verts[j+1],verts[j],Math.sqrt(14*28)));}
}
assert.ok(minRigid>.1,`Rigid part folds: ${minRigid}`);assert.ok(minCloth>.65,`Cloth folds: ${minCloth}`);assert.ok(maxStep<.14,`Acting pop: ${maxStep}`);
const report={passed:true,frames:241,registeredParts:Object.keys(rig.parts).length,minRigidArea:minRigid,minClothArea:minCloth,maxStep,winDurationMs:FANG_WIN_MS};
fs.writeFileSync(path.join(root,'design/source/fang_delivery/symbols/acting_v2/verification.json'),JSON.stringify(report,null,2));
console.log('Fang articulated acting: registered rest composites, fixed hinges, 241 poses, cloth topology, normal/turbo duration and exact return to rest passed.',report);
