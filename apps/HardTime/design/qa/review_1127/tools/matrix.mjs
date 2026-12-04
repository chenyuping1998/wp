// Reuse one browser/page for responsive QA: a cold profile for every viewport
// repeatedly decodes all media on this 8 GB machine and distorts timings.
import {open,sleep} from './cdp_lib.mjs';
import {boot} from './boot.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
const root='/Users/stone/stake-engine',qa=`${root}/wp/apps/HardTime/design/qa/review_1127`;
const preload=readFileSync(`${root}/dist/hardtime-playtest/stub-data.js`,'utf8')+';\n'+readFileSync(`${root}/wp/apps/HardTime/design/playtest_stub.js`,'utf8');
const p=await open({size:'1024x768',out:`${qa}/matrix`,preload,debug:false,params:'currency=USD&lang=en'});await boot(p);
const source=readFileSync(`${qa}/tools/smoke.mjs`,'utf8');
const body=source.slice(source.indexOf('let domShot=null;'),source.indexOf('p.cleanup();'))+'\nreturn result;';
const run=new (Object.getPrototypeOf(async function(){}).constructor)('p','size','lang','extra','out','writeFileSync','sleep',body);
const summary=[];const resumed=process.env.MATRIX_RESUME==='1';
for(const size of ['1024x768','390x844','425x812','320x568','800x450','1024x576','400x225','1440x900']){
 await p.send('Page.stopScreencast',{},p.sessionId).catch(()=>{});
 if(resumed&&['1024x768','390x844'].includes(size)){const r=JSON.parse(readFileSync(`${qa}/smoke/${size}_en_/report.json`,'utf8'));if(r.problems.length||!r.confirmGate)throw Error('Bad saved size');summary.push({size,deltaWon:r.deltaWon,menu:r.menu,info:r.info,pay:r.pay,buy:r.buy,problems:r.problems});continue;}
 const exits=[];for(let pass=0;pass<8;pass++){
 const close=await p.evaluate(`(()=>{for(const e of document.querySelectorAll('button')){const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(/×|✕/.test(e.innerText)&&r.width&&x>0&&x<innerWidth&&y>0&&y<innerHeight&&e.contains(document.elementFromPoint(x,y)))return {x,y}}return null})()`);
 if(!close)break;exits.push(close);await p.mouse('mouseMoved',close.x,close.y,{button:'none'});await p.mouse('mousePressed',close.x,close.y);await sleep(60);await p.mouse('mouseReleased',close.x,close.y);await sleep(700);
 }
 writeFileSync(`${qa}/matrix/exit-${size}.json`,JSON.stringify(exits));
 const [w,h]=size.split('x').map(Number),mobile=w<700&&h>w;
 await p.send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:mobile?2:1,mobile},p.sessionId);
 await p.send('Emulation.setTouchEmulationEnabled',{enabled:mobile,maxTouchPoints:5},p.sessionId);
 p.vw=w;p.vh=h;
 p.click=async(x,y)=>{if(mobile){await p.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]},p.sessionId);await sleep(60);await p.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]},p.sessionId)}else{await p.mouse('mouseMoved',x,y,{button:'none'});await p.mouse('mousePressed',x,y);await sleep(60);await p.mouse('mouseReleased',x,y)}};
 await sleep(1200);
 const out=`${qa}/smoke/${size}_en_`;mkdirSync(out,{recursive:true});console.log('START',size);
 const result=await run(p,size,'en','',out,writeFileSync,sleep);
 summary.push({size,deltaWon:result.deltaWon,menu:result.menu,info:result.info,pay:result.pay,buy:result.buy,problems:result.problems});
 if(!result.menu||!result.info||!result.pay||!result.buy||result.problems.length)throw Error('Incomplete UI paths at '+size);
}
writeFileSync(`${qa}/matrix/report.json`,JSON.stringify(summary,null,2));p.cleanup();process.exit(0);
