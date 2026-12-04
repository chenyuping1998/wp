// Production build smoke: real keyboard/mouse controls, fake RGS, no game-state hooks.
import {open,sleep} from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import {writeFileSync} from 'node:fs';
const out=new URL('./built/',import.meta.url).pathname;
const api='http://127.0.0.1:4312';
await fetch(api+'/__admin',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({seq:['baseWinH3','baseThrowWasted','baseWinH3'],balance:1000})});
await fetch(api+'/__reset',{method:'POST'});
const p=await open({size:'1440x900',out,query:'sessionID=review1130&rgs_url=http://127.0.0.1:4312&currency=USD&lang=en',preload:`localStorage.setItem('pixiPreference','webgl')`});
const log=()=>fetch(api+'/__log').then(r=>r.json());
const key=async()=>{await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true}));true`);await sleep(70);await p.evaluate(`window.dispatchEvent(new KeyboardEvent('keyup',{key:' ',code:'Space',bubbles:true}));true`);};
const shot=async(name)=>{const d=await p.evaluate(`window.__PIXI_APP__.renderer.extract.canvas({target:window.__PIXI_APP__.stage,frame:window.__PIXI_APP__.screen,resolution:1}).toDataURL()`);writeFileSync(out+'/'+name+'.png',Buffer.from(d.split(',')[1],'base64'));};
try{
 if(!await p.waitFor('!!window.__PIXI_APP__',240))throw Error('No Pixi mount');
 await sleep(5000);await shot('opening');await p.click(720,450);await sleep(2000);
 for(let n=1;n<=3;n++){
  for(let tries=0;tries<3;tries++){
   if((await log()).filter(e=>e.path==='/wallet/play').length>=n)break;
   await key();await sleep(1200);
  }
  // A zero-payout response has active=false and is already closed by the RGS;
  // it correctly makes no end-round request. The following real spin proves
  // that its animations return control to the player.
  if(n===2)await sleep(4000);
  const expectedEnds=n===3?2:1;
  let ended=false;
  for(let i=0;i<80;i++){const l=await log();if(l.filter(e=>e.path==='/wallet/play').length>=n&&l.filter(e=>e.path==='/wallet/end-round').length>=expectedEnds){ended=true;break;}await sleep(250);}
  if(!ended)throw Error('Production round did not end '+n);
  await sleep(800);await shot('round-'+n);
 }
 const result={devHooks:await p.evaluate('!!window.__ef'),log:await log(),problems:[...new Set(p.problems)],networkHosts:[...new Set(p.requests.map(r=>new URL(r.url).host))]};
 writeFileSync(out+'/report.json',JSON.stringify(result,null,2));
 console.log(JSON.stringify({devHooks:result.devHooks,play:result.log.filter(x=>x.path==='/wallet/play').length,endRound:result.log.filter(x=>x.path==='/wallet/end-round').length,problems:result.problems}));
}finally{p.cleanup()}
