import { clearRelease, type ClearingCell } from './clearMotion.ts';
import { clamp01 } from './symbolMotion.ts';

export type ClearChip = {
 side:number; shape:number; size:number; angle:number;
 start:number; turn:number; seat:number;
 x:number; y:number; outerX:number; outerY:number; leader:boolean;
};

export function clearChips(cell:ClearingCell,breakup:number,seat:number,charge:number):ClearChip[]{
 const seed=cell.reel*7+cell.row*3;
 const release=clearRelease(cell)*breakup;
 const count=charge===1?6:4;
 return Array.from({length:count},(_,i)=>{
  const side=i%2===0?-1:1;
  const layer=Math.floor(i/2);
  const spread=(seed+i*3)%5;
  return {
   side,shape:(seed+i)%4,size:4.2+spread*.58+charge*1.5,angle:seed*.89+i*2.4,
   start:release+i*breakup*.012,
   turn:breakup*(.718-.059*charge+layer*.029),
   seat:seat-layer*(3+charge),
   x:side*(5+spread),y:(layer-1)*5+spread-3,
   outerX:side*(32+spread*1.4+charge*3-layer*3),
   outerY:side*(22-layer*17+spread+charge*5),
   leader:layer===0,
  };
 });
}

export function clearChipPose(chip:ClearChip,age:number){
 if(age<chip.turn){
  const t=clamp01((age-chip.start)/(chip.turn-chip.start));
  const flight=1-(1-t)**2.8;
  const alpha=clamp01(t*11)*(.90-.37*t);
  return {x:chip.x+(chip.outerX-chip.x)*flight,y:chip.y+(chip.outerY-chip.y)*flight,
   angle:chip.angle+chip.side*flight*3.2,size:chip.size,alpha,returning:0};
 }
 const returning=clamp01((age-chip.turn)/(chip.seat-chip.turn));
 const t=returning**1.32,q=1-t;
 // Cubic return follows the field past the apex before turning toward the contact point.
 const x=q**3*chip.outerX+3*q*q*t*(chip.outerX+chip.side*5)+3*q*t*t*chip.side*11;
 const y=q**3*chip.outerY+3*q*q*t*(chip.outerY-chip.side*22)+3*q*t*t*(5-chip.side*17)+t**3*5;
 const alpha=(.53+.44*clamp01(returning*3))*(1-clamp01((returning-.88)/.12));
 return {x,y,angle:chip.angle+chip.side*(3.2+returning*5),size:chip.size*(1-.56*t),alpha,returning};
}
