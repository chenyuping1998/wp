import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const [game, ...sizes] = process.argv.slice(2);
const onlyWatch = process.env.HYPNO_WATCH === '1';
const fullTurbo = process.env.HYPNO_TURBO === '1';
const base = 'http://127.0.0.1:4341';
const references = game === 'pearl' || game === 'alchemy';
const evaluateScene = `(() => {
 const app=window.__PIXI_APP__, bg=app?.stage.children.flatMap(c=>[c,...c.children]).find(c=>c.label?.startsWith('Hypno circus'));
 return bg?.children[1]?.alpha ?? null;
})()`;
for (const size of sizes) {
 const out = resolve(new URL('./recordings',import.meta.url).pathname,game,size,onlyWatch?'watch':fullTurbo?'full-turbo':'feature');
 mkdirSync(out,{recursive:true});
 const session = [game,size,onlyWatch?'watch':'feature',Date.now()].join('-');
 const [width,height] = size.split('x').map(Number);
 const query=new URLSearchParams({qa:game,sessionID:session,currency:'USD',lang:'en',rgs_url:base+'/api/'+game,device:width<height?'mobile':'desktop',...(onlyWatch?{qaWatch:'1'}:{})}).toString();
 const p = await open({size,out,query,preload:`localStorage.setItem('pixiPreference','webgl')`});
 try {
  if (!await p.waitFor('!!window.__PIXI_APP__ && !!document.querySelector("canvas")',160,250)) throw Error('No Pixi mount');
  await sleep(2600);
  await p.click(width/2,height*.54);await sleep(1700);
  if (fullTurbo) await p.click(width * .864, height * .944);
  await p.evaluate(`(() => {
   const stream = document.querySelector('canvas').captureStream(24);
   const recorder = new MediaRecorder(stream,{mimeType:'video/webm',videoBitsPerSecond:2100000});
   const run = window.__qaRec={recorder,chunks:[],start:performance.now(),frames:[],last:performance.now()};
   window.__PIXI_APP__.ticker.add(()=>{const now=performance.now();run.frames.push(now-run.last);run.last=now;});
   recorder.ondataavailable=e=>{if(e.data.size)run.chunks.push(e.data)};
   recorder.start(200);
  })()`);
  await sleep(1000);await p.css('mg-start');await sleep(3800);await p.css('mg-end');
  const elapsed=()=>p.evaluate('performance.now()-window.__qaRec.start');
  const mark=await elapsed();await p.space();await sleep(300);
  const log=()=>fetch(base+'/api/'+game+'/__log?session='+session).then(r=>r.json());
  if(!(await log()).requests?.some(e=>e.route==='/wallet/play'))await p.click(width*.80,height*.91);
  const motion=[];
  const maxMs=references?16000:onlyWatch?21000:Number(process.env.HYPNO_CAPTURE_MS||42000);
  let lastSkip=0,lastShot=0;
  while(await elapsed()<mark+maxMs) {
   const t=await elapsed(), mode=await p.evaluate(evaluateScene);
   motion.push({t,mode});
   if(t>mark+5800&&t-lastSkip>2700){
    if ((await log()).requests?.some(e=>e.route==='/wallet/end-round')) {
     await sleep(900);await p.css('returned');
     motion.push({ t: await elapsed(), mode: await p.evaluate(evaluateScene) });
     break;
    }
    await p.space();lastSkip=t;
   }
   if(t>mark+9000&&t-lastShot>4600) {
    await p.css('run-'+String(Math.round(t/1000)).padStart(2,'0'));lastShot=t;
   }
   await sleep(380);
  }
  const duration=await elapsed();await p.evaluate('window.__qaRec.recorder.stop();true');await sleep(280);
  const len=await p.evaluate(`(async()=>{const q=window.__qaRec;return new Promise(resolve=>{
   const f=new FileReader();f.onload=()=>{q.b64=f.result.split(';base64,')[1];resolve(q.b64.length)};
   f.readAsDataURL(new Blob(q.chunks,{type:'video/webm'}));
  })})()`);
  const chunks=[];for(let i=0;i<len;i+=262144)chunks.push(Buffer.from(await p.evaluate(`window.__qaRec.b64.slice(${i},${i+262144})`),'base64'));
  const video=Buffer.concat(chunks);if(video.readUInt32BE(0)!==0x1a45dfa3)throw Error('Bad recording');
  writeFileSync(out+'/actual.webm',video);
  const perf=await p.evaluate(`(()=>{const a=window.__qaRec.frames.slice(5).sort((a,b)=>a-b);return{p50:a[Math.floor(a.length*.5)],p95:a[Math.floor(a.length*.95)]}})()`);
  const report={game,size,mark,duration,perf,motion,problems:[...new Set(p.problems)],...await log()};
  writeFileSync(out+'/report.json',JSON.stringify(report,null,2));
  console.log(JSON.stringify({game,size,mark,duration,phase:motion.find(e=>e.mode===1)?.t,perf,play:report.requests?.filter(e=>e.route==='/wallet/play'),problems:report.problems.slice(0,8)}));
  if (fullTurbo && !(report.requests?.some(e=>e.route==='/wallet/end-round') && motion.some(e=>e.mode===1) && motion.at(-1)?.mode===0)) throw Error('Feature did not return to the plaza');
 } finally {p.cleanup();}
}
