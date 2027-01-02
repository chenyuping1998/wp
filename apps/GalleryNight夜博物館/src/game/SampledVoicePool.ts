import { masterBus } from './masterBus';
/** Audio-clock releases and bounded voices for the recorded sound set. */
export const SFX_HEADROOM = 0.88;
export const COUNTER_RELEASE_SECONDS = 0.09;
export const STINGER_RELEASE_SECONDS = 0.045;

export function musicDuckFactor(names: Iterable<string>, counting = false): number {
 let gain = counting ? 0.56 : 1;
 for (const name of names) {
  if (name.startsWith('win_tier_') || name === 'win_cap') gain = Math.min(gain, 0.56);
  else if (['feature_bell', 'fs_intro', 'fs_outro'].includes(name)) gain = Math.min(gain, 0.67);
  else if (['ladder_step', 'wild_release'].includes(name)) gain = Math.min(gain, 0.79);
  else if (['cast_release', 'cast_impact', 'convert_gold', 'convert_seal', 'transition'].includes(name)) gain = Math.min(gain, 0.75);
  // 12-25: the hits on the beat. The tune is 10-15 dB louder there than between the beats; it gives way for the length of the hit.
  else if (['theme_tier_hit', 'theme_ladder_hit', 'theme_plus3', 'theme_count_end'].includes(name)) gain = Math.min(gain, 0.67);
  // the last reel, a merged block and the wind-up before the cast take the stage; the light stops only a step
  else if (['theme_stop_last', 'theme_windup'].includes(name)) gain = Math.min(gain, 0.67);
  else if (['theme_stop_slam', 'theme_pay_hit_a', 'theme_pay_hit_b', 'reel_stop', 'theme_pay_stop', 'reel_stop_block'].includes(name)) gain = Math.min(gain, 0.8);
 }
 return gain;
}

export function rampGain(param: AudioParam, now: number, value: number, seconds = 0.04) {
 // Keep the interpolated value if a previous fade is still running.
 if (typeof param.cancelAndHoldAtTime === 'function') param.cancelAndHoldAtTime(now);
 else { const held = param.value; param.cancelScheduledValues(now); param.setValueAtTime(held, now); }
 if (value === 0 && seconds === 0) param.setValueAtTime(0, now);
 else param.linearRampToValueAtTime(Math.max(0, value), now + seconds);
}

/** 12-25: the music starts giving way this long before a scheduled hit sounds (the duck's own way down takes .035 s) */
const DUCK_LEAD_SECONDS = 0.03;
type Voice<N> = { name:N; source:AudioBufferSourceNode; gain:GainNode; scale:number; retiring:boolean; at:number };
export class SampledVoicePool<N extends string = string> {
 active = new Set<Voice<N>>();
 private lastCue = new Map<string, number>();
 private volume: () => number;
 private changed: () => void;
 constructor(volume: () => number, changed: () => void = () => {}) { this.volume=volume; this.changed=changed; }
 private level(scale:number) { return Math.min(1,Math.max(0,this.volume()*scale))*SFX_HEADROOM; }
 private retire(voice:Voice<N>,seconds:number) {
  if(voice.retiring)return;
  voice.retiring=true; const now=voice.source.context.currentTime;
  rampGain(voice.gain.gain,now,0,seconds);
  try { voice.source.stop(now+seconds+0.003); } catch { this.finish(voice); }
 }
 private finish(voice:Voice<N>) {
  voice.source.disconnect(); voice.gain.disconnect(); this.active.delete(voice); this.changed();
 }
 play(ctx:AudioContext,buffer:AudioBuffer,name:N,scale=1,rate=1,delay=0):boolean {
  const at=ctx.currentTime+delay;
  // A point burst is one audible gesture. Reel and Scatter callbacks are never coalesced.
  if(name==='vial_fill' && at-(this.lastCue.get(name)??-Infinity)<0.024)return false;
  this.lastCue.set(name,at);
  if(name.startsWith('win_tier_') || name==='win_cap')this.stopTiers(STINGER_RELEASE_SECONDS);
  const peers=[...this.active].filter(v=>v.name===name&&!v.retiring);
  const limit=name==='vial_fill'?3: ['btn','line_win'].includes(name)?2:name==='spin'?1:12;
  for(const voice of peers.slice(0,Math.max(0,peers.length-limit+1)))this.retire(voice,0.025);
  const crowd=name==='vial_fill'?Math.pow(0.72,Math.min(peers.length,2)):1;
  const gain=ctx.createGain();gain.gain.setValueAtTime(0,at);
  gain.gain.linearRampToValueAtTime(this.level(scale*crowd),at+0.004);gain.connect(masterBus(ctx));
  const source=ctx.createBufferSource();source.buffer=buffer;source.playbackRate.value=rate;source.connect(gain);
  const voice:Voice<N>={name,source,gain,scale:scale*crowd,retiring:false,at};this.active.add(voice);
  source.onended=()=>this.finish(voice);source.start(at);this.changed();
  if(delay>DUCK_LEAD_SECONDS)setTimeout(()=>{if(this.active.has(voice))this.changed();},(delay-DUCK_LEAD_SECONDS)*1000);
  return true;
 }
 stop(name:N,seconds=0.04) { for(const voice of this.active)if(voice.name===name)this.retire(voice,seconds);this.changed(); }
 stopTiers(seconds=STINGER_RELEASE_SECONDS) { for(const voice of this.active)if(voice.name.startsWith('win_tier_'))this.retire(voice,seconds);this.changed(); }
 fade(name:N,from:number,to:number,seconds:number):boolean {
  let found=false;
  for(const voice of this.active)if(voice.name===name&&!voice.retiring){
   found=true;const original=voice.scale;const now=voice.source.context.currentTime;
   voice.gain.gain.cancelScheduledValues(now);voice.gain.gain.setValueAtTime(this.level(original*from),now);
   voice.scale=original*to;voice.gain.gain.linearRampToValueAtTime(this.level(voice.scale),now+seconds);
   if(to===0){voice.retiring=true;voice.source.stop(now+seconds+0.003);}
  }
  return found;
 }
 volumeChanged() {
  for(const voice of this.active){
   if(voice.retiring&&this.volume()>0)continue;
   rampGain(voice.gain.gain,voice.source.context.currentTime,this.level(voice.scale)*(voice.retiring?0:1),0);
  }
 }
 names() { return [...this.active].filter(v=>!v.retiring&&v.source.context.currentTime>=v.at-DUCK_LEAD_SECONDS-0.006).map(v=>v.name); }
 clear() {
  for(const voice of this.active){voice.source.onended=null;try{voice.source.stop();}catch{}voice.source.disconnect();voice.gain.disconnect();}
  this.active.clear();this.lastCue.clear();this.changed();
 }
}
