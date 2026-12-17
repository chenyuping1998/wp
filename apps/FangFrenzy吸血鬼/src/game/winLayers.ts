/** Win-presentation layers that sit under and over the winning tiles. Pure drawing; the theme passes its colour.
 *  The line itself is each game's own (WinLines.svelte); these add depth around it:
 *    halo  – soft light BEHIND a winning tile (WinScrim's layer), breathing on the win gesture's three beats
 *    gloss – one slanted band of light crossing the tile as the line reaches it
 *  No stars, no hard rings, no frames: stacked translucent plates and a clipped band. */
import type { Graphics } from 'pixi.js';
const clamp=(x:number)=>Math.max(0,Math.min(1,x));
const ease=(x:number)=>{const t=clamp(x);return t*t*(3-2*t)};
const WIN_BEATS=[0,520,1040];
/** 1 on each beat of the win gesture, decaying between them. */
export const winSurge=(age:number)=>{let e=0;for(const beat of WIN_BEATS){const d=age-beat;if(d>=0)e=Math.max(e,Math.exp(-d/170));}return e;};
/** (x, y) is the cell centre. Twelve thin plates 2 % apart: fewer and the steps between them show as rings. */
export function drawWinHalo(g:Graphics,x:number,y:number,size:number,age:number,color:number){
 if(age<0)return;const alpha=ease(age/160)*(.02+.024*winSurge(age));
 for(let i=12;i>=1;i--){const half=size*(.5+i*.02);g.roundRect(x-half,y-half,half*2,half*2,size*(.14+i*.02)).fill({color,alpha});}
}
const clipX=(poly:number[][],limit:number,keepLess:boolean)=>{
 const out:number[][]=[],inside=(p:number[])=>keepLess?p[0]<=limit:p[0]>=limit;
 for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length];
  if(inside(a))out.push(a);
  if(inside(a)!==inside(b)){const f=(limit-a[0])/(b[0]-a[0]);out.push([limit,a[1]+(b[1]-a[1])*f]);}
 }return out;
};
export function drawGlossSweep(g:Graphics,x:number,y:number,size:number,age:number,color:number){
 const t=(age-40)/460;if(t<=0||t>=1)return;
 const half=size*.455,slant=size*.3,cx=x-half*2+ease(t)*half*4,fade=Math.sin(Math.PI*t);
 for(const [width,alpha]of [[size*.36,.05],[size*.2,.08],[size*.07,.14]]){
  let poly=[[cx-width/2+slant,y-half],[cx+width/2+slant,y-half],[cx+width/2-slant,y+half],[cx-width/2-slant,y+half]];
  poly=clipX(clipX(poly,x-half,false),x+half,true);
  if(poly.length>=3)g.poly(poly.flat(),true).fill({color,alpha:alpha*fade});
 }
}
/** The amount plate lands with a small overshoot and ticks on the second beat. */
export const readoutPop=(age:number)=>age<=0?0:age<110?.6+.56*(age/110):1.16-.16*ease((age-110)/170)+.035*winSurge(age-280);
export const WIN_HALO_COLOR=0xc8324e,WIN_GLOSS_COLOR=0xf2e6ee;
