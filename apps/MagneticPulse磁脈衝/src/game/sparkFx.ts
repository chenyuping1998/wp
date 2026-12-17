import type { Graphics } from 'pixi.js';
import { sparkPose, type Spark } from './sparkMotion';

export function drawSpark(g:Graphics,cx:number,cy:number,spark:Spark,progress:number,tint:number,scale=1,opacity=1){
 const pose=sparkPose(spark,progress);
 const alpha=pose.alpha*opacity;
 if(alpha<.02)return;
 const x=cx+pose.x*scale,y=cy+pose.y*scale;
 const stretch=scale*(.065+.105*pose.heat);
 const tx=x-pose.u*stretch,ty=y-pose.v*stretch;
 g.moveTo(tx,ty).lineTo(x,y).stroke({color:tint,width:2.7*scale,alpha:alpha*.34,cap:'round'});
 g.moveTo(tx+(x-tx)*.34,ty+(y-ty)*.34).lineTo(x,y)
  .stroke({color:pose.heat>.20?0xfff5cf:tint,width:1.35*scale,alpha,cap:'round'});
}
