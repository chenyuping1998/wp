// Every symbol must be schedulable; actual low-accessory curves must move,
// differ, stay bounded and return continuously to the resting illustration.
import fs from 'node:fs';
import {accessoryPose,LOW_PARTS} from '../src/game/symbolAccessoryMotion.ts';
import {FRAME_ACTS} from '../src/game/symbolFrameAct.ts';
const src=fs.readFileSync(new URL('../src/game/idleLife.svelte.ts',import.meta.url),'utf8');
const names=['H1','H2','H3','H4','W','S','P','L1','L2','L3','L4','L5'];
const body=src.match(/FIDGET_NAMES = new Set\(\[([^\]]+)/)?.[1]??'';
for(const n of names)if(!body.includes(`'${n}'`))throw Error(`${n} cannot act at rest`);
const curves=[];
for(const [name,parts]of Object.entries(LOW_PARTS)){
 const curve=[];let magnitude=0;
 for(let t=0;t<=1200;t+=10)for(const part of parts){
  const p=accessoryPose(name,part,t,1,1);
  const values=[p.dx,p.dy,p.rotation,p.sx-1,p.sy-1];
  if(values.some(v=>!Number.isFinite(v)||Math.abs(v)>.3))throw Error(`${name}: invalid pose`);
  if((t===0||t===1200)&&values.some(v=>Math.abs(v)>1e-8))throw Error(`${name}: endpoint snap`);
  magnitude=Math.max(magnitude,...values.map(Math.abs));curve.push(...values);
 }
 if(magnitude<.08)throw Error(`${name}: no visible accessory performance`);
 const signature=curve.map(v=>v.toFixed(4)).join(',');
 if(curves.includes(signature))throw Error(`${name}: duplicated performance`);
 curves.push(signature);
}
// 7 premium/feature acts (H1-H4, W, S, P) + 12-06 the five low-symbol win acts (L1-L5, played on a win only)
const ACTS=Object.keys(FRAME_ACTS);
const missing=['H1','H2','H3','H4','W','S','P','L1','L2','L3','L4','L5'].filter(k=>!ACTS.includes(k));
if(missing.length)throw Error('Missing drawn acts: '+missing.join(', '));
console.log(`check_symbol_idle OK — 12 symbols; ${ACTS.length} drawn acts (7 premium/feature + 5 low win), 5 distinct accessory acts`);
