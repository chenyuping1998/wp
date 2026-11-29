/** Offline QA copy: real published books, intercepted RGS calls, no live wallet. */
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const app=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const build=path.join(app,'build'),out=path.join(app,'build-replaytest');
if(path.dirname(out)!==app)throw new Error('QA destination escaped app');
const books=JSON.parse(fs.readFileSync(path.join(app,'design/source/volt_delivery/qa_data.json'),'utf8'));
// This Windows Node build crashes in recursive cpSync; use the installed Python copier.
const incremental=process.argv.includes('--code-audio-only');
// Audio/loading-only iterations retain already verified large texture folders.
if(incremental&&!fs.existsSync(path.join(out,'assets')))throw new Error('Initial QA asset copy required');
execFileSync('python',['-c',incremental
 ? 'import shutil,sys; from pathlib import Path; a,b=map(Path,sys.argv[1:]); [shutil.copytree(p,b/p.name,dirs_exist_ok=True) if p.is_dir() else shutil.copy2(p,b/p.name) for p in a.iterdir() if p.name!="assets"]; [shutil.copytree(a/p,b/p,dirs_exist_ok=True) for p in ["assets/audio","assets/sprites/voltUi"]]'
 : 'import shutil,sys; shutil.copytree(sys.argv[1],sys.argv[2],dirs_exist_ok=True)',build,out],{stdio:'inherit'});
