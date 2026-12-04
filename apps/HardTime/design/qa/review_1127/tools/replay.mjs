import {open,sleep} from './cdp_lib.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {boot} from './boot.mjs';
const root='/Users/stone/stake-engine',out=`${root}/wp/apps/HardTime/design/qa/review_1127/replay-final`;mkdirSync(out,{recursive:true});
const preload=readFileSync(`${root}/dist/hardtime-playtest/stub-data.js`,'utf8')+';\n'+readFileSync(`${root}/wp/apps/HardTime/design/playtest_stub.js`,'utf8');
const social=process.argv.includes('--social'),bonus=process.argv.includes('--bonus'),expected=bonus?/2[.,]00/:/3[.,]00/;
const query=`rgs_url=stub.local&replay=true&game=hard-time&version=3&mode=${bonus?'bonus':'base'}&event=${bonus?4081:49}&amount=5000000&currency=${social?'XSC':'EUR'}&lang=zz&device=desktop&social=${social}`;
const p=await open({size:'400x225',out,preload,query,debug:false});
await boot(p);
let imagePending=true,shotName='intro';p.on('Page.screencastFrame',(r,sid)=>{p.send('Page.screencastFrameAck',{sessionId:r.sessionId},sid).catch(()=>{});if(imagePending){imagePending=false;writeFileSync(`${out}/${bonus?'bonus':social?'social':'eur'}-${shotName}.jpg`,Buffer.from(r.data,'base64'))}});
await p.send('Page.startScreencast',{format:'jpeg',quality:90,maxWidth:400,maxHeight:225,everyNthFrame:3},p.sessionId);for(let i=0;i<40&&imagePending;i++)await sleep(100);

const button=`(()=>{for(const e of document.querySelectorAll('button')){const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(/start|play replay/i.test(e.innerText)&&r.width&&x>0&&x<innerWidth&&y>0&&y<innerHeight&&e.contains(document.elementFromPoint(x,y)))return{x,y}}return null})()`;
if(!await p.waitFor(`!!(${button})`,480))throw Error('Replay intro did not appear');
const intro=await p.evaluate('document.body.innerText');
const b=await p.evaluate(button);await p.click(b.x,b.y);
await p.waitFor('!!window.__PIXI_APP__',240);await sleep(7000);
// Start the game loader if this replay initially shows it (the replay round
// itself is dispatched by the Start Replay button, never a wallet play).
const txt=`(()=>{const r=[];const walk=(o,a=1)=>{a*=o.alpha??1;if(!o.visible||a<.02)return;if(o.text)r.push(o.text);for(const c of o.children||[])walk(c,a)};if(window.__PIXI_APP__)walk(window.__PIXI_APP__.stage);return r})()`;
let texts=[];for(let i=0;i<480;i++){texts=await p.evaluate(txt);if(texts.some(s=>expected.test(s)))break;if(i%20===0&&texts.some(s=>/PRESS|TAP|CONTINUE/.test(s)))await p.click(200,100);await sleep(400);}
let replayed=true,repeatStates=[];if(!bonus){
const replayPoint=`(()=>{let found=null;const walk=(o,a=1)=>{a*=o.alpha??1;if(o.text==='↺'){const b=o.getBounds();let n=o;while(n&&n.cursor!=='pointer'&&n.cursor!=='not-allowed')n=n.parent;if(n){found={x:b.x+b.width/2,y:b.y+b.height/2,cursor:n.cursor}}}for(const c of o.children||[])walk(c,a)};walk(__PIXI_APP__.stage);return found})()`;
const repeat=await p.evaluate(replayPoint);if(!repeat||repeat.cursor!=='pointer')throw Error('Replay-again not ready');
await p.evaluate(`window.__repeatStates=[];window.__repeatTimer=setInterval(()=>{const p=${replayPoint};if(p)__repeatStates.push(p.cursor)},40);true`);
await p.click(repeat.x,repeat.y);await p.waitFor(`__repeatStates.includes('not-allowed')&&__repeatStates.at(-1)==='pointer'`,480);repeatStates=await p.evaluate('clearInterval(__repeatTimer);__repeatStates');texts=await p.evaluate(txt);replayed=repeatStates.includes('not-allowed')&&repeatStates.at(-1)==='pointer';
}
const wallet=p.consoleLog.filter(s=>/\[stub\].*\/wallet\//.test(s));
shotName='end';imagePending=true;for(let i=0;i<40&&imagePending;i++)await sleep(100);
const costProof=!bonus||/500[.,]00/.test(intro);const report={social,bonus,costProof,intro,texts,wallet,replayed,repeatStates,problems:p.problems.filter(s=>!s.startsWith('WARNING'))};writeFileSync(`${out}/${bonus?'bonus':social?'social':'eur'}.json`,JSON.stringify(report,null,2));console.log(JSON.stringify({...report,repeatStates:[...new Set(repeatStates)]}));p.cleanup();process.exit(!costProof||!replayed||wallet.length||report.problems.length||!texts.some(s=>expected.test(s))?1:0);
