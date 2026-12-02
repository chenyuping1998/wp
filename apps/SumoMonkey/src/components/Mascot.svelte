<script lang="ts" module>
 export type EmitterEventMascot = {type:'mascotChestBeat'}|{type:'mascotThrow'}|{type:'mascotGoggleTease'}|{type:'mascotAcknowledge'}|{type:'mascotSaltThrow'}|{type:'mascotWinReact';x:number}|{type:'mascotReady'}|{type:'mascotReadyEnd'};
</script>
<script lang="ts">
 import { Container, Graphics } from 'pixi-svelte';
 import { getContext } from '../game/context';
 import SumoFigure from './SumoFigure.svelte';
 import CastFrames from './CastFrames.svelte';
 import castBounds from '../game/sumoCastPlacement.json';
 import framesMeta from '../game/sumoFramesMeta.json';
 import { BOARD_SIZES } from '../game/constants';
 import { createSumoMotionDirector, type SumoPerformance } from '../game/sumoMotionDirector';
 import { stateXstateDerived } from '../game/stateXstate';
 import { onMount } from 'svelte';
 const context=getContext();
 // frame art: the visible ring below the reel opening, as a fraction of the 4-row opening height
 const FRAME_RING=.084,BAND_START=.6; // ring measured on screen: 1440×810 frame bottom at 639 for opening 597
 let performance=$state<SumoPerformance>({animation:'idle',loop:true,serial:0});
 const director=createSumoMotionDirector(next=>performance=next);
 const cast=$derived(context.stateGame.gameType==='freegame'?'fg':'mg');
 type Box={left:number;right:number;top:number;bottom:number};
 // the hand-drawn moves' own silhouettes (export_frames.py bounds): the shiko peak's raised leg reaches a little
 // further back than any skeleton clip, so placement counts them with the clips
 const drawnBounds=(c:'mg'|'fg'):Box[]=>Object.entries(framesMeta as Record<string,{bounds?:Box}>).filter(([k,v])=>k.startsWith(c+'_')&&v.bounds).map(([,v])=>v.bounds as Box);
 // PORTRAIT (review 2026-11-19): the side strip is too narrow on a phone, so
 // the rikishi used to vanish and portrait played with no character at all.
 // He now stands behind the board, waist-up above the frame's top beam (the
 // Pickle Panic portrait), head clear of the free-spin ticket. The cut sits
 // inside the beam's wood (frame_edge.png opaque 66-115 of 1280, the frame
 // drawn at 1.28x the cells and after him), so the wood hides the edge and
 // nothing he does ever reaches the symbols.
 const portrait=$derived.by(()=>{
  const layout=context.stateLayoutDerived.mainLayout(),board=context.stateGameDerived.boardLayout();
  if(layout.width>=layout.height)return null;
  // The floor stays put while the dohyo rises (stateGame boardLayout), so he is
  // sized and stood off the 4-row board and only the cut follows the live
  // beam: extra rows rise in front of him instead of shrinking him.
  const H=board.height*board.scale,floor=board.y+H/2;
  const H4=Math.min(board.baseScale*BOARD_SIZES.height,H);
  const clipY=floor-H*1.05,clip4=floor-H4*1.05;
  const top=board.ticketTop+board.ticketHeight+8;
  const bounds=castBounds[cast],used=[bounds.idle,bounds.idle_weave,bounds.punch,bounds.celebrate];
  // as v25: the drawn moves do not move him here (the beam hides the raised leg; the head sets the size)
  const rise=Math.max(...used.map(clip=>-clip.top));
  const outward=Math.max(...used.map(clip=>-clip.left)),reach=Math.max(...used.map(clip=>clip.right));
  // head (the highest any used clip goes) on the ticket's floor; the beam cuts just under the mawashi
  let height=(clip4-top)/(rise-.4);
  height=Math.min(height,layout.width*.62/(outward+reach));
  if(height<120)return null;
  const margin=layout.width*.04;
  return {x:layout.width-margin-height*outward,y:clip4+height*.4,height,clipY};
 });
 const placement=$derived.by(()=>{
  if(portrait)return {x:portrait.x,y:portrait.y,height:portrait.height};
  const layout=context.stateLayoutDerived.mainLayout(),board=context.stateGameDerived.boardLayout();
  // Off the 4-row frame, not the live one: extra dohyo rows shrink the cells,
  // and a narrower board must not make the rikishi bigger mid-feature.
  // Stone 2026-11-10: bigger, higher, feet level with the board's bottom edge. The side band now starts
  // just past the frame's visible ring (was .64) and the screen margin is tighter (was 16).
  const left=board.x+board.width*board.baseScale*BAND_START,gap=layout.width-left;
  if(gap<225)return null;
  // Bounds use the filled alpha silhouette, normalized by the baked rig height.
  // The mirrored idle stance fits the side band; punches travel toward the reels.
  const bounds=castBounds[cast],margin=6,clips=Object.values(bounds);
  const outward=Math.max(...clips.map(clip=>-clip.left));
  const span=bounds.idle.right+outward;
  // the furthest punch may cross the frame's wood (as before) but never reach the symbols: the reel opening's
  // right edge is the hard limit for the deepest reach of any animation
  const reach=Math.max(...clips.map(clip=>clip.right));
  const opening=board.x+board.width*board.baseScale/2+4;
  const height=Math.min(layout.height*.81,(gap-margin*2)/span,(layout.width-margin-opening)/(outward+reach));
  // soles on the frame's visible bottom edge (was 0.14 of the 4-row board below the opening, i.e. below the
  // frame); it stays put while the dohyo rises
  const edge=board.y+board.height*board.scale/2+BOARD_SIZES.height*board.baseScale*FRAME_RING;
  // size and stance as v25 (skeleton clips); a drawn move may use the screen margin, and only past it (the
  // shiko's raised leg, one in-between ~0.01 rig heights further back) does he step in by those pixels
  const drawnOut=Math.max(outward,...drawnBounds(cast).map(clip=>-clip.left));
  const past=Math.max(0,height*(drawnOut-outward)-margin+1);
  return {x:layout.width-margin-height*outward-past,y:Math.min(edge-height*bounds.idle.bottom,layout.height-112),height};
 });
 $effect(()=>{cast;director.reset();});
 // nowhere to stand (a layout too narrow for him): a one-shot move must still
 // finish, or the director would wait on it for the rest of the session
 $effect(()=>{const p=performance;if(!placement&&(p.frames||!p.loop))queueMicrotask(()=>director.complete(p.serial));});
 $effect(()=>{const p=placement;context.stateGame.mascotThrowOrigin=p?{x:p.x-p.height*.28,y:p.y-p.height*.65}:null;});
 // the drawn moves fade in over the skeleton and out to it (CastFrames, 2026-11-23): it stays drawn under
 // the drawing while either fade runs
 let skeletonUnder=$state(true);
 // a drawn move straight after another (shiko -> cheer) starts fully drawn: they meet on the same rest drawing
 let chainIn=$state(false);
 // the skeleton eases to the idle's first frame (the rest drawing) before a drawing fades in, and is set back on
 // it as the last drawing fades out, so the two are the same pose while both are visible
 let rest=$state({key:0,mix:0,freeze:false});
 // 11-24 (Stone 「右邊角色平常動作銜接再順一點」): 0.15 s had him slide to the rest pose at 5x the idle's speed
 // (design/qa/review_1124b probe_mg). Only for the win pump, the everyday reaction: the shiko and the salt keep
 // 0.15 so the stomp still lands with the plaque and its sound. CastFrames waits the same (restMsFor).
 const restMixFor=(move:string|undefined)=>move==='pump'?.3:.15;
 // IDLE LIFE (review 2026-11-26): left alone, he used to hold the guard and sway for ever. When no round has run for
 // IDLE_AFTER ms he shadow-boxes every IDLE_EVERY ms or so: a jab at the air, then a bob and weave, in turn.
 const IDLE_AFTER=6000,IDLE_EVERY=8500;
 let lastPump=0,lastActive=Date.now(),lastFidget=0,fidgets=0,readyAt=0;
 onMount(()=>{
  const id=setInterval(()=>{
   const now=Date.now();
   // never left crouching: a round that ended without its stand-up (an error, a resume) gets one after 6 s
   if(performance.animation==='ready'&&now-readyAt>6000)director.request('readyUp');
   if(!stateXstateDerived.isIdle()){lastActive=now;return;}
   const resting=!performance.frames&&performance.loop&&performance.animation==='idle';
   if(!resting||now-lastActive<IDLE_AFTER||now-lastFidget<IDLE_EVERY+((fidgets*1777)%2000))return;
   lastFidget=now;director.request(fidgets++%2?'tease':'punch');
  },500);
  return()=>clearInterval(id);
 });
 context.eventEmitter.subscribeOnMount({
  mascotChestBeat:()=>director.request('celebrate'),mascotThrow:()=>director.request('punch'),mascotGoggleTease:()=>director.request('tease'),
  mascotAcknowledge:()=>director.request('acknowledge'),
  banditLevelUp:()=>director.request('punch'),
  // Review 2026-11-19: he answered only a big win, with one beat. Now every
  // win level gets a visible answer: a sway for under 2x (winInfo's
  // acknowledge), a jab at the board for 2x-15x, and a celebration that lasts
  // the whole plaque for a big win (released on winHide).
  mascotSaltThrow:()=>director.request('salt'),
  // Review 2026-11-26 ("Character animations could be improved", v43): by the maths 97% of base spins showed him
  // only the idle (a sway under 2x, nothing on a dead spin). Every win now gets a move as its symbols light (winInfo):
  // a punch at the board under 1x, the drawn fist pump from 1x. The total (setWin) adds the pump only if he has not
  // pumped in the last 6 s (a collect's second total, 17007, comes about 3 s after the first); after a small-win punch a
  // total that reaches 2x still gets its pump.
  // the crouch while the reels run (sumo_add_ready.py 'ready' loop), every spin, base and free game; he stands up
  // ('ready_up') when the last reel has stopped. A free spin that paid nothing starts the next one on the same
  // millisecond, so through a dead streak he simply stays down (measured 11-26: readyEnd and the next ready 0-1 ms apart).
  mascotReady:()=>{lastActive=Date.now();readyAt=Date.now();director.request('ready');},
  mascotReadyEnd:()=>{lastActive=Date.now();director.request('readyUp');},
  mascotWinReact:({x})=>{lastActive=Date.now();if(x>=1)lastPump=Date.now();director.request(x>=1?'jab':'punch');},
  winUpdate:({winLevelData})=>{
   // a big win: the hand-drawn shiko stomp as the plaque lands, then he
   // celebrates for as long as it is up
   lastActive=Date.now();
   if(winLevelData.type==='big'){director.request('shiko');director.request('hold');}
   else if(winLevelData.level>=4&&Date.now()-lastPump>6000){lastPump=Date.now();director.request('jab');}
  },
  winHide:()=>director.release(),
 });
