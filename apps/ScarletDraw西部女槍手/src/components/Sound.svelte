<script lang="ts" module>
	import type { MusicName, SoundEffectName, SoundName } from '../game/sound';
	import { HOLD_AND_SPIN_MODE_KEY } from '../game/constants';
	import type { CountFoleyCue } from '../game/countFoley';

	// Audio (2027-01-02, design/scarlet/build_west_audio.py and build_west_voices.py): CC0 recordings, Lumina renders,
	// plucked-string guitars and a whistle, E minor. Sources in design/source/west_audio/LICENSES.json. MascotVoice /
	// WheelCue / soundCount stay only as types for the old Fang components still in the tree; nothing mounted sends them.
	export type MascotVoice = 'roar' | 'effort' | 'wave' | 'cheer' | 'laugh' | 'disappoint' | 'land';

	// `at` (2027-01-02): the performance.now() moment the sound has to be HEARD; it is started early by what the speakers
	// take. For a cue with a pick-up (LEAD) that is the moment of its hit, not of its first note.
	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName; at?: number }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean; delay?: number; at?: number }
		| { type: 'soundLoop'; name: SoundEffectName; delay?: number; at?: number }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell'; at?: number }
		| { type: 'soundBigWinBlast'; at?: number }
		| { type: 'soundWinTier'; tier: string; delay?: number; at?: number }
		| { type: 'soundWinRiser'; at: number }
		| { type: 'soundWinCut' } // the count is skipped: what was on its way to the next tier falls silent
		| { type: 'soundMascotVoice'; name: MascotVoice; delay?: number }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		| { type: 'soundWheel'; cue: WheelCue; level?: number; n?: number; at?: number }
		| { type: 'soundMusicDuck'; on: boolean }
		| { type: 'soundHold'; cue: 'land' | 'reset' | 'tally' }
		// 2026-11-29 (design/build_fang_audio_v3.py extra_cues): the symbol acts, the Count's own moves, the hall
		| { type: 'soundSymbolAct'; symbol: string; delay?: number; at?: number }
		| { type: 'soundCount'; cue: CountFoleyCue | 'bats'; delay?: number; n?: number }
		// 2026-12-12: the hits of a move that was cut before they sounded (Mascot.play)
		| { type: 'soundCountCancel' }
		| { type: 'soundAmbience'; cue: 'bat'; pan?: number }
		| { type: 'soundBet' }
		| { type: 'soundBuyConfirm' }
		// 2026-12-20 Scarlet Draw: the board's own moves (respin, posters, collect, cylinder) and the hostesses
		| { type: 'soundBloom'; cue: BloomCue; n?: number; value?: number; hostess?: 'scarlett' | 'delilah'; delay?: number; at?: number };
	export type BloomCue =
		| 'moonLock' | 'moonRespin'
		| 'posterNail' | 'heroineLand' | 'shot' | 'plateShot' | 'posterCatch' | 'tallyMultiply' | 'tallyTotal'
		| 'wildLand' | 'posterLand' // a Wild or a poster coming down with its reel
		| 'lineHit' | 'countEnd' // the last cell of a win line; a count reaching its figure
		| 'bulletLoad' | 'cylinderUp' | 'cylinderThrow' | 'coinIn' | 'secondShot'
		| 'gunUp' | 'holster' | 'blow' // her own gun: the big-win salute, back in the leather, smoke off the barrel
		| 'storm' // the dust wall of every change of scene
		| 'pick' | 'act' | 'featureDialogue' | 'featureExitDialogue' | 'spinChatter' | 'featureChatter' | 'entrySteps' | 'entryReveal' | 'hostessWin'
		| 'teaseRun' | 'winBuild' | 'standoff' // drums that run up to a moment: a last reel (n beats), a big win's plaque, her first bullet
		| 'teaseDialogue' | 'niceDialogue' | 'bigDialogue'; // she says something about the last reel / a good line / a big win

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
 import { ctxTimeAt, followOutput, outputLagMs } from '../game/audioClock';
 import { hush, speak } from '../game/speech';
 import { chordAt, climb as chordClimb, toChord } from '../game/harmony';
 import { bloomBoard } from '../game/bloomBoard.svelte';
 const context=getContext();
 const props: { gameVisible: boolean } = $props();
 const CUES = ['btn','ui_chip','ui_buy','spin','reel_stop_1','reel_stop_2','reel_stop_3','reel_stop_4','reel_stop_5',
  'scatter_1','scatter_2','scatter_3','scatter_4','scatter_5','reel_tension','reel_hold','reel_respin','line_draw','line_bullet','wild_land','poster_land',
  'win_small','win_medium','win_rollup_loop','win_rollup_loop_126','win_rollup_loop_108','win_rollup_end','coin_shimmer','bigwin_hit',
  'win_riser','win_riser_126','win_riser_108','win_build','win_build_126','win_build_108','tease_run','standoff','win_big','win_big_126','win_big_108','win_super','win_super_126','win_super_108',
  'win_mega','win_mega_126','win_mega_108','win_epic','win_epic_126','win_epic_108','win_max','win_max_126','win_max_108','win_panel','win_cap',
  'fg_trigger','fg_intro_126','fg_intro_108','storm','doors','poster_nail_1','poster_nail_2','poster_nail_3','heroine_land',
  'shot_scarlett_1','shot_scarlett_2','shot_scarlett_3','shot_delilah_1','shot_delilah_2','shot_delilah_3','second_shot','gun_up','holster','blow',
  'poster_catch','coin_in','cylinder_throw','tally_multiply','tally_total','bullet_load','cylinder_up_2','cylinder_up_3','cylinder_up_5','cylinder_up_10',
  'pick_scarlett','pick_delilah','act_scarlett','act_delilah','hostess_win_scarlett','hostess_win_delilah',
  'voice_pick_scarlett','voice_pick_delilah','voice_cast_scarlett','voice_cast_delilah',
  'voice_moon_scarlett','voice_moon_delilah','voice_fg_scarlett','voice_fg_delilah',
  'voice_opening_scarlett','voice_opening_delilah','voice_fgexit_scarlett','voice_fgexit_delilah',
  'voice_idle1_scarlett','voice_idle2_scarlett','voice_idle3_scarlett',
  'voice_spin1_scarlett','voice_spin2_scarlett','voice_spin3_scarlett',
  'voice_inside1_scarlett','voice_inside2_scarlett','voice_inside3_scarlett','voice_inside4_scarlett',
  'voice_idle1_delilah','voice_idle2_delilah','voice_idle3_delilah',
  'voice_spin1_delilah','voice_spin2_delilah','voice_spin3_delilah',
  'voice_inside1_delilah','voice_inside2_delilah','voice_inside3_delilah','voice_inside4_delilah',
  'voice_idle4_scarlett','voice_spin4_scarlett','voice_idle4_delilah','voice_spin4_delilah',
  'voice_tease1_scarlett','voice_tease2_scarlett','voice_nice1_scarlett','voice_nice2_scarlett','voice_nice3_scarlett',
  'voice_big1_scarlett','voice_big2_scarlett','voice_level1_scarlett','voice_level2_scarlett',
  'voice_tease1_delilah','voice_tease2_delilah','voice_nice1_delilah','voice_nice2_delilah','voice_nice3_delilah',
  'voice_big1_delilah','voice_big2_delilah','voice_level1_delilah','voice_level2_delilah',
  'act_h1','act_h2','act_h3','act_h4','act_w_scarlett','act_w_delilah','act_s','act_low',
  'amb_bed','amb_horse','amb_sign','amb_raven','amb_bell','amb_steps','amb_gust','amb_owl'] as const;
 type CnSfxName = (typeof CUES)[number];
 const CN_SFX_FILES = Object.fromEntries(CUES.map(c=>[c,`west/${c}.ogg`])) as Record<CnSfxName,string>;
 const GAIN:Partial<Record<CnSfxName,number>>={reel_tension:.5,line_bullet:.5,win_rollup_loop:.5,coin_shimmer:.6,storm:.8,doors:.6,
  shot_scarlett_1:.68,shot_scarlett_2:.68,shot_scarlett_3:.68,shot_delilah_1:.68,shot_delilah_2:.68,shot_delilah_3:.68,second_shot:.84,
  poster_catch:.55,coin_in:.62,cylinder_throw:.8,bullet_load:.6,wild_land:.66,poster_land:.5,poster_nail_1:.9,heroine_land:.95,reel_hold:.92,tally_multiply:.9,fg_trigger:1,fg_intro_126:.95,fg_intro_108:.95,cylinder_up_2:.92,scatter_1:.84,scatter_2:.9,scatter_3:.96,scatter_4:1,scatter_5:1,reel_stop_1:.62,reel_stop_2:.64,reel_stop_3:.66,reel_stop_4:.7,reel_stop_5:.92,
  win_rollup_loop_126:.5,win_rollup_loop_108:.5,win_riser:.6,win_riser_126:.6,win_riser_108:.6,win_build:.62,win_build_126:.62,win_build_108:.62,tease_run:.58,standoff:.78,gun_up:.5,holster:.5,blow:.5,
  amb_horse:.4,amb_sign:.38,amb_raven:.36,amb_bell:.4,amb_steps:.4,amb_gust:.42,amb_owl:.4,amb_bed:.48};
 const g=(n:CnSfxName)=>GAIN[n]??.8;
 const spriteMap: Partial<Record<SoundEffectName,CnSfxName>> = {
  sfx_btn_general:'btn',sfx_btn_spin:'spin',sfx_line_bats:'line_bullet',
  sfx_reel_stop_1:'reel_stop_1',sfx_reel_stop_2:'reel_stop_2',sfx_reel_stop_3:'reel_stop_3',sfx_reel_stop_4:'reel_stop_4',sfx_reel_stop_5:'reel_stop_5',
  sfx_scatter_stop_1:'scatter_1',sfx_scatter_stop_2:'scatter_2',sfx_scatter_stop_3:'scatter_3',sfx_scatter_stop_4:'scatter_4',sfx_scatter_stop_5:'scatter_5',
  sfx_winlevel_small:'win_small',sfx_scatter_win:'win_small',sfx_scatter_win_v2:'win_medium',sfx_superfreespin:'win_medium',
  sfx_youwon_panel:'win_panel',sfx_winlevel_end:'win_cap',sfx_royals_landing:'reel_stop_1',
 };
 type Playing={src:AudioBufferSourceNode;gain:GainNode};
 type MusicKey='base'|'fs_scarlett'|'fs_delilah';
 const MUSIC_FILE:Record<MusicKey,string>={base:'west/bgm_main.ogg',fs_scarlett:'west/bgm_fs_scarlett.ogg',fs_delilah:'west/bgm_fs_delilah.ogg'};
 const DRIVE_FILE:Record<MusicKey,string>={base:'west/bgm_main_drive.ogg',fs_scarlett:'west/bgm_fs_scarlett_drive.ogg',fs_delilah:'west/bgm_fs_delilah_drive.ogg'};
 // cues that play WITH the music exist once a tempo; LEAD is their pick-up before the hit, in beats (build_west_audio.py)
 const LEAD:Partial<Record<CnSfxName,number>>={win_big:.75,win_super:.75,win_mega:.75,win_epic:.75,win_max:.75,win_riser:2,win_build:3,tease_run:4,standoff:2};
 const paced=(name:CnSfxName)=>(music==='fs_scarlett'?`${name}_126`:music==='fs_delilah'?`${name}_108`:name) as CnSfxName;
 const leadOf=(name:CnSfxName)=>(LEAD[name]??0)*PULSE[music??'base'];
 let ctx:AudioContext|null=null,master:GainNode|null=null,sfxBus:GainNode|null=null,musicBus:GainNode|null=null,pumpBus:GainNode|null=null;
 const buffers=new Map<string,Promise<AudioBuffer>>();
 const loops=new Map<CnSfxName,Playing>(),epochs=new Map<string,number>();
 const voices=new Set<Playing>();const scoped=new Set<Playing>();
 let speechMix = $state(1);
 let alive=true,rollup=false,duck=$state(1),duckSeconds=$state(.1),music:MusicKey|null=null,musicNode:Playing|null=null,musicEpoch=0;
 function engine(){
  if(!ctx){ctx=new AudioContext();master=ctx.createGain();master.gain.value=.82;
   const compressor=ctx.createDynamicsCompressor();compressor.threshold.value=-18;compressor.ratio.value=2;compressor.attack.value=.022;compressor.release.value=.18;
   sfxBus=ctx.createGain();musicBus=ctx.createGain();pumpBus=ctx.createGain();sfxBus.connect(master);musicBus.connect(pumpBus).connect(master);
   // the last stop: a hit, her voice and the brass at once must not clip (its own make-up gain is taken back out)
   const ceiling=ctx.createDynamicsCompressor(),trim=ctx.createGain();ceiling.threshold.value=-3;ceiling.knee.value=2;ceiling.ratio.value=20;ceiling.attack.value=.001;ceiling.release.value=.09;trim.gain.value=.84;
   master.connect(compressor).connect(ceiling).connect(trim).connect(ctx.destination);
   sfxBus.gain.value=stateSoundDerived.volumeSoundEffect();musicBus.gain.value=stateSoundDerived.volumeMusic()*duck*speechMix;
  }
  if(ctx.state==='suspended')void ctx.resume();else followOutput(ctx);return ctx;
 }
 async function buffer(file:string){const c=engine();if(!buffers.has(file))buffers.set(file,fetch(`${base}/assets/audio/${file}`).then(r=>{if(!r.ok)throw new Error(file);return r.arrayBuffer();}).then(b=>c.decodeAudioData(b)).catch(error=>{buffers.delete(file);throw error;}));return buffers.get(file)!;}
 function fade(node:Playing,seconds=.12){if(!ctx)return;const t=ctx.currentTime;node.gain.gain.cancelScheduledValues(t);node.gain.gain.setValueAtTime(Math.max(.0001,node.gain.gain.value),t);node.gain.gain.exponentialRampToValueAtTime(.0001,t+seconds);try{node.src.stop(t+seconds+.01);}catch{ /* already ended */ }}
 /** when to start a sample that is to be heard at `at`; `lead`: its hit comes that many seconds in */
 function startFor(at:number,lead=0){const c=engine(),t=ctxTimeAt(at)??c.currentTime+(at-performance.now())/1000;return t-lead;}
 /** a breath of near silence just before something big: the quiet is what makes the hit large */
 function stillness(at?:number){if(!ctx||!pumpBus||at===undefined)return;const t=startFor(at);if(t-ctx.currentTime<.05)return;pumpBus.gain.setTargetAtTime(.16,Math.max(ctx.currentTime,t-.17),.03);}
 /** the music steps back for a hit and comes up again under its tail */
 function pump(depth:number,at?:number,back=.14){if(!ctx||!pumpBus)return;const t=Math.max(ctx.currentTime,at===undefined?0:startFor(at)-.012);pumpBus.gain.setTargetAtTime(depth,t,.008);pumpBus.gain.setTargetAtTime(1,t+.07,back);}
 function make(b:AudioBuffer,bus:GainNode,gain:number,loop=false,rate=1,delay=0,pan=0,from?:number,offset=0){const c=engine(),src=c.createBufferSource(),gn=c.createGain();src.buffer=b;src.loop=loop;src.playbackRate.value=rate;gn.gain.value=gain;if(pan&&c.createStereoPanner){const sp=c.createStereoPanner();sp.pan.value=Math.max(-1,Math.min(1,pan));src.connect(gn).connect(sp).connect(bus);}else src.connect(gn).connect(bus);const node={src,gain:gn};voices.add(node);src.onended=()=>{voices.delete(node);scoped.delete(node);src.disconnect();gn.disconnect();};
  // too late for its first notes: come in where the cue should be by now, so the hit is still in place (a few ms late: just play)
  const begin=from??c.currentTime+Math.max(0,delay),late=c.currentTime-begin;
  if(late>.05&&!loop&&late<b.duration){const t=c.currentTime;gn.gain.setValueAtTime(.0001,t);gn.gain.linearRampToValueAtTime(gain,t+.012);src.start(t,late+offset);}
  else src.start(Math.max(c.currentTime,begin),offset);
  return node;}
 // wins, posters, the tally and her answers are cut off by the next spin
 const spinScoped=(n:string)=>/^(win_|coin_|act_|line_|poster_|tally_|wild_|hostess_win|bullet_|cylinder_)/.test(n);
 async function playCnSfx(name:CnSfxName,gain=g(name),rate=1,delay=0,pan=0,bus?:GainNode,at?:number,lead=0){const stamp=epochs.get('spin')??0;try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||(spinScoped(name)&&stamp!==(epochs.get('spin')??0)))return null;const n=make(b,bus??sfxBus!,gain,false,rate,delay,pan,at===undefined?undefined:startFor(at,lead));if(spinScoped(name))scoped.add(n);return n;}catch(e){console.warn('West sound unavailable',name,e);return null;}}
 async function playCnLoop(name:CnSfxName,gain=g(name),delay=0,at?:number){if(loops.has(name))return;const stamp=(epochs.get(name)??0)+1;epochs.set(name,stamp);try{const b=await buffer(CN_SFX_FILES[name]);if(!alive||epochs.get(name)!==stamp||loops.has(name))return;const t=at===undefined?ctx!.currentTime+Math.max(0,delay):Math.max(ctx!.currentTime,startFor(at));const n=make(b,sfxBus!,gain,true,1,0,0,t);n.gain.gain.setValueAtTime(.0001,t);n.gain.gain.exponentialRampToValueAtTime(Math.max(.0001,gain),t+(at===undefined?.08:.012));loops.set(name,n);}catch(e){console.warn('West loop unavailable',name,e);}}
 function stopCnLoop(name:CnSfxName,seconds=.12){epochs.set(name,(epochs.get(name)??0)+1);const n=loops.get(name);if(n){loops.delete(name);fade(n,seconds);}}
 const climb=new Set<Playing>();const toClimb=(n:Playing|null|undefined)=>{if(!n)return;climb.add(n);n.src.addEventListener('ended',()=>climb.delete(n),{once:true});};
 /** the drums under a teased reel: the last `beats` of the run, so that it stops with the reel */
 const runs=new Set<Playing>();
 async function teaseRun(beats:number,at:number){try{const b=await buffer(CN_SFX_FILES.tease_run);if(!alive)return;const beat=PULSE[music??'base'],n=make(b,sfxBus!,g('tease_run'),false,1,0,0,startFor(at,beats*beat),((LEAD.tease_run??4)-beats)*beat);runs.add(n);n.src.addEventListener('ended',()=>runs.delete(n),{once:true});}catch(e){console.warn('West sound unavailable','tease_run',e);}}
 const ROLLS=['win_rollup_loop','win_rollup_loop_126','win_rollup_loop_108'] as const;
 function endRollup(){if(!rollup)return;rollup=false;duck=1;duckSeconds=.25;for(const n of ROLLS)stopCnLoop(n,.06);}
 function spin(){epochs.set('spin',(epochs.get('spin')??0)+1);for(const n of scoped)fade(n,.07);scoped.clear();endRollup();void playCnSfx('spin');}
 const hostess=()=>context.stateGame.hostess==='delilah'?'delilah':'scarlett';
 /** `at`: the first beat is heard then, at full weight (the free spins open on it); without it the music fades in now */
 async function playBgm(which:MusicKey,at?:number){
  if(music===which)return;music=which;const stamp=++musicEpoch;
  try{const b=await buffer(MUSIC_FILE[which]);if(!alive||stamp!==musicEpoch)return;
   const c=ctx!,t=Math.max(c.currentTime+.03,at===undefined?0:startFor(at));
   if(musicNode)fade(musicNode,.45);if(driveNode)fade(driveNode,.3);driveNode=null;
   const n=make(b,musicBus!,.8,true,1,0,0,t);musicClock.set(c,t,b.duration,PULSE[which]);void startHall();
   const up=at===undefined?.45:.006;n.gain.gain.setValueAtTime(.0001,t);n.gain.gain.linearRampToValueAtTime(.8,t+up);musicNode=n;
   void buffer(DRIVE_FILE[which]).then(d=>{
    if(!alive||stamp!==musicEpoch)return;
    // four bars that divide the loop evenly: started late, it comes in where the music is
    const from=Math.max(t,c.currentTime+.03);driveNode=make(d,musicBus!,driveLevel(),true,1,0,0,from,(from-t)%d.duration);
   }).catch(()=>{});
  }catch(e){console.warn('West music unavailable',e);music=null;}
 }
 function stopBgm(){musicEpoch++;music=null;musicClock.clear();if(musicNode)fade(musicNode,.15);if(driveNode)fade(driveNode,.15);musicNode=driveNode=null;}
 // the drums over the music follow the round: silent while nothing turns, a gallop under the reels, more of it while a last
 // reel or her guns are on; in the free spins every level of the cylinder brings them further up
 let driveNode:Playing|null=null;
 const turning=$derived(context.stateGame.board.some((reel)=>reel.reelState.motion==='spinning'));
 const waiting=$derived(context.stateGame.board.some((reel)=>reel.reelState.anticipating));
 const driveLevel=()=>{
  const now=bloomBoard.collect||bloomBoard.nails.length||bloomBoard.cast?.releaseAt!=null?.72:waiting?.62:turning?.5:0;
  if(context.stateGame.gameType!=='freegame')return Math.max(.0001,now);
  const m=bloomBoard.cylinder.multiplier;return Math.max(.0001,Math.min(.9,(m>=10?.85:m>=5?.68:m>=3?.5:m>=2?.34:0)+.3*now+(stateUi.freeSpinCounterTotal>0&&stateUi.freeSpinCounterCurrent>=stateUi.freeSpinCounterTotal?.2:0)));
 };
 let driveWas=0;
 $effect(()=>{const level=driveLevel();if(ctx&&driveNode)driveNode.gain.gain.setTargetAtTime(level,ctx.currentTime,level>driveWas?.07:.5);driveWas=level;});
 $effect(()=>{const vol=stateSoundDerived.volumeMusic()*duck*speechMix;const seconds=duckSeconds;if(ctx&&musicBus)musicBus.gain.setTargetAtTime(vol,ctx.currentTime,seconds);});
 $effect(()=>{const vol=stateSoundDerived.volumeSoundEffect();if(ctx&&sfxBus)sfxBus.gain.setTargetAtTime(vol,ctx.currentTime,.025);});
 // ---- the town from the boardwalk: wind over flat ground, insects, a low fire as a quiet bed under the music, and now
 // and then something from one side (a horse, a hanging sign, a raven or at Delilah's an owl, the church bell, spurs on
 // the porch, a gust).
 let hallNode:Playing|null=null,hallTimer:ReturnType<typeof setTimeout>|null=null,lastFar:string[]=[];
 async function startHall(){
  if(hallNode||!alive)return;
  try{const b=await buffer(CN_SFX_FILES.amb_bed);if(!alive||hallNode)return;const n=make(b,musicBus!,g('amb_bed'),true);n.gain.gain.setValueAtTime(.0001,ctx!.currentTime);n.gain.gain.linearRampToValueAtTime(g('amb_bed'),ctx!.currentTime+2.5);hallNode=n;scheduleFar();}catch(e){console.warn('West ambience unavailable',e);}
 }
 function scheduleFar(){
  if(hallTimer)clearTimeout(hallTimer);
  hallTimer=setTimeout(()=>{
   if(alive&&!document.hidden){
    const pool=(['amb_horse','amb_sign',hostess()==='delilah'?'amb_owl':'amb_raven','amb_bell','amb_steps','amb_gust'] as CnSfxName[]).filter(n=>!lastFar.includes(n));
    const pick=pool[Math.floor(Math.random()*pool.length)];lastFar=[pick,lastFar[0]];
    void playCnSfx(pick,g(pick),.96+Math.random()*.08,0,(Math.random()<.5?-1:1)*(.3+Math.random()*.5),musicBus!);
   }
   scheduleFar();
  },(12+Math.random()*16)*1000);
 }
 const actOf=(symbol:string):CnSfxName=>symbol==='W'?(hostess()==='delilah'?'act_w_delilah':'act_w_scarlett'):({H1:'act_h1',H2:'act_h2',H3:'act_h3',H4:'act_h4',S:'act_s'} as Record<string,CnSfxName>)[symbol]??'act_low';
 // the notes the board plays belong to the chord they are heard over (game/harmony.ts); all of them are recorded in E minor
 const chord=(at?:number)=>chordAt(music,musicClock.beatsAt(at??performance.now()+70));
 const tuned=(midi:number,at?:number)=>2**(toChord(midi,chord(at))/12);
 const rising=(midi:number,n=0,at?:number)=>2**(chordClimb(midi,Math.min(4,n),chord(at))/12);
 // a pentatonic climb (E minor: E G A B D) for what has no pitch of its own
 const STEP=[0,3,5,7,10,12];
 const up=(n=0)=>2**(STEP[Math.max(0,Math.min(STEP.length-1,n))]/12);
 let spoken: Playing | null = null;
 let speechEpoch = 0;
 let loadingSpeech = false;
 const CHARACTER_LINES = {
  idle: ['idle1', 'idle2', 'idle3', 'idle4'],
  spin: ['spin1', 'spin2', 'spin3', 'spin4'],
  inside: ['inside1', 'inside2', 'inside3', 'inside4'],
  tease: ['tease1', 'tease2'],
  nice: ['nice1', 'nice2', 'nice3'],
  big: ['big1', 'big2'],
  level: ['level1', 'level2'],
 } as const;
 type ChatterPhase = keyof typeof CHARACTER_LINES;
 type ChatterLine = (typeof CHARACTER_LINES)[ChatterPhase][number];
 type PlayLine = 'pick' | 'cast' | 'moon' | 'opening' | 'fg' | 'fgexit' | ChatterLine;
 const heard: Record<HostessId, Partial<Record<ChatterPhase, ChatterLine>>> = { scarlett: {}, delilah: {} };
 let nextChatterAt = 0;

 async function playDialogue(role: HostessId, use: PlayLine, delay = 0) {
  if (stateSoundDerived.volumeSoundEffect() === 0) return;
  const epoch = ++speechEpoch;
  loadingSpeech = true;
  try {
   const audio = await buffer(CN_SFX_FILES[`voice_${use}_${role}`]);
   if (!alive || epoch !== speechEpoch) return;
   if (spoken) fade(spoken, .075);
   const projected = use === 'fg' || use === 'fgexit' || use.startsWith('big') || use.startsWith('level');
   speechMix = projected ? .28 : .36;
   const node = make(audio, sfxBus!, projected ? 1.12 : 1, false, 1, delay);
   spoken = node;
   speak(`voice_${use}_${role}`, performance.now() + delay * 1000 + outputLagMs());
   node.src.addEventListener('ended', () => {
    if (spoken !== node) return;
    spoken = null;
    hush();
    speechMix = 1;
   }, { once: true });
  } catch (error) {
   if (epoch === speechEpoch && !spoken) speechMix = 1;
   console.warn('West dialogue unavailable', error);
  } finally {
   if (epoch === speechEpoch) loadingSpeech = false;
  }
 }
 function chatter(role: HostessId, phase: ChatterPhase) {
  const now = performance.now();
  if (document.hidden || stateSoundDerived.volumeSoundEffect() === 0 || spoken || loadingSpeech || now < nextChatterAt) return;
  nextChatterAt = now + (phase === 'inside' ? 6500 : 8900) + Math.random() * 2100;
  void playDialogue(role, lineOf(role, phase));
 }
 /** one of her lines for the occasion, never the same twice running */
 function lineOf(role: HostessId, phase: ChatterPhase): ChatterLine {
  const choices: ChatterLine[] = [...CHARACTER_LINES[phase]].filter((line) => line !== heard[role][phase]);
  const cue = choices[Math.floor(Math.random() * choices.length)];
  heard[role][phase] = cue;
  return cue;
 }
 /** what she says about something that happened: it may cut small talk short, but never comes right after another remark */
 let nextRemarkAt = 0;
 function remark(role: HostessId, phase: 'tease' | 'nice' | 'big' | 'level', delay = 0) {
  const now = performance.now(), gap = phase === 'big' ? 0 : phase === 'tease' ? 5000 : 9000;
  if (document.hidden || stateSoundDerived.volumeSoundEffect() === 0 || now < nextRemarkAt - (9000 - gap)) return;
  nextRemarkAt = now + 9000;
  nextChatterAt = Math.max(nextChatterAt, now + delay * 1000 + 6000);
  void playDialogue(role, lineOf(role, phase), delay);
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

 // three recordings a gun, never the same twice running; in a fast volley each report ducks the tail of the one before
 const lastShot:Record<HostessId,number>={scarlett:0,delilah:0};let report:Playing|null=null;
 function shoot(h:HostessId,delay:number,at?:number,level=1){
  const n=lastShot[h]=(lastShot[h]+1+Math.floor(Math.random()*2))%3;
  const name=(h==='delilah'?['shot_delilah_1','shot_delilah_2','shot_delilah_3'] as const:['shot_scarlett_1','shot_scarlett_2','shot_scarlett_3'] as const)[n];
  void playCnSfx(name,g(name)*level,.98+Math.random()*.04,delay,0,undefined,at).then(node=>{
   if(!node)return;const before=report;report=node;
   if(before&&voices.has(before)&&ctx)before.gain.gain.setTargetAtTime(g(name)*.3,at===undefined?ctx.currentTime+delay:Math.max(ctx.currentTime,startFor(at)),.06);
  });
  pump(.74,at);
 }
 function bloom({cue,n,value,hostess:who,delay,at}:{cue:BloomCue;n?:number;value?:number;hostess?:'scarlett'|'delilah';delay?:number;at?:number}){
  const h=who??hostess(),d=delay??0;
  const play=(name:CnSfxName,gain=g(name),rate=1,pan=0)=>void playCnSfx(name,gain,rate,d,pan,undefined,at);
  switch(cue){
   case 'moonLock':stillness(at);play('reel_hold');pump(.22,at,.3);void playDialogue(h,'moon',.35);break;
   case 'moonRespin':play('reel_respin');pump(.55,at);break;
   case 'posterNail':play((['poster_nail_1','poster_nail_2','poster_nail_3'] as const)[(n??0)%3],g('poster_nail_1'),1,.12*((n??0)%3-1));pump(.5,at);break;
   case 'heroineLand':stillness(at);play('heroine_land');pump(.18,at,.34);break;
   case 'wildLand':play('wild_land',g('wild_land'),up(n)**.5);pump(.5,at);break;
   case 'posterLand':play('poster_land',g('poster_land'),.94+.05*(n??0),((n??2)-2)*.16);break;
   case 'lineHit':play((value??0)>=500?'win_medium':'win_small',(value??0)>=100?.72:.56);pump((value??0)>=500?.55:.78,at);break;
   case 'countEnd':play('win_rollup_end',.55);break;
   case 'shot':shoot(h,d,at);break;
   // under a stamp of the tally: the iron is the hit, her gun is why
   case 'plateShot':shoot(h,d,at,.72);break;
   case 'posterCatch':play('poster_catch',g('poster_catch'),rising(76,n,at));break;
   case 'tallyMultiply':play('tally_multiply',g('tally_multiply'),up(n)**.5);pump(.34,at,.2);break;
   case 'tallyTotal':stillness(at);play('tally_total',.95);pump(.14,at,.4);break;
   case 'bulletLoad':play('bullet_load',g('bullet_load'),1+.025*(n??0));void playCnSfx('line_draw',.34,.5*rising(76,n,at),0,-.3,undefined,at);break; // a string an octave down climbs with the chambers
   case 'coinIn':play('coin_in',g('coin_in'),rising(76,n,at));break;
   // spun up and thrown: it arrives with the stamp
   case 'cylinderThrow':void playCnSfx('cylinder_throw',g('cylinder_throw'),1,0,-.2,undefined,at,.42);break;
   case 'cylinderUp':{const v=value??2;void playCnSfx(v>=10?'cylinder_up_10':v>=5?'cylinder_up_5':v>=3?'cylinder_up_3':'cylinder_up_2',g('cylinder_up_2'),1,0,0,undefined,at,.33);pump(v>=5?.18:.28,at,.38);if(v>=3||Math.random()<.4)remark(h,'level',Math.max(0,(at??0)-performance.now())/1000+.5);break;}
   case 'secondShot':stillness(at);play('second_shot');pump(.2,at,.34);break;
   case 'gunUp':play('gun_up');break;
   case 'holster':play('holster');break;
   case 'blow':play('blow');break;
   case 'storm':play('storm');break;
   case 'teaseRun':if(at!==undefined)void teaseRun(n??4,at);break;
   case 'winBuild':void playCnSfx(paced('win_build'),g('win_build'),1,0,0,undefined,at,leadOf('win_build')).then(toClimb);break;
   case 'standoff':void playCnSfx('standoff',g('standoff'),1,0,0,undefined,at,leadOf('standoff'));break;
   case 'pick':uiFeedback++;void playCnSfx(h==='delilah'?'pick_delilah':'pick_scarlett',.42,1,d);void playDialogue(h,'pick');break;
   case 'act':void playCnSfx(h==='delilah'?'act_delilah':'act_scarlett',.60,1,d);void playDialogue(h,'cast');break;
   case 'featureDialogue':void playDialogue(h,'fg',d);break;
   case 'featureExitDialogue':void playDialogue(h,'fgexit',d);break;
   case 'teaseDialogue':remark(h,'tease',d);break;
   case 'niceDialogue':remark(h,'nice',d);break;
   case 'bigDialogue':remark(h,'big',d);break;
   case 'spinChatter':chatter(h,'spin');break;
   case 'featureChatter':chatter(h,'inside');break;
   case 'entrySteps':void playCnSfx('amb_steps',.9,1,.16);break; // up the saloon's steps, before its doors are thrown open
   case 'entryReveal':void playCnSfx('doors',g('doors'));void playDialogue(h,'opening',d);break;
   case 'hostessWin':void playCnSfx(h==='delilah'?'hostess_win_delilah':'hostess_win_scarlett',g('hostess_win_scarlett')*.8,1,d,0,undefined,at);break;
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
 const REEL_NOTE:Partial<Record<CnSfxName,number>>={reel_stop_1:64,reel_stop_2:67,reel_stop_3:69,reel_stop_4:71,reel_stop_5:76};
 context.eventEmitter.subscribeOnMount({
  soundPressGeneral:clickCue,soundPressBet:()=>{ // the same button stops a spin, and Space reaches it under a sign too: only a press that starts a spin sounds like one
   if(context.stateXstateDerived.isIdle()){uiFeedback++;spin();}else clickCue();},
  soundBetMode:()=>void playBgm('base'),
  soundMusic:({name,at})=>{if(name==='bgm_main')void playBgm('base',at);else if(name==='bgm_freespin')void playBgm(hostess()==='delilah'?'fs_delilah':'fs_scarlett',at);},
  soundOnce:({name,delay,at})=>{if(name==='sfx_btn_spin'){spin();return;}const n=name==='jng_intro_fs'?(hostess()==='delilah'?'fg_intro_108':'fg_intro_126'):spriteMap[name];const reel=n?REEL_NOTE[n]:undefined;if(n)void playCnSfx(n,g(n),reel?tuned(reel,at):1,delay??0,0,undefined,at);},
  soundLoop:({name,delay,at})=>{if(name==='sfx_bigwin_coinloop'&&!rollup){rollup=true;duck=.62;duckSeconds=.12;const d=delay??0;void playCnSfx('coin_shimmer',g('coin_shimmer'),1,d,0,undefined,at);void playCnLoop(paced('win_rollup_loop'),g('win_rollup_loop'),d,at);}},
  soundStop:({name})=>{if(name==='sfx_bigwin_coinloop')endRollup();else if(name==='sfx_anticipation')stopCnLoop('reel_tension');else if(name==='bgm_main'||name==='bgm_freespin')stopBgm();},
  soundFade:({name})=>{if(name==='sfx_anticipation')stopCnLoop('reel_tension');},
  soundScatterCounterIncrease:()=>context.stateGame.scatterCounter++,soundScatterCounterClear:()=>{context.stateGame.scatterCounter=0;for(const n of runs)fade(n,.06);runs.clear();},
  // the feature's own music is fetched while the bell rings
  soundFreeGameBell:({at})=>{stillness(at);pump(.12,at,.8);void playCnSfx('fg_trigger',g('fg_trigger'),1,0,0,undefined,at);const key=hostess()==='delilah'?'fs_delilah':'fs_scarlett';for(const f of [MUSIC_FILE[key],DRIVE_FILE[key]])void buffer(f).catch(()=>{});},
  soundBigWinBlast:({at})=>{void playCnSfx('bigwin_hit',g('bigwin_hit'),1,0,0,undefined,at);pump(.3,at,.3);},
  soundWinTier:({tier,delay,at})=>{const names:Record<string,CnSfxName>={big:'win_big',superwin:'win_super',mega:'win_mega',epic:'win_epic',max:'win_max'};const n=names[tier];if(n)void playCnSfx(paced(n),g(n),1,delay??0,0,undefined,at,leadOf(n)).then(toClimb);},
  soundWinRiser:({at})=>void playCnSfx(paced('win_riser'),g('win_riser'),1,0,0,undefined,at,leadOf('win_riser')).then(toClimb),
  soundWinCut:()=>{for(const n of climb)fade(n,.05);climb.clear();},
  soundSymbolAct:({symbol,delay,at})=>{const n=actOf(symbol);void playCnSfx(n,n==='act_low'?.5:.7,1,delay??0,0,undefined,at);},
  soundBet:()=>{uiFeedback++;void playCnSfx('ui_chip',.75,.95+Math.random()*.1);},
  soundBuyConfirm:()=>{uiFeedback++;void playCnSfx('ui_buy');},
  soundReelTensionStart:()=>void playCnLoop('reel_tension',g('reel_tension'),0,musicClock.nextAt(1)),soundReelTensionStop:()=>stopCnLoop('reel_tension'),
  soundMusicDuck:({on})=>{duckSeconds=on?.1:.2;duck=on?.3:1;},
  soundBloom:bloom,
  // the Fang wheels, H&S coins, the Count and the castle bats are gone; of the old wheel cues only these two remain
  soundWheel:({cue,level,n,at})=>{
   if(cue==='bandageSweep'){void playCnSfx('storm');return;}
   if(cue!=='lineDraw')return;
   const note=Math.max(0,Math.min(4,n??0));
   void playCnSfx('line_draw',level?.7:.52,rising(76,note,at),0,(note-2)*.15,undefined,at);
  },
 });
 $effect(() => { if (props.gameVisible) untrack(() => { void playBgm('base'); }); });
 onMount(()=>{
  alive=true;const unlock=()=>{engine();};window.addEventListener('pointerdown',unlock,{once:true});
  document.addEventListener('click', nativeClick, true);
  // the music first: it is the one thing that has to be there the moment the doors open
  void buffer(MUSIC_FILE.base).catch(()=>{});
  for(const role of ['scarlett','delilah'] as const)void buffer(CN_SFX_FILES[`voice_opening_${role}`]).catch(()=>{});
  for(const f of Object.values(CN_SFX_FILES))void buffer(f).catch(()=>{});
  return()=>{alive=false;document.removeEventListener('click',nativeClick,true);for(const timer of pendingClicks)clearTimeout(timer);pendingClicks.clear();musicEpoch++;musicClock.clear();if(hallTimer)clearTimeout(hallTimer);hallNode=null;window.removeEventListener('pointerdown',unlock);for(const key of Object.keys(CN_SFX_FILES))epochs.set(key,(epochs.get(key)??0)+1);for(const n of voices){try{n.src.stop();}catch{}}void ctx?.close();ctx=null;};
 });
</script>
