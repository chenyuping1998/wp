/** Acting is authored against the new Volt illustrations, in 256px art space. */
import {blob,polyline,ramp,restPose,smoothstep,type MeshWinSpec,type PartSpec,type Point,type Pose,type Rig} from './meshRig';
import {gesture,motion,winEnvelope} from './voltMotion';
const GRID={x0:0,y0:0,x1:256,y1:256,cols:48,rows:48};
const keys:[number,number][]=[[0,0],[140,-.35],[410,1],[650,0],[1000,0],[1180,.75],[1400,0],[1500,0]];
function beat(t:number,delay=0){
 const time=t-delay;if(time<=0)return 0;
 for(let k=1;k<keys.length;k++)if(time<=keys[k][0]){
  const [a,x]=keys[k-1],[b,y]=keys[k];return x+(y-x)*smoothstep((time-a)/(b-a));
 }return 0;
}
function feature(name:string,parent:string,pivot:Point,dist:(p:Point)=>number,fade=16):PartSpec{
 return{name,parent,pivot,dist,priority:24,keep:(p)=>1-ramp(dist(p),0,fade)};
}
const bone=(rig:Rig,p:Pose,name:string)=>p.bones[rig.bones.findIndex(b=>b.name===name)];
function cut(s:string,parts:PartSpec[],act:(r:Rig,p:Pose,t:number)=>void,limits:MeshWinSpec['limits']):MeshWinSpec{
 return{symbol:s,key:'gb'+s,mode:'cut',feetY:238,durationMs:1500,landMs:1400,hitMs:410,
  flashTint:s==='S'?0xb05cff:0x4ff0c8,rig:{grid:GRID,soft:9,parts},limits,
  pose:(r,t)=>{
   const p=restPose(r),b=beat(t);
   p.rigid.dy=-Math.max(0,b)*2.5;p.rigid.pop=1+Math.max(0,b)*.018;
   p.air=Math.max(0,b)*.65;p.flash=Math.max(0,b)*.22;
   p.sheen=t>200&&t<650?(t-200)/450:-1;act(r,p,t);return p;
  }};
}
const H1=cut('H1',[
 {name:'jar',pivot:[128,235],dist:blob([128,161],63,77)},
 feature('cap','jar',[128,97],blob([128,82],63,25),23),
 feature('wire','cap',[128,66],blob([128,41],52,24),21),
 feature('brain','jar',[128,151],blob([128,151],42,37),23),
],(r,p,t)=>{
 const b=gesture('H1',t),up=Math.max(0,b);
 p.rigid.dy=0;p.rigid.pop=1;
 bone(r,p,'cap').angle=b*2.1;
 const wire=bone(r,p,'wire');wire.angle=gesture('H1',t,67)*4.8;
 const brain=bone(r,p,'brain');brain.dy=-gesture('H1',t,67)*6.2;brain.across=1+gesture('H1',t,67)*.023;
},{jar:{pos:0,neg:0},cap:{pos:3,neg:3},wire:{pos:6,neg:6},brain:{pos:0,neg:0}});
const H2=cut('H2',[
 {name:'base',pivot:[128,232],dist:blob([128,191],100,43)},
 feature('blade','base',[73,174],polyline([[73,174],[177,62]],22).dist,28),
 feature('grip','blade',[175,67],blob([190,44],28,35),26),
],(r,p,t)=>{
 const b=gesture('H2',t);p.rigid.dx=0;p.rigid.dy=0;p.rigid.pop=1;
 bone(r,p,'blade').angle=gesture('H2',t)*5.4;
 bone(r,p,'grip').angle=-gesture('H2',t,67)*2.6;
},{base:{pos:0,neg:0},blade:{pos:6,neg:6},grip:{pos:3,neg:3}});
const H3=cut('H3',[
 {name:'glass',pivot:[128,234],dist:blob([128,164],77,74)},
 feature('liquid','glass',[128,170],blob([128,172],52,46),28),
 feature('cork','glass',[128,59],blob([128,43],43,23),28),
 feature('bubbles','glass',[128,94],blob([128,82],25,22),20),
],(r,p,t)=>{
 const b=gesture('H3',t),up=Math.max(0,b);p.rigid.rot=0;
 p.rigid.dy=0;p.rigid.pop=1;
 const liquid=bone(r,p,'liquid');liquid.angle=gesture('H3',t,100)*2;liquid.dy=-gesture('H3',t,100)*2;
 const cork=bone(r,p,'cork');cork.dy=-gesture('H3',t)*7.5;cork.angle=gesture('H3',t,67)*2.6;
 const bubbles=bone(r,p,'bubbles');bubbles.dy=-gesture('H3',t,133)*4.2;bubbles.across=1+gesture('H3',t,133)*.04;
},{glass:{pos:0,neg:0},liquid:{pos:3,neg:3},cork:{pos:3,neg:3},bubbles:{pos:0,neg:0}});
const H4=cut('H4',[
 {name:'cell',pivot:[128,188],dist:blob([117,130],102,63)},
 feature('terminal','cell',[199,129],blob([213,129],20,44),22),
 feature('charge','cell',[153,128],blob([153,128],27,28),25),
],(r,p,t)=>{
 const b=gesture('H4',t);p.rigid.dx=0;p.rigid.dy=0;p.rigid.pop=1;
 bone(r,p,'terminal').dx=gesture('H4',t)*4.3;
 const charge=bone(r,p,'charge');charge.along=1+gesture('H4',t,67)*.03;charge.dy=-gesture('H4',t,67)*2.5;
},{cell:{pos:0,neg:0},terminal:{pos:0,neg:0},charge:{pos:0,neg:0}});
const W=cut('W',[
 {name:'jacket',pivot:[128,236],dist:blob([128,186],84,53)},
 feature('head','jacket',[128,110],blob([128,72],38,47),24),
 {...feature('face','head',[128,76],blob([128,70],27,25),24),priority:32},
 {...feature('boltLeft','jacket',[99,99],blob([86,99],16,13),12),priority:42},
 {...feature('boltRight','jacket',[151,99],blob([162,99],16,13),12),priority:42},
 {...feature('hair','head',[128,40],blob([128,31],38,17),25),priority:46},
 {...feature('mouth','face',[128,83],blob([128,83],21,12),16),priority:46},
],(r,p,t)=>{
 const b=gesture('W',t),up=Math.max(0,b);p.rigid.dy=-up*3;p.rigid.pop=1;p.rigid.rot=0;
 bone(r,p,'head').angle=gesture('W',t)*3.8;
 bone(r,p,'face').dx=motion(t,[[0,0],[200,-3],[433,4],[633,4],[867,-2],[1100,1],[1367,0],[1500,0]]);
 bone(r,p,'boltLeft').angle=gesture('W',t,33)*8;
 bone(r,p,'boltRight').angle=-gesture('W',t,67)*8;
 const hair=bone(r,p,'hair');hair.dy=-gesture('W',t,67)*4.1;hair.angle=gesture('W',t,67)*2.5;
 const laugh=motion(t,[[0,0],[267,0],[433,1],[567,.15],[700,.95],[867,0],[1500,0]]);
 const mouth=bone(r,p,'mouth');mouth.along=1+laugh*.085;mouth.dy=laugh*3.7;
},{jacket:{pos:0,neg:0},head:{pos:4,neg:4},face:{pos:0,neg:0},boltLeft:{pos:8,neg:8},boltRight:{pos:8,neg:8},hair:{pos:3,neg:3},mouth:{pos:0,neg:0}});
const S=cut('S',[
 {name:'stand',pivot:[128,235],dist:blob([128,211],68,24)},
 feature('globe','stand',[128,174],blob([128,108],91,86),30),
 {...feature('core','globe',[128,105],blob([128,105],27,28),28),priority:46},
],(r,p,t)=>{
 const b=Math.max(0,gesture('S',t));p.rigid.dy=0;p.rigid.pop=1;p.rigid.rot=0;
 const globe=bone(r,p,'globe');globe.along=1;globe.across=1;
 const core=bone(r,p,'core'),e=winEnvelope(t);core.dx=Math.sin(t/190)*e*2;
 core.dy=-gesture('S',t,67)*2.8;core.across=1+gesture('S',t,67)*.032;
},{stand:{pos:0,neg:0},globe:{pos:0,neg:0},core:{pos:0,neg:0}});
function letter(s:string,index:number){
 return cut(s,[{name:'letter',pivot:[128,210],dist:()=>0}],(_r,p,t)=>{
  const e=winEnvelope(t);
  // A stamps, K kicks twice, Q twists, J swings, 10 ratchets upward.
  const jump=motion(t,[[0,0],[133,-.18],[367,1],[567,0],[733,.25],[933,.65],[1167,0],[1500,0]],index*20);
  const b=Math.max(0,jump);p.rigid.pop=1;
  if(index===0){p.rigid.dy=-b*22;}
  if(index===1){p.rigid.dx=Math.sin(t/125)*e*9;p.rigid.dy=-b*15;p.rigid.rot=jump*-12;}
  if(index===2){p.rigid.rot=Math.sin(t/170)*e*11;p.rigid.dy=-e*9;}
  if(index===3){p.rigid.rot=Math.sin(t/240)*e*13;p.rigid.dx=Math.sin(t/240)*e*10;p.rigid.dy=-b*12;}
  if(index===4){p.rigid.dy=-motion(t,[[0,0],[167,0],[333,.4],[500,.4],[667,1],[900,.6],[1167,0],[1500,0]])*20;}
 },{letter:{pos:0,neg:0}});
}
export const VOLT_SYMBOLS:Record<string,MeshWinSpec>={H1,H2,H3,H4,W,S,
 ...Object.fromEntries(['L1','L2','L3','L4','L5'].map((s,i)=>[s,letter(s,i)]))};
