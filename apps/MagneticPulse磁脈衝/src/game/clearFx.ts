import type { FillGradient, Graphics, Texture } from 'pixi.js';
import { clearFinishPose, clearPose, type ClearingCell } from './clearMotion';
import { clearChipPose, type ClearChip } from './clearCurl';
import { clamp01 } from './symbolMotion';
import { SYMBOL_SURFACE } from './symbolSurface';
import { vaporPuff } from './vaporFx';
import { drawSpark } from './sparkFx';
import { REFILL_SPARKS } from './sparkMotion';
import type { SymbolName } from './types';

export function drawSurfaceCrack(g:Graphics,name:SymbolName,progress:number,size:number){
 const open=clamp01((progress-.34)/.66);
 if(open<=0)return;
 const {tone,fissures}=SYMBOL_SURFACE[name];
 for(const [index,line] of fissures.entries()){
  const count=line.length/2-1;
  const length=clamp01(open*1.30-index*.25)*count;
  if(length<=0)continue;
  for(const [width,tint,alpha] of [[2.9,0x221523,.68],[1.55,tone,.83],[.68,0xfff7d9,.66]]){
   g.moveTo(line[0]*size,line[1]*size);
   for(let segment=0;segment<Math.ceil(length);segment++){
    const part=Math.min(1,length-segment),i=segment*2;
    g.lineTo((line[i]+(line[i+2]-line[i])*part)*size,(line[i+1]+(line[i+3]-line[i+1])*part)*size);
   }
   g.stroke({color:tint,width,alpha:Math.min(1,open*2)*alpha,cap:'round',join:'round'});
  }
  const lead=Math.ceil(length)-1;
  const i=lead*2;
  const tip=length-lead;
  const tail=Math.max(0,tip-.56);
  const dx=(line[i+2]-line[i])*size,dy=(line[i+3]-line[i+1])*size;
  const x=line[i]*size,y=line[i+1]*size;
  const glow=clamp01(open*4)*(.5+.5*open);
  g.moveTo(x+dx*tail,y+dy*tail).lineTo(x+dx*tip,y+dy*tip)
   .stroke({color:0xfffae6,width:1.28,alpha:glow,cap:'round'});
  g.circle(x+dx*tip,y+dy*tip,.86).fill({color:0xfffae6,alpha:glow});
 }
}

export function drawClearLight(g:Graphics,vapor:FillGradient,cell:ClearingCell,cx:number,cy:number,progress:number){
 const {pinch,fracture,fade,snap,dust,stored,shock}=clearPose(cell,progress);
 if(!pinch||!fade)return;
 const surface=cell.rawSymbol?SYMBOL_SURFACE[cell.rawSymbol.name]:undefined;
 const tint=surface?.tone??0x79e7ff;
 const pressure=pinch**1.9*(1-clamp01(fracture/.16));
 const vent=surface?1:.65;
 vaporPuff(g,vapor,cx-22+pressure*14,cy+4,20,21,0xff922c,pressure*.24*vent);
 vaporPuff(g,vapor,cx+23-pressure*15,cy,22,22,0x48ddff,pressure*.23*vent);
 vaporPuff(g,vapor,cx,cy+3,29,19,tint,snap*.52);
 vaporPuff(g,vapor,cx,cy+8,23+fracture*7,10+fracture*8,tint,dust*.51);
 const power=Math.max(stored,shock);
 if(power<=.015)return;
 const release=clamp01(fracture/.22);
 const flare=1-(1-release)**3;
 const aperture=38-18*Math.max(stored,shock*(1-flare))+5*shock*flare;
 for(const side of [-1,1]){
  const x=cx+side*aperture;
  const height=12+7*flare;
  const color=side<0?0xffb16a:0x7aeaff;
  g.moveTo(x+side*7,cy-height-5).lineTo(x,cy-height).lineTo(x,cy+height).lineTo(x+side*7,cy+height+5)
   .stroke({color,width:1.2+.90*shock,alpha:power*.63,cap:'round',join:'round'});
  if(shock>.08){
   g.moveTo(x+side*1.5,cy-height*.60).lineTo(x+side*1.5,cy+height*.60)
    .stroke({color:0xfff9e8,width:1.05,alpha:shock*.78,cap:'round'});
  }
 }
}

