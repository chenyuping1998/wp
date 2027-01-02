// Keep the public asset IDs used by the game/math, replace their visual sources.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),file=path.join(root,'src/game/assets.ts');
let text=fs.readFileSync(file,'utf8');
const map={};
for(const name of ['H1','H2','H3','H4','L1','L2','L3','L4','L5','W','S','P','X'])map['gb'+name]='fangSymbols/'+name.toLowerCase()+'.png';
for(const name of ['H2','H3','H4','W'])if(fs.existsSync(path.join(root,'static/assets/sprites/fangActingV2',name.toLowerCase()+'.png')))map['gb'+name]='fangActingV2/'+name.toLowerCase()+'.png';
map.gbFrameBg='fangFrame/frame_bg.png';map.gbFrameEdge='fangFrame/frame_edge.png';
map.gbBgBase='fangIntro/castle_loading_far_v1.png';map.gbBgFeature='fangBackground/bg_feature_far_v1.png';map.gbBgHoldAndSpin='fangBackground/bg_holdandspin_far_v2.png';
for(const [key,rel]of Object.entries(map)){
 const re=new RegExp('(\\b'+key+':\\s*\\{[^}]*?new URL\\(\\s*[\'\"])([^\'\"]+)([\'\"])','s');
 if(!re.test(text))throw new Error('Missing asset '+key);
 text=text.replace(re,(_,a,b,c)=>a+'../../assets/sprites/'+rel+c);
}
const extra={fangCoffinBody:'coffin_body',fangCoffinLid:'coffin_lid',fangWildBlink:'w_blink',fangWildLaugh:'w_laugh',fangWildScared:'w_scared'};
for(let i=1;i<=5;i++){extra[`fangL${i}Letter`]=`l${i}_letter`;extra[`fangL${i}Recess`]=`l${i}_plate`;}
let lines='';for(const [key,name]of Object.entries(extra))if(!text.includes(key+':'))lines+=` ${key}: {type:'sprite',src:new URL('../../assets/sprites/fangSymbols/${name}.png',import.meta.url).href,preload:true},\n`;
text=text.replace('export default {','export default {\n'+lines);fs.writeFileSync(file,text);
console.log(`Installed ${Object.keys(map).length} Fang texture replacements and ${Object.keys(extra).length} acting parts`);
