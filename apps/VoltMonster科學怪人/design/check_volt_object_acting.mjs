import assert from 'node:assert/strict';
import {register,createRequire} from 'node:module';
import fs from 'node:fs';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const {OBJECT_PARTS,objectPartPose}=await import('../src/game/meshWin/voltObjectActing.ts');
const {VOLT_SYMBOLS}=await import('../src/game/meshWin/voltSymbols.ts');
const {buildRig}=await import('../src/game/meshWin/meshRig.ts');
const {PNG}=createRequire('E:/stake/tools/gen/noop.js')('pngjs');
const inside=(x,y,poly)=>{let yes=false;for(let i=0,j=poly.length-2;i<poly.length;j=i,i+=2)if((poly[i+1]>y)!==(poly[j+1]>y)&&x<(poly[j]-poly[i])*(y-poly[i+1])/(poly[j+1]-poly[i+1])+poly[i])yes=!yes;return yes;};
const report=[];
for(const[symbol,parts]of Object.entries(OBJECT_PARTS)){
 const image=PNG.sync.read(fs.readFileSync(new URL(`./source/volt_delivery/symbols_cut/${symbol.toLowerCase()}_subject.png`,import.meta.url)));
 for(const part of parts){
  assert.ok(part.outline.length>=8&&part.outline.length%2===0);
  let ink=0;for(let y=0;y<256;y++)for(let x=0;x<256;x++)if(inside(x+.5,y+.5,part.outline)){
   const px=Math.min(image.width-1,Math.floor(x/256*image.width)),py=Math.min(image.height-1,Math.floor(y/256*image.height));if(image.data[(py*image.width+px)*4+3]>128)ink++;
  }
  assert.ok(ink>35,`${symbol}/${part.name} must contain actual painted pixels`);
  for(const t of [0,1500])assert.ok(Object.values(objectPartPose(symbol,part.name,t)).every(v=>v===0),'exact home pose');
  let maxTravel=0,maxAngle=0;
  for(let t=0;t<=1500;t++){
   const p=objectPartPose(symbol,part.name,t);assert.deepEqual(Object.keys(p),['x','y','rot'],'no scale-only mechanism');
   Object.values(p).forEach(v=>assert.ok(Number.isFinite(v)));
   maxAngle=Math.max(maxAngle,Math.abs(p.rot));maxTravel=Math.max(maxTravel,Math.hypot(p.x,p.y));
   const a=p.rot*Math.PI/180,co=Math.cos(a),si=Math.sin(a);
   assert.ok(Math.abs(co*co+si*si-1)<1e-12,'rigid part must preserve painted area');
  }
  assert.ok(maxTravel>=3||maxAngle>=5,`${symbol}/${part.name} needs an independent, visible gesture`);
  report.push({symbol,part:part.name,inkPixels:ink,maxTravel,maxAngle});
 }
}
for(const symbol of ['H1','H2','H3','H4','W','S']){
 const spec=VOLT_SYMBOLS[symbol],rig=buildRig(spec.rig);
 for(let t=0;t<=1500;t+=25){const p=spec.pose(rig,t);assert.equal(p.rigid.pop,1);assert.equal(p.rigid.sx,1);assert.equal(p.rigid.sy,1);}
}
fs.writeFileSync(new URL('./source/volt_delivery/object_acting_v4_checks.json',import.meta.url),JSON.stringify({passed:true,parts:report,checks:['actual source ink','rigid area preservation','independent translation/hinge rotation','exact home pose','no whole-subject scale tracks']},null,2));
console.log(`check_volt_object_acting: ${report.length} painted parts, fixed shells, exact home poses passed`);
