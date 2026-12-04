import { open } from './cdp.mjs';
import * as fs from 'node:fs';
import { createInterface } from 'node:readline';
const out = new URL('.', import.meta.url).pathname;
const preload = fs.readFileSync('/Users/stone/stake-engine/dist/staticshift-playtest/stub-data.js', 'utf8') + ';\n' + fs.readFileSync('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/playtest_stub.js', 'utf8');
const p = await open({size:'1440x900',out,preload,params:'currency=USD&lang=en'});
await p.waitFor('!!window.__PIXI_APP__',100);
console.log('READY',p.problems);
const rl = createInterface({input:process.stdin,output:process.stdout});
for await (const line of rl) {
 try { console.log(await new (Object.getPrototypeOf(async function(){}).constructor)('p','fs','out',line)(p,fs,out)); }
 catch(e) {console.log('ERROR',e.stack);}
}
p.cleanup();
