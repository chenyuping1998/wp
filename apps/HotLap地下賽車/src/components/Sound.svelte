<script lang="ts" module>
	import type { MusicName, SoundEffectName, SoundName } from '../game/sound';
	import { HOLD_AND_SPIN_MODE_KEY } from '../game/constants';

	// Audio (2026-12-27, design/build_hotlap_audio.py): CC0 workshop / car recordings, CC0 drums and bass, modelled strings.
	// Sources in design/source/hotlap_audio/LICENSES.json.

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean; delay?: number }
		| { type: 'soundLoop'; name: SoundEffectName; delay?: number }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		| { type: 'soundBigWinBlast' }
		| { type: 'soundWinTier'; tier: string; delay?: number }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		| { type: 'soundWheel'; cue: WheelCue; level?: number; n?: number }
		| { type: 'soundLineSprint'; seconds: number; endReel: number; soft?: boolean }
		| { type: 'soundMusicDuck'; on: boolean }
		| { type: 'soundSymbolAct'; symbol: string; delay?: number }
		| { type: 'soundBet' }
		| { type: 'soundBuyConfirm' }
		// the board's own moves (red lights, burnouts, nitro) and the drivers
		| { type: 'soundBloom'; cue: BloomCue; pace?: number; reel?: number; n?: number; value?: number; hostess?: 'roxy' | 'jade'; delay?: number };
	export type BloomCue =
		| 'moonLock' | 'moonRespin'
		| 'ignition' | 'vineGrow' | 'vineWild' | 'vineSpread' | 'stickyLock'
		| 'potionFall' | 'potionSplash' | 'potionStack' | 'potionWin'
		| 'fullBurn' | 'overheat'
		| 'pick' | 'act' | 'featureDialogue' | 'featureExitDialogue' | 'spinChatter' | 'featureChatter' | 'entryReveal' | 'hostessWin';

	/** the two cues left of the base build's wheel sounds: a pay line's note, the car wipe */
	export type WheelCue = 'lineDraw' | 'bandageSweep';
</script>


