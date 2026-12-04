import {open,sleep} from './cdp_lib.mjs';
import {boot,scene} from './boot.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
const root='/Users/stone/stake-engine',q=`${root}/wp/apps/HardTime/design/qa/review_1127`,out=q+'/baseline';mkdirSync(out,{recursive:true});
const preload=readFileSync(root+'/dist/hardtime-playtest/stub-data.js','utf8')+';\n'+readFileSync(root+'/wp/apps/HardTime/design/playtest_stub.js','utf8');
const p=await open({size:'1440x900',preload,out,debug:true,params:'currency=USD&lang=en'});await boot(p);let target=null;
p.on('Page.screencastFrame',(r,s)=>{p.send('Page.screencastFrameAck',{sessionId:r.sessionId},s).catch(()=>{});if(target){writeFileSync(out+'/'+target+'.jpg',Buffer.from(r.data,'base64'));target=null}});
await p.send('Page.startScreencast',{format:'jpeg',quality:90,maxWidth:1440,maxHeight:1000,everyNthFrame:3},p.sessionId);
for(const [w,h]of[[1440,900],[390,844]]){
 await p.send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<700},p.sessionId);await sleep(2500);target=`${w}x${h}`;await sleep(700);writeFileSync(`${out}/${w}x${h}.json`,JSON.stringify(await p.evaluate(scene),null,2));
}
writeFileSync(out+'/problems.json',JSON.stringify(p.problems));console.log(JSON.stringify({problems:p.problems}));p.cleanup();process.exit(0);