export function drawClearFinish(g:Graphics,vapor:FillGradient,cx:number,cy:number,pose:ReturnType<typeof clearFinishPose>,details:boolean,textured:boolean){
 const {gather,residue,spread,current,lock,strike,wake,charge}=pose;
 const mid=cy+5;
 const gain=details?1:.40;
 if(!textured&&details&&residue>.025){
  const orbit=gather*gather;
  for(const side of [-1,1]){
   const tint=side<0?0xffaa49:0x56e4ff;
   const x=cx+side*(39-13*orbit);
   const lift=22-12*orbit;
   const y=mid+side*lift;
   const back=cx+side*(45-5*orbit);
   vaporPuff(g,vapor,x,y,12,7,tint,residue*.48);
   g.moveTo(back,mid+side*(lift+8)).quadraticCurveTo(back,mid+side*(lift+2),x,y)
    .stroke({color:tint,width:3.3+1.2*charge,alpha:residue*.84,cap:'round'});
   g.ellipse(x,y,3.2,2.05).fill({color:side<0?0xffd498:0xb2f7ff,alpha:residue});
  }
 }
 if(current){
  const radius=19+24*spread;
  const lift=2+12*spread;
  const strength=current*gain*(textured?.72:1);
  for(const side of [-1,1]){
   const tip=cx+side*(.8+25*spread);
   const tint=side<0?0xffaa49:0x56e4ff;
   const tail=cx+side*radius;
   const control=cx+side*(radius*.63);
   if(details){
    vaporPuff(g,vapor,tip,mid,12,7,tint,strength*(textured?.24:.42));
    g.moveTo(tail,mid+side*lift).quadraticCurveTo(control,mid+side*lift,tip,mid)
     .stroke({color:tint,width:textured?5:9,alpha:strength*.23,cap:'round'});
   }
   g.moveTo(tail,mid+side*lift).quadraticCurveTo(control,mid+side*lift,tip,mid)
    .stroke({color:tint,width:(textured?2.75:3.7)+1.7*charge,alpha:strength,cap:'round'});
   g.ellipse(tip,mid,3.5,1.9).fill({color:side<0?0xfff0c9:0xe7fcff,alpha:strength});
  }
 }
 if(!lock)return;
 const strength=lock*gain;
 const heavy=charge===1;
 const reach=9+(19+8*charge)*lock+5*strike;
 const height=2+(6+3*charge)*lock-2.8*strike;
 for(const side of [-1,1]){
  const tint=side<0?0xff9c39:0x55e5ff;
  if(details){
   vaporPuff(g,vapor,cx+side*15*lock,mid,24+3*charge,12+4*charge,tint,strength*(.52+.18*charge+.15*strike));
   if(strike>.07){
    g.moveTo(cx+side*14,mid).lineTo(cx+side*(reach+8),mid)
     .stroke({color:tint,width:1.3,alpha:strike*.80,cap:'round'});
   }
  }
  g.poly([cx,mid-height,cx+side*reach,mid+side*height*.35,cx,mid+height])
   .fill({color:tint,alpha:strength});
  if(details&&charge>=2/3&&strike>.045){
   const expansion=1-strike;
   const tip=cx+side*(21+22*expansion);
   for(const edge of [-1,1]){
    g.moveTo(cx+side*9,mid+edge*(7+6*expansion))
     .quadraticCurveTo(tip,mid+edge*(9+7*expansion),tip,mid+edge*3)
     .stroke({color:tint,width:1.5+charge,alpha:strike*charge*.72,cap:'round'});
   }
  }
  if(details&&heavy){
   // After the inward lock, two shorter pressure rims rebound outward.
   for(const delay of [0,.22]){
    const ring=clamp01((wake-delay)/.67);
    const flare=Math.sin(Math.PI*ring)*(1-ring*.62);
    if(flare<=.015)continue;
    const outer=13+32*(1-(1-ring)**2),rise=6+18*ring;
    g.moveTo(cx+side*outer*.55,mid-side*rise)
     .quadraticCurveTo(cx+side*outer*1.23,mid-side*rise*.78,cx+side*outer,mid+side*rise*.45)
     .stroke({color:tint,width:3.6-2*ring,alpha:flare*(delay?.45:.84),cap:'round'});
   }
  }
 }
 const core=4+(9+3*charge)*lock+(3+3*charge)*strike;
 g.poly([cx-core,mid,cx,mid-height*.76,cx+core,mid,cx,mid+height*.76])
  .fill({color:0xfffcf0,alpha:strength});
}

