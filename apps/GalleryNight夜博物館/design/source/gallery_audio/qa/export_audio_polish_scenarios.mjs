// Render schedules from the ACTUAL voice pool. Fake audio-clock nodes retain gain
// automation for the PCM renderer; no browser, money or game state is involved.
import fs from 'node:fs';import path from 'node:path';
import {SampledVoicePool,SFX_HEADROOM,COUNTER_RELEASE_SECONDS,musicDuckFactor,rampGain} from '../../../../src/game/SampledVoicePool.ts';
class Param{
 constructor(ctx){this.ctx=ctx;this.events=[{t:-1,v:1,k:'set'}];}
 at(t){let prev=this.events[0];for(const e of this.events.slice(1)){if(e.t>t)return e.k==='linear'?prev.v+(e.v-prev.v)*Math.max(0,(t-prev.t)/(e.t-prev.t)):prev.v;prev=e;}return prev.v;}
 get value(){return this.at(this.ctx.currentTime);}set value(v){this.setValueAtTime(v,this.ctx.currentTime);}
 setValueAtTime(v,t){this.events.push({t,v,k:'set'});this.events.sort((a,b)=>a.t-b.t);}
 linearRampToValueAtTime(v,t){this.events.push({t,v,k:'linear'});this.events.sort((a,b)=>a.t-b.t);}
 cancelScheduledValues(t){this.events=this.events.filter(e=>e.t<t);}
 cancelAndHoldAtTime(t){const v=this.at(t),next=this.events.find(e=>e.t>t);this.cancelScheduledValues(t);this.events.push({t,v,k:next?.k==='linear'?'linear':'set'});}
}
class Context{
 currentTime=0;destination={};sources=[];
 createGain(){return {context:this,gain:new Param(this),connect(){},disconnect(){}};}
 createBufferSource(){const source={context:this,playbackRate:{value:1},started:null,stopped:Infinity,loop:false,finished:false,connect(g){this.g=g;},disconnect(){},start(t){this.started=t??this.context.currentTime;},stop(t){this.stopped=t??this.context.currentTime;}};this.sources.push(source);return source;}
 advance(t){while(true){const candidates=this.sources.filter(s=>s.started!==null&&!s.finished).map(s=>({s,end:Math.min(s.stopped,s.loop?Infinity:s.started+s.buffer.duration/s.playbackRate.value)})).filter(x=>x.end<=t).sort((a,b)=>a.end-b.end);if(!candidates.length)break;const {s,end}=candidates[0];this.currentTime=end;s.finished=true;s.onended?.();}this.currentTime=t;}
}
const root=process.argv[2]?path.dirname(path.resolve(process.argv[2])):'E:/stake/wp/apps';
const selected=process.argv[2]?[[process.argv[3],path.basename(path.resolve(process.argv[2]))]]:[['fjord','FjordSaga維京長屋'],['gallery','GalleryNight夜博物館'],['spray','SprayMonkey塗鴉猴']];
for(const [theme,app] of selected){
 const dir=path.join(root,app,'static/assets/audio/wild_alchemy/sfx');const buffers={};
 for(const file of fs.readdirSync(dir).filter(f=>f.endsWith('.wav'))){const b=fs.readFileSync(path.join(dir,file));buffers[file.slice(0,-4)]={name:file.slice(0,-4),duration:(b.length-44)/(44100*4)};}
 const scenarios={};
 for(const scenario of ['twenty_spins','wins_and_skip']){
  const ctx=new Context(),music=new Param(ctx);let counting=false;music.value=.5625;
  const refresh=()=>{const target=.5625*musicDuckFactor(pool.names(),counting);rampGain(music,ctx.currentTime,target,target<music.value?.035:.28);};
  const pool=new SampledVoicePool(()=>.5625,refresh);let counter;
  const events=[];const call=(t,fn)=>events.push({t,fn});
  const play=(t,name,scale=1,rate=1)=>call(t,()=>pool.play(ctx,buffers[name],name,scale,rate));
  const counterOn=t=>call(t,()=>{counting=true;const gain=ctx.createGain();gain.gain.setValueAtTime(0,ctx.currentTime);gain.gain.linearRampToValueAtTime(.5625*.8*SFX_HEADROOM,ctx.currentTime+.035);const source=ctx.createBufferSource();source.buffer=buffers.coin_shimmer;source.loop=true;source.connect(gain);source.start();counter={gain,source};refresh();});
  const counterOff=(t,skipped=false)=>call(t,()=>{if(skipped)pool.stopTiers();counting=false;rampGain(counter.gain.gain,ctx.currentTime,0,COUNTER_RELEASE_SECONDS);counter.source.stop(ctx.currentTime+COUNTER_RELEASE_SECONDS+.003);refresh();});
  let duration;
  if(scenario==='twenty_spins'){
   duration=62;
   for(let r=0;r<20;r++){
    const t=r*3;play(t,'spin',.9);
    for(let i=0;i<6;i++)play(t+1+i*.15,i===2&&r%4===0?'reel_stop_block':'reel_stop',i===2&&r%4===0?.6:.38);
    if(r%3===1)play(t+1.95,'line_win',.72);
    if(r%5===2)for(let i=0;i<36;i++)play(t+1.9+i*.008,'vial_fill',.7,1+(i%3)*.03);
    if(r%6===4)play(t+1.45,'scatter_1');
   }
  }else{
   duration=29;
   for(const [i,tier] of ['big','super','mega','epic','max'].entries()){
    const t=.7+i*4.2;play(t,'win_tier_'+tier,.86+i*.02);counterOn(t);counterOff(t+2.43);call(t+3.73,()=>pool.stopTiers());
    if(i===4)play(t+3.76,'win_cap');
   }
   const skipAt=24.55;play(24.2,'win_tier_max',.94);counterOn(24.2);counterOff(skipAt,true);play(25.3,'spin',.9);
   for(let i=0;i<6;i++)play(26.2+i*.15,'reel_stop',.38);
  }
  events.sort((a,b)=>a.t-b.t);for(const e of events){ctx.advance(e.t);e.fn();}ctx.advance(duration);
  const sources=ctx.sources.filter(s=>s.started!==null).map(s=>({name:s.buffer.name,start:s.started,rate:s.playbackRate.value,loop:s.loop,end:Number.isFinite(s.stopped)?s.stopped:null,gain:s.g.gain.events}));
  scenarios[scenario]={duration,volume_master:.75,volume_music:.75,volume_sfx:.75,music:music.events,sources,skip_at:scenario==='wins_and_skip'?24.55:null};
 }
 const out=path.join(root,app,'design/source',theme+'_audio','MIX_SCENARIOS.json');fs.writeFileSync(out,JSON.stringify(scenarios,null,2));console.log(theme,'exported actual pool schedules',Object.values(scenarios).map(s=>s.sources.length));
}
