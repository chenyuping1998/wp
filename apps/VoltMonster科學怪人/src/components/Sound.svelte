<script lang="ts" module>
	import type { MusicName, SoundEffectName, SoundName } from '../game/sound';
	import { HOLD_AND_SPIN_MODE_KEY } from '../game/constants';

	// Built from CC0 recordings (instruments, foley, slowed animal calls); see volt_audio/PROVENANCE.md.
	export type MascotVoice = 'roar' | 'effort' | 'wave' | 'cheer' | 'laugh' | 'disappoint' | 'land' | 'clap' | 'zap';

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean }
		| { type: 'soundLoop'; name: SoundEffectName }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		| { type: 'soundBigWinBlast' }
		| { type: 'soundWinTier'; tier: string }
		| { type: 'soundMascotVoice'; name: MascotVoice }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		| { type: 'soundWheel'; cue: WheelCue; level?: number; n?: number }
		| { type: 'soundMusicDuck'; on: boolean }
		| { type: 'soundLabPower'; cue: 'charge' | 'discharge' | 'contact' }
		| { type: 'soundHold'; cue: 'land' | 'reset' | 'tally' };

	// Dedicated wheel cues and their loop lifecycles.
	export type WheelCue =
		| 'scarabRise'
		| 'scarabPress'
		| 'scarabTick'
		| 'scarabStop'
		| 'scarabFly'
		| 'scarabMult'
		| 'scarabSink'
		| 'sunShow'
		| 'sunCount'
		| 'sunStart'
		| 'sunTick'
		| 'sunStop'
		| 'sunLevelUp'
		| 'sunWin'
		| 'sunScore'
		| 'lineDraw'
		| 'bandageSweep'
		| 'scarabWait' | 'scarabWaitStop' | 'sunWait' | 'sunWaitStop' | 'sunScoreStop';
</script>


