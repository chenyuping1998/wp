// Production-only regression: UI purchase + retrigger, viewport matrix, menu.
import {open,sleep} from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import {writeFileSync} from 'node:fs';
const out=new URL('./extra-built/',import.meta.url).pathname,api='http://127.0.0.1:4312';
const admin=body=>fetch(api+'/__admin',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
await admin({seq:['bonusRetrigger'],balance:1000,round:null,social:false});await fetch(api+'/__reset',{method:'POST'});
const p=await open({size:'1440x900',out,preload:`localStorage.setItem('pixiPreference','webgl')`,query:'sessionID=extra1130&rgs_url=http://127.0.0.1:4312&currency=USD&lang=en'});
const log=()=>fetch(api+'/__log').then(r=>r.json());
const save=name=>p.css(name);
async function clickDOM(selector){const r=await p.evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});if(!e||e.disabled)return null;const r=e.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2,top:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.outerHTML?.slice(0,180)}})()`);if(!r)throw Error('Missing UI '+selector);console.log('DOM control',selector,r);await p.click(r.x,r.y);await sleep(700);}
try{
 if(!await p.waitFor('!!window.__PIXI_APP__',240))throw Error('No mount');await sleep(4500);await p.click(720,450);await sleep(1200);
 for(const [w,h] of (process.env.SKIP_MATRIX?[]:[[1920,1080],[1440,900],[1024,768],[1920,820],[1000,800],[844,390],[390,844],[400,225]])){
  await p.send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<h},p.sessionId);await sleep(400);await save('layout-'+w+'x'+h);
 }
 await p.send('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false},p.sessionId);await sleep(500);
 await p.click(344,818);await sleep(500);await save('menu');await p.click(344,818);await sleep(200);
 await p.click(1244,846);await sleep(200); // actual turbo control
 await p.click(212,818);await sleep(700);await save('buy');
 await clickDOM('.pop-up-wrap .ticket .enter');
 if(!await p.waitFor('!!document.querySelector(".pop-up-wrap [data-test=confirm-button]")',8,150))throw Error('Purchase confirmation did not open');
 await save('confirm');await clickDOM('.pop-up-wrap [data-test="confirm-button"]');
 let done=false,lastPress=0;
 for(let i=0;i<650;i++){
  const l=await log();if(l.some(e=>e.path==='/wallet/end-round')){done=true;break;}
  if(Date.now()-lastPress>3000){await p.space();lastPress=Date.now();}
  await sleep(300);
 }
 await sleep(900);await save('bought-retrigger-ended');const requests=await log();
 const plays=requests.filter(e=>e.path==='/wallet/play');if(!done||plays.length!==1||String(plays[0].body.mode).toUpperCase()!=='BONUS')throw Error('Buy/retrigger did not finish with BONUS request');
 const result={done,devHooks:await p.evaluate('!!window.__ef'),requests,problems:[...new Set(p.problems)]};writeFileSync(out+'/report.json',JSON.stringify(result,null,2));console.log(JSON.stringify({done,devHooks:result.devHooks,mode:plays[0].body.mode,problems:result.problems}));
}finally{p.cleanup()}
