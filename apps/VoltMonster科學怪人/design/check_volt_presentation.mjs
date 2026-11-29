import assert from 'node:assert/strict';
import {register} from 'node:module';
import fs from 'node:fs';
import {graphicsRecorder} from './volt_graphics_record.mjs';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const {LAB_TRANSITION,transitionPhase,drawLightningTransition,growVoltagePath,pathSamples,drawVoltagePath,drawVoltageSocket,drawVoltageReadout,winPresentationHold}=await import('../src/game/voltPresentation.ts');
const {VOLT_SYMBOLS}=await import('../src/game/meshWin/voltSymbols.ts');
const longest=Math.max(...Object.values(VOLT_SYMBOLS).map(s=>s.durationMs));
for(const speed of [1,1.35,2,4])for(const stagger of [90,40])for(let last=0;last<5;last++)assert.ok((last+1)*stagger+winPresentationHold(stagger,speed)>=last*stagger+longest/speed-.001,'last winning symbol must finish before its line hides');
for(const speeds of [[1,2,2,1.35,2],[2,2,1,2,2]])for(const stagger of [90,40]){
 const end=speeds.length*stagger+winPresentationHold(stagger,Math.min(...speeds));
 speeds.forEach((speed,i)=>assert.ok(end>=i*stagger+longest/speed-.001,'changing turbo during a line must not cut an earlier symbol short'));
}
assert.equal(transitionPhase(LAB_TRANSITION.cover).flash,1);
const finite=v=>{if(typeof v==='number')assert.ok(Number.isFinite(v),'non-finite geometry');else if(Array.isArray(v))v.forEach(finite);else if(v&&typeof v==='object')Object.values(v).forEach(finite);};
let frames=0;
for(const [w,h]of [[320,640],[390,844],[1280,720],[1920,1080]])for(let t=0;t<=1300;t+=20){
 const g=graphicsRecorder();drawLightningTransition(g,w,h,t);finite(g.commands);assert.ok(g.commands.length<400,'bounded transition geometry');
 for(const c of g.commands)if(c.alpha!==undefined)assert.ok(c.alpha>=0&&c.alpha<=1,'alpha in range');
 if(t===1300)assert.equal(g.commands.length,0,'no transition residue');frames++;
}
const g=graphicsRecorder();drawLightningTransition(g,1280,720,LAB_TRANSITION.cover);
assert.deepEqual(g.commands.at(-1),{kind:'rect',x:0,y:0,w:1280,h:720,color:0xedfff8,alpha:1,paint:'fill'},'scene swaps under a full opaque cover');
const paid=[{x:0,y:0},{x:100,y:80},{x:200,y:0}];
assert.deepEqual(growVoltagePath(paid,.5),[{x:0,y:0},{x:50,y:40}]);
assert.deepEqual(growVoltagePath(paid,99),paid,'do not extend beyond paid cells');
assert.deepEqual(pathSamples(paid,0,200,0),[]);
for(let t=0;t<=1800;t+=20){const line=graphicsRecorder();drawVoltagePath(line,growVoltagePath(paid,t/90),t,2,1);drawVoltageSocket(line,100,80,1,t-90);finite(line.commands);drawVoltageReadout(line,80,118,t);finite(line.commands);}
const result={passed:true,transitionFrames:frames,viewports:4,coverMs:LAB_TRANSITION.cover,durationMs:LAB_TRANSITION.duration,longestWinMs:longest,timingCases:44,checks:['opaque scene handoff','finite geometry','mobile bounds/budget','winning path endpoints','last-symbol normal/turbo completion','turbo changes during a win']};
fs.writeFileSync(new URL('./source/volt_delivery/presentation_checks.json',import.meta.url),JSON.stringify(result,null,2));
console.log('check_volt_presentation: transition cover, 4 viewports, circuit paths and 44 normal/turbo timing cases passed');
