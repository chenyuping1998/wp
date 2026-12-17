import { FillGradient, type Graphics } from 'pixi.js';

export function createVaporFill(){
 return new FillGradient({type:'radial',center:{x:.5,y:.5},outerRadius:.5,textureSpace:'local',colorStops:[
  {offset:0,color:'rgba(255,255,255,0.88)'},
  {offset:.32,color:'rgba(255,255,255,0.56)'},
  {offset:.67,color:'rgba(255,255,255,0.17)'},
  {offset:1,color:'rgba(255,255,255,0)'},
 ]});
}

export function vaporPuff(g:Graphics,fill:FillGradient,x:number,y:number,rx:number,ry:number,color:number,alpha:number){
 if(alpha>.008)g.ellipse(x,y,rx,ry).fill({fill,color,alpha});
}