export function drawClearCurl(g:Graphics,vapor:FillGradient,chips:ClearChip[],textures:Texture[],cx:number,cy:number,material:number,age:number,charge:number,memory:number){
 for(const chip of chips){
  if(age<chip.start||age>=chip.seat)continue;
  const head=clearChipPose(chip,age);
  if(head.alpha<.02)continue;
  const tint=chip.side<0?0xffa751:0x57e6ff;
  if(chip.leader&&head.returning>0){
   // Ink Studio's aged trail samples narrow and fade toward the oldest end.
   let last=clearChipPose(chip,Math.max(chip.turn,age-memory));
   for(let step=1;step<=4;step++){
    const fresh=step/4;
    const at=Math.max(chip.turn,age-(1-fresh)*memory);
    const next=step===4?head:clearChipPose(chip,at);
    if(Math.abs(next.x-last.x)+Math.abs(next.y-last.y)>.1){
     g.moveTo(cx+last.x,cy+last.y).lineTo(cx+next.x,cy+next.y)
      .stroke({color:tint,width:(1+4*fresh)*(1+.38*charge),alpha:head.alpha*fresh*.84,cap:'round'});
    }
    last=next;
   }
   vaporPuff(g,vapor,cx+head.x,cy+head.y,10+4*charge,6+2*charge,tint,head.alpha*.55);
  }
  const spinX=Math.cos(head.angle),spinY=Math.sin(head.angle);
  g.setTransform(spinX,spinY,-spinY,spinX,cx+head.x,cy+head.y)
   .setFillStyle({alpha:head.alpha})
   .texture(textures[chip.shape],head.returning>.06?tint:material,-head.size*.5,-head.size*.40,head.size,head.size*.80)
   .resetTransform();
 }
}

export function drawClearDebris(g:Graphics,vapor:FillGradient,cell:ClearingCell,cx:number,cy:number,progress:number,charge:number,textured:boolean){
 const {fracture,fade,snap,dust,scatter}=clearPose(cell,progress);
 if(!fracture||!fade||fracture>=.73)return;
 const tail=1-clamp01((fracture-.57)/.16);
 const surface=cell.rawSymbol?SYMBOL_SURFACE[cell.rawSymbol.name]:undefined;
 const tint=surface?.tone??0x8de7ff;
 const ceramic=surface?.debris==='ceramic';
 const metal=surface?.debris==='metal';
 const seed=cell.reel*.87-cell.row*.59;
 const [cutX,cutY,nextX,nextY]=surface?.fissures[0]??[0,0,.08,-.04];
 const flashX=cx+cutX*58,flashY=cy+cutY*58;
 vaporPuff(g,vapor,flashX,flashY,ceramic?14:21,9,tint,snap*.92);
 vaporPuff(g,vapor,flashX,flashY,ceramic?6:10,3.3,0xfffae9,snap);
 if(snap>.05){
  const length=Math.hypot(nextX-cutX,nextY-cutY);
  const dx=(nextX-cutX)/length,dy=(nextY-cutY)/length;
  const reach=6+4*charge+scatter*(18+6*charge),mouth=1.2+1.2*charge+scatter*3.5;
  g.poly([
   flashX-dx*5,flashY-dy*5,
   flashX-dy*mouth,flashY+dx*mouth,
   flashX+dx*reach,flashY+dy*reach,
   flashX+dy*mouth,flashY-dx*mouth,
  ]).fill({color:0xfffae6,alpha:snap*.94});
 }
 vaporPuff(g,vapor,cx-7+scatter*15,cy+3-scatter*24,15+scatter*6,9+scatter*11,0x91abc0,dust*.41*tail);
 vaporPuff(g,vapor,cx+6-scatter*10,cy+12-scatter*14,19+scatter*7,9+scatter*9,tint,dust*.37*tail);

 if(textured)return;
 const count=surface?(metal?7:5):3;
 for(let i=0;i<count;i++){
  const life=clamp01((fracture-i*.019)/(.87-i*.029));
  if(!life||life>=1)continue;
  const angle=seed+i*2.399;
  const dx=Math.cos(angle),dy=Math.sin(angle);
  const launch=1-(1-life)**3.1;
  const distance=8+launch*(23+6*charge+i*1.65);
  const drag=clamp01((life-.26)/.62)**1.65;
  const x=cx+dx*distance*(1-.27*drag);
  const y=cy+dy*(7+launch*24)-life*(ceramic?20:12)+life**2*(metal?43:31);
  const heat=clamp01(life*31)*(1-life)**1.48*tail;
  const size=(i%3+2.4)*(ceramic?1.04:.86)*(1-life*.47);
  const spin=angle+life*(i%2?-4:5);
  const ux=Math.cos(spin)*size,uy=Math.sin(spin)*size;
  const shape=[x+ux,y+uy,x-uy*.43,y+ux*.43,x-ux*.58,y-uy*.58,x+uy*.35,y-ux*.35];
  g.poly(shape).stroke({color:0x161624,width:1.7,alpha:heat*.66});
  g.poly(shape)
   .fill({color:ceramic?0xf2e3c4:tint,alpha:heat*.96});
  g.moveTo(x-ux*.53,y-uy*.53).lineTo(x+ux*.90,y+uy*.90)
   .stroke({color:0xfff7da,width:.94,alpha:heat*.91});
  if(i<4&&i%2===0)drawSpark(g,flashX,flashY,{
   delay:i*.035,
   life:metal?.55:.39,
   vx:dx*(metal?69:48),
   vy:dy*(ceramic?47:32)-19,
   gravity:metal?34:22,
  },fracture,metal?0xffb972:tint,.91,metal?.91:.71);
 }
}

