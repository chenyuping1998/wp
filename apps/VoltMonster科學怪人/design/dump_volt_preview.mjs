/** Preview poses from the same rigs and skinning functions as the runtime. */
import fs from 'node:fs';import path from 'node:path';import {register} from 'node:module';import{fileURLToPath,pathToFileURL}from'node:url';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const app=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const {buildRig,skin}=await import(pathToFileURL(path.join(app,'src/game/meshWin/meshRig.ts')).href);
const {VOLT_SYMBOLS}=await import(pathToFileURL(path.join(app,'src/game/meshWin/voltSymbols.ts')).href);
const {drawVoltWinDetail}=await import(pathToFileURL(path.join(app,'src/game/meshWin/voltWinDetail.ts')).href);
const {OBJECT_PARTS,objectPartPose}=await import(pathToFileURL(path.join(app,'src/game/meshWin/voltObjectActing.ts')).href);
const all={};for(const[key,spec]of Object.entries(VOLT_SYMBOLS)){
 const rig=buildRig(spec.rig);all[key]={frames:[],fx:[],parts:OBJECT_PARTS[key]??[],acting:[]};
 for(let i=0;i<31;i++){
  const positions=new Float32Array(rig.rest.length);skin(rig,spec.pose(rig,i*50),spec.feetY,positions);
  all[key].frames.push(Array.from(positions,(v,j)=>Math.round((v-rig.rest[j])*10000)/10000));
  all[key].acting.push((OBJECT_PARTS[key]??[]).map(p=>objectPartPose(key,p.name,i*50,spec.durationMs)));
  const commands=[];let shape;
  const g={clear(){return this},poly(points,closed){shape={kind:'path',points,closed};return this},circle(x,y,r){shape={kind:'circle',x,y,r};return this},stroke(style){commands.push({...shape,...style,paint:'stroke'});return this},fill(style){commands.push({...shape,...style,paint:'fill'});return this}};
  const point=(x,y)=>{if(OBJECT_PARTS[key])return[x,y];const col=Math.max(0,Math.min(48,Math.round(x/256*48))),row=Math.max(0,Math.min(48,Math.round(y/256*48))),index=(row*49+col)*2;return[x+positions[index]-rig.rest[index],y+positions[index+1]-rig.rest[index+1]]};
  drawVoltWinDetail(g,key,i*50,spec.durationMs,point);all[key].fx.push(commands);
 }
}
fs.writeFileSync(path.join(app,'design/.volt_preview_poses.json'),JSON.stringify(all));
