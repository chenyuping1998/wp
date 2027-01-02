import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {createRequire} from 'node:module';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),req=createRequire('E:/stake/tools/gen/package.json'),{PNG}=req('pngjs');
const source=path.join(root,'design/source/fang_delivery'),stats={};
const activeFile=name=>path.join(root,'static/assets/sprites/fangPolished',name+'.png');
const symbols=['h1','h2','h3','h4','l1','l2','l3','l4','l5','w','s'];
for(const name of symbols){
 const p=PNG.sync.read(fs.readFileSync(activeFile(name)));assert.equal(p.width,256);assert.equal(p.height,256);
 let sum=0,count=0,clear=0,painted=0;
 for(let y=0;y<p.height;y++)for(let x=0;x<p.width;x++){const i=(y*p.width+x)*4,a=p.data[i+3]/255;if(!a)clear++;else painted++;
  if(x>=51&&x<205&&y>=51&&y<205){sum+=(p.data[i]*.2126+p.data[i+1]*.7152+p.data[i+2]*.0722)*a+25.8*(1-a);count++;}
 }
 assert.ok(clear>100&&painted>100,`${name}: transparent margins or subject missing`);stats[name]=sum/count;
}
const minHigh=Math.min(...['h1','h2','h3','h4'].map(k=>stats[k])),maxLow=Math.max(...['l1','l2','l3','l4','l5'].map(k=>stats[k]));
assert.ok(minHigh>=70,`Dim high symbol ${minHigh}`);assert.ok(maxLow<minHigh,`Low plates overwhelm high objects ${maxLow} >= ${minHigh}`);
const rig=JSON.parse(fs.readFileSync(path.join(root,'static/assets/spines/fangCount/fangCount.json')));
for(const name of ['idle','wave','point','throw','cheer','laugh','disappoint','dance'])assert.ok(rig.animations[name],`Count motion missing: ${name}`);
for(const name of ['head_blink','head_laugh','head_scared'])assert.ok(rig.skins[0].attachments.head[name],`Count expression missing: ${name}`);
fs.writeFileSync(path.join(source,'symbols/readability.json'),JSON.stringify({passed:true,centralLuminance:stats,minHigh,maxLow},null,2));
console.log(`Fang art: alpha margins, high/low contrast, 8 Count actions and 3 expressions passed (${minHigh.toFixed(1)} > ${maxLow.toFixed(1)}).`);
