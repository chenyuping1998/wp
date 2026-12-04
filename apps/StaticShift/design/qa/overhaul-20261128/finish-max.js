var log=[];
for(let i=0;i<100;i++) {
 const state=await p.evaluate(`(()=>{const a=[];const visible=n=>{for(let x=n;x;x=x.parent)if(!x.visible||x.alpha<.02)return false;return true};function w(n){if(typeof n.text==='string'&&visible(n))a.push(n.text);n.children?.forEach(w)}w(window.__PIXI_APP__.stage);return {stats:window.__stub.stats(),texts:a}})()`);
 if(state.stats.won>0){log.push(state);break;}
 if(state.texts.some(t=>/PRESS ANYWHERE|PRESS TO|TAP ANYWHERE|CONTINUE/i.test(t))) {
  await p.css('packaged-max-step-'+i);
  log.push(state);await p.click(720,750);
 }
 await new Promise(r=>setTimeout(r,500));
}
var state=await p.evaluate('window.__stub.stats()');
fs.writeFileSync(out+'/packaged-max-progress.json',JSON.stringify({log,state},null,2));
return state;
