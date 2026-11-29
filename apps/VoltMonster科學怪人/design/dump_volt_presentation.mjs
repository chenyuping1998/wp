import fs from 'node:fs';import {register} from 'node:module';
import {graphicsRecorder} from './volt_graphics_record.mjs';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const {drawLightningTransition,growVoltagePath,drawVoltagePath,drawVoltageSocket,drawVoltageReadout}=await import('../src/game/voltPresentation.ts');
const books=JSON.parse(fs.readFileSync(new URL('./source/volt_delivery/qa_data.json',import.meta.url),'utf8'));
let fixture;
for(const book of books.base){for(let i=0;i<book.events.length;i++){const e=book.events[i];if(e.type!=='winInfo'||e.wins.length<2)continue;const reveal=book.events.slice(0,i).findLast(x=>x.type==='reveal');if(reveal){fixture={board:reveal.board,wins:e.wins};break;}}if(fixture)break;}
if(!fixture)throw Error('Need a real multi-line book for visual QA');
const transition=[];for(let t=0;t<=1300;t+=40){const g=graphicsRecorder();drawLightningTransition(g,960,540,t);transition.push({t,commands:g.commands});}
const cell=104,k=cell/118,left=34,top=46;
const move=(c,dx,dy,scale=1,alpha=1)=>{
 const n={...c,alpha:(c.alpha??1)*alpha};
 if(c.points)n.points=c.points.map((v,i)=>v*scale+(i%2?dy:dx));
 if(c.x!==undefined){n.x=c.x*scale+dx;n.y=c.y*scale+dy;}
 for(const key of ['w','h','r','width'])if(c[key]!==undefined)n[key]=c[key]*scale;return n;
};
const circuits=[];
for(let t=0;t<=1900;t+=50){
 const g=graphicsRecorder(),sockets=new Map(),labels=new Map(),seen=new Set();
 for(const [i,win]of fixture.wins.entries()){
  const ps=win.positions.toSorted((a,b)=>a.reel-b.reel),key=ps.map(p=>`${p.reel},${p.row}`).join(';');
  const points=ps.map(p=>({x:left+(p.reel+.5)*cell,y:top+(p.row-.2)*cell}));
  if(!seen.has(key)){drawVoltagePath(g,growVoltagePath(points,t/90),t,i,k,fixture.wins.length>=6?.75:1);seen.add(key);}
  for(const p of ps)if(t>=p.reel*90)sockets.set(`${p.reel},${p.row}`,p);
  const first=ps[0],labelKey=`${first.reel},${first.row}`,old=labels.get(labelKey);labels.set(labelKey,{...first,win:(old?.win??0)+win.win});
 }
 for(const p of sockets.values())drawVoltageSocket(g,left+(p.reel+.5)*cell,top+(p.row-.2)*cell,k,t-p.reel*90);
 const amounts=[];
 for(const p of labels.values()){
  const text='$'+(p.win/100).toFixed(2),w=text.length*cell*.097,scale=(1+Math.max(0,1-t/260)*.12)*Math.min(1,cell*.9/(w+28*k)),alpha=Math.min(1,t/140);
  const x=left+(p.reel+.5)*cell,y=top+(p.row-.14)*cell,readout=graphicsRecorder();drawVoltageReadout(readout,w,cell,t);
  g.commands.push(...readout.commands.map(c=>move(c,x,y,scale,alpha)));
  amounts.push({text,x:x+6*k*scale,y,fontSize:cell*.17*scale,alpha});
 }
 circuits.push({t,commands:g.commands,amounts});
}
fs.writeFileSync(new URL('./.volt_presentation_frames.json',import.meta.url),JSON.stringify({transition,circuits,fixture,cell,left,top}));
console.log('Dumped real transition commands and a published winning-circuit fixture');
