// Real rendered play of unchanged published books. One Chrome, serial cases.
// BB_BASE=http://127.0.0.1:3047 node verify.mjs [1440x900|390x844]
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
const size = process.argv[2] ?? '1440x900';
const root = path.dirname(new URL(import.meta.url).pathname);
const out = path.join(root, size); mkdirSync(out, { recursive: true });
const books = JSON.parse(readFileSync(path.join(root, '../../../src/dev/devBooks.json')));
const mobile = size.startsWith('390');
const p = await open({ size, out, preload: `localStorage.setItem('pixiPreference','webgl')`, query: 'mock=1&skipLoading=1&sessionID=dev&rgs_url=mock.local&currency=USD&lang=en&book=baseWin' });
const evaluate = (x) => Promise.race([p.evaluate(x), sleep(20000).then(() => { throw Error('CDP evaluate timeout'); })]);
const key = async () => { await evaluate(`window.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true}));true`); await sleep(60); await evaluate(`window.dispatchEvent(new KeyboardEvent('keyup',{key:' ',code:'Space',bubbles:true}));true`); };
const saveShot = async (name) => {
 const data = await evaluate(`window.__PIXI_APP__.renderer.extract.canvas({target:window.__PIXI_APP__.stage,frame:window.__PIXI_APP__.screen,resolution:1}).toDataURL()`);
 writeFileSync(path.join(out, name+'.png'), Buffer.from(data.split(',')[1], 'base64'));
};
try {
 if (!await p.waitFor('!!window.__ef && !!window.__PIXI_APP__',240)) throw Error('Game did not mount');
 await sleep(4000);
 for(let i=0;i<20;i++){if(!await evaluate('window.__ef.stateLayout.showLoadingScreen'))break;await key();await sleep(500);}
 await p.waitFor('window.__ef.stateXstateDerived.isIdle()',100);
 await saveShot('idle');
 await evaluate(`(() => {
 const E=window.__ef, app=window.__PIXI_APP__, Q=window.__review={events:[],textures:[],raf:[],plaqueAt:0,frames:[],last:performance.now(),t0:0};
 const originalFetch=window.fetch.bind(window);
 window.fetch=async(input,init)=>{const res=await originalFetch(input,init),url=String(input);if(!url.endsWith('/wallet/play')||!Q.book)return res;const data=await res.json(),b=Q.book;data.round.state=b.state;data.round.payoutMultiplier=b.payoutMultiplier/100;data.round.payout=data.round.amount*b.payoutMultiplier/100;Q.served=b.id;return new Response(JSON.stringify(data),{status:200,headers:{'content-type':'application/json'}});};
 Q.capture=(tag)=>{if(Q.textures.length>=16)return;Q.textures.push({tag,t:performance.now()-Q.t0,tex:app.renderer.generateTexture({target:app.stage,frame:app.screen,resolution:.65})});};
 const note=(ev)=>{
  const t=performance.now()-Q.t0;
  if(['scatterWinsShow','tumbleRun','hypnoWatchDrop','hypnoWatchSettle','hypnoThrow','freeSpinCounterUpdate','freeSpinIntroShow','freeSpinOutroShow','freeSpinIntroHide','freeSpinOutroHide','transition','winUpdate'].includes(ev.type))Q.events.push({t,type:ev.type,won:ev.wins?.map(w=>w.symbol),current:ev.current,mult:ev.mult});
  if(['freeSpinIntroShow','freeSpinOutroShow'].includes(ev.type))Q.plaqueAt=performance.now();
  if(['freeSpinIntroHide','freeSpinOutroHide'].includes(ev.type))Q.plaqueAt=0;
  if(ev.type==='scatterWinsShow'&&!Q.firstWin){Q.firstWin=true;for(const ms of [100,350,480,850,1200])Q.raf.push(setTimeout(()=>Q.capture('win-'+ms),ms));}
  if(ev.type==='hypnoWatchDrop'&&!Q.firstWatch){Q.firstWatch=true;Q.raf.push(setTimeout(()=>Q.capture('watch'),1000));}
  if(ev.type==='hypnoThrow')Q.raf.push(setTimeout(()=>Q.capture('readout'),1000));
  if(ev.type==='transition')Q.raf.push(setTimeout(()=>Q.capture('portal'),1100));
  if(ev.type==='freeSpinCounterUpdate'&&ev.current===3)Q.capture('freegame');
  if(ev.type==='winUpdate'&&ev.winLevelData?.type==='big')Q.raf.push(setTimeout(()=>Q.capture('bigwin'),650));
 };
 const b=E.eventEmitter.broadcast.bind(E.eventEmitter),ba=E.eventEmitter.broadcastAsync.bind(E.eventEmitter);
 E.eventEmitter.broadcast=(ev)=>{note(ev);return b(ev)};E.eventEmitter.broadcastAsync=(ev)=>{note(ev);return ba(ev)};
 app.ticker.add(()=>{let now=performance.now();Q.frames.push(now-Q.last);Q.last=now;},null,-50);
 return true;})()`);
 const cases=mobile?[
  ['baseWinH3',true],['baseTumbleChain',true],['baseThrowWasted',true],['baseTrigger',true]
 ]:[['baseWinH1',false],['baseWinH2',false],['baseWinH3',false],['baseWinH4',false],['baseWinTopH5',false],['baseTumbleChain',true],['baseThrow',false],['baseThrowWasted',false],['baseTrigger',false]];
 const results=[];
 for(const [name,turbo] of cases){
  const book=books[name]?.[0];if(!book)throw Error('Missing fixture '+name);
  await evaluate(`(()=>{let q=window.__review;q.raf.forEach(clearTimeout);q.raf=[];q.events=[];q.frames=[];q.book=${JSON.stringify(book)};q.firstWin=false;q.firstWatch=false;q.t0=performance.now();q.served=null;window.__ef.stateBetDerived.updateIsTurbo(${turbo},{persistent:true});return true})()`);
  await key();
  if(!await p.waitFor('!window.__ef.stateXstateDerived.isIdle()',40,100)){await key();}
  let done=false;
  for(let i=0;i<650;i++){
   await sleep(300);
   if(await evaluate('window.__ef.stateXstateDerived.isIdle()')){done=true;break;}
   if(await evaluate('window.__review.plaqueAt>0 && performance.now()-window.__review.plaqueAt>2600'))await key();
  }
  const r=await evaluate(`(()=>{const Q=window.__review,F=Q.frames.filter(x=>x<500).sort((a,b)=>a-b);return {served:Q.served,events:Q.events,elapsed:performance.now()-Q.t0,gameType:window.__ef.stateGame.gameType,median:F[Math.floor(F.length/2)],p95:F[Math.floor(F.length*.95)]}})()`);
  for(let i=0;i<await evaluate('window.__review.textures.length');i++){
   const s=await evaluate(`(()=>{const f=window.__review.textures[${i}];return{tag:f.tag,t:f.t,data:window.__PIXI_APP__.renderer.extract.canvas(f.tex).toDataURL()}})()`);
   writeFileSync(path.join(out,`${name}-${turbo?'turbo':'normal'}-${i}-${s.tag}.png`),Buffer.from(s.data.split(',')[1],'base64'));
  }
  await evaluate('window.__review.textures.forEach(f=>f.tex.destroy(true));window.__review.textures=[];true');
  const steps=r.events.flatMap((e,i)=>{if(e.type!=='scatterWinsShow')return[];const t=r.events.slice(i+1).find(x=>x.type==='tumbleRun');return t?[{won:e.won,markMs:Math.round(t.t-e.t)}]:[]});
  const result={name,turbo,done,...r,steps};results.push(result);
  writeFileSync(path.join(out,'report.json'),JSON.stringify({size,results,problems:p.problems,console:p.consoleLog.slice(-20)},null,2));
  console.log(JSON.stringify({name,turbo,done,served:r.served,elapsed:Math.round(r.elapsed),gameType:r.gameType,median:r.median,steps}));
  if(!done||r.gameType!=='basegame')throw Error('Round failed '+name);
 }
 // The same page must survive orientation changes and still show a sound board.
 for(const [w,h] of [[390,844],[1280,800],[1024,768],[320,568],[400,225],[800,450]]){
  await p.send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<h},p.sessionId);await sleep(500);await saveShot('layout-'+w+'x'+h);
 }
 console.log('Completed',results.length,'real books; issues',JSON.stringify([...new Set(p.problems)]));
} finally { p.cleanup(); }
