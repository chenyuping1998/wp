import {open,sleep} from './cdp_lib.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {boot} from './boot.mjs';
const [label='after',throttled='no']=process.argv.slice(2),root='/Users/stone/stake-engine';
const out=`${root}/wp/apps/HardTime/design/qa/review_1127/load-${label}-${throttled}`;mkdirSync(out,{recursive:true});
const preload=readFileSync(`${root}/dist/hardtime-playtest/stub-data.js`,'utf8')+';\n'+readFileSync(`${root}/wp/apps/HardTime/design/playtest_stub.js`,'utf8');
const started=Date.now()/1000;
const p=await open({size:'390x844',out,preload,debug:false,params:'currency=USD&lang=en',network:throttled==='yes'?{offline:false,latency:40,downloadThroughput:4*1024*1024/8,uploadThroughput:3*1024*1024/8,connectionType:'cellular4g'}:undefined});
const textExpr=`(()=>{let found=false;const walk=(o,alpha=1)=>{alpha*=o.alpha??1;if(!o.visible||alpha<.95)return;if(typeof o.text==='string'&&/PRESS|TAP/i.test(o.text))found=true;for(const c of o.children||[])walk(c,alpha)};if(window.__PIXI_APP__)walk(window.__PIXI_APP__.stage);return found})()`;
const ready=await p.waitFor(textExpr,1200,250),intro=Date.now()/1000;
const pageMs=await p.evaluate('performance.now()');
await boot(p);await sleep(6000);
const end=Date.now()/1000;
const rows=readFileSync(`${root}/wp/apps/HardTime/design/qa/review_1127/requests.jsonl`,'utf8').trim().split('\n').map(s=>JSON.parse(s)).filter(r=>r.t>=started&&r.t<=end&&!/stub/.test(r.path));
const totals={toIntro:0,toGame:0};for(const r of rows){totals.toGame+=r.bytes;if(r.t<=intro)totals.toIntro+=r.bytes;}
const report={label,throttled,ready,started,intro,end,pageMs,bytes:totals,networkTargets:p.networkTargets,problems:p.problems.filter(s=>!s.startsWith('WARNING'))};writeFileSync(`${out}/report.json`,JSON.stringify(report,null,2));console.log(JSON.stringify(report));p.cleanup();process.exit(ready&&!report.problems.length?0:1);
