import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const [variant, ...sizes] = process.argv.slice(2);
if (!['control', 'trial'].includes(variant) || !sizes.length) throw Error('Use control|trial followed by sizes');
const base = 'http://127.0.0.1:4367';
const effect = variant === 'trial';
const preload = `
 window.watchQaImpact=(x,y,value,fast)=>{
  if(window.watchRun) window.watchRun.strikes.push({ms: performance.now()-window.watchRun.start,x,y,value,fast});
 };
 const gameConnect=AudioNode.prototype.connect;
 AudioNode.prototype.connect=function(target,...args) {
  if (target===this.context.destination && this instanceof DynamicsCompressorNode) {
   const capture=this.context.createMediaStreamDestination();
   gameConnect.call(this,capture);
   window.watchQaSound=capture.stream;
  }
  return gameConnect.call(this,target,...args);
 };
` + (effect ? `
 const atlas = new Image();
 atlas.src = '/watch-atlas.png';
 let textures, sprite;
 window.watchQaDraw=(graphics,heavy,Sprite,Texture,Rectangle)=>{
  if (!graphics.parent || !atlas.complete || !atlas.naturalWidth) return false;
  if (!sprite) {
   const canvas=document.createElement('canvas');
   canvas.width=atlas.naturalWidth;
   canvas.height=atlas.naturalHeight;
   canvas.getContext('2d').drawImage(atlas,0,0);
   const source=Texture.from(canvas).source;
   const tile = 192;
   textures=Array.from({length:15},(_,i)=>new Texture({source,
     frame:new Rectangle(2+(i%5)*196,2+Math.floor(i/5)*196,tile,tile)}));
   sprite=new Sprite({texture:textures[0],anchor:0.5,label:'QA watch effect',visible:false});
  }
  if (sprite.parent!==graphics.parent) graphics.parent.addChildAt(sprite,graphics.parent.getChildIndex(graphics));
  if (!heavy) { sprite.visible=false; return false; }
  sprite.visible=true;
  const frame=Math.min(textures.length-1,Math.floor(heavy.ring*textures.length));
  sprite.texture=textures[frame];
  sprite.position.set(heavy.x,heavy.y);
  sprite.width=320;
  sprite.height=320;
  window.watchFxDrawn??=new Set();
  window.watchFxDrawn.add(frame);
  return true;
 };
` : '');

for (const size of sizes) {
 const out = fileURLToPath(new URL(`recordings/${variant}/${size}/`,import.meta.url));
 const [width,height] = size.split('x').map(Number);
 const session = `${variant}-watch-${size}-${Date.now()}`;
 const query = new URLSearchParams({qa:'after',fx:variant,sessionID:session,currency:'USD',lang:'en',rgs_url:base+'/api/after',device:width<height?'mobile':'desktop'}).toString();
 const page = await open({size,out,query,preload});
 try {
  if(!await page.waitFor('!!window.__PIXI_APP__ && !!document.querySelector("canvas")',150,200)) throw Error('Pixi mount failed');
  await sleep(2400);
  await page.click(width/2,height*.54);
  await sleep(1600);
  await page.evaluate(`(() => {
   const stream=document.querySelector('canvas').captureStream(30);
   const audio=window.watchQaSound?.getAudioTracks()??[];
   audio.forEach(track=>stream.addTrack(track));
   const recorder=new MediaRecorder(stream,{mimeType:audio.length?'video/webm;codecs=vp8,opus':'video/webm;codecs=vp8',videoBitsPerSecond:4200000});
   const run=window.watchRun={recorder,chunks:[],strikes:[],frames:[],start:performance.now(),last:performance.now(),audio:audio.length};
   window.__PIXI_APP__.ticker.add(()=>{const now=performance.now();run.frames.push(now-run.last);run.last=now;});
   recorder.ondataavailable=e=>{if(e.data.size)run.chunks.push(e.data)};
   recorder.start(200);
  })()`);
  await sleep(1800);
  const elapsed=()=>page.evaluate('performance.now()-window.watchRun.start');
  const spin=await elapsed();
  await page.space();
  await sleep(450);
  const log=()=>fetch(base+'/api/after/__log?session='+session).then(r=>r.json());
  if(!(await log()).requests.some(e=>e.route==='/wallet/play'))await page.click(width*.80,height*.91);
  if(!await page.waitFor('window.watchRun.strikes.length>0',65,160))throw Error('No heavy watch impact');
  await sleep(4050);
  const state=await page.evaluate(`(async()=>{
   const run=window.watchRun;
   await new Promise(resolve=>{run.recorder.onstop=resolve;run.recorder.stop();});
   run.b64=await new Promise(resolve=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(reader.result.split(';base64,')[1]);
    reader.readAsDataURL(new Blob(run.chunks,{type:'video/webm'}));
   });
   const frames=run.frames.slice(5).sort((a,b)=>a-b);
   return {length:run.b64.length,strikes:run.strikes,frames:[...window.watchFxDrawn??[]],
    audio:run.audio,p50:frames[Math.floor(frames.length*.5)],p95:frames[Math.floor(frames.length*.95)]};
  })()`);
  const chunks=[];
  for(let i=0;i<state.length;i+=262144)chunks.push(Buffer.from(await page.evaluate(`window.watchRun.b64.slice(${i},${i+262144})`),'base64'));
  writeFileSync(out+'actual.webm',Buffer.concat(chunks));
  const report={variant,size,spin,...state,problems:[...new Set(page.problems)],...await log()};
  writeFileSync(out+'report.json',JSON.stringify(report,null,2));
  console.log(JSON.stringify(report));
  if(report.requests.filter(e=>e.route==='/wallet/play').map(e=>e.book).join()!=='17441') throw Error('Wrong replay book');
  if(state.strikes.length!==1 || state.strikes[0].value!==100) throw Error('Wrong watch');
  if(effect && state.frames.length<10) throw Error('QA effect was not drawn');
 } finally {page.cleanup();}
}
