<script lang="ts" module>
	import type { MusicName, SoundEffectName, SoundName } from '../game/sound';
	import { HOLD_AND_SPIN_MODE_KEY } from '../game/constants';
	import type { CountFoleyCue } from '../game/countFoley';

	// Audio (2026-12-20, design/build_bloom_audio.py): CC0 instrument recordings, OGA hits and Lumina renders.
	// Sources in design/source/bloom_audio/LICENSES.json. MascotVoice / WheelCue / soundCount are kept only as
	// types for the old Fang components still in the tree; nothing mounted sends them.
	export type MascotVoice = 'roar' | 'effort' | 'wave' | 'cheer' | 'laugh' | 'disappoint' | 'land';

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean; delay?: number }
		| { type: 'soundLoop'; name: SoundEffectName; delay?: number }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		| { type: 'soundBigWinBlast' }
		| { type: 'soundWinTier'; tier: string; delay?: number }
		| { type: 'soundMascotVoice'; name: MascotVoice; delay?: number }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		| { type: 'soundWheel'; cue: WheelCue; level?: number; n?: number }
		| { type: 'soundMusicDuck'; on: boolean }
		| { type: 'soundHold'; cue: 'land' | 'reset' | 'tally' }
		// 2026-11-29 (design/build_fang_audio_v3.py extra_cues): the symbol acts, the Count's own moves, the hall
		| { type: 'soundSymbolAct'; symbol: string; delay?: number }
		| { type: 'soundCount'; cue: CountFoleyCue | 'bats'; delay?: number; n?: number }
		// 2026-12-12: the hits of a move that was cut before they sounded (Mascot.play)
		| { type: 'soundCountCancel' }
		| { type: 'soundAmbience'; cue: 'bat'; pan?: number }
		| { type: 'soundBet' }
		| { type: 'soundBuyConfirm' }
		// 2026-12-20 Midnight Bloom: the board's own moves (moon, vines, potions) and the hostesses
		| { type: 'soundBloom'; cue: BloomCue; n?: number; value?: number; hostess?: 'vesper' | 'isolde'; delay?: number };
	export type BloomCue =
		| 'moonLock' | 'moonRespin'
		| 'vineGrow' | 'vineWild' | 'vineSpread' | 'stickyLock'
		| 'potionFall' | 'potionSplash' | 'potionStack' | 'potionWin'
		| 'pick' | 'act' | 'featureDialogue' | 'featureExitDialogue' | 'spinChatter' | 'featureChatter' | 'entryReveal' | 'hostessWin';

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
 import { onMount, untrack } from 'svelte';
 import { base } from '$app/paths';
 import { stateModal, stateSoundDerived, stateUi, stateUrlDerived } from 'state-shared';
 import { hostessPick, type HostessId } from '../game/hostessPlay.svelte';
 import { getContext } from '../game/context';
 import { musicClock, PULSE } from '../game/musicClock';
 const context=getContext();
 const props: { gameVisible: boolean } = $props();
 // 2026-12-20: Midnight Bloom's own pack (design/build_bloom_audio.py, CC0 recordings + Lumina), F# minor 4/4.
 // Gains are the manifest's (design/source/bloom_audio/manifest.json); the Fang castle pack (fang3/) is gone.
 const CUES = ['btn','ui_chip','ui_buy','spin','reel_stop_1','reel_stop_2','reel_stop_3','reel_stop_4','reel_stop_5',
  'scatter_1','scatter_2','scatter_3','scatter_4','scatter_5','reel_tension','line_draw','line_moths','win_small','win_medium',
  'win_rollup_loop','win_rollup_end','coin_shimmer','bigwin_hit','win_big','win_super','win_mega','win_epic','win_max','win_panel','win_cap',
  'fg_trigger','fg_intro','transition','moon_lock','moon_respin','vine_grow','vine_wild','vine_spread','sticky_lock',
  'potion_fall','potion_splash_2','potion_splash_3','potion_splash_5','potion_stack','potion_win',
  'pick_vesper','pick_isolde','act_vesper','act_isolde','hostess_win_vesper','hostess_win_isolde',
  'voice_pick_vesper','voice_pick_isolde','voice_cast_vesper','voice_cast_isolde',
  'voice_moon_vesper','voice_moon_isolde','voice_fg_vesper','voice_fg_isolde',
  'voice_opening_vesper','voice_opening_isolde','voice_fgexit_vesper','voice_fgexit_isolde',
  'voice_idle1_vesper','voice_idle2_vesper','voice_idle3_vesper',
  'voice_spin1_vesper','voice_spin2_vesper','voice_spin3_vesper',
  'voice_inside1_vesper','voice_inside2_vesper','voice_inside3_vesper','voice_inside4_vesper',
  'voice_idle1_isolde','voice_idle2_isolde','voice_idle3_isolde',
  'voice_spin1_isolde','voice_spin2_isolde','voice_spin3_isolde',
  'voice_inside1_isolde','voice_inside2_isolde','voice_inside3_isolde','voice_inside4_isolde',
  'act_h1','act_h2','act_h3','act_h4','act_w_vesper','act_w_isolde','act_s','act_low',
  'amb_bed','amb_moth','amb_drip','amb_glass','amb_bubble','amb_leaves','amb_chime'] as const;
 type CnSfxName = (typeof CUES)[number];
 const CN_SFX_FILES = Object.fromEntries(CUES.map(c=>[c,`bloom/${c}.ogg`])) as Record<CnSfxName,string>;
 const GAIN:Partial<Record<CnSfxName,number>>={reel_tension:.5,line_moths:.57,win_rollup_loop:.56,coin_shimmer:.63,potion_win:.49,
  amb_moth:.4,amb_drip:.4,amb_glass:.37,amb_bubble:.4,amb_leaves:.38,amb_chime:.4,amb_bed:.48};
 const g=(n:CnSfxName)=>GAIN[n]??.8;
 const spriteMap: Partial<Record<SoundEffectName,CnSfxName>> = {
  sfx_btn_general:'btn',sfx_btn_spin:'spin',sfx_line_bats:'line_moths',
  sfx_reel_stop_1:'reel_stop_1',sfx_reel_stop_2:'reel_stop_2',sfx_reel_stop_3:'reel_stop_3',sfx_reel_stop_4:'reel_stop_4',sfx_reel_stop_5:'reel_stop_5',
  sfx_scatter_stop_1:'scatter_1',sfx_scatter_stop_2:'scatter_2',sfx_scatter_stop_3:'scatter_3',sfx_scatter_stop_4:'scatter_4',sfx_scatter_stop_5:'scatter_5',
  sfx_winlevel_small:'win_small',sfx_scatter_win:'win_small',sfx_scatter_win_v2:'win_medium',sfx_superfreespin:'win_medium',
  sfx_youwon_panel:'win_panel',sfx_winlevel_end:'win_cap',jng_intro_fs:'fg_intro',sfx_royals_landing:'reel_stop_1',
 };
 type Playing={src:AudioBufferSourceNode;gain:GainNode};
 type MusicKey='base'|'fs_vesper'|'fs_isolde';
 const MUSIC_FILE:Record<MusicKey,string>={base:'bloom/bgm_main.ogg',fs_vesper:'bloom/bgm_fs_vesper.ogg',fs_isolde:'bloom/bgm_fs_isolde.ogg'};
 let ctx:AudioContext|null=null,master:GainNode|null=null,sfxBus:GainNode|null=null,musicBus:GainNode|null=null;
 const buffers=new Map<string,Promise<AudioBuffer>>();
 const loops=new Map<CnSfxName,Playing>(),epochs=new Map<string,number>();
 const voices=new Set<Playing>();const scoped=new Set<Playing>();
 let speechMix = $state(1);
 let alive=true,rollup=false,duck=$state(1),duckSeconds=$state(.1),music:MusicKey|null=null,musicNode:Playing|null=null,musicEpoch=0;
 function engine(){
  if(!ctx){ctx=new AudioContext();master=ctx.createGain();master.gain.value=.82;
   const compressor=ctx.createDynamicsCompressor();compressor.threshold.value=-18;compressor.ratio.value=2;compressor.attack.value=.012;compressor.release.value=.18;
   sfxBus=ctx.createGain();musicBus=ctx.createGain();sfxBus.connect(master);musicBus.connect(master);master.connect(compressor).connect(ctx.destination);
   sfxBus.gain.value=stateSoundDerived.volumeSoundEffect();musicBus.gain.value=stateSoundDerived.volumeMusic()*duck*speechMix;
  }
  if(ctx.state==='suspended')void ctx.resume();return ctx;
 }
 async function buffer(file:string){const c=engine();if(!buffers.has(file))buffers.set(file,fetch(`${base}/assets/audio/${file}`).then(r=>{if(!r.ok)throw new Error(file);return r.arrayBuffer();}).then(b=>c.decodeAudioData(b)).catch(error=>{buffers.delete(file);throw error;}));return buffers.get(file)!;}
 function fade(node:Playing,seconds=.12){if(!ctx)return;const t=ctx.currentTime;node.gain.gain.cancelScheduledValues(t);node.gain.gain.setValueAtTime(Math.max(.0001,node.gain.gain.value),t);node.gain.gain.exponentialRampToValueAtTime(.0001,t+seconds);try{node.src.stop(t+seconds+.01);}catch{ /* already ended */ }}
 function make(b:AudioBuffer,bus:GainNode,gain:number,loop=false,rate=1,delay=0,pan=0){const c=engine(),src=c.createBufferSource(),gn=c.createGain();src.buffer=b;src.loop=loop;src.playbackRate.value=rate;gn.gain.value=gain;if(pan&&c.createStereoPanner){const sp=c.createStereoPanner();sp.pan.value=Math.max(-1,Math.min(1,pan));src.connect(gn).connect(sp).connect(bus);}else src.connect(gn).connect(bus);const node={src,gain:gn};voices.add(node);src.onended=()=>{voices.delete(node);scoped.delete(node);src.disconnect();gn.disconnect();};src.start(c.currentTime+Math.max(0,delay));return node;}
 // wins, potions and the hostesses' answers are cut off by the next spin
 const spinScoped=(n:string)=>/^(win_|coin_|act_|line_|potion_|hostess_win|vine_|sticky_)/.test(n);
 async function playCnSfx(name:CnSfxName,gain=g(name),rate=1,delay=0,pan=0,bus?:GainNode){const stamp=epochs.get('spin')??0;try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||(spinScoped(name)&&stamp!==(epochs.get('spin')??0)))return null;const n=make(b,bus??sfxBus!,gain,false,rate,delay,pan);if(spinScoped(name))scoped.add(n);return n;}catch(e){console.warn('Bloom sound unavailable',name,e);return null;}}
 async function playCnLoop(name:CnSfxName,gain=g(name),delay=0){if(loops.has(name))return;const stamp=(epochs.get(name)??0)+1;epochs.set(name,stamp);try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||epochs.get(name)!==stamp||loops.has(name))return;const n=make(b,sfxBus!,gain,true,1,delay);const at=ctx!.currentTime+Math.max(0,delay);n.gain.gain.setValueAtTime(.0001,at);n.gain.gain.exponentialRampToValueAtTime(Math.max(.0001,gain),at+.08);loops.set(name,n);}catch(e){console.warn('Bloom loop unavailable',name,e);}}
 function stopCnLoop(name:CnSfxName,seconds=.12){epochs.set(name,(epochs.get(name)??0)+1);const n=loops.get(name);if(n){loops.delete(name);fade(n,seconds);}}
 function endRollup(){if(!rollup)return;rollup=false;stopCnLoop('win_rollup_loop');void playCnSfx('win_rollup_end',.65);}
 function spin(){epochs.set('spin',(epochs.get('spin')??0)+1);for(const n of scoped)fade(n,.07);scoped.clear();endRollup();void playCnSfx('spin');}
 const hostess=()=>context.stateGame.hostess==='isolde'?'isolde':'vesper';
 async function playBgm(which:MusicKey){
  if(music===which)return;music=which;const stamp=++musicEpoch;
  try{const b=await buffer(MUSIC_FILE[which]);if(!alive||stamp!==musicEpoch)return;
   if(musicNode)fade(musicNode,.45);const n=make(b,musicBus!,.8,true);musicClock.set(ctx!,ctx!.currentTime,b.duration,PULSE[which==='base'?'base':'freespin']);void startHall();n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(.8,ctx!.currentTime+.45);musicNode=n;
  }catch(e){console.warn('Bloom music unavailable',e);music=null;}
 }
 function stopBgm(){musicEpoch++;music=null;musicClock.clear();if(musicNode)fade(musicNode,.15);musicNode=null;}
 $effect(()=>{const vol=stateSoundDerived.volumeMusic()*duck*speechMix;const seconds=duckSeconds;if(ctx&&musicBus)musicBus.gain.setTargetAtTime(vol,ctx.currentTime,seconds);});
 $effect(()=>{const vol=stateSoundDerived.volumeSoundEffect();if(ctx&&sfxBus)sfxBus.gain.setTargetAtTime(vol,ctx.currentTime,.025);});
 // ---- the glasshouse at night: wind on the panes, a brook, crickets as a quiet bed under the music, and now and
 // then something small from one side (a moth, a drip, a pane ticking, a flask bubbling, leaves, a wind chime).
 let hallNode:Playing|null=null,hallTimer:ReturnType<typeof setTimeout>|null=null,lastFar:string[]=[];
 async function startHall(){
  if(hallNode||!alive)return;
  try{const b=await buffer(CN_SFX_FILES.amb_bed);if(!alive||hallNode)return;const n=make(b,musicBus!,g('amb_bed'),true);n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(g('amb_bed'),ctx!.currentTime+2.5);hallNode=n;scheduleFar();}catch(e){console.warn('Bloom ambience unavailable',e);}
 }
 function scheduleFar(){
  if(hallTimer)clearTimeout(hallTimer);
  hallTimer=setTimeout(()=>{
   if(alive&&!document.hidden){
    const pool=(['amb_moth','amb_drip','amb_glass','amb_bubble','amb_leaves','amb_chime'] as CnSfxName[]).filter(n=>!lastFar.includes(n));
    const pick=pool[Math.floor(Math.random()*pool.length)];lastFar=[pick,lastFar[0]];
    void playCnSfx(pick,g(pick),.96+Math.random()*.08,0,(Math.random()<.5?-1:1)*(.3+Math.random()*.5),musicBus!);
   }
   scheduleFar();
  },(12+Math.random()*16)*1000);
 }
 const actOf=(symbol:string):CnSfxName=>symbol==='W'?(hostess()==='isolde'?'act_w_isolde':'act_w_vesper'):({H1:'act_h1',H2:'act_h2',H3:'act_h3',H4:'act_h4',S:'act_s'} as Record<string,CnSfxName>)[symbol]??'act_low';
 // a pentatonic climb (F# minor: F# A B C# E) for notes that rise cell by cell
 const STEP=[0,3,5,7,10,12];
 const up=(n=0)=>2**(STEP[Math.max(0,Math.min(STEP.length-1,n))]/12);
 let spoken: Playing | null = null;
 let speechEpoch = 0;
 let loadingSpeech = false;
 const CHARACTER_LINES = {
  idle: ['idle1', 'idle2', 'idle3'],
  spin: ['spin1', 'spin2', 'spin3'],
  inside: ['inside1', 'inside2', 'inside3', 'inside4'],
 } as const;
 type ChatterPhase = keyof typeof CHARACTER_LINES;
 type ChatterLine = (typeof CHARACTER_LINES)[ChatterPhase][number];
 type PlayLine = 'pick' | 'cast' | 'moon' | 'opening' | 'fg' | 'fgexit' | ChatterLine;
 const heard: Record<HostessId, Partial<Record<ChatterPhase, ChatterLine>>> = { vesper: {}, isolde: {} };
 let nextChatterAt = 0;

 async function playDialogue(role: HostessId, use: PlayLine, delay = 0) {
  if (stateSoundDerived.volumeSoundEffect() === 0) return;
  const epoch = ++speechEpoch;
  loadingSpeech = true;
  try {
   const audio = await buffer(CN_SFX_FILES[`voice_${use}_${role}`]);
   if (!alive || epoch !== speechEpoch) return;
   if (spoken) fade(spoken, .075);
   const projected = use === 'fg' || use === 'fgexit';
   speechMix = projected ? .28 : .41;
   const node = make(audio, sfxBus!, projected ? 1.12 : 1, false, 1, delay);
   spoken = node;
   node.src.addEventListener('ended', () => {
    if (spoken !== node) return;
    spoken = null;
    speechMix = 1;
   }, { once: true });
  } catch (error) {
   if (epoch === speechEpoch && !spoken) speechMix = 1;
   console.warn('Bloom dialogue unavailable', error);
  } finally {
   if (epoch === speechEpoch) loadingSpeech = false;
  }
 }
 function chatter(role: HostessId, phase: ChatterPhase) {
  const now = performance.now();
  if (document.hidden || stateSoundDerived.volumeSoundEffect() === 0 || spoken || loadingSpeech || now < nextChatterAt) return;
  const choices: ChatterLine[] = [...CHARACTER_LINES[phase]].filter((line) => line !== heard[role][phase]);
  const cue = choices[Math.floor(Math.random() * choices.length)];
  heard[role][phase] = cue;
  nextChatterAt = now + (phase === 'inside' ? 6500 : 8900) + Math.random() * 2100;
  void playDialogue(role, cue);
 }

 $effect(() => {
  const role = hostess();
  if (!context.stateGame.entryReady || context.stateGame.gameType !== 'basegame' ||
      !context.stateXstateDerived.isIdle() || !hostessPick.picked || hostessPick.open ||
      stateUi.menuOpen || stateModal.modal || stateUrlDerived.replay()) return;
  let timer: ReturnType<typeof setTimeout>;
  const schedule = () => {
   timer = setTimeout(() => {
    chatter(role, 'idle');
    schedule();
   }, 10000 + Math.random() * 5500);
  };
  schedule();
  return () => clearTimeout(timer);
 });

 function bloom({cue,n,value,hostess:who,delay}:{cue:BloomCue;n?:number;value?:number;hostess?:'vesper'|'isolde';delay?:number}){
  const h=who??hostess(),d=delay??0;
  switch(cue){
   case 'moonLock':void playCnSfx('moon_lock',.58,1,d);void playDialogue(h,'moon');break;
   case 'moonRespin':void playCnSfx('moon_respin',g('moon_respin'),1,d);break;
   case 'vineGrow':void playCnSfx('vine_grow',g('vine_grow')*.85,up(n),d);break;
   case 'vineWild':void playCnSfx('vine_wild',g('vine_wild'),up(n)**.5,d);break;
   case 'vineSpread':void playCnSfx('vine_spread',g('vine_spread'),1,d);break;
   case 'stickyLock':void playCnSfx('sticky_lock',g('sticky_lock'),.98+Math.random()*.04,d);break;
   case 'potionFall':void playCnSfx('potion_fall',g('potion_fall')*.8,.97+Math.random()*.06,d);break;
   case 'potionSplash':{const v=value??2;void playCnSfx(v>=5?'potion_splash_5':v>=3?'potion_splash_3':'potion_splash_2',g('potion_splash_2'),1,d);break;}
   case 'potionStack':void playCnSfx('potion_stack',g('potion_stack'),up(n),d);break;
   case 'potionWin':void playCnSfx('potion_win',g('potion_win'),1,d);break;
   case 'pick':uiFeedback++;void playCnSfx(h==='isolde'?'pick_isolde':'pick_vesper',.42,1,d);void playDialogue(h,'pick');break;
   case 'act':void playCnSfx(h==='isolde'?'act_isolde':'act_vesper',.60,1,d);void playDialogue(h,'cast');break;
   case 'featureDialogue':void playDialogue(h,'fg',d);break;
   case 'featureExitDialogue':void playDialogue(h,'fgexit',d);break;
   case 'spinChatter':chatter(h,'spin');break;
   case 'featureChatter':chatter(h,'inside');break;
   case 'entryReveal':void playCnSfx('transition',.36);void playDialogue(h,'opening',d);break;
   case 'hostessWin':void playCnSfx(h==='isolde'?'hostess_win_isolde':'hostess_win_vesper',g('hostess_win_vesper')*.8,1,d);break;
  }
 }
 // Shared HTML dialogs use native buttons. Give unscored controls the same cue
 // as the Pixi bar while keeping each control's dedicated cue when it has one.
 let uiFeedback = 0;
 const clickCue = () => { uiFeedback++; void playCnSfx('btn'); };
 const pendingClicks = new Set<ReturnType<typeof setTimeout>>();
 function nativeClick(event: MouseEvent) {
  const control = event.target instanceof Element
   ? event.target.closest('button, [role="button"], input[type="button"], input[type="submit"]')
   : null;
  if (!control || control.matches(':disabled') || control.closest('[aria-disabled="true"], .pop-up-wrap.disabled')) return;
  engine();
  const before = uiFeedback;
  const timer = setTimeout(() => {
   pendingClicks.delete(timer);
   if (alive && before === uiFeedback) clickCue();
  }, 0);
  pendingClicks.add(timer);
 }
 context.eventEmitter.subscribeOnMount({
  soundPressGeneral:clickCue,soundPressBet:()=>{uiFeedback++;spin();},
  soundBetMode:()=>void playBgm('base'),
  soundMusic:({name})=>{if(name==='bgm_main')void playBgm('base');else if(name==='bgm_freespin')void playBgm(hostess()==='isolde'?'fs_isolde':'fs_vesper');},
  soundOnce:({name,delay})=>{if(name==='sfx_btn_spin'){spin();return;}const n=spriteMap[name];if(n)void playCnSfx(n,g(n),1,delay??0);},
  soundLoop:({name,delay})=>{if(name==='sfx_bigwin_coinloop'&&!rollup){rollup=true;const d=delay??0;void playCnSfx('coin_shimmer',g('coin_shimmer'),1,d);void playCnLoop('win_rollup_loop',g('win_rollup_loop'),d);}},
  soundStop:({name})=>{if(name==='sfx_bigwin_coinloop')endRollup();else if(name==='sfx_anticipation')stopCnLoop('reel_tension');else if(name==='bgm_main'||name==='bgm_freespin')stopBgm();},
  soundFade:({name})=>{if(name==='sfx_anticipation')stopCnLoop('reel_tension');},
  soundScatterCounterIncrease:()=>context.stateGame.scatterCounter++,soundScatterCounterClear:()=>context.stateGame.scatterCounter=0,
  soundFreeGameBell:()=>void playCnSfx('fg_trigger'),soundBigWinBlast:()=>void playCnSfx('bigwin_hit'),
  soundWinTier:({tier,delay})=>{const names:Record<string,CnSfxName>={big:'win_big',superwin:'win_super',mega:'win_mega',epic:'win_epic',max:'win_max'};if(names[tier])void playCnSfx(names[tier],g(names[tier]),1,delay??0);},
  soundSymbolAct:({symbol,delay})=>{const n=actOf(symbol);void playCnSfx(n,n==='act_low'?.5:.7,1,delay??0);},
  soundBet:()=>{uiFeedback++;void playCnSfx('ui_chip',.75,.95+Math.random()*.1);},
  soundBuyConfirm:()=>{uiFeedback++;void playCnSfx('ui_buy');},
  soundReelTensionStart:()=>void playCnLoop('reel_tension'),soundReelTensionStop:()=>stopCnLoop('reel_tension'),
  soundMusicDuck:({on})=>{duckSeconds=on?.1:.2;duck=on?.3:1;},
  soundBloom:bloom,
  // the Fang wheels, H&S coins, the Count and the castle bats are gone; of the old wheel cues only these two remain
  soundWheel:({cue,level,n})=>{
   if(cue==='bandageSweep'){void playCnSfx('transition');return;}
   if(cue!=='lineDraw')return;
   const note=Math.max(0,Math.min(4,n??0));
   void playCnSfx('line_draw',level?.7:.52,2**([0,3,5,7,10][note]/12),0,(note-2)*.15);
  },
 });
 $effect(() => { if (props.gameVisible) untrack(() => { void playBgm('base'); }); });
 onMount(()=>{
  alive=true;const unlock=()=>{engine();};window.addEventListener('pointerdown',unlock,{once:true});
  document.addEventListener('click', nativeClick, true);
  for(const role of ['vesper','isolde'] as const)void buffer(CN_SFX_FILES[`voice_opening_${role}`]).catch(()=>{});
  for(const f of Object.values(CN_SFX_FILES))void buffer(f).catch(()=>{});
  return()=>{alive=false;document.removeEventListener('click',nativeClick,true);for(const timer of pendingClicks)clearTimeout(timer);pendingClicks.clear();musicEpoch++;musicClock.clear();if(hallTimer)clearTimeout(hallTimer);hallNode=null;window.removeEventListener('pointerdown',unlock);for(const key of Object.keys(CN_SFX_FILES))epochs.set(key,(epochs.get(key)??0)+1);for(const n of voices){try{n.src.stop();}catch{}}void ctx?.close();ctx=null;};
 });
</script>
