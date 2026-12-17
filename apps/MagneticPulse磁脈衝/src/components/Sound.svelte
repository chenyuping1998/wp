<script lang="ts" module>
 export type CueTiming={at:number;signal?:AbortSignal};
 export type EmitterEventSound =
 | {type:'soundOnce';name:string;forcePlay?:boolean}|{type:'soundMusic';name:string}|{type:'soundLoop';name:string}
 | {type:'soundStop';name:string}|{type:'soundFade';name:string;from:number;to:number;duration:number}
 | {type:'soundCue';cue:string;rate?:number;priority?:number;pan?:number;turbo?:boolean;level?:number;timing?:CueTiming}
 | {type:'soundSyncLead';receive:(lead:number)=>void}|{type:'soundReset'}|{type:'soundUnlock'}
 | {type:'soundPulseFocus';on:boolean}|{type:'soundCascadeFocus';on:boolean}
 | {type:'soundWinCount';duration:number;signal:AbortSignal}
 | {type:'soundFreeGameBell'}|{type:'soundBigWinBlast';tier?:1|2|3|4|5}
 | {type:'soundTransitionBlast'}|{type:'soundEntryReveal'}|{type:'soundReelTensionStart'}|{type:'soundReelTensionStop'}
 | {type:'soundScatterCounterIncrease'}|{type:'soundScatterCounterClear'};
</script>
<script lang="ts">
 import { onMount } from 'svelte';
 import { assets } from '$app/paths';
 import { stateBet, stateSoundDerived } from 'state-shared';
 import { getContext } from '../game/context';
 import { PulseSound } from '../game/pulseSound.js';

 const context=getContext();
 const {entered}:{entered:boolean}=$props();
 const sound=new PulseSound(assets+'/assets/audio/pulse/');
 const tiers=['win_big','win_super','win_mega','win_epic','win_max'];
 let pulseFocus=$state(false), awardFocus=$state(false), cascadeFocus=$state(false), overlay=$state(false);
 const play=(name:string,pan=0,rate=1,turbo=stateBet.isTurbo,level=1,timing?:CueTiming)=>void sound.cue(name,pan,rate*(turbo?1.28:1),level,timing);
 onMount(()=>{
  sound.prepare();
  const unlock=()=>sound.unlock();
  window.addEventListener('pointerdown',unlock,{passive:true,capture:true});
  window.addEventListener('keydown',unlock,{capture:true});
  return()=>{
   window.removeEventListener('pointerdown',unlock,true);
   window.removeEventListener('keydown',unlock,true);
   sound.dispose();
  };
 });
 $effect(()=>{
  const music=stateSoundDerived.volumeMusic();
  const effects=stateSoundDerived.volumeSoundEffect();
  sound.setVolumes(music,effects,overlay?.34:pulseFocus?.53:cascadeFocus?.49:awardFocus?.66:1);
 });
 $effect(()=>{
  if(entered)void sound.setTrack(context.stateGame.gameType==='freegame'?'bgm_freespin':'bgm_main');
 });

 context.eventEmitter.subscribeOnMount({
  soundUnlock:()=>sound.unlock(),
  soundPressGeneral:()=>play('uiTap',0,1,false),
  soundPressBet:()=>{if(!context.stateXstateDerived.isIdle())play('uiTap',0,.89,false);},
  soundOnce:({name})=>{
   if(name.startsWith('sfx_reel_stop'))play('land',(Number(name.at(-1))-3)*.19);
   else if(name.startsWith('sfx_scatter'))play('add');
   else if(name==='sfx_btn_spin')play('spinEngage',0,1,false);
   else if(name.startsWith('sfx_btn'))play('uiTap',0,1,false);
   else if(name.includes('transition')||name.includes('intro'))play('charge');
   else if(name.includes('respins')||name.includes('youwon'))play('score');
  },
  soundCue:({cue,pan,rate,turbo,level,timing})=>play(cue,pan,rate,turbo,level,timing),
  soundSyncLead:({receive})=>receive(sound.presentationLead()),
  soundReset:()=>{pulseFocus=false;awardFocus=false;cascadeFocus=false;overlay=false;},
  soundPulseFocus:({on})=>pulseFocus=on,
  soundCascadeFocus:({on})=>cascadeFocus=on,
  scatterWinsShow:()=>awardFocus=true,
  scatterWinsHide:()=>awardFocus=false,
  winShow:()=>overlay=true,
  winHide:()=>overlay=false,
  freeSpinIntroShow:()=>overlay=true,
  freeSpinIntroHide:()=>overlay=false,
  freeSpinOutroShow:()=>overlay=true,
  freeSpinOutroHide:()=>overlay=false,
  soundScatterCounterIncrease:()=>context.stateGame.scatterCounter++,
  soundScatterCounterClear:()=>context.stateGame.scatterCounter=0,
  soundBigWinBlast:({tier})=>play(tiers[(tier??1)-1]),
  soundWinCount:({duration,signal})=>void sound.cue('winCountBed',0,stateBet.isTurbo?1.18:1,1,
   {at:performance.now()+80,signal,loopFor:duration-80}),
  soundTransitionBlast:()=>play('transition'),
  soundEntryReveal:()=>play('open'),
  soundFreeGameBell:()=>play('stinger_fg_intro'),
  soundReelTensionStart:()=>play('charge'),
 });
</script>
