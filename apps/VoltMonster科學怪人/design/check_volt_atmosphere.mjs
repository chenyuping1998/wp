import assert from 'node:assert/strict';import fs from 'node:fs';import {register} from 'node:module';
import {graphicsRecorder} from './volt_graphics_record.mjs';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const {VOLT_PROPS,propMotion,cableDisplacement,lampPoint}=await import('../src/game/voltBackground.ts');
const {drawVoltAtmosphere,filament,stormLight}=await import('../src/game/voltAtmosphereDrawing.ts');
const finite=x=>{if(typeof x==='number')assert.ok(Number.isFinite(x));else if(Array.isArray(x))x.forEach(finite);else if(x&&typeof x==='object')Object.values(x).forEach(finite);};
const peaks={},duty={};let frames=0,maxCommands=0,minLampArea=Infinity,maxLampArea=0;
for(const mode of ['base','feature','hold']){
 let lit=0,total=0,peak=0;
 for(let t=0;t<=60000;t+=40){
  const g=graphicsRecorder(),r=drawVoltAtmosphere(g,mode,t);finite(g.commands);maxCommands=Math.max(maxCommands,g.commands.length);assert.ok(g.commands.length<300,'bounded background draw budget');
  for(const c of g.commands)if(c.alpha!==undefined)assert.ok(c.alpha>=0&&c.alpha<=1);
  peak=Math.max(peak,r.filaments);lit+=r.filaments>0;total++;frames++;
  for(const p of VOLT_PROPS[mode]){
   const m=propMotion(p,t);finite(m);
   if(p.motion==='swing')assert.ok(Math.abs(m.angle)<=Math.PI/72+.0001,'restrained suspension');
   if(p.texture==='voltCables')for(const u of [0,.08,.12,.88,.92,1])assert.ok(Math.abs(cableDisplacement(p,t,u))<1e-10,'cable brackets stay pinned');
   if(p.texture==='voltLamp'){
    assert.deepEqual(lampPoint(p,t,p.w*.5,p.h*.035),[p.w*.5,p.h*.035]);
    // The shade remains rigid; the short chain blend must keep positive area.
    const cols=6,rows=28;
    for(let row=0;row<rows;row++)for(let col=0;col<cols;col++){
     const a=lampPoint(p,t,p.w*col/cols,p.h*row/rows),b=lampPoint(p,t,p.w*(col+1)/cols,p.h*row/rows),c=lampPoint(p,t,p.w*col/cols,p.h*(row+1)/rows);
     const area=((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/(p.w/cols*p.h/rows);
     minLampArea=Math.min(minLampArea,area);maxLampArea=Math.max(maxLampArea,area);assert.ok(area>.8&&area<1.2,'no ceiling-lamp folds or stretching');
    }
   }
  }
 }
 assert.ok(peak>0,`${mode} must visibly discharge`);peaks[mode]=peak;duty[mode]=lit/total;
}
for(let t=0;t<10000;t+=11){const a=[23,77],b=[180,103],line=filament(a,b,t,7,-14,5);assert.deepEqual(line[0],a);assert.deepEqual(line.at(-1),b);finite(line);assert.ok(stormLight(t)<=.59);}
const result={passed:true,frames,maxCommands,peaks,duty,minLampArea,maxLampArea,checks:['pinned cable brackets','fixed ceiling mounts','lamp mesh area','metal-contact endpoints','bounded finite effects','all three scenes discharge']};
fs.writeFileSync(new URL('./source/volt_delivery/background_motion_v2_checks.json',import.meta.url),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