<script lang="ts">
 import { onMount, untrack } from 'svelte';
 import { CAST_RELEASE_MS } from '../game/bloomBoard.svelte';
 import { winTimeScale } from '../game/timeScale';
 import { accentDelay, accentRate, seatTime } from '../game/skillTiming';
 import { base } from '$app/paths';
 import { stateBet, stateModal, stateSoundDerived, stateUi, stateUrlDerived } from 'state-shared';
 import { hostessPick, type HostessId } from '../game/hostessPlay.svelte';
 import { getContext } from '../game/context';
 import { musicClock, PULSE } from '../game/musicClock';
 const context=getContext();
 const props: { gameVisible: boolean } = $props();
 // 2026-12-27: HOT LAP's own pack (design/build_hotlap_audio.py), E minor 4/4. Gains are the manifest's
 // (design/source/hotlap_audio/manifest.json); check_audio.mjs keeps the two in step.
 const CUES = ['btn','ui_chip','ui_buy','spin','reel_stop_1','reel_stop_2','reel_stop_3','reel_stop_4','reel_stop_5',
  'scatter_1','scatter_2','scatter_3','scatter_4','scatter_5','reel_tension','line_draw','line_lights','win_small','win_medium',
  'win_rollup_loop','win_rollup_end','coin_shimmer','bigwin_hit','win_big','win_super','win_mega','win_epic','win_max','win_panel','win_cap',
  'fg_trigger','fg_intro','transition','red_lock','red_respin','burn_charge','burn_clutch','burn_bite','nitro_crack','burn_run','burn_wild','burn_spread','sticky_lock','full_burn',
  'nitro_throw','nitro_hit_2','nitro_hit_3','nitro_hit_5','nitro_stack','overheat','nitro_win',
  'pick_roxy','pick_jade','act_roxy','act_jade','driver_win_roxy','driver_win_jade',
  'act_h1','act_h2','act_h3','act_h4','act_w_roxy','act_w_jade','act_s','act_low',
  'amb_bed','amb_car','amb_drip','amb_tool','amb_chain','amb_steam','amb_radio_static'] as const;
 type CnSfxName = (typeof CUES)[number];
 const CN_SFX_FILES = Object.fromEntries(CUES.map(c=>[c,`hotlap/${c}.ogg`])) as Record<CnSfxName,string>;
 const GAIN:Partial<Record<CnSfxName,number>>={full_burn:.85,bigwin_hit:.9,win_big:.85,win_super:.85,win_mega:.85,win_epic:.85,win_max:.85,win_cap:.9,fg_trigger:.85,
  amb_car:.4,amb_drip:.4,amb_tool:.37,amb_chain:.4,amb_steam:.38,amb_radio_static:.4,amb_bed:.48};
 const g=(n:CnSfxName)=>GAIN[n]??.8;
 const spriteMap: Partial<Record<SoundEffectName,CnSfxName>> = {
  sfx_btn_general:'btn',sfx_btn_spin:'spin',sfx_line_bats:'line_lights',
  sfx_reel_stop_1:'reel_stop_1',sfx_reel_stop_2:'reel_stop_2',sfx_reel_stop_3:'reel_stop_3',sfx_reel_stop_4:'reel_stop_4',sfx_reel_stop_5:'reel_stop_5',
  sfx_scatter_stop_1:'scatter_1',sfx_scatter_stop_2:'scatter_2',sfx_scatter_stop_3:'scatter_3',sfx_scatter_stop_4:'scatter_4',sfx_scatter_stop_5:'scatter_5',
  sfx_winlevel_small:'win_small',sfx_scatter_win:'win_small',sfx_scatter_win_v2:'win_medium',sfx_superfreespin:'win_medium',
  sfx_youwon_panel:'win_panel',sfx_winlevel_end:'win_cap',jng_intro_fs:'fg_intro',sfx_royals_landing:'reel_stop_1',
 };
 type Playing={src:AudioBufferSourceNode;gain:GainNode};
 type MusicKey='base'|'fs_roxy'|'fs_jade';
 const MUSIC_FILE:Record<MusicKey,string>={base:'hotlap/bgm_main.ogg',fs_roxy:'hotlap/bgm_fs_roxy.ogg',fs_jade:'hotlap/bgm_fs_jade.ogg'};
 // the balance the user approved in the listening page (2026-12-27): effects 7 dB over the music
 const MUSIC_GAIN=.62,SFX_BUS=1.4;
 let ctx:AudioContext|null=null,master:GainNode|null=null,sfxBus:GainNode|null=null,musicBus:GainNode|null=null;
 const buffers=new Map<string,Promise<AudioBuffer>>();
 const loops=new Map<CnSfxName,Playing>(),epochs=new Map<string,number>();
 const voices=new Set<Playing>();const scoped=new Set<Playing>();
 let speechMix = $state(1);
 let alive=true,rollup=false,duck=$state(1),duckSeconds=$state(.1),music:MusicKey|null=null,musicNode:Playing|null=null,musicEpoch=0;
 function engine(){
  if(!ctx){ctx=new AudioContext();master=ctx.createGain();master.gain.value=.72;
   const compressor=ctx.createDynamicsCompressor();compressor.threshold.value=-18;compressor.ratio.value=2;compressor.attack.value=.012;compressor.release.value=.18;
   sfxBus=ctx.createGain();musicBus=ctx.createGain();sfxBus.connect(master);musicBus.connect(master);master.connect(compressor).connect(ctx.destination);
   sfxBus.gain.value=SFX_BUS*stateSoundDerived.volumeSoundEffect();musicBus.gain.value=stateSoundDerived.volumeMusic()*duck*speechMix;
  }
  if(ctx.state==='suspended')void ctx.resume();return ctx;
 }
 async function buffer(file:string){const c=engine();if(!buffers.has(file))buffers.set(file,fetch(`${base}/assets/audio/${file}`).then(r=>{if(!r.ok)throw new Error(file);return r.arrayBuffer();}).then(b=>c.decodeAudioData(b)).catch(error=>{buffers.delete(file);throw error;}));return buffers.get(file)!;}
 function fade(node:Playing,seconds=.12){if(!ctx)return;const t=ctx.currentTime;node.gain.gain.cancelScheduledValues(t);node.gain.gain.setValueAtTime(Math.max(.0001,node.gain.gain.value),t);node.gain.gain.exponentialRampToValueAtTime(.0001,t+seconds);try{node.src.stop(t+seconds+.01);}catch{ /* already ended */ }}
 function make(b:AudioBuffer,bus:GainNode,gain:number,loop=false,rate=1,delay=0,pan=0,at?:number){const c=engine(),src=c.createBufferSource(),gn=c.createGain();src.buffer=b;src.loop=loop;src.playbackRate.value=rate;gn.gain.value=gain;if(pan&&c.createStereoPanner){const sp=c.createStereoPanner();sp.pan.value=Math.max(-1,Math.min(1,pan));src.connect(gn).connect(sp).connect(bus);}else src.connect(gn).connect(bus);const node={src,gain:gn};voices.add(node);src.onended=()=>{voices.delete(node);scoped.delete(node);src.disconnect();gn.disconnect();};src.start(at ?? c.currentTime+Math.max(0,delay));return node;}
 // wins, burnouts, nitro and the drivers' answers are cut off by the next spin
 const spinScoped=(n:string)=>/^(spin$|reel_stop_|scatter_|win_|coin_|act_|line_|nitro_|driver_win|burn_|full_burn|overheat|sticky_)/.test(n);
 async function playCnSfx(name:CnSfxName,gain=g(name),rate=1,delay=0,pan=0,bus?:GainNode,at?:number){const stamp=epochs.get('spin')??0;try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||(spinScoped(name)&&stamp!==(epochs.get('spin')??0)))return null;const n=make(b,bus??sfxBus!,gain,false,rate,delay,pan,at);if(spinScoped(name))scoped.add(n);return n;}catch(e){console.warn('HotLap sound unavailable',name,e);return null;}}
 async function playCnLoop(name:CnSfxName,gain=g(name),delay=0){if(loops.has(name))return;const stamp=(epochs.get(name)??0)+1;epochs.set(name,stamp);try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||epochs.get(name)!==stamp||loops.has(name))return;const n=make(b,sfxBus!,gain,true,1,delay);const at=ctx!.currentTime+Math.max(0,delay);n.gain.gain.setValueAtTime(.0001,at);n.gain.gain.exponentialRampToValueAtTime(Math.max(.0001,gain),at+.08);loops.set(name,n);}catch(e){console.warn('HotLap loop unavailable',name,e);}}
 function stopCnLoop(name:CnSfxName,seconds=.12){epochs.set(name,(epochs.get(name)??0)+1);const n=loops.get(name);if(n){loops.delete(name);fade(n,seconds);}}
 function endRollup(){if(!rollup)return;rollup=false;stopCnLoop('win_rollup_loop');void playCnSfx('win_rollup_end',.65);}
 function spin(){epochs.set('spin',(epochs.get('spin')??0)+1);for(const n of scoped)fade(n,.07);scoped.clear();endRollup();void playCnSfx('spin',g('spin'),stateBet.isTurbo?1.28:1);}
 const hostess=()=>context.stateGame.hostess==='jade'?'jade':'roxy';
 async function playBgm(which:MusicKey){
  if(music===which)return;music=which;const stamp=++musicEpoch;
  try{const b=await buffer(MUSIC_FILE[which]);if(!alive||stamp!==musicEpoch)return;
   if(musicNode)fade(musicNode,.45);const n=make(b,musicBus!,MUSIC_GAIN,true);musicClock.set(ctx!,ctx!.currentTime,b.duration,PULSE[which==='base'?'base':'freespin']);void startHall();n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(MUSIC_GAIN,ctx!.currentTime+.45);musicNode=n;
  }catch(e){console.warn('HotLap music unavailable',e);music=null;}
 }
 function stopBgm(){musicEpoch++;music=null;musicClock.clear();if(musicNode)fade(musicNode,.15);musicNode=null;}
 $effect(()=>{const vol=stateSoundDerived.volumeMusic()*duck*speechMix;const seconds=duckSeconds;if(ctx&&musicBus)musicBus.gain.setTargetAtTime(vol,ctx.currentTime,seconds);});
 $effect(()=>{const vol=SFX_BUS*stateSoundDerived.volumeSoundEffect();if(ctx&&sfxBus)sfxBus.gain.setTargetAtTime(vol,ctx.currentTime,.025);});
 // ---- under the flyover at night: rain, far traffic and a lamp tube as a quiet bed under the music, and now and
 // then something small from one side (a passing car, a drip, a ratchet, a chain, an air line, radio static).
 let hallNode:Playing|null=null,hallTimer:ReturnType<typeof setTimeout>|null=null,lastFar:string[]=[];
 async function startHall(){
  if(hallNode||!alive)return;
  try{const b=await buffer(CN_SFX_FILES.amb_bed);if(!alive||hallNode)return;const n=make(b,musicBus!,g('amb_bed'),true);n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(g('amb_bed'),ctx!.currentTime+2.5);hallNode=n;scheduleFar();}catch(e){console.warn('HotLap ambience unavailable',e);}
 }
 function scheduleFar(){
  if(hallTimer)clearTimeout(hallTimer);
  hallTimer=setTimeout(()=>{
   if(alive&&!document.hidden){
    const pool=(['amb_car','amb_drip','amb_tool','amb_chain','amb_steam','amb_radio_static'] as CnSfxName[]).filter(n=>!lastFar.includes(n));
    const pick=pool[Math.floor(Math.random()*pool.length)];lastFar=[pick,lastFar[0]];
    void playCnSfx(pick,g(pick),.96+Math.random()*.08,0,(Math.random()<.5?-1:1)*(.3+Math.random()*.5),musicBus!);
   }
   scheduleFar();
  },(12+Math.random()*16)*1000);
 }
 const actOf=(symbol:string):CnSfxName=>symbol==='W'?(hostess()==='jade'?'act_w_jade':'act_w_roxy'):({H1:'act_h1',H2:'act_h2',H3:'act_h3',H4:'act_h4',S:'act_s'} as Record<string,CnSfxName>)[symbol]??'act_low';
 // a pentatonic climb (E minor: E G A B D) for notes that rise cell by cell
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
 const heard: Record<HostessId, Partial<Record<ChatterPhase, ChatterLine>>> = { roxy: {}, jade: {} };
 let nextChatterAt = 0;
 let nextActionAt = 0;

 async function playDialogue(role: HostessId, use: PlayLine, delay = 0) {
  if (document.hidden || stateSoundDerived.volumeSoundEffect() === 0) return;
  // Repeated locks and casts must not restart a line mid-word, especially in turbo.
  const action = use === 'moon' || use === 'cast';
  if (action && (spoken || loadingSpeech || performance.now() < nextActionAt)) return;
  const epoch = ++speechEpoch;
  loadingSpeech = true;
  try {
   const audio = await buffer(`hotlap/voice_${use}_${role}.ogg`);
   if (!alive || epoch !== speechEpoch || document.hidden || stateSoundDerived.volumeSoundEffect() === 0) return;
   const ends = performance.now() + (delay + audio.duration) * 1000;
   nextChatterAt = Math.max(nextChatterAt, ends + 1850);
   if (action) nextActionAt = ends + 3500;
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
   console.warn('HotLap dialogue unavailable', error);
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

 // Snapshot the audio clock once, before either asynchronous buffer lookup.
 function contact(delay:number, pan:number, attack:[CnSfxName, number, number], tail:[CnSfxName, number, number]) {
  const at=engine().currentTime+Math.max(0,delay);
  for(const [name,gain,rate] of [attack,tail]) void playCnSfx(name,gain,rate,0,pan,undefined,at);
 }

 function bloom({cue,n,value,hostess:who,delay,reel,pace=1}:Extract<EmitterEventSound,{type:'soundBloom'}>){
  const pan = ((reel ?? 2)-2)*.17;
  const quick = pace < 1;
  const h=who??hostess(),d=delay??0;
  switch(cue){
   case 'moonLock':void playCnSfx('red_lock',g('red_lock'),1,d);void playDialogue(h,'moon');break;
   case 'moonRespin':void playCnSfx('red_respin',g('red_respin'),1,d);break;
   case 'ignition':
    contact(d,.25,['burn_clutch',quick ? .39 : .52,quick ? 1.28 : .97],
      ['burn_spread',.36,quick?1.65:1.13]);
    break;
   case 'vineGrow':void playCnSfx('burn_run',.58,quick?1.48:1.05,d,pan);break;
   case 'vineWild':{
    const pitch=up(n)**.5*(quick?1.15:1);
    contact(d,pan,['burn_bite',(quick ? .35 : .47)+(n===0 ? .09 : 0),pitch],
      ['burn_wild',quick ? .29 : .42,pitch]);
    break;
   }
   case 'vineSpread':void playCnSfx('burn_spread',g('burn_spread'),1,d);break;
   case 'stickyLock':void playCnSfx('sticky_lock',g('sticky_lock'),.98+Math.random()*.04,d);break;
   case 'potionFall':{
    const pitch=(quick?1.55:1.04)*(1+.04*((n??0)%3));
    if(n) void playCnSfx('nitro_throw',.4,pitch,d,.34);
    else contact(d,.34,['burn_clutch',quick ? .32 : .44,quick ? 1.48 : 1.2],
      ['nitro_throw',.54,pitch]);
    break;
   }
   case 'potionSplash':{
    const v=value??2;
    contact(d,pan,['nitro_crack',quick ? .32 : .44,(quick?1.13:1)+.025*(v-2)],
      [v>=5?'nitro_hit_5':v>=3?'nitro_hit_3':'nitro_hit_2',quick ? .45 : .62,quick?1.12:1]);
    break;
   }
   case 'potionStack':void playCnSfx('nitro_stack',g('nitro_stack'),up(n),d);break;
   case 'potionWin':void playCnSfx('nitro_win',g('nitro_win'),1,d);break;
   case 'fullBurn':void playCnSfx('full_burn',g('full_burn'),(value??2)>=3?1.06:1,d);break;
   case 'overheat':void playCnSfx('overheat',g('overheat'),.98+Math.random()*.04,d);break;
   case 'pick':uiFeedback++;void playCnSfx(h==='jade'?'pick_jade':'pick_roxy',.42,1,d);void playDialogue(h,'pick');break;
   case 'act':{
    const wind=CAST_RELEASE_MS*pace/1000;
    const rate=Math.max(h==='jade'?1.16:1,.28/wind);
    void playCnSfx('burn_charge',quick ? .24 : .35,rate,d+Math.max(0,wind-.28/rate),.24);
    void playCnSfx(h==='jade'?'act_jade':'act_roxy',.52,Math.min(1.5,1/pace),d);
    void playDialogue(h,'cast');break;
   }
   case 'featureDialogue':void playDialogue(h,'fg',d);break;
   case 'featureExitDialogue':void playDialogue(h,'fgexit',d);break;
   case 'spinChatter':chatter(h,'spin');break;
   case 'featureChatter':chatter(h,'inside');break;
   case 'entryReveal':void playCnSfx('transition',.36);void playDialogue(h,'opening',d);break;
   case 'hostessWin':void playCnSfx(h==='jade'?'driver_win_jade':'driver_win_roxy',g('driver_win_roxy')*.8,1,d);break;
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
  soundPressGeneral:clickCue,soundPressBet:()=>{uiFeedback++;},
  soundBetMode:()=>void playBgm('base'),
  soundMusic:({name})=>{if(name==='bgm_main')void playBgm('base');else if(name==='bgm_freespin')void playBgm(hostess()==='jade'?'fs_jade':'fs_roxy');},
  soundOnce:({name,delay})=>{
   if(name==='sfx_btn_spin'){spin();return;}
   const n=spriteMap[name];
   if(!n)return;
   const reel=/^sfx_reel_stop_([1-5])$/.exec(name);
   if(!reel){void playCnSfx(n,g(n),1,delay??0);return;}
   const index=Number(reel[1]);
   void playCnSfx(n,g(n),stateBet.isTurbo && index<5 ? 1.12 : 1,delay??0,(index-3)*.12);
  },
  soundLoop:({name,delay})=>{if(name==='sfx_bigwin_coinloop'&&!rollup){rollup=true;const d=delay??0;void playCnSfx('coin_shimmer',g('coin_shimmer'),1,d);void playCnLoop('win_rollup_loop',g('win_rollup_loop'),d);}},
  soundStop:({name})=>{if(name==='sfx_bigwin_coinloop')endRollup();else if(name==='sfx_anticipation')stopCnLoop('reel_tension');else if(name==='bgm_main'||name==='bgm_freespin')stopBgm();},
  soundFade:({name})=>{if(name==='sfx_anticipation')stopCnLoop('reel_tension');},
  soundScatterCounterIncrease:()=>context.stateGame.scatterCounter++,soundScatterCounterClear:()=>context.stateGame.scatterCounter=0,
  soundFreeGameBell:()=>void playCnSfx('fg_trigger'),soundBigWinBlast:()=>void playCnSfx('bigwin_hit'),
  soundWinTier:({tier,delay})=>{const names:Record<string,CnSfxName>={big:'win_big',superwin:'win_super',mega:'win_mega',epic:'win_epic',max:'win_max'};if(names[tier])void playCnSfx(names[tier],g(names[tier]),1,delay??0);},
  soundSymbolAct:({symbol,delay=0})=>{
   const n=actOf(symbol), speed=winTimeScale(), rate=accentRate(symbol,speed);
   const low=n==='act_low', seat=seatTime[symbol];
   void playCnSfx(n,low ? .46 : .61,rate,delay+accentDelay(symbol,speed,rate));
   // One landing for the lead symbol only. Suppress this extra accent on
   // silent replays and reduced motion. The spin epoch cancels a pending seat.
   if(seat && !matchMedia('(prefers-reduced-motion: reduce)').matches)
    void playCnSfx('burn_bite',low ? .17 : .23,low ? 1.42 : 1.16,delay+seat/speed);
  },
  soundBet:()=>{uiFeedback++;void playCnSfx('ui_chip',.75,.95+Math.random()*.1);},
  soundBuyConfirm:()=>{uiFeedback++;void playCnSfx('ui_buy');},
  soundReelTensionStart:()=>void playCnLoop('reel_tension'),soundReelTensionStop:()=>stopCnLoop('reel_tension'),
  soundMusicDuck:({on})=>{duckSeconds=on?.1:.2;duck=on?.3:1;},
  soundBloom:bloom,
  soundLineSprint:({seconds,endReel,soft})=>{
   // The existing pass-by has a baked left-to-right pan. Time its tail
   // to the finish gate and let the amount answer with one quiet click.
   if(!soft) void playCnSfx('burn_spread',.32,Math.min(1.6,.44/seconds),0,(endReel-4)*.1);
   void playCnSfx('line_draw',soft ? .20 : .43,1.72,seconds,(endReel-2)*.15);
  },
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
  for(const role of ['roxy','jade'] as const) {
   for(const line of ['opening','cast']) void buffer(`hotlap/voice_${line}_${role}.ogg`).catch(()=>{});
  }
  for(const f of Object.values(CN_SFX_FILES))void buffer(f).catch(()=>{});
  return()=>{alive=false;document.removeEventListener('click',nativeClick,true);for(const timer of pendingClicks)clearTimeout(timer);pendingClicks.clear();musicEpoch++;musicClock.clear();if(hallTimer)clearTimeout(hallTimer);hallNode=null;window.removeEventListener('pointerdown',unlock);for(const key of Object.keys(CN_SFX_FILES))epochs.set(key,(epochs.get(key)??0)+1);for(const n of voices){try{n.src.stop();}catch{}}void ctx?.close();ctx=null;};
 });
</script>
