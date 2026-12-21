<script lang="ts" module>
	import type { MusicName, SoundEffectName, SoundName } from '../game/sound';
	import { HOLD_AND_SPIN_MODE_KEY } from '../game/constants';
	import type { CountFoleyCue } from '../game/countFoley';

	// Audio v3 (design/build_fang_audio_v3.py): CC0 instrument recordings, OGA hits and Lumina renders; the Count's
	// cues are cape/wing foley stingers. Sources in design/source/fang_audio_v3/LICENSES.json.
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
		| { type: 'soundBuyConfirm' };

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
 import { musicClock, PULSE } from '../game/musicClock';
 const context=getContext();
 type CnSfxName = 'btn' | 'spin' | 'reel_stop_1' | 'reel_stop_2' | 'reel_stop_3' | 'reel_stop_4' | 'reel_stop_5' | 'scatter_1' | 'scatter_2' | 'scatter_3' | 'scatter_4' | 'scatter_5' | 'win_small' | 'win_medium' | 'line_draw' | 'cat_land' | 'scarab_rise' | 'scarab_press' | 'scarab_tick' | 'scarab_stop' | 'scarab_fly' | 'scarab_sink' | 'sun_tick' | 'sun_count' | 'sun_stop' | 'coin_land' | 'bandage_pop' | 'scarab_mult_1' | 'scarab_mult_2' | 'scarab_mult_3' | 'sun_win_1' | 'sun_win_2' | 'sun_win_3' | 'sun_win_4' | 'bigwin_hit' | 'win_big' | 'win_super' | 'win_mega' | 'win_epic' | 'win_max' | 'win_panel' | 'win_cap' | 'fg_trigger' | 'fg_intro' | 'coin_reset' | 'hs_tally' | 'win_rollup_end' | 'scarab_button_idle' | 'reel_tension' | 'sun_wait_loop' | 'sun_score_loop' | 'win_rollup_loop' | 'cat_wave' | 'cat_laugh' | 'cat_cheer' | 'cat_disappoint' | 'voice_sun_start' | 'voice_levelup_1' | 'voice_levelup_2' | 'voice_levelup_3' | 'bandage_sweep' | 'tomb_rumble' | 'sun_show' | 'sun_start' | 'sun_levelup' | 'coin_shimmer' | 'act_h1' | 'act_h2' | 'act_h3' | 'act_h4' | 'act_w' | 'act_s' | 'act_low' | 'count_hiss' | 'count_cape' | 'count_bats' | 'count_tremble' | 'count_clap_1' | 'count_clap_2' | 'count_knock' | 'count_slap' | 'count_step_1' | 'count_step_2' | 'count_stomp' | 'count_tap' | 'count_clink' | 'count_rub' | 'amb_bed' | 'amb_owl' | 'amb_wolf' | 'amb_thunder' | 'amb_raven' | 'amb_steps' | 'amb_door' | 'amb_creak' | 'amb_heart' | 'amb_ghost' | 'bg_bat' | 'line_bats' | 'ui_chip' | 'ui_buy';
 const CN_SFX_FILES: Record<CnSfxName, string> = {
		btn: 'fang3/btn.ogg',
		spin: 'fang3/spin.ogg',
		reel_stop_1: 'fang3/reel_stop_1.ogg',
		reel_stop_2: 'fang3/reel_stop_2.ogg',
		reel_stop_3: 'fang3/reel_stop_3.ogg',
		reel_stop_4: 'fang3/reel_stop_4.ogg',
		reel_stop_5: 'fang3/reel_stop_5.ogg',
		scatter_1: 'fang3/scatter_1.ogg',
		scatter_2: 'fang3/scatter_2.ogg',
		scatter_3: 'fang3/scatter_3.ogg',
		scatter_4: 'fang3/scatter_4.ogg',
		scatter_5: 'fang3/scatter_5.ogg',
		win_small: 'fang3/win_small.ogg',
		win_medium: 'fang3/win_medium.ogg',
		line_draw: 'fang3/line_draw.ogg',
		cat_land: 'fang3/cat_land.ogg',
		scarab_rise: 'fang3/scarab_rise.ogg',
		scarab_press: 'fang3/scarab_press.ogg',
		scarab_tick: 'fang3/scarab_tick.ogg',
		scarab_stop: 'fang3/scarab_stop.ogg',
		scarab_fly: 'fang3/scarab_fly.ogg',
		scarab_sink: 'fang3/scarab_sink.ogg',
		sun_tick: 'fang3/sun_tick.ogg',
		sun_count: 'fang3/sun_count.ogg',
		sun_stop: 'fang3/sun_stop.ogg',
		coin_land: 'fang3/coin_land.ogg',
		bandage_pop: 'fang3/bandage_pop.ogg',
		scarab_mult_1: 'fang3/scarab_mult_1.ogg',
		scarab_mult_2: 'fang3/scarab_mult_2.ogg',
		scarab_mult_3: 'fang3/scarab_mult_3.ogg',
		sun_win_1: 'fang3/sun_win_1.ogg',
		sun_win_2: 'fang3/sun_win_2.ogg',
		sun_win_3: 'fang3/sun_win_3.ogg',
		sun_win_4: 'fang3/sun_win_4.ogg',
		bigwin_hit: 'fang3/bigwin_hit.ogg',
		win_big: 'fang3/win_big.ogg',
		win_super: 'fang3/win_super.ogg',
		win_mega: 'fang3/win_mega.ogg',
		win_epic: 'fang3/win_epic.ogg',
		win_max: 'fang3/win_max.ogg',
		win_panel: 'fang3/win_panel.ogg',
		win_cap: 'fang3/win_cap.ogg',
		fg_trigger: 'fang3/fg_trigger.ogg',
		fg_intro: 'fang3/fg_intro.ogg',
		coin_reset: 'fang3/coin_reset.ogg',
		hs_tally: 'fang3/hs_tally.ogg',
		win_rollup_end: 'fang3/win_rollup_end.ogg',
		scarab_button_idle: 'fang3/scarab_button_idle.ogg',
		reel_tension: 'fang3/reel_tension.ogg',
		sun_wait_loop: 'fang3/sun_wait_loop.ogg',
		sun_score_loop: 'fang3/sun_score_loop.ogg',
		win_rollup_loop: 'fang3/win_rollup_loop.ogg',
		cat_wave: 'fang3/cat_wave.ogg',
		cat_laugh: 'fang3/cat_laugh.ogg',
		cat_cheer: 'fang3/cat_cheer.ogg',
		cat_disappoint: 'fang3/cat_disappoint.ogg',
		voice_sun_start: 'fang3/voice_sun_start.ogg',
		voice_levelup_1: 'fang3/voice_levelup_1.ogg',
		voice_levelup_2: 'fang3/voice_levelup_2.ogg',
		voice_levelup_3: 'fang3/voice_levelup_3.ogg',
		bandage_sweep: 'fang3/bandage_sweep.ogg',
		tomb_rumble: 'fang3/tomb_rumble.ogg',
		sun_show: 'fang3/sun_show.ogg',
		sun_start: 'fang3/sun_start.ogg',
		sun_levelup: 'fang3/sun_levelup.ogg',
		coin_shimmer: 'fang3/coin_shimmer.ogg',
		act_h1: 'fang3/act_h1.ogg',
		act_h2: 'fang3/act_h2.ogg',
		act_h3: 'fang3/act_h3.ogg',
		act_h4: 'fang3/act_h4.ogg',
		act_w: 'fang3/act_w.ogg',
		act_s: 'fang3/act_s.ogg',
		act_low: 'fang3/act_low.ogg',
		count_hiss: 'fang3/count_hiss.ogg',
		count_cape: 'fang3/count_cape.ogg',
		count_bats: 'fang3/count_bats.ogg',
		count_tremble: 'fang3/count_tremble.ogg',
		count_clap_1: 'fang3/count_clap_1.ogg',
		count_clap_2: 'fang3/count_clap_2.ogg',
		count_knock: 'fang3/count_knock.ogg',
		count_slap: 'fang3/count_slap.ogg',
		count_step_1: 'fang3/count_step_1.ogg',
		count_step_2: 'fang3/count_step_2.ogg',
		count_stomp: 'fang3/count_stomp.ogg',
		count_tap: 'fang3/count_tap.ogg',
		count_clink: 'fang3/count_clink.ogg',
		count_rub: 'fang3/count_rub.ogg',
		amb_bed: 'fang3/amb_bed.ogg',
		amb_owl: 'fang3/amb_owl.ogg',
		amb_wolf: 'fang3/amb_wolf.ogg',
		amb_thunder: 'fang3/amb_thunder.ogg',
		amb_raven: 'fang3/amb_raven.ogg',
		amb_steps: 'fang3/amb_steps.ogg',
		amb_door: 'fang3/amb_door.ogg',
		amb_creak: 'fang3/amb_creak.ogg',
		amb_heart: 'fang3/amb_heart.ogg',
		amb_ghost: 'fang3/amb_ghost.ogg',
		bg_bat: 'fang3/bg_bat.ogg',
		line_bats: 'fang3/line_bats.ogg',
		ui_chip: 'fang3/ui_chip.ogg',
		ui_buy: 'fang3/ui_buy.ogg',
 };
 const spriteMap: Partial<Record<SoundEffectName,CnSfxName>> = {
  sfx_btn_general:'btn',sfx_btn_spin:'spin',sfx_line_bats:'line_bats',
  sfx_reel_stop_1:'reel_stop_1',sfx_reel_stop_2:'reel_stop_2',sfx_reel_stop_3:'reel_stop_3',sfx_reel_stop_4:'reel_stop_4',sfx_reel_stop_5:'reel_stop_5',
  sfx_scatter_stop_1:'scatter_1',sfx_scatter_stop_2:'scatter_2',sfx_scatter_stop_3:'scatter_3',sfx_scatter_stop_4:'scatter_4',sfx_scatter_stop_5:'scatter_5',
  sfx_multiplier_landing:'cat_land',sfx_winlevel_small:'win_small',sfx_scatter_win:'win_small',sfx_scatter_win_v2:'win_medium',sfx_superfreespin:'win_medium',
  sfx_youwon_panel:'win_panel',sfx_winlevel_end:'win_cap',jng_intro_fs:'fg_intro',
  sfx_wild_explode:'coin_land',sfx_multiplier_update:'coin_reset',sfx_anticipation_start:'btn',sfx_symbols_landing:'coin_land',sfx_royals_landing:'reel_stop_1',
 };
 type Playing={src:AudioBufferSourceNode;gain:GainNode};
 let ctx:AudioContext|null=null,master:GainNode|null=null,sfxBus:GainNode|null=null,musicBus:GainNode|null=null;
 const buffers=new Map<string,Promise<AudioBuffer>>();
 const loops=new Map<CnSfxName,Playing>(),epochs=new Map<string,number>();
 const voices=new Set<Playing>();const scoped=new Set<Playing>();
 let alive=true,rollup=false,duck=$state(1),duckSeconds=$state(.1),music:'base'|'freespin'|'hold'|null=null,musicNode:Playing|null=null,musicEpoch=0;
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
 function make(b:AudioBuffer,bus:GainNode,gain:number,loop=false,rate=1,delay=0,pan=0){const c=engine(),src=c.createBufferSource(),g=c.createGain();src.buffer=b;src.loop=loop;src.playbackRate.value=rate;g.gain.value=gain;if(pan&&c.createStereoPanner){const sp=c.createStereoPanner();sp.pan.value=Math.max(-1,Math.min(1,pan));src.connect(g).connect(sp).connect(bus);}else src.connect(g).connect(bus);const node={src,gain:g};voices.add(node);src.onended=()=>{voices.delete(node);scoped.delete(node);src.disconnect();g.disconnect();};src.start(c.currentTime+Math.max(0,delay));return node;}
 const spinScoped=(n:string)=>/^(win_|coin_|scarab_mult|cat_laugh|hs_tally|act_|line_draw)/.test(n);
 async function playCnSfx(name:CnSfxName,gain=1,rate=1,delay=0,pan=0,bus?:GainNode){const stamp=epochs.get('spin')??0;try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||(spinScoped(name)&&stamp!==(epochs.get('spin')??0)))return null;const n=make(b,bus??sfxBus!,gain,false,rate,delay,pan);if(spinScoped(name))scoped.add(n);return n;}catch(e){console.warn('Fang sound unavailable',name,e);return null;}}
 async function playCnLoop(name:CnSfxName,gain=1,delay=0){if(loops.has(name))return;const stamp=(epochs.get(name)??0)+1;epochs.set(name,stamp);try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||epochs.get(name)!==stamp||loops.has(name))return;const n=make(b,sfxBus!,gain,true,1,delay);const at=ctx!.currentTime+Math.max(0,delay);n.gain.gain.setValueAtTime(.0001,at);n.gain.gain.exponentialRampToValueAtTime(Math.max(.0001,gain),at+.08);loops.set(name,n);}catch(e){console.warn('Fang loop unavailable',name,e);}}
 function stopCnLoop(name:CnSfxName,seconds=.12){epochs.set(name,(epochs.get(name)??0)+1);const n=loops.get(name);if(n){loops.delete(name);fade(n,seconds);}}
 function endRollup(){if(!rollup)return;rollup=false;stopCnLoop('win_rollup_loop');void playCnSfx('win_rollup_end',.65);}
 function spin(){epochs.set('spin',(epochs.get('spin')??0)+1);for(const n of scoped)fade(n,.07);scoped.clear();endRollup();void playCnSfx('spin',.85);}
 async function playBgm(which:'base'|'freespin'|'hold'){
  if(music===which)return;music=which;const stamp=++musicEpoch;
  try{const b=await buffer(`fang3/${which==='hold'?'bgm_hold':which==='base'?'bgm_main':'bgm_freespin'}.ogg`);if(!alive||stamp!==musicEpoch)return;
   if(musicNode)fade(musicNode,.45);const n=make(b,musicBus!,1,true);musicClock.set(ctx!,ctx!.currentTime,b.duration,PULSE[which]);void startHall();n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(1,ctx!.currentTime+.45);musicNode=n;
  }catch(e){console.warn('Fang music unavailable',e);music=null;}
 }
 function stopBgm(){musicEpoch++;music=null;musicClock.clear();if(musicNode)fade(musicNode,.15);musicNode=null;}
 $effect(()=>{const vol=stateSoundDerived.volumeMusic()*duck;const seconds=duckSeconds;if(ctx&&musicBus)musicBus.gain.setTargetAtTime(vol,ctx.currentTime,seconds);});
 $effect(()=>{const vol=stateSoundDerived.volumeSoundEffect();if(ctx&&sfxBus)sfxBus.gain.setTargetAtTime(vol,ctx.currentTime,.025);});
 // ---- the hall (2026-11-29): rain on the windows and the hearth as a quiet bed under the music, and now and then
 // something far off (an owl, a wolf, thunder), from one side. Never while the tab is hidden.
 let hallNode:Playing|null=null,hallTimer:ReturnType<typeof setTimeout>|null=null,lastFar:string[]=[];
 const FAR_GAIN:Partial<Record<CnSfxName,number>>={amb_thunder:.45,amb_steps:.55,amb_door:.4,amb_heart:.42,amb_ghost:.4};
 async function startHall(){
  if(hallNode||!alive)return;
  try{const b=await buffer(CN_SFX_FILES.amb_bed);if(!alive||hallNode)return;const n=make(b,musicBus!,.4,true);n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(.4,ctx!.currentTime+2.5);hallNode=n;scheduleFar();}catch(e){console.warn('Fang hall unavailable',e);}
 }
 function scheduleFar(){
  if(hallTimer)clearTimeout(hallTimer);
  hallTimer=setTimeout(()=>{
   if(alive&&!document.hidden){
    // 2026-12-19 (user: scarier background): more of the castle - a raven, steps on the floor above, a door far off,
    // a beam creaking, a heartbeat, a ghost's breath - and more often (12-28 s, was 22-48). Never the same as either
    // of the last two.
    const pool=(['amb_owl','amb_wolf','amb_thunder','amb_raven','amb_steps','amb_steps','amb_door','amb_creak','amb_creak','amb_heart','amb_ghost','amb_ghost'] as CnSfxName[]).filter(n=>!lastFar.includes(n));
    const pick=pool[Math.floor(Math.random()*pool.length)];lastFar=[pick,lastFar[0]];
    void playCnSfx(pick,FAR_GAIN[pick]??.38,.96+Math.random()*.08,0,(Math.random()<.5?-1:1)*(.3+Math.random()*.5),musicBus!);
   }
   scheduleFar();
  },(12+Math.random()*16)*1000);
 }
 const ACT:Record<string,CnSfxName>={H1:'act_h1',H2:'act_h2',H3:'act_h3',H4:'act_h4',W:'act_w',S:'act_s',L1:'act_low',L2:'act_low',L3:'act_low',L4:'act_low',L5:'act_low'};
 // 2026-12-12: the Count's foley. Repeated hits alternate two takes (clap, step) and every hit is detuned a little, so a
 // run of claps or knocks is not one sample fired five times; the steeple's second tap goes up a minor third.
 // Hits still waiting to sound are called off when his move is cut (soundCountCancel); ringing ones are left alone.
 const COUNT:Record<CountFoleyCue|'bats',{take:CnSfxName[];gain:number}>={hiss:{take:['count_hiss'],gain:.7},cape:{take:['count_cape'],gain:.7},bats:{take:['count_bats'],gain:.6},tremble:{take:['count_tremble'],gain:.7},
  clap:{take:['count_clap_1','count_clap_2'],gain:.62},knock:{take:['count_knock'],gain:.6},slap:{take:['count_slap'],gain:.58},step:{take:['count_step_1','count_step_2'],gain:.5},
  stomp:{take:['count_stomp'],gain:.62},tap:{take:['count_tap'],gain:.42},clink:{take:['count_clink'],gain:.55},rub:{take:['count_rub'],gain:.42}};
 const countPending=new Map<Playing,number>();
 async function playCount(cue:CountFoleyCue|'bats',delay=0,n=0){const c=COUNT[cue];if(!c)return;const name=c.take[n%c.take.length];
  const rate=(cue==='tap'?2**((n%2)*3/12):1)*(.97+Math.random()*.06);const at=(ctx?.currentTime??0)+delay;
  const node=await playCnSfx(name,c.gain*(.92+Math.random()*.08),rate,delay,cue==='step'||cue==='stomp'?(n%2?.12:-.12):0);if(node){countPending.set(node,at);node.src.addEventListener('ended',()=>countPending.delete(node));}}
 function cancelCount(){if(!ctx)return;const now=ctx.currentTime;for(const [node,at] of countPending)if(at>now+.01){try{node.src.stop();}catch{ /* not started */ }countPending.delete(node);}}
 let lastScarabTick=0,lastSunTick=0;
 const voiceMap:Record<MascotVoice,CnSfxName>={roar:'cat_cheer',effort:'cat_wave',wave:'cat_wave',cheer:'cat_cheer',laugh:'cat_laugh',disappoint:'cat_disappoint',land:'cat_land'};
 context.eventEmitter.subscribeOnMount({
  soundPressGeneral:()=>void playCnSfx('btn',.5),soundPressBet:spin,
  soundBetMode:({betModeKey})=>void playBgm(betModeKey==='HOLDANDSPIN'?'hold':'base'),
  soundMusic:({name})=>{if(name==='bgm_main')void playBgm(stateBet.activeBetModeKey==='HOLDANDSPIN'?'hold':'base');else if(name==='bgm_freespin')void playBgm('freespin');},
  soundOnce:({name,delay})=>{if(name==='sfx_btn_spin'){spin();return;}const n=spriteMap[name];if(n)void playCnSfx(n,1,1,delay??0);},
  soundLoop:({name,delay})=>{if(name==='sfx_bigwin_coinloop'&&!rollup){rollup=true;const d=delay??0;void playCnSfx('coin_shimmer',.4,1,d);void playCnLoop('win_rollup_loop',.55,d);}},
  soundStop:({name})=>{if(name==='sfx_bigwin_coinloop')endRollup();else if(name==='sfx_anticipation')stopCnLoop('reel_tension');else if(name==='bgm_main'||name==='bgm_freespin')stopBgm();},
  soundFade:({name})=>{if(name==='sfx_anticipation')stopCnLoop('reel_tension');},
  soundScatterCounterIncrease:()=>context.stateGame.scatterCounter++,soundScatterCounterClear:()=>context.stateGame.scatterCounter=0,
  soundFreeGameBell:()=>void playCnSfx('fg_trigger'),soundBigWinBlast:()=>void playCnSfx('bigwin_hit',.9),
  soundWinTier:({tier,delay})=>{const names:Record<string,CnSfxName>={big:'win_big',superwin:'win_super',mega:'win_mega',epic:'win_epic',max:'win_max'};if(names[tier])void playCnSfx(names[tier],.8,1,delay??0);},
  soundMascotVoice:({name,delay})=>void playCnSfx(voiceMap[name],.65,1,delay??0),
  soundSymbolAct:({symbol,delay})=>{const n=ACT[symbol];if(n)void playCnSfx(n,n==='act_low'?.45:.62,1,delay??0);},
  soundCount:({cue,delay,n})=>void playCount(cue,delay??0,n??0),soundCountCancel:cancelCount,
  soundAmbience:({pan})=>{if(!document.hidden)void playCnSfx('bg_bat',.4,.9+Math.random()*.2,0,pan??0,musicBus!);},
  soundBet:()=>void playCnSfx('ui_chip',.55,.95+Math.random()*.1),
  soundBuyConfirm:()=>void playCnSfx('ui_buy',.8),
  soundHold:({cue})=>void playCnSfx(cue==='land'?'coin_land':cue==='reset'?'coin_reset':'hs_tally',.7),
  soundReelTensionStart:()=>void playCnLoop('reel_tension',.48),soundReelTensionStop:()=>stopCnLoop('reel_tension'),
  soundMusicDuck:({on})=>{duckSeconds=on?.1:.2;duck=on?.3:1;},
  soundWheel:({cue,level,n})=>{
   const now=performance.now();if(cue==='scarabTick'){if(now-lastScarabTick<25)return;lastScarabTick=now;}if(cue==='sunTick'){if(now-lastSunTick<25)return;lastSunTick=now;}
   switch(cue){
    case 'scarabWait':void playCnLoop('scarab_button_idle',.35);break;
    case 'scarabWaitStop':stopCnLoop('scarab_button_idle',.08);break;
    case 'sunWait':void playCnLoop('sun_wait_loop',.6);break;
    case 'sunWaitStop':stopCnLoop('sun_wait_loop',.15);break;
    case 'sunScore':void playCnLoop('sun_score_loop',.5);break;
    case 'sunScoreStop':stopCnLoop('sun_score_loop');break;
    case 'scarabRise':void playCnSfx('scarab_rise',.9);break;
    case 'scarabPress':void playCnSfx('scarab_press',.75);break;
    case 'scarabTick':void playCnSfx('scarab_tick',.27);break;
    case 'scarabStop':void playCnSfx('scarab_stop',.8);break;
    case 'scarabFly':void playCnSfx('scarab_fly',.5);break;
    case 'scarabSink':void playCnSfx('scarab_sink',.4);break;
    case 'scarabMult':void playCnSfx(`scarab_mult_${Math.min(3,Math.max(1,level??1))}` as CnSfxName,.8);break;
    case 'sunShow':void playCnSfx('sun_show',.95);void playCnSfx('voice_sun_start',.5);break;
    case 'sunCount':void playCnSfx('sun_count',.55,1+.0625*Math.max(0,5-(n??5)));break;
    case 'sunStart':void playCnSfx('sun_start',.75);break;
    case 'sunTick':void playCnSfx('sun_tick',.24);break;
    case 'sunStop':void playCnSfx('sun_stop',.85);break;
    case 'sunLevelUp':void playCnSfx('sun_levelup',.8,2**(Math.min(3,Math.max(1,(level??2)-1))*2/12));void playCnSfx(`voice_levelup_${Math.min(3,Math.max(1,(level??2)-1))}` as CnSfxName,.6);break;
    case 'sunWin':void playCnSfx(`sun_win_${Math.min(4,Math.max(1,level??1))}` as CnSfxName,.85);break;
    case 'bandageSweep':void playCnSfx('bandage_sweep',.85);break;
    case 'lineDraw':{
     const note=Math.max(0,Math.min(4,n??0));
     void playCnSfx('line_draw',level?.63:.46,2**([0,3,7,9,12][note]/12),0,(note-2)*.15);
     break;
    }
   }
  },
 });
 onMount(()=>{
  alive=true;engine();const unlock=()=>{void ctx?.resume();};window.addEventListener('pointerdown',unlock,{once:true});
  for(const f of Object.values(CN_SFX_FILES))void buffer(f).catch(()=>{});
  void playBgm(stateBet.activeBetModeKey==='HOLDANDSPIN'?'hold':'base');
  return()=>{alive=false;musicEpoch++;musicClock.clear();if(hallTimer)clearTimeout(hallTimer);hallNode=null;window.removeEventListener('pointerdown',unlock);for(const key of Object.keys(CN_SFX_FILES))epochs.set(key,(epochs.get(key)??0)+1);for(const n of voices){try{n.src.stop();}catch{}}void ctx?.close();ctx=null;};
 });
</script>
