import { clamp01 } from './symbolMotion.ts';
import type { RawSymbol } from './types';

// Shares of six- and seven-symbol prefixes selected for presentation. Calibrated
// against weighted published books with design/check_gauntlet_rate.mjs.
const cueRates:Record<string,readonly [number,number]>={BASE:[.116,1],CHARGE:[.659,1],OVERDRIVE:[1,.766]};

export function gauntletEligible(board:RawSymbol[][],mode:string){
 const rates=cueRates[mode.toUpperCase()];
 if(!rates)return false;
 const counts=new Map<string,number>();
 let fingerprint=2166136261;
 for(const column of board.slice(0,-1)){
  for(const {name} of column.slice(1,-1)){
   for(const char of name)fingerprint=Math.imul(fingerprint^char.charCodeAt(0),16777619);
   if(name!=='P'&&name!=='S')counts.set(name,(counts.get(name)??0)+1);
  }
 }
 const most=Math.max(...counts.values());
 if(most!==6&&most!==7)return false;
 fingerprint=Math.imul(fingerprint^(fingerprint>>>16),0x85ebca6b);
 return ((fingerprint^(fingerprint>>>13))>>>0)/0x100000000<rates[most-6];
}

export const gauntletRiseMs=(turbo:boolean)=>turbo?104:172;

export function gauntletChargePose(elapsed:number,rise:number,fade=0,won=false,vent=false){
 const charge=clamp01(elapsed/rise);
 // Early readable light, then a tighter hold on the knuckles before contact.
 const ignition=clamp01((charge-.09)/.74);
 const energy=(1-(1-ignition)**1.75)*(1-fade)**1.45;
 const contact=won&&fade>0?Math.sin(Math.PI*clamp01(fade*2.2))*(1-fade):0;
 const filament=clamp01((charge-.19)/.61)*(1-fade)**1.7;
 const escape=vent?fade:0;
 return {energy,contact,filament,escape,clock:elapsed/1000,extent:(.58+.42*charge)*(1-fade*.58)};
}