export function drawRefillRail(g:Graphics,vapor:FillGradient,x:number,currentY:number,targetY:number,fall:number,contact:number,color:number,weight:number,final:boolean){
 const energy=clamp01((fall-.13)/.80)**1.45*weight;
 if(contact===0&&energy>.02&&currentY>-28){
  const tip=Math.max(5,currentY+23);
  const guide=clamp01((fall-.65)/.35)**1.35*weight;
  const dock=targetY+34;
  for(const dir of [-1,1]){
   const edge=x+dir*(39-5*fall);
   const trail=Math.max(5,tip-13-45*fall);
   g.moveTo(edge,trail).lineTo(edge,tip).stroke({color,width:5,alpha:energy*.18,cap:'round'});
   g.moveTo(edge,trail).lineTo(edge,tip).quadraticCurveTo(edge,tip+4,edge-dir*7,tip+8)
    .stroke({color,width:1.8,alpha:energy*.81,cap:'round',join:'round'});
   g.moveTo(edge,Math.max(trail,tip-14)).lineTo(edge,tip)
    .stroke({color:0xf2fbff,width:1.15,alpha:energy*.88,cap:'round'});
   if(guide>.025){
    const xDock=x+dir*(27+7*(1-fall));
    g.moveTo(xDock,dock-8).lineTo(xDock,dock-2).lineTo(xDock-dir*8,dock-2)
     .stroke({color,width:1.8,alpha:guide*.81,cap:'round',join:'round'});
   }
  }
  return;
 }
 if(contact<=0||contact>=1)return;
 const y=targetY+34;
 const fade=(1-contact)**1.7*weight;
 const travel=1-(1-contact)**2.65;
 const span=20+22*travel;
 const seat=(1-clamp01(contact/.54))**1.15*weight;
 const impactColor=final?0xffdfa2:0xe4f9ff;
 vaporPuff(g,vapor,x,y,span+1,5+contact*8,final?0xffb45a:color,fade*.64);
 if(seat>.02){
  g.moveTo(x-span*.65,y).lineTo(x+span*.65,y)
   .stroke({color:impactColor,width:2.5+seat,alpha:seat*.92,cap:'round'});
 }
 for(const dir of [-1,1]){
  const rim=final?(dir<0?0xffac57:0x73e9ff):color;
  const edge=x+dir*span;
  const lip=11-7*travel;
  g.moveTo(edge-dir*(13+5*travel),y).lineTo(edge-dir*4,y)
   .quadraticCurveTo(edge,y,edge,y-lip)
   .stroke({color:rim,width:4.5,alpha:fade*.28,cap:'round'});
  g.moveTo(edge-dir*12,y).lineTo(edge-dir*4,y).quadraticCurveTo(edge,y,edge,y-lip)
   .stroke({color:rim,width:2.2,alpha:fade*.98,cap:'round'});
  if(final&&contact<.81){
   const seal=clamp01(contact/.81);
   const notch=x+dir*(40-22*seal);
   g.moveTo(notch+dir*8,y-7).lineTo(notch,y-7).lineTo(notch-dir*4,y-4)
    .stroke({color:rim,width:1.7,alpha:weight*(1-seal)**1.3,cap:'round',join:'round'});
  }
  for(let index=0;index<(final?3:2);index++){
   const spark=REFILL_SPARKS[index];
   drawSpark(g,x+dir*16,y,{...spark,vx:spark.vx*dir},contact,final?0xffcd87:color,.83,weight*.94);
  }
  g.moveTo(x+dir*(8+contact*22),y-3).lineTo(x+dir*(10+contact*26),y-6-contact*7)
   .stroke({color:0xeefaff,width:1.35,alpha:fade*.76,cap:'round'});
 }
}
