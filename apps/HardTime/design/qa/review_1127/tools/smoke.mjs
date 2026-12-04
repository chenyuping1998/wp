import {open,sleep} from './cdp_lib.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {boot} from './boot.mjs';
const [size='1440x900',lang='en',extra='']=process.argv.slice(2);
const root='/Users/stone/stake-engine',out=`${root}/wp/apps/HardTime/design/qa/review_1127/smoke/${size}_${lang}_${extra.replace(/\W/g,'')}`;
mkdirSync(out,{recursive:true});
const preload=readFileSync(`${root}/dist/hardtime-playtest/stub-data.js`,'utf8')+';\n'+readFileSync(`${root}/wp/apps/HardTime/design/playtest_stub.js`,'utf8');
const p=await open({size,out,preload,debug:false,params:`currency=${extra.includes('social')?'XGC':'USD'}&lang=${lang}&${extra}`});
await boot(p);
let domShot=null;
await p.inject('/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts/social_text_audit.js');
await p.inject('/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/scripts/ui_center_audit.js');
if(extra.includes('social')){
 const canary=await p.evaluate(`(()=>{const e=document.createElement('span');e.id='qa-canary';e.textContent='a pay-anywhere slot';document.body.append(e);const r=__textAudit.scan();e.remove();__textAudit.reset();return r})()`);
 writeFileSync(out+'/audit-canary.json',JSON.stringify(canary));if(canary.verdict!=='FAIL')throw Error('Text audit canary did not fail');
}