</script>
{#if placement}
 <Container>
  <!-- Keep the mask alive across layout changes. pixi-svelte Graphics does not
       clear its parent's mask when unmounted; the old destroyed mask then stops
       the renderer when a portrait game rotates back to landscape. -->
  <Graphics isMask={!!portrait} draw={(g)=>{g.clear();if(portrait){g.rect(0,-4000,context.stateLayoutDerived.mainLayout().width,4000+portrait.clipY);g.fill(0xffffff);}}}/>
  <SumoFigure {...placement} {cast} animation={performance.frames?'idle':performance.animation} loop={performance.frames?true:performance.loop} duration={performance.duration} restart={performance.serial} mirror visible={!performance.frames||skeletonUnder} rest={rest.key} restMix={rest.mix} restFreeze={rest.freeze} oncomplete={()=>{if(!performance.frames)director.complete(performance.serial);}}/>
  {#if performance.frames}
   {#key performance.serial}
    {@const serial=performance.serial}
    <CastFrames {...placement} {cast} move={performance.frames} release={performance.release} mirror
     oncue={()=>{
      if(performance.frames==='shiko'){context.eventEmitter.broadcast({type:'boardFrameImpact',strength:1.2});context.eventEmitter.broadcast({type:'soundOnce',name:'sfx_shiko_stomp'});}
      else if(performance.frames==='salt')context.eventEmitter.broadcast({type:'soundOnce',name:'sfx_salt_throw'});
     }}
     fadeIn={!chainIn} chained={()=>(chainIn=director.nextDrawn())}
     onentering={()=>{skeletonUnder=true;rest={key:rest.key+1,mix:restMixFor(performance.frames),freeze:true};}} onentered={()=>{skeletonUnder=false;chainIn=false;}} onleaving={()=>{rest={key:rest.key+1,mix:0,freeze:false};skeletonUnder=true;}}
     oncomplete={()=>director.complete(serial)}/>
   {/key}
  {/if}
 </Container>
{/if}
