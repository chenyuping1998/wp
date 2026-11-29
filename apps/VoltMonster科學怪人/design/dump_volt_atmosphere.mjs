import fs from 'node:fs';import {register} from 'node:module';import{graphicsRecorder}from'./volt_graphics_record.mjs';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const {VOLT_PROPS,propMotion,cableDisplacement,lampPoint}=await import('../src/game/voltBackground.ts');
const {drawVoltAtmosphere,stormLight}=await import('../src/game/voltAtmosphereDrawing.ts');
const out={};for(const mode of ['base','feature','hold']){
 out[mode]=[];
 for(let i=0;i<80;i++){
  const t=i*100,g=graphicsRecorder();drawVoltAtmosphere(g,mode,t);
  const parts=VOLT_PROPS[mode].map(p=>{
   const deform=p.texture==='voltCables'?'cable':p.texture==='voltLamp'?'lamp':null,cols=deform==='cable'?24:6,rows=deform==='cable'?6:28,offsets=[];
   if(deform)for(let row=0;row<=rows;row++)for(let col=0;col<=cols;col++){
    const x=p.w*col/cols,y=p.h*row/rows,point=deform==='lamp'?lampPoint(p,t,x,y):[x,y+cableDisplacement(p,t,col/cols)];offsets.push(point[0]-x,point[1]-y);
   }
   return{...p,angle:propMotion(p,t).angle,deform,cols,rows,offsets};
  });
  out[mode].push({t,parts,commands:g.commands,storm:mode==='base'?stormLight(t):0});
 }
}
fs.writeFileSync(new URL('./.volt_atmosphere_frames.json',import.meta.url),JSON.stringify(out));