const unsubscribeShots=p.on('Page.screencastFrame',(r,sid)=>{p.send('Page.screencastFrameAck',{sessionId:r.sessionId},sid).catch(()=>{});if(domShot){writeFileSync(`${out}/${domShot}-screen.jpg`,Buffer.from(r.data,'base64'));domShot=null;}});
await p.send('Page.startScreencast',{format:'jpeg',quality:85,maxWidth:Math.min(p.vw,960),maxHeight:Math.min(p.vh,1000),everyNthFrame:4},p.sessionId);
const visibleScene=`(()=>{const a=window.__PIXI_APP__,r=[];const walk=(o,alpha=1)=>{alpha*=o.alpha??1;if(!o.visible||alpha<.01)return;const text=o.text;const file=o.texture?.source?.resource?.src||o.texture?.source?.label||'';if(text||file){const b=o.getBounds();r.push({text,file,x:b.x+b.width/2,y:b.y+b.height/2,w:b.width,h:b.height})}for(const c of o.children||[])walk(c,alpha)};walk(a.stage);return r})()`;
const snap=async(name)=>{
 domShot=name;await sleep(400);
 const scene=await p.evaluate(visibleScene);
 const audit=await p.evaluate('__textAudit.scan()');const centre=await p.evaluate('({html:__centerAudit.html(),glyphs:__centerAudit.glyphs()})');
 writeFileSync(`${out}/${name}-audits.json`,JSON.stringify({audit,centre},null,2));
 if(audit.verdict!=='PASS')throw Error('Text audit '+name+': '+JSON.stringify(audit));
 const dom=await p.evaluate(`({text:document.body.innerText,scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],images:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),buttons:[...document.querySelectorAll('button')].map(e=>{const r=e.getBoundingClientRect();return {text:e.innerText,x:r.x,y:r.y,w:r.width,h:r.height}}).filter(r=>r.w&&r.h)})`);
 writeFileSync(`${out}/${name}.json`,JSON.stringify({scene,dom},null,2));
 return {scene,dom};
};
const clickArt=async(fragment)=>{
 const all=await p.evaluate(visibleScene);const v=all.find(s=>s.file.includes(fragment)&&s.x>0&&s.x<p.vw&&s.y>0&&s.y<p.vh);
 if(!v)return false;await p.click(v.x,v.y);await sleep(1000);return true;
};
const escape=async()=>{await p.send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27},p.sessionId);await p.send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27},p.sessionId);await sleep(800);};
const result={size,lang,extra,steps:{}};
result.steps.board=await snap('board');
const initialStats=await p.evaluate('window.__stub.stats()');
await p.evaluate('window.__stub.force(49);true');await p.space();
if(!await p.waitFor(`Math.abs(window.__stub.stats().won-${initialStats.won+0.6})<1e-6`,480))throw Error('book49 did not settle');
await sleep(600);result.steps.win=await snap('win');
result.stats=await p.evaluate('window.__stub.stats()');
result.deltaWon=result.stats.won-initialStats.won;
result.menu=await clickArt('/menu.png');result.steps.menu=await snap('menu');
// Menu icons are still Pixi controls. Rules/paytable content is DOM.
result.info=await clickArt('/info.png');await sleep(1000);result.steps.info=await snap('info');
await escape();
// Modal close buttons vary by language; use their data-test/aria label if present.
const close=await p.evaluate(`(()=>{const e=[...document.querySelectorAll('button')].find(e=>{const r=e.getBoundingClientRect();return /close|×|✕/i.test(e.innerText+' '+e.getAttribute('aria-label'))&&r.width&&r.y>=0&&r.y<innerHeight});if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
if(close)await p.click(close.x,close.y);await sleep(600);
await clickArt('/menu.png');result.pay=await clickArt('/payTable.png');await sleep(1000);result.steps.pay=await snap('pay');await escape();
if(!result.pay)await clickArt('/menu.png');
await escape();
const closePay=await p.evaluate(`(()=>{const e=[...document.querySelectorAll('button')].find(e=>{const r=e.getBoundingClientRect();return /×|✕/.test(e.innerText)&&r.width&&r.y>=0&&r.y<innerHeight});if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
if(closePay)await p.click(closePay.x,closePay.y);await sleep(700);
// v3's buy control is the painted jar, not the old rectangular buy tile.
const buyArt=(await p.evaluate(visibleScene)).find(s=>/hardTimeUi\/buybonus_plate\.(webp|png)$/.test(s.file)&&s.x<p.vw*.3&&s.y>p.vh*.65);
result.buy=!!buyArt;if(buyArt)await p.click(buyArt.x,buyArt.y);await sleep(1000);result.steps.buy=await snap('buy');
// Popup keeps a hidden measurement copy. Click the actual topmost button.
const findPrice=()=>p.evaluate(`(()=>{for(const e of document.querySelectorAll('.card button:not(:disabled)')){const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(r.width&&r.height&&x>0&&x<innerWidth&&y>0&&y<innerHeight&&e.contains(document.elementFromPoint(x,y)))return {x,y}}return null})()`);
let priceButton=await findPrice();
for(let pass=0;!priceButton&&pass<5;pass++){
 await p.send('Input.dispatchMouseEvent',{type:'mouseWheel',x:p.vw/2,y:p.vh*.72,deltaX:0,deltaY:190},p.sessionId);await sleep(450);priceButton=await findPrice();
}
const beforeConfirm=await p.evaluate('window.__stub.stats()');
if(priceButton)await p.click(priceButton.x,priceButton.y);await sleep(700);
result.steps.confirm=await snap('confirm');
result.confirmGate=!!priceButton&&await p.evaluate(`(()=>{const e=[...document.querySelectorAll('[data-test="confirm-button"]')].find(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&r.y>=0&&r.y<innerHeight});return !!e})()`)&&(await p.evaluate('window.__stub.stats()')).rounds===beforeConfirm.rounds;
result.problems=[...new Set(p.problems.filter(s=>!s.startsWith('WARNING')))];
writeFileSync(`${out}/report.json`,JSON.stringify(result,null,2));
console.log(JSON.stringify({size,lang,extra,stats:result.stats,menu:result.menu,info:result.info,pay:result.pay,buy:result.buy,problems:result.problems}));
unsubscribeShots();await p.send('Page.stopScreencast',{},p.sessionId);
p.cleanup();process.exit(result.problems.length||!result.menu||!result.info||!result.pay||!result.buy||!result.confirmGate?1:0);
