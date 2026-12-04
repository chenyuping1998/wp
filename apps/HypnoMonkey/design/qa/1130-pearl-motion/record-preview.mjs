// Actual game canvas and original mixed audio, at wall-clock speed.
// BB_BASE=http://127.0.0.1:3047 node record-preview.mjs [desktop|mobile]
import {open,sleep} from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import path from 'node:path';
const root=path.dirname(new URL(import.meta.url).pathname), mobile=process.argv[2]==='mobile';
const videoRoot=process.env.HYPNO_VIDEO_DIR?path.resolve(process.env.HYPNO_VIDEO_DIR):path.join(root,'video');
const out=path.join(videoRoot,mobile?'mobile':'desktop');mkdirSync(out,{recursive:true});
const books=JSON.parse(readFileSync(path.join(root,'../../../src/dev/devBooks.json')));
const size=mobile?'390x844':'1440x900';
const p=await open({size,out,preload:`localStorage.setItem('pixiPreference','webgl')`,query:'mock=1&skipLoading=1&sessionID=preview&rgs_url=mock.local&currency=USD&lang=en&book=baseWin'});
process.on('SIGTERM',()=>{p.cleanup();process.exit(143)});
const ev=x=>Promise.race([p.evaluate(x),sleep(20000).then(()=>{throw Error('CDP evaluate timeout')})]);
const key=async()=>{await ev(`window.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true}));true`);await sleep(70);await ev(`window.dispatchEvent(new KeyboardEvent('keyup',{key:' ',code:'Space',bubbles:true}));true`);};
try{
 if(!await p.waitFor('!!window.__ef && !!window.__PIXI_APP__',240))throw Error('No game mount');
 await sleep(4000);
 for(let i=0;i<20;i++){if(!await ev('window.__ef.stateLayout.showLoadingScreen'))break;await key();await sleep(400);}
 if(!await p.waitFor('window.__ef.stateXstateDerived.isIdle()',120))throw Error('Game not ready');
 await p.click(mobile?30:720,mobile?420:450);await sleep(400);
 await ev(`(() => {
  const E=window.__ef,Q=window.__movie={book:null,events:[],start:0,plaqueAt:0,frames:[],last:performance.now(),served:null};
  const fetch0=window.fetch.bind(window);
  window.fetch=async(input,init)=>{const response=await fetch0(input,init);if(!String(input).endsWith('/wallet/play')||!Q.book)return response;const d=await response.json(),b=Q.book;d.round.state=b.state;d.round.payoutMultiplier=b.payoutMultiplier/100;d.round.payout=d.round.amount*b.payoutMultiplier/100;Q.served=b.id;return new Response(JSON.stringify(d),{status:200,headers:{'content-type':'application/json'}});};
  const note=e=>{Q.events.push({t:performance.now()-Q.start,type:e.type,current:e.current,mult:e.mult,won:e.wins?.map(w=>w.symbol)});if(['freeSpinIntroShow','freeSpinOutroShow'].includes(e.type))Q.plaqueAt=performance.now();if(['freeSpinIntroHide','freeSpinOutroHide'].includes(e.type))Q.plaqueAt=0;};
  const b=E.eventEmitter.broadcast.bind(E.eventEmitter),ba=E.eventEmitter.broadcastAsync.bind(E.eventEmitter);
  E.eventEmitter.broadcast=e=>{note(e);return b(e)};E.eventEmitter.broadcastAsync=e=>{note(e);return ba(e)};
  window.__PIXI_APP__.ticker.add(()=>{const n=performance.now();Q.frames.push(n-Q.last);Q.last=n;},null,-50);
  E.eventEmitter.broadcast({type:'soundPressGeneral'});return true;
 })()`);
 await sleep(500);
 console.log('READY',size,'audio',await ev('!!window.__hypnoAudio'));
 const start=async()=>ev(`(()=>{
  const video=document.querySelector('canvas').captureStream(30),audio=window.__hypnoAudio?.tap();
  const stream=new MediaStream([...video.getVideoTracks(),...(audio?.getAudioTracks()??[])]);
  const mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp8,opus')?'video/webm;codecs=vp8,opus':'video/webm';
  const recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:${mobile?3500000:6500000},audioBitsPerSecond:160000});
  window.__movie.rec=recorder;window.__movie.chunks=[];window.__movie.recordError=null;
  recorder.ondataavailable=e=>{if(e.data.size)window.__movie.chunks.push(e.data)};
  recorder.onerror=e=>{window.__movie.recordError=String(e.error?.message??e.type)};
  recorder.start(250);return{audio:stream.getAudioTracks().length,mime};
 })()`);
 const save=async(name)=>{
  await ev(`(()=>{const r=window.__movie.rec;if(r.state==='recording')r.requestData();return true})()`);await sleep(400);
  await ev(`(()=>{const r=window.__movie.rec;if(r.state!=='inactive')r.stop();return true})()`);await sleep(400);
  const len=await ev(`(async()=>{const Q=window.__movie;if(Q.recordError)throw Error(Q.recordError);const b=new Blob(Q.chunks,{type:'video/webm'});return new Promise((resolve,reject)=>{const f=new FileReader();f.onerror=reject;f.onload=()=>{const s=String(f.result);Q.b64=s.slice(s.indexOf(';base64,')+8);resolve(Q.b64.length)};f.readAsDataURL(b)})})()`);
  const data=[];for(let at=0;at<len;at+=262144)data.push(Buffer.from(await ev(`window.__movie.b64.slice(${at},${at+262144})`),'base64'));
  const file=path.join(out,name+'.webm'),bytes=Buffer.concat(data);
  if(bytes.length<1000||bytes.readUInt32BE(0)!==0x1a45dfa3)throw Error('Invalid recorded WebM '+name);
  writeFileSync(file,bytes);
  await ev(`(()=>{const Q=window.__movie;Q.rec.stream.getTracks().forEach(t=>t.stop());Q.rec=null;Q.chunks=[];Q.b64=null;return true})()`);
  return file;
 };
 const cases=mobile?[
  {name:'mobile-turbo',book:'baseTumbleChain',turbo:true}
 ]:[
  ...['H1','H2','H3','H4','H5'].map(n=>({name:'symbol-'+n,book:'baseWin'+n})),
  {name:'cascade-normal',book:'baseTumbleChain'},
  {name:'cascade-turbo',book:'baseTumbleChain',turbo:true},
  {name:'watch-heavy',book:'baseThrowHeavy'},
  {name:'free-spins',book:'baseTrigger',feature:true}
 ];
 const report=[];
 for(const c of cases.filter(c=>!process.env.ONLY_BEATS||process.env.ONLY_BEATS.split(',').includes(c.name))){
  if(!books[c.book]?.length)throw Error('Missing real book '+c.book);
  await ev(`(()=>{const Q=window.__movie;Q.book=${JSON.stringify(books[c.book][0])};Q.events=[];Q.frames=[];Q.served=null;Q.plaqueAt=0;window.__ef.stateBetDerived.updateIsTurbo(${!!c.turbo},{persistent:true});Q.start=performance.now();return true})()`);
  const capture=await start();await sleep(300);await key();
  let began=await p.waitFor('!window.__ef.stateXstateDerived.isIdle()',20,100);if(!began){await key();began=await p.waitFor('!window.__ef.stateXstateDerived.isIdle()',20,100);}
  if(!began)throw Error('Round did not start '+c.name);
  console.log('START',c.name,'book',await ev('window.__movie.served'));
  let done=false;const until=Date.now()+(c.feature?210000:60000);
  while(Date.now()<until){
   if(await ev('window.__ef.stateXstateDerived.isIdle()')){done=true;break;}
   if(await ev('window.__movie.plaqueAt>0 && performance.now()-window.__movie.plaqueAt>2800'))await key();
   await sleep(200);
  }
  await sleep(500);const file=await save(c.name);
  const result=await ev(`(()=>{const Q=window.__movie,F=Q.frames.slice(5).sort((a,b)=>a-b);return{events:Q.events,served:Q.served,gameType:window.__ef.stateGame.gameType,frameMedian:F[Math.floor(F.length/2)],frameP95:F[Math.floor(F.length*.95)]}})()`);
  report.push({...c,...capture,...result,done,file});writeFileSync(path.join(out,'report.json'),JSON.stringify({size,report,problems:[...new Set(p.problems)],productionAssetsUnchanged:true},null,2));
  console.log('SAVED',c.name,'done',done,'median',result.frameMedian,'p95',result.frameP95);
  if(!done)throw Error('Round did not finish '+c.name);
 }
}finally{p.cleanup()}
