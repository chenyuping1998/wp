import assert from 'node:assert/strict';
import {fangArtVertex} from '../src/game/fangArtMotion.ts';
import {fangLinePoints,pointOnTrail,fangWinHoldMs,fangTransitionPose,roundPayline} from '../src/game/fangPresentation.ts';
const positions=[{reel:2,row:5},{reel:0,row:1},{reel:1,row:3},{reel:-1,row:1},{reel:3,row:6}];
const paid=fangLinePoints(positions,5,118,.5,5);
assert.equal(paid.length,3);assert.equal(paid.at(-1).x,295);
assert.equal(fangLinePoints(positions,1,118,.5,5).length,1);
assert.equal(fangLinePoints([...positions,{reel:0,row:1}],5,118,.5,5).length,3);
assert.deepEqual(pointOnTrail(paid,0),{...paid[0],angle:Math.atan2(236,118)});
assert.equal(pointOnTrail(paid,1).x,paid.at(-1).x);
assert.equal(pointOnTrail([],0),null);
const elbow = [{x:0,y:0},{x:40,y:30},{x:80,y:0}];
const round = roundPayline(elbow,8);
assert.deepEqual([round[0],round.at(-1)],[elbow[0],elbow.at(-1)]);
assert.ok(round.every((p,i)=>p.y<30&&(!i||p.x>round[i-1].x)));
assert.deepEqual(roundPayline([elbow[0],elbow[1],elbow[1]],8),elbow.slice(0,2));
for(const speed of [1,1.35,2])for(const stagger of [40,90])assert.ok(stagger+fangWinHoldMs(1500,speed,stagger)>=1500/speed);
for(const width of [390,1280,2560]){
 const start=fangTransitionPose(0,width),end=fangTransitionPose(1,width);
 assert.ok(start.edge+.1*width<0);assert.ok(end.rear-.2*width>width);
 for(const p of [.48,.5,.52,.55]){const pose=fangTransitionPose(p,width);assert.ok(pose.edge-.16*width>width);assert.ok(pose.rear+.08*width<0);assert.equal(pose.fade,1);}
}
let minArea=Infinity;const minima={};
for(const kind of ['bat','bell','garlic','goblet'])for(let frame=0;frame<=180;frame++){
 const time=frame/60,vertices=[];
 for(let y=0;y<=32;y++)for(let x=0;x<=32;x++){
  const v=fangArtVertex(kind,x/32,y/32,time,1);assert.ok(v.every(Number.isFinite));vertices.push(v);
  assert.deepEqual(fangArtVertex(kind,x/32,y/32,time,0),[x/32,y/32]);
 }
 const area=(a,b,c)=>((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*1024;
 for(let y=0;y<32;y++)for(let x=0;x<32;x++){const a=y*33+x,b=a+33;const v=Math.min(area(vertices[a],vertices[a+1],vertices[b+1]),area(vertices[a],vertices[b+1],vertices[b]));minArea=Math.min(minArea,v);minima[kind]=Math.min(minima[kind]??Infinity,v);}
}
console.log(minima);assert.ok(minArea>.2,`Mesh inversion or collapsed triangle: ${minArea}`);
console.log(`Fang presentation: paid-cell trails, normal/turbo timing, scene-cover safety and 4 mesh skins passed; minimum triangle area ${minArea.toFixed(3)}.`);
