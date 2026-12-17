/** Deterministic laboratory hardware, electricity and winning-circuit drawing. */
import type { Graphics } from 'pixi.js';
export type WirePoint={x:number;y:number};
export const LAB_TRANSITION={duration:1300,cover:650,discharge:510} as const;
export const WIN_GESTURE_MS=1500;
export const winPresentationHold=(stagger:number,speed:number)=>Math.max(220,WIN_GESTURE_MS/speed-stagger);
const clamp=(x:number)=>Math.max(0,Math.min(1,x));
const ease=(x:number)=>{const t=clamp(x);return t*t*(3-2*t)};
export function transitionPhase(ms:number){
 return{charge:ease(ms/360),flash:ms<510?0:ms<600?ease((ms-510)/90):ms<=710?1:1-ease((ms-710)/190),energy:clamp((ms-180)/340)*(1-ease((ms-850)/350))};
}
const path=(g:Graphics,points:number[],width:number,color:number,alpha=1)=>g.poly(points,false).stroke({width,color,alpha,cap:'round',join:'round'});
/** Fine forks grow along a stable strike; only the electrical contour flickers. */
function electricContour(points:WirePoint[],ms:number,roughness:number,seed:number){
 const out:number[]=[];
 for(let i=1;i<points.length;i++){
  const a=points[i-1],b=points[i],dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy)||1;
  const n=Math.max(2,Math.ceil(len/19));
  for(let j=0;j<n;j++){
   const f=j/n,v=Math.sin(Math.PI*f)*(Math.sin(j*2.17+i*7.1+seed+ms/43)*.62+Math.sin(j*4.7-i+ms/27)*.38)*roughness;
   out.push(a.x+dx*f-dy/len*v,a.y+dy*f+dx/len*v);
  }
 }
 if(points.length)out.push(points.at(-1)!.x,points.at(-1)!.y);return out;
}
function electricLight(g:Graphics,points:number[],k:number,energy:number,width=1){
 for(const [size,color,alpha]of [[44,0x4ff0c8,.035],[24,0x4ff0c8,.075],[11,0x64fbd5,.2],[4,0xa4ffe8,.7],[1.3,0xf4fffd,.98]])path(g,points,size*k*width,color,alpha*energy);
}
export function drawLightningTransition(g:Graphics,w:number,h:number,ms:number){
 g.clear();if(ms<0||ms>=LAB_TRANSITION.duration)return;
 const p=transitionPhase(ms),u=Math.min(w,h),k=u/720;
 const pulse=.76+.14*Math.sin(ms/39)+.1*Math.sin(ms/17);
 const strength=p.energy*pulse;
 g.rect(0,0,w,h).fill({color:0x07131b,alpha:.22*p.charge*(1-ease((ms-850)/350))});
 const cx=w*.53,cy=h*.55;
 // Overlapping translucent discs make a soft falloff, rather than three hard rings.
 for(let ring=14;ring>=1;ring--){const f=ring/14;g.circle(cx,cy,u*.32*f).fill({color:0x4ff0c8,alpha:.014*(1-f*.7)*strength});}
 if(ms>160&&ms<1170){
  const main=[{x:w*.53,y:0},{x:w*.46,y:h*.24},{x:w*.55,y:h*.24},{x:w*.48,y:h*.53},{x:w*.565,y:h*.46},{x:w*.49,y:h*.76},{x:w*.53,y:h}];
  const lead=growVoltagePath(main,ease((ms-160)/260)*(main.length-1));
  if(lead.length>1){
   const points=electricContour(lead,ms,6*k,0);
   electricLight(g,points,k,strength);
  }
  if(ms>280){
   const branches=[
    [{x:w*.49,y:h*.36},{x:w*.36,y:h*.32},{x:w*.38,y:h*.43},{x:w*.17,y:h*.49},{x:w*.04,y:h*.65}],
    [{x:w*.51,y:h*.51},{x:w*.68,y:h*.57},{x:w*.65,y:h*.65},{x:w*.84,y:h*.64},{x:w*.97,y:h*.77}],
    [{x:w*.5,y:h*.73},{x:w*.34,y:h*.79},{x:w*.35,y:h*.86},{x:w*.19,y:h*.96}],
   ];
   for(const [n,branch]of branches.entries()){
    const grown=growVoltagePath(branch,clamp((ms-280-n*40)/180)*(branch.length-1));
    if(grown.length<2)continue;
    const points=electricContour(grown,ms,3.4*k,n*2.3);
    electricLight(g,points,k,strength*(.6+n*.08),.45);
   }
  }
  // Secondary leaders hang off the forks; each dies at a different time.
  for(let i=0;i<4;i++){
   const age=ms-380-i*47;if(age<0||age>470)continue;
   const x=w*(i%2?.72:.29),y=h*(.30+i*.13),side=i%2?1:-1;
   const nodes=[{x,y},{x:x+side*u*.024,y:y+u*.03},{x:x+side*u*.08,y:y+u*.07},{x:x+side*u*.105,y:y+u*.14}];
   const branch=growVoltagePath(nodes,ease(age/140)*3);
   if(branch.length>1)electricLight(g,electricContour(branch,ms,2.5*k,i+8),k,Math.sin(Math.PI*age/470)*.55,.24);
  }
 }
 if(p.flash>0)g.rect(0,0,w,h).fill({color:0xedfff8,alpha:p.flash});
}
export function growVoltagePath(points:WirePoint[],progress:number){
 if(!points.length)return[];
 const n=Math.min(points.length-1,Math.max(0,progress)),i=Math.floor(n),out=points.slice(0,i+1);
 if(i<points.length-1&&n>i){const a=points[i],b=points[i+1],f=n-i;out.push({x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f});}return out;
}
export function pathSamples(points:WirePoint[],from:number,to:number,step:number):WirePoint[]{
 if(step<=0)return[];
 const out:WirePoint[]=[];let walked=0,next=Math.max(0,from);
 for(let i=1;i<points.length;i++){const a=points[i-1],b=points[i],len=Math.hypot(b.x-a.x,b.y-a.y);if(len<.0001)continue;
  while(next<=walked+len&&next<=to){const f=(next-walked)/len;out.push({x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f});next+=step;}walked+=len;if(next>to)break;
 }return out;
}
// ── the winning circuit ─────────────────────────────────────────────────────
// A line is not a stroke that appears: it is a conductor that gets LIVE. Layers, back to front:
//   halo behind every winning tile (WinScrim, between the two board layers) · the tile's own gesture ·
//   one gloss sweep across the tile as its reel is reached · the conductor · a live arc riding it ·
//   current packets · the contact strike on each socket · the readout.
// Everything keys off the same three beats as the symbols' 1.5 s gesture, so tile, light and wire move together.
const WIN_BEATS=[0,520,1040];
/** 1 on each beat of the win gesture, decaying between them. */
export const winSurge=(age:number)=>{let e=0;for(const beat of WIN_BEATS){const d=age-beat;if(d>=0)e=Math.max(e,Math.exp(-d/170));}return e;};
export function drawVoltagePath(g:Graphics,points:WirePoint[],age:number,index:number,k:number,density=1){
 if(points.length<2)return;const nums=points.flatMap(p=>[p.x,p.y]),thin=k*density,surge=winSurge(age-index*27);
 // insulated copper conductor with a lit core
 path(g,nums,11*thin,0x061219,.8);path(g,nums,6.4*thin,0xc47a3a,.95);path(g,nums,3.2*thin,0x143f3e,.95);path(g,nums,1.9*thin,0x4ff0c8,.55+.45*surge);
 // the arc: it leaves the wire between sockets and returns to it at every one, and swells on the beat.
 // Past six lines the board is already full of wire; the rest stay conductors.
 if(index<6){
  const arc=electricContour(points,age,(2+2.6*surge)*k,index*1.7);
  path(g,arc,15*thin,0x4ff0c8,.04+.08*surge);path(g,arc,6.5*thin,0x64fbd5,.09+.2*surge);path(g,arc,2.3*thin,0xa4ffe8,.3+.5*surge);path(g,arc,.9*thin,0xf4fffd,.45+.5*surge);
 }
 for(const delay of [0,650]){const head=(age-80-index*27-delay)*1.08*k;if(head<0)continue;
  const packet=pathSamples(points,Math.max(0,head-68*k),head,7*k);if(packet.length<2)continue;
  const zig=packet.flatMap((p,i)=>[p.x,p.y+Math.sin(i*2.8+age/38)*2.2*k]);
  path(g,zig,13*thin,0x4ff0c8,.13);path(g,zig,4*thin,0x4ff0c8,.85);path(g,zig,1.5*thin,0xf0fffa,.95);
 }
}
export function drawVoltageSocket(g:Graphics,x:number,y:number,k:number,age:number){
 if(age<0)return;const hit=Math.max(0,1-age/300),beat=winSurge(age);
 if(hit>0){
  // the strike: a soft bloom and three short forks thrown off the contact, gone in 0.3 s
  for(let i=5;i>=1;i--)g.circle(x,y,(8+i*5.5)*k*(1.15-hit*.35)).fill({color:0x4ff0c8,alpha:.05*hit});
  for(let i=0;i<3;i++){
   const a=i*2.094+x*.013+y*.007,len=(16+7*i)*k*(1-hit*.4),mid=len*.55,jag=Math.sin(age/21+i*2.3)*4*k,cos=Math.cos(a),sin=Math.sin(a);
   path(g,[x,y,x+cos*mid-sin*jag,y+sin*mid+cos*jag,x+cos*len,y+sin*len],1.5*k,0xeafff9,hit*.85);
  }
 }
 g.roundRect(x-9*k,y-6*k,18*k,12*k,3.2*k).fill({color:0x101f27}).stroke({width:2*k,color:0xc47a3a});
 g.circle(x,y,(3+1.6*beat+hit*2)*k).fill({color:0x4ff0c8,alpha:.7+.3*Math.max(beat,hit)});
 g.circle(x,y,1.3*k).fill({color:0xf4fffd,alpha:.55+.45*Math.max(beat,hit)});
}
/** Soft light behind a winning tile, breathing on the beat. (x, y) is the cell centre. No edge anywhere: stacked translucent plates. */
export function drawWinHalo(g:Graphics,x:number,y:number,size:number,age:number){
 if(age<0)return;const alpha=ease(age/160)*(.02+.024*winSurge(age));
 // twelve thin plates 2 % apart: fewer and the steps between them show as rings
 for(let i=12;i>=1;i--){const half=size*(.5+i*.02);g.roundRect(x-half,y-half,half*2,half*2,size*(.14+i*.02)).fill({color:0x4ff0c8,alpha});}
}
const clipX=(poly:number[][],limit:number,keepLess:boolean)=>{
 const out:number[][]=[],inside=(p:number[])=>keepLess?p[0]<=limit:p[0]>=limit;
 for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length];
  if(inside(a))out.push(a);
  if(inside(a)!==inside(b)){const f=(limit-a[0])/(b[0]-a[0]);out.push([limit,a[1]+(b[1]-a[1])*f]);}
 }return out;
};
/** One slanted band of light crossing a tile as the current reaches it; clipped to the tile. */
export function drawGlossSweep(g:Graphics,x:number,y:number,size:number,age:number){
 const t=(age-40)/460;if(t<=0||t>=1)return;
 const half=size*.455,slant=size*.3,cx=x-half*2+ease(t)*half*4,fade=Math.sin(Math.PI*t);
 for(const [width,alpha]of [[size*.36,.05],[size*.2,.08],[size*.07,.14]]){
  let poly=[[cx-width/2+slant,y-half],[cx+width/2+slant,y-half],[cx+width/2-slant,y+half],[cx-width/2-slant,y+half]];
  poly=clipX(clipX(poly,x-half,false),x+half,true);
  if(poly.length>=3)g.poly(poly.flat(),true).fill({color:0xeafff9,alpha:alpha*fade});
 }
}
/** The readout lands with a small overshoot and ticks on each beat. */
export const readoutPop=(age:number)=>age<=0?0:age<110?.6+.56*(age/110):1.16-.16*ease((age-110)/170)+.035*winSurge(age-280);
export function drawVoltageReadout(g:Graphics,w:number,cellSize:number,age:number){
 g.clear();const k=cellSize/118,h=cellSize*.27,width=w+30*k,left=-width/2;
 g.roundRect(left-3*k,-h/2-3*k,width+6*k,h+6*k,6*k).fill({color:0x4ff0c8,alpha:.1+.14*winSurge(age)});
 g.roundRect(left,-h/2,width,h,4*k).fill({color:0x101e27}).stroke({width:1.7*k,color:0xc47a3a});
 g.rect(left+1.5*k,-h*.33,3*k,h*.66).fill({color:0xe6ac6c});
 g.rect(width/2-4.5*k,-h*.33,3*k,h*.66).fill({color:0xc47a3a});
 for(let i=0;i<3;i++)g.roundRect(left+8*k+i*3.5*k,-h*.2,2.3*k,h*.4,.7*k).fill({color:age>80+i*70?0x4ff0c8:0x203f42});
 g.poly([left+8*k,-h/2+2.5*k,width/2-8*k,-h/2+2.5*k],false).stroke({width:k,color:0xeafff9,alpha:.32});
}
