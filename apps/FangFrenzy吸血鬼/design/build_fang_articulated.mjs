// Extract isolated painted parts and register them on one 256px rig canvas.
// Source atlases are preserved; this is deterministic game-asset assembly.
import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),source=path.join(root,'design/source/fang_delivery/symbols/acting_v2'),out=path.join(root,'static/assets/sprites/fangActingV2');
const req=createRequire('E:/stake/tools/gen/package.json'),{PNG}=req('pngjs');fs.mkdirSync(out,{recursive:true});
const blank=(w=256,h=256)=>new PNG({width:w,height:h}),read=p=>PNG.sync.read(fs.readFileSync(p));
const save=(name,p)=>fs.writeFileSync(path.join(out,name+'.png'),PNG.sync.write(p));
function crop(p,x,y,w,h){const q=blank(w,h);for(let row=0;row<h;row++)p.data.copy(q.data,row*w*4,((y+row)*p.width+x)*4,((y+row)*p.width+x+w)*4);return q;}
function trim(p){let x0=p.width,y0=p.height,x1=-1,y1=-1;for(let y=0;y<p.height;y++)for(let x=0;x<p.width;x++)if(p.data[(y*p.width+x)*4+3]>96){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);}if(x1<0)throw Error('Empty part');return crop(p,x0,y0,x1-x0+1,y1-y0+1);}
function draw(dst,src,dx=0,dy=0,dw=256,dh=256){
 for(let y=Math.max(0,Math.floor(dy));y<Math.min(dst.height,Math.ceil(dy+dh));y++)for(let x=Math.max(0,Math.floor(dx));x<Math.min(dst.width,Math.ceil(dx+dw));x++){
  const sx=Math.max(0,Math.min(src.width-1,(x-dx+.5)*src.width/dw-.5)),sy=Math.max(0,Math.min(src.height-1,(y-dy+.5)*src.height/dh-.5)),ix=Math.floor(sx),iy=Math.floor(sy),fx=sx-ix,fy=sy-iy;
  let a=0,r=0,g=0,b=0;
  for(const [xx,yy,k]of [[ix,iy,(1-fx)*(1-fy)],[Math.min(ix+1,src.width-1),iy,fx*(1-fy)],[ix,Math.min(iy+1,src.height-1),(1-fx)*fy],[Math.min(ix+1,src.width-1),Math.min(iy+1,src.height-1),fx*fy]]){const i=(yy*src.width+xx)*4,aa=src.data[i+3]/255*k;a+=aa;r+=src.data[i]*aa;g+=src.data[i+1]*aa;b+=src.data[i+2]*aa;}
  if(a<.005)continue;const i=(y*dst.width+x)*4,da=dst.data[i+3]/255,oa=a+da*(1-a);dst.data[i]=(r+dst.data[i]*da*(1-a))/oa;dst.data[i+1]=(g+dst.data[i+1]*da*(1-a))/oa;dst.data[i+2]=(b+dst.data[i+2]*da*(1-a))/oa;dst.data[i+3]=oa*255;
 }
}
function cell(p,col,row,rows=2){const x=Math.floor(col*p.width/2),y=rows===3?[0,418,800][row]:Math.floor(row*p.height/rows),right=Math.floor((col+1)*p.width/2),bottom=rows===3?[418,800,p.height][row]:Math.floor((row+1)*p.height/rows);return trim(crop(p,x,y,right-x,bottom-y));}
const parts={},keys={};
function part(name,p,rect,key,clipY){const q=blank();draw(q,p,...rect);if(clipY!==undefined)for(let y=clipY;y<256;y++)q.data.fill(0,y*256*4,(y+1)*256*4);parts[name]=q;keys[key]=name;save(name,q);return q;}
function composite(name,names){const q=blank();for(const n of names)draw(q,parts[n]);save(name,q);}
const bat=read(path.join(source,'bat_parts_v2.png'));
part('bat_body',cell(bat,0,0),[88,56,80,144],'fangBatBody');part('bat_blink',cell(bat,1,1),[88,56,80,144],'fangBatBlink');
part('bat_wing_l',cell(bat,1,0),[7,108,104,78],'fangBatWingL');part('bat_wing_r',cell(bat,0,1),[145,108,104,78],'fangBatWingR');
composite('h4',['bat_wing_l','bat_wing_r','bat_body']);
const goblet=read(path.join(source,'goblet_parts_v2.png'));
part('goblet_body',cell(goblet,0,0),[62,70,136,174],'fangGobletBody');
part('goblet_umbrella',cell(goblet,1,0),[140,12,92,114],'fangGobletUmbrella',89);
part('goblet_straw',cell(goblet,0,1),[36,28,53,81],'fangGobletStraw',88);
part('goblet_liquid',cell(goblet,1,1),[70,76,121,22],'fangGobletLiquid');
composite('h2',['goblet_body','goblet_liquid','goblet_umbrella','goblet_straw']);
const garlic=read(path.join(source,'garlic_parts_v2.png'));
part('garlic_body',cell(garlic,0,0,3),[55,77,146,164],'fangGarlicBody');
part('garlic_blink',cell(garlic,0,2,3),[55,77,146,164],'fangGarlicBlink');
part('garlic_grin',cell(garlic,1,2,3),[55,77,146,164],'fangGarlicGrin');
part('garlic_sprout',cell(garlic,1,0,3),[108,11,70,86],'fangGarlicSprout');
part('garlic_clove_l',cell(garlic,0,1,3),[26,87,91,147],'fangGarlicCloveL');part('garlic_clove_r',cell(garlic,1,1,3),[139,87,91,147],'fangGarlicCloveR');
composite('h3',['garlic_clove_l','garlic_clove_r','garlic_body','garlic_sprout']);
// The same Count atlas used by the front-facing mascot; move the head independently.
const count=read(path.join(root,'design/source/fang_delivery/mascot/count_parts_atlas_v1.png')),cw=Math.floor(count.width/4);
const raw=(row,col)=>{const y=[0,350,770][row],bottom=[350,770,count.height][row],x=row===2&&col===1?345:col*cw,right=row===2&&col===0?345:col===3?count.width:(col+1)*cw;return crop(count,x,y,right-x,bottom-y);};
const wb=blank(),cape=trim(raw(2,0));draw(wb,crop(cape,0,0,cape.width,Math.round(cape.height*.33)),8,82,240,132);draw(wb,trim(raw(1,0)),63,144,130,186);parts.wild_body=wb;keys.fangWildBody='wild_body';save('wild_body',wb);
for(const [name,col,key]of [['wild_head',0,'fangWildHead'],['wild_head_blink',1,'fangWildHeadBlink'],['wild_head_laugh',2,'fangWildHeadLaugh'],['wild_head_scared',3,'fangWildHeadScared']])part(name,raw(0,col),[54,0,148,177],key);
composite('w',['wild_body','wild_head']);
const rig={version:2,canvas:256,parts:keys,static:{gbH2:'h2',gbH3:'h3',gbH4:'h4',gbW:'w'},staticParts:{h2:['goblet_body','goblet_liquid','goblet_umbrella','goblet_straw'],h3:['garlic_clove_l','garlic_clove_r','garlic_body','garlic_sprout'],h4:['bat_wing_l','bat_wing_r','bat_body'],w:['wild_body','wild_head']},pivots:{batWingL:[103,146],batWingR:[153,146],gobletFoot:[128,239],umbrella:[163,87],straw:[79,84],liquid:[128,86],garlicRoot:[128,230],sprout:[124,92],cloveL:[104,228],cloveR:[152,228],wildNeck:[128,148]}};
fs.writeFileSync(path.join(source,'rig.json'),JSON.stringify(rig,null,2));
fs.copyFileSync(path.join(source,'cape_cloth_v2.png'),path.join(out,'cape_cloth.png'));
let assets=fs.readFileSync(path.join(root,'src/game/assets.ts'),'utf8'),insert='';
for(const [key,name]of Object.entries({...keys,...rig.static,fangBat:'h4',fangCapeClothTexture:'cape_cloth'})){
 const re=new RegExp('(\\b'+key+':\\s*\\{[^}]*?new URL\\(\\s*[\'\"])([^\'\"]+)([\'\"])','s'),rel='../../assets/sprites/fangActingV2/'+name+'.png';
 if(re.test(assets))assets=assets.replace(re,(_,a,b,c)=>a+rel+c);else insert+=` ${key}:{type:'sprite',src:new URL('${rel}',import.meta.url).href,preload:true},\n`;
}
assets=assets.replace('export default {','export default {\n'+insert);fs.writeFileSync(path.join(root,'src/game/assets.ts'),assets);
console.log(`Built ${Object.keys(keys).length} registered articulated parts, four matching static symbols and joint metadata.`);
