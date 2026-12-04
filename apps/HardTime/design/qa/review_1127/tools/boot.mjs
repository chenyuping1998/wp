import {sleep} from './cdp_lib.mjs';
export const scene=`(()=>{const r=[];const walk=(o,a=1)=>{a*=o.alpha??1;if(!o.visible||a<.02)return;const file=o.texture?.source?.resource?.src||o.texture?.source?.label||'';if(o.text||file){const b=o.getBounds();r.push({text:o.text,file,label:o.label,x:b.x+b.width/2,y:b.y+b.height/2,w:b.width,h:b.height,alpha:a})}for(const c of o.children||[])walk(c,a)};walk(window.__PIXI_APP__.stage);return r})()`;
export async function boot(p){
 if(!await p.waitFor('!!window.__PIXI_APP__',480))throw Error('Pixi did not initialize');
 const prompt=`(()=>{let ok=false;const walk=(o,a=1)=>{a*=o.alpha??1;if(!o.visible||a<.05)return;if(typeof o.text==='string'&&(/PRESS|TAP|CONTINUE|FORTFAHREN|TIPPEN|НАЖМИТ|ПРОДОЛЖ|КОСНИТ/i.test(o.text)))ok=true;for(const c of o.children||[])walk(c,a)};walk(window.__PIXI_APP__.stage);return ok})()`;
 if(!await p.waitFor(prompt,480))throw Error('Start prompt missing');
 const ready=String.raw`(()=>{let n=0;const walk=(o,a=1)=>{a*=o.alpha??1;if(!o.visible||a<.1)return;const s=o.texture?.source?.resource?.src||o.texture?.source?.label||'';if(/hardTimeSymbols\/(?:h[1-5]|l[1-4]|w|fs|sw)\.(png|webp)$/.test(s))n++;for(const c of o.children||[])walk(c,a)};walk(window.__PIXI_APP__.stage);return n>=15})()`;
 for(let i=0;i<180;i++){if(await p.evaluate(ready)){await sleep(1000);return}if(i%8===0)await p.click(p.vw/2,p.vh/2);await sleep(250)}
 throw Error('Board did not appear');
}
