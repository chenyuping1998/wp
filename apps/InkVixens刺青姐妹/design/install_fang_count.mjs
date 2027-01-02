import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import {createRequire} from 'node:module';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),src=path.join(root,'design/source/fang_delivery/mascot'),built=path.join(root,'design/source/fang_delivery/mascot_built');
const out=path.join(root,'static/assets/spines/fangCount');fs.mkdirSync(out,{recursive:true});
const req=createRequire('E:/stake/tools/gen/package.json'),{PNG}=req('pngjs'),{Resvg}=req('@resvg/resvg-js');
for(const f of fs.readdirSync(path.join(built,'game')))fs.copyFileSync(path.join(built,'game',f),path.join(out,f));
const json=JSON.parse(fs.readFileSync(path.join(out,'fangCount.json'),'utf8')),c=JSON.parse(fs.readFileSync(path.join(built,'_work/crops.json'),'utf8')).head;
const skin=json.skins.find(s=>s.name==='default')??json.skins[0],base=skin.attachments.head.head;
let atlas=fs.readFileSync(path.join(out,'fangCount.atlas'),'utf8');
for(const name of ['head_blink','head_laugh','head_scared']){
 const full=PNG.sync.read(fs.readFileSync(path.join(src,'layers',name+'.png'))),crop=new PNG({width:c.w,height:c.h});
 for(let y=0;y<c.h;y++)full.data.copy(crop.data,y*c.w*4,((c.y+y)*full.width+c.x)*4,((c.y+y)*full.width+c.x+c.w)*4);
 const data=PNG.sync.write(crop).toString('base64'),w=c.w/2,h=c.h/2;
 const png=new Resvg(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><image href="data:image/png;base64,${data}" width="${w}" height="${h}"/></svg>`).render().asPng();
 fs.writeFileSync(path.join(out,name+'.png'),png);
 atlas+=`\n${name}.png\nsize:${w},${h}\nformat:RGBA8888\nfilter:Linear,Linear\nrepeat:none\npma:false\n${name}\nbounds:0,0,${w},${h}\n`;
 skin.attachments.head[name]={...structuredClone(base),path:name};
}
// Hip bridge sits behind the full trouser legs; its crop must not read as shorts.
json.slots=[...json.slots.filter(s=>s.name==='pelvis'),...json.slots.filter(s=>s.name!=='pelvis')];
const directed=path.join(root,'design/source/fang_delivery/character_v3/animations.json');
if(fs.existsSync(directed))json.animations=JSON.parse(fs.readFileSync(directed,'utf8'));
fs.writeFileSync(path.join(out,'fangCount.atlas'),atlas);fs.writeFileSync(path.join(out,'fangCount.json'),JSON.stringify(json));
fs.copyFileSync(path.join(src,'layers/cape_back.png'),path.join(out,'cape_back.png'));
const f=path.join(root,'src/game/assets.ts');let assets=fs.readFileSync(f,'utf8').replaceAll('spines/mummyCat/mummyCat.','spines/fangCount/fangCount.');
if(!assets.includes('fangCountCape:'))assets=assets.replace('export default {',`export default {\n fangCountCape:{type:'sprite',src:new URL('../../assets/spines/fangCount/cape_back.png',import.meta.url).href,preload:true},`);
fs.writeFileSync(f,assets);console.log('Installed template Spine Count, three matching head replacements and independent cape.');
