// Behavioral audio-clock tests: bursts, skips, mute, tier replacement and clean disposal.
import assert from 'node:assert/strict';
import { SampledVoicePool, musicDuckFactor } from '../../../../src/game/SampledVoicePool.ts';
class Param {
 value=1;events=[];
 setValueAtTime(v,t){this.value=v;this.events.push(['set',v,t]);}
 linearRampToValueAtTime(v,t){this.value=v;this.events.push(['ramp',v,t]);}
 cancelScheduledValues(t){this.events.push(['cancel',t]);}
 cancelAndHoldAtTime(t){this.events.push(['hold',t]);}
}
class Context {
 currentTime=10;destination={};sources=[];
 createGain(){return {context:this,gain:new Param(),connect(){},disconnect(){this.disconnected=true;}};}
 createBufferSource(){const s={context:this,playbackRate:{value:1},connect(){},disconnect(){this.disconnected=true;},start(t){this.started=t;},stop(t){this.stopped=t??this.context.currentTime;},onended:null};this.sources.push(s);return s;}
}
let volume=1;const ctx=new Context();const pool=new SampledVoicePool(()=>volume);const buffer={};
// Six physical reel callbacks remain six scheduled voices at one pitch.
for(let i=0;i<6;i++)pool.play(ctx,buffer,'reel_stop',.38,1,i*.072);
assert.equal(pool.active.size,6);assert(ctx.sources.every(s=>s.playbackRate.value===1));assert.equal(new Set(ctx.sources.map(s=>s.started)).size,6);
pool.clear();assert(ctx.sources.every(s=>s.disconnected));
// Thirty-six points landing in a frame must not create thirty-six loud samples.
let played=0;for(let i=0;i<36;i++)played+=Number(pool.play(ctx,buffer,'vial_fill',.7,1,0));assert.equal(played,1);
for(let i=1;i<10;i++){ctx.currentTime+=.03;pool.play(ctx,buffer,'vial_fill',.7);}
assert([...pool.active].filter(v=>!v.retiring).length<=3);
pool.clear();
// An upgrade fades the prior tier over the audio clock; skip also releases the current one.
pool.play(ctx,buffer,'win_tier_big');const first=[...pool.active][0];
ctx.currentTime+=.2;pool.play(ctx,buffer,'win_tier_max');assert(first.retiring);assert(first.source.stopped>ctx.currentTime);
assert.equal(pool.names().filter(n=>n.startsWith('win_tier_')).length,1);
pool.stopTiers();assert.equal(pool.names().length,0);assert([...pool.active].every(v=>v.source.stopped>ctx.currentTime));
// Muting during an in-progress release must silence both old and new voices immediately.
volume=0;pool.volumeChanged();assert([...pool.active].every(v=>v.gain.gain.value===0));
pool.clear();assert.equal(pool.active.size,0);
volume=1;pool.play(ctx,buffer,'line_win',.72);assert(pool.fade('line_win',1,0,.12));assert([...pool.active][0].source.stopped>ctx.currentTime+.12);
pool.clear();
assert.equal(musicDuckFactor(['btn','spin','reel_stop','vial_fill']),1,'ordinary play must not pump the music');
assert(musicDuckFactor(['win_tier_big'])<musicDuckFactor(['wild_release']));assert.equal(musicDuckFactor([],true),musicDuckFactor(['win_tier_max']));
console.log('PASS: reel separation, burst coalescing, polyphony, audio-clock skip releases, immediate mute, fades, disposal and music priority');
