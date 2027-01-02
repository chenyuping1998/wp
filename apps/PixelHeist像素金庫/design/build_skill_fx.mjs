// The energy gathering in the hand before a throw (the hits are in build_caper_fx.mjs). Render only the energy layers, in the heist palette. PixelFX (MIT), see CREDITS_SKILLS.md.
import { readFileSync,writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createFx, createFrame, clearFrame } from '../../../library/pixelfx/src/core/fx.js';
import * as orb from '../../../library/pixelfx/src/fx/arcane/spell-charge.js';
const {PNG}=createRequire(import.meta.url)('../../../../tools/gen/node_modules/pngjs');
const pal=JSON.parse(readFileSync(new URL('palette_heist.json',import.meta.url)));
const dir=new URL('../static/assets/sprites/pixelHeist/scene/',import.meta.url);
const size=88,frames={},sheet=new PNG({width:16*90,height:3*90});
function render(row,name,mod,colors,cx,cy,begin,end){
 const palette=colors.map(v=>pal[v]);
 const ramp=palette.map(v=>Buffer.from(v.slice(1)+'ff','hex'));
 const frame=createFrame(size,size,cx-size/2,cy-size/2);
 const fx=createFx(mod,{palette,seed:31+row,light:.5});
 for(let i=0;i<16;i++){
  fx.update(begin+(end-begin)*i/15-fx.t);clearFrame(frame);fx.draw(frame);
  const x=i*90+1,y=row*90+1;
  for(let j=0;j<frame.color.length;j++){
   const c=frame.color[j],l=frame.light[j],px=j%size,py=Math.floor(j/size);
   if(!c&&!l)continue;
   const rgb=[0,8,16].map(bit=>Math.min(255,((c>>>bit)&255)+((l>>>bit)&255)));
   if(!c&&Math.max(...rgb)<105)continue;
   // Thin out the extreme fringe to keep the edge of the sheet invisible.
   const r=Math.hypot(px-44,py-44);
   if(r>43||r>36&&(j+py)%3<(r-36)/3)continue;
   let best=Infinity,idx=0;
   for(let k=0;k<ramp.length;k++){
    const dist=rgb.reduce((v,b,ch)=>v+(b-ramp[k][ch])**2,0);
    if(dist<best){best=dist;idx=k}
   }
   if(idx<2)continue;
   ramp[idx].copy(sheet.data,((py+y)*sheet.width+x+px)*4);
  }
  frames['phFx_'+name+i]={frame:{x,y,w:size,h:size},anchor:{x:.5,y:.5},rotated:false,trimmed:false,sourceSize:{w:size,h:size},spriteSourceSize:{x:0,y:0,w:size,h:size}};
 }
}
const styles=[
 ['hacker',['ink0','night1','purple1','cyan1','blue','cyan2','steel3','white']],
 ['locksmith',['ink0','red0','orange0','orange2','gold0','gold1','cream','white']],
 ['demolition',['ink0','red0','red1','red2','orange2','gold1','cream','white']]
];
for(const [i,[hero,palette]] of styles.entries()){
 render(i,hero+'_wind',orb,palette,15,-22,.14,.55);
}
writeFileSync(new URL('skills.png',dir),PNG.sync.write(sheet));
writeFileSync(new URL('skills.json',dir),JSON.stringify({frames,meta:{image:'skills.png',scale:'1',size:{w:sheet.width,h:sheet.height}}}));
