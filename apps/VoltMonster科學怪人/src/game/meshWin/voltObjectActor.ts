/** Runtime cutout compositing: rigid mechanisms move without stretching their paint. */
import {Container,Graphics,Sprite,Texture} from 'pixi.js';
import {OBJECT_PARTS,objectPartPose,type ObjectPart} from './voltObjectActing';
const cache=new WeakMap<Texture,Map<string,Texture[]>>();
const SIZE=512,K=SIZE/256;
function path(ctx:CanvasRenderingContext2D,p:ObjectPart){
 ctx.beginPath();for(let i=0;i<p.outline.length;i+=2){const x=p.outline[i],y=p.outline[i+1];if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}ctx.closePath();
}
function texturesFor(source:Texture,symbol:string){
 let bySymbol=cache.get(source);if(!bySymbol){bySymbol=new Map();cache.set(source,bySymbol);}
 const known=bySymbol.get(symbol);if(known)return known;
 const parts=OBJECT_PARTS[symbol],image=source.source.resource as CanvasImageSource;
 const canvas=()=>{const c=document.createElement('canvas');c.width=c.height=SIZE;const ctx=c.getContext('2d')!;ctx.scale(K,K);return{c,ctx};};
 const base=canvas();base.ctx.drawImage(image,0,0,256,256);
 for(const part of parts){base.ctx.save();path(base.ctx,part);base.ctx.globalCompositeOperation='destination-out';base.ctx.fill();base.ctx.restore();}
 // Recesses belong behind a movable piece. The glass and copper shells stay fixed.
 for(const part of parts)if(part.well){
  base.ctx.save();path(base.ctx,part);base.ctx.clip();base.ctx.globalCompositeOperation='destination-over';
  const lo=part.well==='glass'?85:part.well==='potion'?78:part.well==='plasma'?107:198,hi=part.well==='glass'?170:part.well==='potion'?178:part.well==='plasma'?148:236;
  const grad=base.ctx.createLinearGradient(lo,0,hi,0);
  if(part.well==='glass'){grad.addColorStop(0,'#04aebb');grad.addColorStop(.5,'#10d7d5');grad.addColorStop(1,'#078d9e');}
  else if(part.well==='potion'){grad.addColorStop(0,'#2e9518');grad.addColorStop(.5,'#4fb50a');grad.addColorStop(1,'#437709');}
  else if(part.well==='plasma'){grad.addColorStop(0,'#542b8d');grad.addColorStop(.5,'#643498');grad.addColorStop(1,'#492779');}
  else{grad.addColorStop(0,'#704422');grad.addColorStop(.45,'#f1a148');grad.addColorStop(1,'#844923');}
  base.ctx.fillStyle=grad;base.ctx.fillRect(0,0,256,256);base.ctx.restore();
 }
 const out=[Texture.from(base.c)];
 for(const part of parts){const {c,ctx}=canvas();path(ctx,part);ctx.clip();ctx.drawImage(image,0,0,256,256);out.push(Texture.from(c));}
 bySymbol.set(symbol,out);return out;
}
export function makeVoltObjectActor(source:Texture,symbol:string){
 const specs=OBJECT_PARTS[symbol];if(!specs)return null;
 const textures=texturesFor(source,symbol),root=new Container();root.label=`Volt ${symbol} rigid object acting`;
 const base=new Sprite(textures[0]);base.setSize(256,256);root.addChild(base);
 const pieces=specs.map((part,i)=>{
  const s=new Sprite(textures[i+1]);s.setSize(256,256);s.pivot.set(part.pivot[0]*K,part.pivot[1]*K);s.position.set(...part.pivot);s.label=`Volt ${symbol} moving ${part.name}`;root.addChild(s);
  if(part.clip){const mask=new Graphics().poly(part.clip).fill(0xffffff);root.addChild(mask);s.mask=mask;}
  return{part,s};
 });
 return{root,tick(t:number,duration:number){for(const{part,s}of pieces){const p=objectPartPose(symbol,part.name,t,duration);s.position.set(part.pivot[0]+p.x,part.pivot[1]+p.y);s.angle=p.rot;}}};
}