<script lang="ts">
 import { onMount } from 'svelte';
 import { base } from '$app/paths';
 import { stateBet, stateSoundDerived } from 'state-shared';
 import { getContext } from '../game/context';
 const context=getContext();
 import { VOLT_SFX_FILES, VOLT_MUSIC_FILES, type VoltSfxName, type VoltMusicScene } from '../game/voltAudio';
 const spriteMap: Partial<Record<SoundEffectName,VoltSfxName>> = {
  sfx_btn_general:'button',sfx_btn_spin:'spin',
  sfx_reel_stop_1:'reel_stop_1',sfx_reel_stop_2:'reel_stop_2',sfx_reel_stop_3:'reel_stop_3',sfx_reel_stop_4:'reel_stop_4',sfx_reel_stop_5:'reel_stop_5',
  sfx_scatter_stop_1:'plasma_land_1',sfx_scatter_stop_2:'plasma_land_2',sfx_scatter_stop_3:'plasma_land_3',sfx_scatter_stop_4:'plasma_land_4',sfx_scatter_stop_5:'plasma_land_5',
  sfx_multiplier_landing:'monster_land',sfx_winlevel_small:'win_small',sfx_scatter_win:'win_small',sfx_scatter_win_v2:'win_medium',sfx_superfreespin:'win_medium',
  sfx_youwon_panel:'win_panel',sfx_winlevel_end:'win_cap',jng_intro_fs:'fg_intro',
  sfx_wild_explode:'energy_coin_land',sfx_multiplier_update:'energy_reset',sfx_anticipation_start:'button',sfx_symbols_landing:'energy_coin_land',sfx_royals_landing:'reel_stop_1',
  sfx_fs_respins:'energy_reset',sfx_multiplier_combine_a:'volt_transfer',sfx_multiplier_combine_b:'energy_shimmer',
  sfx_multiplier_explosion_a:'energy_pop',sfx_multiplier_explosion_b:'lightning_sweep',sfx_multiplier_explosion_c:'generator_rumble',
  sfx_multiplier_reset:'energy_reset',sfx_multiplier_up:'volt_charge_1',sfx_multiplier_win:'volt_charge_3',sfx_scatter_reveal:'plasma_land_1',
  sfx_winlevel_nice:'win_small',sfx_winlevel_standard:'win_medium',sfx_winlevel_substantial:'win_medium',
  tumble_win_1:'win_small',tumble_win_2:'volt_charge_1',tumble_win_3:'volt_charge_2',tumble_win_4:'volt_charge_3',
 };
 type Playing={src:AudioBufferSourceNode;gain:GainNode};
 let ctx:AudioContext|null=null,master:GainNode|null=null,sfxBus:GainNode|null=null,musicBus:GainNode|null=null;
 const buffers=new Map<string,Promise<AudioBuffer>>();
 const loops=new Map<VoltSfxName,Playing>(),epochs=new Map<string,number>();
 const voices=new Set<Playing>();const scoped=new Set<Playing>();
 let alive=true,rollup=false,duck=$state(1),duckSeconds=$state(.1),music:VoltMusicScene|null=null,musicNode:Playing|null=null,musicEpoch=0;
 function engine(){
  if(!ctx){ctx=new AudioContext();master=ctx.createGain();master.gain.value=.82;
   const compressor=ctx.createDynamicsCompressor();compressor.threshold.value=-18;compressor.ratio.value=2;compressor.attack.value=.012;compressor.release.value=.18;
   sfxBus=ctx.createGain();musicBus=ctx.createGain();sfxBus.connect(master);musicBus.connect(master);master.connect(compressor).connect(ctx.destination);
   sfxBus.gain.value=stateSoundDerived.volumeSoundEffect();musicBus.gain.value=stateSoundDerived.volumeMusic()*duck;
  }
  if(ctx.state==='suspended')void ctx.resume();return ctx;
 }
 async function buffer(file:string){const c=engine();if(!buffers.has(file))buffers.set(file,fetch(`${base}/assets/audio/${file}`).then(r=>{if(!r.ok)throw new Error(file);return r.arrayBuffer();}).then(b=>c.decodeAudioData(b)).catch(error=>{buffers.delete(file);throw error;}));return buffers.get(file)!;}
 function fade(node:Playing,seconds=.12){if(!ctx)return;const t=ctx.currentTime;node.gain.gain.cancelScheduledValues(t);node.gain.gain.setValueAtTime(Math.max(.0001,node.gain.gain.value),t);node.gain.gain.exponentialRampToValueAtTime(.0001,t+seconds);try{node.src.stop(t+seconds+.01);}catch{ /* already ended */ }}
 function make(b:AudioBuffer,bus:GainNode,gain:number,loop=false,rate=1){const c=engine(),src=c.createBufferSource(),g=c.createGain();src.buffer=b;src.loop=loop;src.playbackRate.value=rate;g.gain.value=gain;src.connect(g).connect(bus);const node={src,gain:g};voices.add(node);src.onended=()=>{voices.delete(node);scoped.delete(node);src.disconnect();g.disconnect();};src.start();return node;}
 const spinScoped=(n:string)=>/^(win_|energy_|volt_charge|monster_laugh)/.test(n);
 async function playVoltSfx(name:VoltSfxName,gain=1,rate=1){const stamp=epochs.get('spin')??0;try{const b=await buffer(VOLT_SFX_FILES[name]);if(!alive||(spinScoped(name)&&stamp!==(epochs.get('spin')??0)))return;const n=make(b,sfxBus!,gain,false,rate);if(spinScoped(name))scoped.add(n);}catch(e){console.warn('Volt sound unavailable',name,e);}}
 async function playVoltLoop(name:VoltSfxName,gain=1){if(loops.has(name))return;const stamp=(epochs.get(name)??0)+1;epochs.set(name,stamp);try{const b=await buffer(VOLT_SFX_FILES[name]);if(!alive||epochs.get(name)!==stamp||loops.has(name))return;const n=make(b,sfxBus!,gain,true);n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.exponentialRampToValueAtTime(Math.max(.0001,gain),ctx!.currentTime+.08);loops.set(name,n);}catch(e){console.warn('Volt loop unavailable',name,e);}}
 function stopVoltLoop(name:VoltSfxName,seconds=.12){epochs.set(name,(epochs.get(name)??0)+1);const n=loops.get(name);if(n){loops.delete(name);fade(n,seconds);}}
 function endRollup(){if(!rollup)return;rollup=false;stopVoltLoop('win_rollup_loop');void playVoltSfx('win_rollup_end',.65);}
 function spin(){epochs.set('spin',(epochs.get('spin')??0)+1);for(const n of scoped)fade(n,.07);scoped.clear();endRollup();void playVoltSfx('spin',.85);}
 async function playBgm(which:VoltMusicScene){
  if(music===which)return;music=which;const stamp=++musicEpoch;
  try{const b=await buffer(VOLT_MUSIC_FILES[which]);if(!alive||stamp!==musicEpoch)return;
   if(musicNode)fade(musicNode,.45);const n=make(b,musicBus!,1,true);n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(1,ctx!.currentTime+.45);musicNode=n;
  }catch(e){console.warn('Volt music unavailable',e);if(stamp===musicEpoch)music=null;}
 }
 function isHold(){return stateBet.activeBetModeKey===HOLD_AND_SPIN_MODE_KEY||context.stateGame.gameType==='holdandspin';}
 function sceneMusic():VoltMusicScene{return isHold()?'hold':context.stateGame.gameType==='freegame'?'feature':'base';}
 // Observe mode transitions as well as explicit cues (including reconnect/resume).
 $effect(()=>{const next=sceneMusic();if(ctx&&alive)void playBgm(next);});
 function stopBgm(){musicEpoch++;music=null;if(musicNode)fade(musicNode,.15);musicNode=null;}
 $effect(()=>{const vol=stateSoundDerived.volumeMusic()*duck;const seconds=duckSeconds;if(ctx&&musicBus)musicBus.gain.setTargetAtTime(vol,ctx.currentTime,seconds);});
 $effect(()=>{const vol=stateSoundDerived.volumeSoundEffect();if(ctx&&sfxBus)sfxBus.gain.setTargetAtTime(vol,ctx.currentTime,.025);});
 let lastScarabTick=0,lastSunTick=0;
 // 2026-11-15: the entry wave no longer 'speaks' (monster_wave is a slowed cat meow and read as a strange voice);
 // he waves to a short power-up hum instead.
 const voiceMap:Record<MascotVoice,VoltSfxName>={roar:'monster_cheer',effort:'monster_wave',wave:'volt_charge_1',cheer:'monster_cheer',laugh:'monster_laugh',disappoint:'monster_disappoint',land:'monster_land',clap:'monster_clap',zap:'energy_pop'};
 context.eventEmitter.subscribeOnMount({
  soundPressGeneral:()=>void playVoltSfx('button',.5),soundPressBet:spin,
  soundBetMode:({betModeKey})=>void playBgm(betModeKey===HOLD_AND_SPIN_MODE_KEY?'hold':'base'),
  soundMusic:({name})=>{if(name==='bgm_main')void playBgm(isHold()?'hold':'base');else if(name==='bgm_freespin')void playBgm(isHold()?'hold':'feature');},
  soundOnce:({name})=>{if(name==='sfx_btn_spin'){spin();return;}const n=spriteMap[name];if(n)void playVoltSfx(n);},
  soundLoop:({name})=>{if(name==='sfx_bigwin_coinloop'&&!rollup){rollup=true;void playVoltSfx('energy_shimmer',.4);void playVoltLoop('win_rollup_loop',.55);}},
  soundStop:({name})=>{if(name==='sfx_bigwin_coinloop')endRollup();else if(name==='sfx_anticipation')stopVoltLoop('reel_tension_loop');else if(name==='bgm_main'||name==='bgm_freespin')stopBgm();},
  soundFade:({name})=>{if(name==='sfx_anticipation')stopVoltLoop('reel_tension_loop');},
  soundScatterCounterIncrease:()=>context.stateGame.scatterCounter++,soundScatterCounterClear:()=>context.stateGame.scatterCounter=0,
  soundFreeGameBell:()=>void playVoltSfx('fg_trigger'),soundBigWinBlast:()=>void playVoltSfx('bigwin_hit',.9),
  soundWinTier:({tier})=>{const names:Record<string,VoltSfxName>={big:'win_big',superwin:'win_super',mega:'win_mega',epic:'win_epic',max:'win_max'};if(names[tier])void playVoltSfx(names[tier],.8);},
  soundMascotVoice:({name})=>void playVoltSfx(voiceMap[name],name==='clap'?.4:.65),
  soundHold:({cue})=>void playVoltSfx(cue==='land'?'energy_coin_land':cue==='reset'?'energy_reset':'energy_tally',.7),
  soundReelTensionStart:()=>void playVoltLoop('reel_tension_loop',.48),soundReelTensionStop:()=>stopVoltLoop('reel_tension_loop'),
  soundMusicDuck:({on})=>{duckSeconds=on?.1:.2;duck=on?.3:1;},
  soundLabPower:({cue})=>{const cues:Record<string,[VoltSfxName,number]>={charge:['tesla_show',.45],discharge:['lightning_sweep',.72],contact:['volt_tick',.16]};const [name,gain]=cues[cue];void playVoltSfx(name,gain);},
  soundWheel:({cue,level,n})=>{
   const now=performance.now();if(cue==='scarabTick'){if(now-lastScarabTick<25)return;lastScarabTick=now;}if(cue==='sunTick'){if(now-lastSunTick<25)return;lastSunTick=now;}
   switch(cue){
    case 'scarabWait':void playVoltLoop('volt_idle_loop',.35);break;
    case 'scarabWaitStop':stopVoltLoop('volt_idle_loop',.08);break;
    case 'sunWait':void playVoltLoop('tesla_wait_loop',.6);break;
    case 'sunWaitStop':stopVoltLoop('tesla_wait_loop',.15);break;
    case 'sunScore':void playVoltLoop('tesla_score_loop',.5);break;
    case 'sunScoreStop':stopVoltLoop('tesla_score_loop');break;
    case 'scarabRise':void playVoltSfx('volt_lift',.9);break;
    case 'scarabPress':void playVoltSfx('volt_press',.75);break;
    case 'scarabTick':void playVoltSfx('volt_tick',.27);break;
    case 'scarabStop':void playVoltSfx('volt_stop',.8);break;
    case 'scarabFly':void playVoltSfx('volt_transfer',.5);break;
    case 'scarabSink':void playVoltSfx('volt_lower',.4);break;
    case 'scarabMult':void playVoltSfx(`volt_charge_${Math.min(3,Math.max(1,level??1))}` as VoltSfxName,.8);break;
    case 'sunShow':void playVoltSfx('tesla_show',.95);void playVoltSfx('voice_tesla_start',.5);break;
    case 'sunCount':void playVoltSfx('tesla_count',.55,1+.0625*Math.max(0,5-(n??5)));break;
    case 'sunStart':void playVoltSfx('tesla_start',.75);break;
    case 'sunTick':void playVoltSfx('tesla_tick',.24);break;
    case 'sunStop':void playVoltSfx('tesla_stop',.85);break;
    case 'sunLevelUp':void playVoltSfx('tesla_levelup',.8,2**(Math.min(3,Math.max(1,(level??2)-1))*2/12));void playVoltSfx(`voice_levelup_${Math.min(3,Math.max(1,(level??2)-1))}` as VoltSfxName,.6);break;
    case 'sunWin':void playVoltSfx(`tesla_award_${Math.min(4,Math.max(1,level??1))}` as VoltSfxName,.85);break;
    case 'bandageSweep':void playVoltSfx('lightning_sweep',.85);break;
    case 'lineDraw':void playVoltSfx('current_line',.3);break;
   }
  },
 });
 onMount(()=>{
  alive=true;engine();const unlock=()=>{void ctx?.resume();};window.addEventListener('pointerdown',unlock,{once:true});
  for(const f of Object.values(VOLT_SFX_FILES))void buffer(f).catch(()=>{});
  void playBgm(sceneMusic());
  return()=>{alive=false;musicEpoch++;window.removeEventListener('pointerdown',unlock);for(const key of Object.keys(VOLT_SFX_FILES))epochs.set(key,(epochs.get(key)??0)+1);for(const n of voices){try{n.src.stop();}catch{}}void ctx?.close();ctx=null;};
 });
</script>
