// Frames of the v2 winning circuit (halo, gloss, conductor + arc, contact strike, readout) on a real published book,
// drawn by the game's own functions. Rendered by render_win_circuit_v2.py.
import fs from 'node:fs';import {register} from 'node:module';
import {graphicsRecorder} from './volt_graphics_record.mjs';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const {growVoltagePath,drawVoltagePath,drawVoltageSocket,drawVoltageReadout,drawWinHalo,drawGlossSweep,readoutPop}=await import('../src/game/voltPresentation.ts');
const books=JSON.parse(fs.readFileSync(new URL('./source/volt_delivery/qa_data.json',import.meta.url),'utf8'));
let fixture;
for(const book of books.base){for(let i=0;i<book.events.length;i++){const e=book.events[i];if(e.type!=='winInfo'||e.wins.length<2)continue;const reveal=book.events.slice(0,i).findLast(x=>x.type==='reveal');if(reveal){fixture={board:reveal.board,wins:e.wins};break;}}if(fixture)break;}
if(!fixture)throw Error('Need a real multi-line book');
const cell=132,k=cell/118,left=30,top=30,STAGGER=90;
const move=(c,dx,dy,scale=1,alpha=1)=>{
 const n={...c,alpha:(c.alpha??1)*alpha};
 if(c.points)n.points=c.points.map((v,i)=>v*scale+(i%2?dy:dx));
 if(c.x!==undefined){n.x=c.x*scale+dx;n.y=c.y*scale+dy;}
 for(const key of ['w','h','r','width'])if(c[key]!==undefined)n[key]=c[key]*scale;return n;
};
const cx=reel=>left+(reel+.5)*cell,cy=(row,f=.5)=>top+(row-1+f)*cell;
const frames=[];let most=0;
for(const t of [60,150,300,470,560,820,1060,1400]){
 const under=graphicsRecorder(),over=graphicsRecorder(),lit=new Map(),labels=new Map(),seen=new Set();
 for(const win of fixture.wins)for(const p of win.positions)if(t>=p.reel*STAGGER)lit.set(`${p.reel},${p.row}`,p);
 for(const p of lit.values()){drawWinHalo(under,cx(p.reel),cy(p.row),cell,t-p.reel*STAGGER);drawGlossSweep(over,cx(p.reel),cy(p.row),cell,t-p.reel*STAGGER);}
 for(const [i,win]of fixture.wins.entries()){
  const ps=win.positions.toSorted((a,b)=>a.reel-b.reel),key=ps.map(p=>`${p.reel},${p.row}`).join(';');
  if(!seen.has(key)){seen.add(key);drawVoltagePath(over,growVoltagePath(ps.map(p=>({x:cx(p.reel),y:cy(p.row,.8)})),t/STAGGER-ps[0].reel),t,i,k,fixture.wins.length>=6?.75:1);}
  const first=ps[0],labelKey=`${first.reel},${first.row}`,old=labels.get(labelKey);labels.set(labelKey,{...first,win:(old?.win??0)+win.win});
 }
 for(const p of lit.values())drawVoltageSocket(over,cx(p.reel),cy(p.row,.8),k,t-p.reel*STAGGER);
 const amounts=[];
 for(const p of labels.values()){
  const text='$'+(p.win/100).toFixed(2),w=text.length*cell*.11,scale=readoutPop(t)*Math.min(1,cell*.94/(w+30*k)),alpha=Math.min(1,t/110);
  const x=cx(p.reel),y=cy(p.row,.86),readout=graphicsRecorder();drawVoltageReadout(readout,w,cell,t);
  over.commands.push(...readout.commands.map(c=>move(c,x,y,scale,alpha)));
  amounts.push({text,x:x+6*k*scale,y,fontSize:cell*.195*scale,alpha});
 }
 most=Math.max(most,under.commands.length+over.commands.length);
 frames.push({t,under:under.commands,over:over.commands,amounts,lit:[...lit.keys()]});
}
for(const f of frames)for(const c of [...f.under,...f.over]){for(const v of Object.values(c))if(typeof v==='number'&&!Number.isFinite(v))throw Error('non-finite geometry');if(c.alpha!==undefined&&(c.alpha<0||c.alpha>1.0001))throw Error('alpha out of range '+c.alpha);}
fs.writeFileSync(new URL('./.win_circuit_v2.json',import.meta.url),JSON.stringify({frames,fixture,cell,left,top}));
console.log(`dumped ${frames.length} frames, ${fixture.wins.length} lines, at most ${most} draw commands per frame`);
