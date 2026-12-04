import {open,sleep} from './cdp_lib.mjs';import fs from 'node:fs';
const q='/Users/stone/stake-engine/wp/apps/HardTime/design/qa/review_1127';const out=q+'/cast-render';fs.mkdirSync(out,{recursive:true});
const p=await open({size:'480x860',out,debug:false,startUrl:'http://127.0.0.1:4217/wp/apps/HardTime/design/qa/review_1127/tools/cast.html'});if(!await p.waitFor('!!window.__castQA',200))throw Error('Cast harness failed');
const all=[];
for(const who of ['prisoner','warden']){
 const info=await p.evaluate(`window.__castQA.mount('/_upload_backups/HardTime-frontend-v23-20261127','${who}','idle')`);
 const clips=[...info.clips,{name:'transition',duration:3.2}];
 for(const clip of clips){
  const duration=Math.max(2.8,clip.duration+.7),n=Math.ceil(duration*60),raw=[];
  await p.evaluate(`window.__castQA.mount('/_upload_backups/HardTime-frontend-v23-20261127','${who}','${clip.name==='transition'?'idle':clip.name}')`);
  for(let i=0;i<=n;i++){
   if(clip.name==='transition'&&[24,40,60].includes(i))await p.evaluate(`window.__castQA.react('${i===24?'win':i===40?'trigger':'winBig'}')`);
   raw.push(await p.evaluate(`window.__castQA.metrics(${i*1000/60})`));
  }
  const selected=new Set([0,n]);for(let i=0;i<=duration*1000;i+=120)selected.add(Math.min(n,Math.round(i/1000*60)));
  for(let b=0;b<raw[0].length;b++){let lo=0,hi=0;for(let i=1;i<raw.length;i++){if(raw[i][b]<raw[lo][b])lo=i;if(raw[i][b]>raw[hi][b])hi=i}selected.add(lo);selected.add(hi)}
  const indices=[...selected].sort((a,b)=>a-b);
  for(const [rev,base]of [['before','/_upload_backups/HardTime-frontend-v23-20261127'],['after','/upload/HardTime/frontend']]){
   const dir=`${out}/${who}/${rev}`;fs.mkdirSync(dir,{recursive:true});await p.evaluate(`window.__castQA.mount('${base}','${who}','${clip.name==='transition'?'idle':clip.name}')`);let next=0;
   for(let i=0;i<=n;i++){
    if(clip.name==='transition'&&[24,40,60].includes(i))await p.evaluate(`window.__castQA.react('${i===24?'win':i===40?'trigger':'winBig'}')`);
    if(i===indices[next]){const data=await p.evaluate(`window.__castQA.frame(${i*1000/60})`);fs.writeFileSync(`${dir}/f_${clip.name}_${String(i).padStart(4,'0')}.png`,Buffer.from(data.split(',')[1],'base64'));next++}
    else await p.evaluate(`window.__castQA.metrics(${i*1000/60})`);
   }
  }
  all.push({who,clip:clip.name,duration,indices,count:indices.length});console.log(who,clip.name,indices.length);
 }
}
fs.writeFileSync(out+'/report.json',JSON.stringify({clips:all,problems:p.problems},null,2));p.cleanup();process.exit(p.problems.length?1:0);