// A retained QA copy may still contain the retired soundtrack from an earlier build.
const retired=path.resolve(out,'assets/audio/mummy');
if(!retired.startsWith(out+path.sep))throw new Error('QA audio path escaped destination');
if(fs.existsSync(retired))execFileSync('python',['-c','import shutil,sys; shutil.rmtree(sys.argv[1])',retired]);
fs.writeFileSync(path.join(out,'volt-qa-data.json'),JSON.stringify(books));
const hook=`(()=>{
 const nativeFetch=window.fetch.bind(window),data=nativeFetch('./volt-qa-data.json').then(r=>r.json());
 localStorage.setItem('pixiPreference','webgl');
 window.__VOLT_QA_REQUESTS__=[];window.__VOLT_QA_ERRORS__=[];
 let visualPaused=false,visualSnapshot=null;
 addEventListener('error',e=>window.__VOLT_QA_ERRORS__.push(e.message));
 addEventListener('unhandledrejection',e=>window.__VOLT_QA_ERRORS__.push(String(e.reason)));
 const audio={fetched:[],decoded:[],started:[],active:[],states:[]},bufferFiles=new WeakMap(),pcmFiles=new WeakMap();
 const decode=AudioContext.prototype.decodeAudioData,start=AudioBufferSourceNode.prototype.start;
 AudioContext.prototype.decodeAudioData=function(bytes,...rest){
  const file=pcmFiles.get(bytes),result=decode.call(this,bytes,...rest);
  result.then(b=>{bufferFiles.set(b,file);audio.decoded.push({file,duration:b.duration});});return result;
 };
 AudioBufferSourceNode.prototype.start=function(...args){
  const entry={file:bufferFiles.get(this.buffer),loop:this.loop};audio.started.push(entry);audio.active.push(entry);
  this.addEventListener('ended',()=>{audio.active=audio.active.filter(x=>x!==entry);},{once:true});
  audio.states.push(this.context.state);return start.apply(this,args);
 };
 // QA-only DOM telemetry, so browser checks can inspect actual canvas state.
 const moved=new Set(),seen=new Set(),seenTexts=new Set(),previous=new WeakMap(),backgroundMax={};
 setInterval(()=>{
  const app=window.__PIXI_APP__,nodes=[],texts=[];
  function visit(n){
   if(!n)return;
   if(n.label?.startsWith('Volt ')||n.label?.startsWith('meshWin ')){
    const state=[n.rotation,n.x,n.y,n.scale?.x,n.scale?.y,n.alpha];
    const last=previous.get(n);if(last&&state.some((v,i)=>Math.abs((v||0)-(last[i]||0))>.00001))moved.add(n.label);
    previous.set(n,state);seen.add(n.label);
    let bounds;
    if(n.label==='Volt BET anchor'||n.label==='Volt circuit score readout'){
     const b=n.getBounds(),r=app.canvas.getBoundingClientRect(),sx=r.width/app.screen.width,sy=r.height/app.screen.height;
     bounds={left:r.left+b.x*sx,top:r.top+b.y*sy,width:b.width*sx,height:b.height*sy};
    }
    const sceneFilters=[];
    if(n.label.includes('independent background objects'))for(let ancestor=n;ancestor;ancestor=ancestor.parent)for(const filter of ancestor.filters||[])sceneFilters.push(filter.constructor.name);
    if(n.voltAtmosphereFrame)backgroundMax[n.label]=Math.max(backgroundMax[n.label]||0,n.voltAtmosphereFrame.filaments);
    nodes.push({label:n.label,rotation:n.rotation,alpha:n.alpha,bounds,sceneFilters,activity:n.voltAtmosphereFrame});
   }
   if(typeof n.text==='string'&&(n.worldAlpha??n.groupAlpha??n.alpha??0)>.05){texts.push(n.text);seenTexts.add(n.text);}
   for(const child of n.children||[])visit(child);
  }
  visit(app?.stage);
  // Explicit QA-only freeze lets screenshots inspect a real, briefly lit circuit.
  const pauseKind=new URLSearchParams(location.search).get('pause'),pauseLabel=pauseKind==='circuit'?'Volt winning circuit paths':null;
  if(!visualPaused&&(pauseLabel&&nodes.some(n=>n.label===pauseLabel)||pauseKind==='objects'&&nodes.some(n=>n.label==='Volt winning circuit paths')&&nodes.some(n=>n.label.includes('rigid object acting')))){
   visualPaused=true;visualSnapshot={kind:pauseKind,readouts:nodes.filter(n=>n.label==='Volt circuit score readout'),texts:[...texts]};setTimeout(()=>{app?.ticker?.stop();app?.ticker?.update(performance.now());app?.render();},pauseKind==='objects'?160:120);
  }
  let output=document.getElementById('volt-qa-status');
  if(!output&&document.body){output=document.createElement('output');output.id='volt-qa-status';output.hidden=true;document.body.append(output);}
  if(output)output.textContent=JSON.stringify({visualPaused,visualSnapshot,audio,seen:[...seen],moving:[...moved],nodes,texts,seenTexts:[...seenTexts],backgroundMax,errors:window.__VOLT_QA_ERRORS__,requests:window.__VOLT_QA_REQUESTS__.map(r=>r.path)});
  for(const [id,label]of [['volt-qa-transition-active','Volt laboratory power transition'],['volt-qa-circuit-active','Volt winning circuit paths']]){
   let indicator=document.getElementById(id);if(!indicator&&document.body){indicator=document.createElement('output');indicator.id=id;indicator.hidden=true;document.body.append(indicator);}
   if(indicator)indicator.dataset.active=String(nodes.some(n=>n.label===label));
  }
 },300);
 window.fetch=async(input,init)=>{
  const url=new URL(input instanceof Request?input.url:String(input),location.href);
  if(url.hostname!=='mock.local'){
   const response=await nativeFetch(input,init);
   if(url.pathname.includes('/assets/audio/')){
    audio.fetched.push({file:url.pathname,status:response.status});
    const read=response.arrayBuffer.bind(response);response.arrayBuffer=async()=>{const bytes=await read();pcmFiles.set(bytes,url.pathname);return bytes;};
   }
   return response;
  }
  const all=await data,params=new URLSearchParams(location.search),body=JSON.parse(init?.body||'{}');
  window.__VOLT_QA_REQUESTS__.push({path:url.pathname,body});
  const mode=(body.mode||params.get('mode')||'base').toLowerCase(),list=all[mode]||all.base;
  const index=Number(params.get('event')||0),amount=Number(body.amount||params.get('amount')||1000000);
  let book=list[index%list.length];
  if(params.get('case')==='objects'){
   // Synthetic visual coverage only: all six acting symbols share one board.
   book=structuredClone(all.base[0]);book.id='synthetic-object-acting';book.payoutMultiplier=600;
   const names=['H1','H2','H3','H4','W'],reveal=book.events.find(e=>e.type==='reveal');
   reveal.board=Array.from({length:5},(_,reel)=>Array.from({length:7},(_,row)=>({name:row>0&&row<6?(reel===4&&row>=3?'S':names[row-1]):'L1'})));
   const wins=names.map((symbol,i)=>({symbol,kind:3,win:100,positions:[0,1,2].map(reel=>({reel,row:i+1})),meta:{lineIndex:i+1,multiplier:1,winWithoutMult:100,globalMult:1,lineMultiplier:1}}));
   wins.push({symbol:'S',kind:3,win:100,positions:[3,4,5].map(row=>({reel:4,row})),meta:{lineIndex:6,multiplier:1,winWithoutMult:100,globalMult:1,lineMultiplier:1}});
   Object.assign(book.events.find(e=>e.type==='winInfo'),{wins,totalWin:600});
   for(const e of book.events)if(['setWin','setTotalWin','finalWin'].includes(e.type))e.amount=600;
  }
  if(params.get('case')==='tesla4'){
   // Explicit visual fixture for all four tiers; this never changes published books.
   book=structuredClone(all.base[3]);book.id='synthetic-tesla4';book.payoutMultiplier=300000;
   for(const event of book.events){
    if(event.type==='rouletteInfo')Object.assign(event,{multiplier:3000,level:4,path:['UP','UP','UP',3000],amount:300000});
    else if(event.type==='setWin'||event.type==='finalWin'||event.type==='setTotalWin'&&event.amount>0)event.amount=300000;
   }
  }
  const balance={amount:100000000000,currency:'USD'};
  let result;
  if(url.pathname.includes('/bet/replay/'))result={id:book.id,payoutMultiplier:book.payoutMultiplier/100,payout:book.payoutMultiplier*amount/100,state:book.events};
  else if(url.pathname==='/wallet/authenticate')result={balance,config:{minBet:100000,maxBet:100000000,stepBet:100000,defaultBetLevel:1000000,betLevels:[100000,200000,500000,1000000,2000000,5000000,10000000,20000000,50000000,100000000],jurisdiction:{}},round:null};
  else if(url.pathname==='/wallet/play')result={balance,round:{id:'volt-qa-'+book.id,betID:'volt-qa-'+book.id,amount,active:true,mode,payout:amount*book.payoutMultiplier/100,payoutMultiplier:book.payoutMultiplier,state:book.events}};
  else if(['/wallet/end-round','/bet/event'].includes(url.pathname))result={balance};
  else throw new Error('Unhandled local QA request '+url.pathname);
  return new Response(JSON.stringify(result),{status:200,headers:{'Content-Type':'application/json'}});
 };
})();`;
fs.writeFileSync(path.join(out,'volt-qa-hook.js'),hook);
const index=path.join(out,'index.html'),html=fs.readFileSync(index,'utf8');
fs.writeFileSync(index,html.replace('<head>','<head><script src="./volt-qa-hook.js?v='+Date.now()+'"></script>'));
console.log(JSON.stringify({out,modes:Object.fromEntries(Object.entries(books).map(([k,v])=>[k,v.length]))},null,2));
