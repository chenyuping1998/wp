<script lang="ts">
 import {onMount} from 'svelte';
 import {Container,Graphics,Sprite,anchorToPivot} from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import {MainContainer} from 'components-layout';
 import {getContext} from '../game/context';
 import {BACKGROUND_SIZE} from '../game/backgroundMotion';
 import geometry from '../game/artGeometry.json';
 type Backdrop='mgBgBase'|'mgBgFree';
 type Props={oncomplete:()=>void;oncover?:()=>void;onreveal?:()=>void;kind?:'portal';tone?:'violet'|'gold';
  /** the scene the gate opens onto; default: the stage (mgBgBase) on the gold way out, the lounge (mgBgFree) on the violet way in */
  backdrop?:Backdrop};
 const props:Props=$props(),context=getContext();
 let elapsed=$state(0);
 // Starburst gate (天使奧丁 FG_Board_Start Out, research/xinstar-angelodin §5.1): the plaque's Out runs 2.33 s and the
 // scene swaps 1.5 s in (6.5 s -> 8.0 s). The painted starburst ring (portal_in turquoise for the way in and the loading
 // screen, portal_out coral for the way out) opens in the middle of the board and grows past every canvas corner by
 // 1.4 s. Through its hole the NEXT show's own painted backdrop shows; the chrome rings clear off between 1.35 and
 // 1.5 s, so at the swap (1.5 s) the screen is that backdrop under a painted bloom (fx_glow, additive). In the game the
 // backdrop then fades off the new scene, which has the same backdrop in the same place, so only the board, cast and
 // bar fade in. From the loading screen the handover at 1.5 s unmounts this component (LoadingScreen), so nothing after
 // the swap plays on that path: EntryReveal takes over.
 // House-rules A21 (12-13, Tunnel Teller v22 "Low quality assets"): the peak was a full-screen flat cream rect over a
 // flat navy disc; no flat colour is drawn now. The only code-drawn shape is the hole's mask, which is never seen.
 const DONE=2330,COVER_MS=1500,REVEAL_MS=1650,GROW_MS=1400;
 const sizes=$derived(context.stateLayoutDerived.canvasSizes());
 const board=$derived(context.stateGameDerived.boardLayout());
 const main=$derived(context.stateLayoutDerived.mainLayout());
 const gold=$derived(props.tone==='gold');
 const backdrop=$derived<Backdrop>(props.backdrop??(gold?'mgBgBase':'mgBgFree'));
 const ring=$derived(gold?geometry.portal.out:geometry.portal.in);
 const squash=$derived(ring.hole.ry/ring.hole.rx);
 // radius in main-container units: from nothing to past every canvas corner (the gate is an
 // ellipse as wide as the ring's hole, so its short axis has to clear the corners too)
 const reach=$derived(Math.hypot(sizes.width,sizes.height)/Math.max(.01,main.scale)/squash);
 const grow=$derived(Math.min(1,elapsed/GROW_MS));
 const radius=$derived(reach*(grow<.35?.12*(grow/.35)**.7:.12+.88*((grow-.35)/.65)**2.2));
 const spin=$derived(elapsed*.0011);
 const smooth=(v:number)=>{const c=Math.max(0,Math.min(1,v));return c*c*(3-2*c);};
 // the gate's backdrop: opaque until the swap, then it fades off the new scene
 const veil=$derived(elapsed<COVER_MS?1:1-smooth((elapsed-COVER_MS)/(DONE-COVER_MS-80)));
 // the chrome rings (and the eye's light) clear off before the swap, so the peak is the next show itself
 const rings=$derived(1-smooth((elapsed-1350)/(COVER_MS-1350)));
 // the painted bloom over the peak (what the cream flash used to do): rises from 1.1 s, tops out at the swap at a
 // strength that keeps the backdrop's curtains readable through it at the centre (fx_glow is 0.5 at 28 % of its radius)
 const BLOOM=.5;
 const bloom=$derived(elapsed<1100?0:elapsed<COVER_MS?BLOOM*((elapsed-1100)/(COVER_MS-1100))**2:BLOOM*Math.max(0,1-(elapsed-COVER_MS)/(DONE-COVER_MS))**1.6);
 // the board's centre in canvas pixels (MainContainer: main.x/y + scale * (local - pivot))
 const pivot=$derived(anchorToPivot({anchor:main.anchor,sizes:{width:main.width,height:main.height}}));
 const gate=$derived({x:main.x+main.scale*(board.x-pivot.x),y:main.y+main.scale*(board.y-pivot.y),r:radius*main.scale});
 // the next show's backdrop exactly where Background draws it (backgroundScene.setBounds: canvas cover, centred)
 const cover=$derived(Math.max(sizes.width/BACKGROUND_SIZE.width,sizes.height/BACKGROUND_SIZE.height));
 const scene=$derived({w:BACKGROUND_SIZE.width*cover,h:BACKGROUND_SIZE.height*cover,x:(sizes.width-BACKGROUND_SIZE.width*cover)/2,y:(sizes.height-BACKGROUND_SIZE.height*cover)/2});
 // Review 2026-11-12 "Poor animations": the inside of the gate was six flat two-tone stripes. The delivered ring
 // itself is the whirlpool: three smaller copies of it turn ever faster towards the centre, over light welling up
 // from the eye, so everything that moves is painted.
 const palette=$derived(gold?{light:0xffe3a0,core:0xfff8e8}:{light:0xffd98a,core:0xfff6e0});
 // the hole is a mask (never drawn): an ellipse the ring's hole wide
 const drawHole=(g:PixiGraphics)=>{g.clear();if(gate.r>0)g.ellipse(0,0,gate.r,gate.r*squash).fill(0xffffff);};
 const INNER=[{k:.62,spin:1.8,alpha:.95},{k:.38,spin:3.1,alpha:.85},{k:.2,spin:4.6,alpha:.7}];
 // the painted ring hugs the hole's rim: its hole (measured on the art) = the radius
 const ringScale=$derived(radius*1.04/ring.hole.rx);
 // a copy drawn past ~3x its texture goes soft: it fades out between 2.6x and 3.6x (canvas px per texture px)
 const sharp=(k:number)=>1-smooth((ringScale*main.scale*k-2.6)/1);
 onMount(()=>{
  let raf=0,last=performance.now(),done=false,covered=false,revealed=false;
  const markCover=()=>{if(!covered){covered=true;props.oncover?.();}};
  const markReveal=()=>{if(!revealed){revealed=true;props.onreveal?.();}};
  const finish=()=>{if(done)return;done=true;markCover();markReveal();props.oncomplete();};
  context.eventEmitter.broadcast({type:'soundTransitionBlast'});
  const tick=(now:number)=>{
   elapsed=Math.min(DONE,elapsed+Math.min(100,Math.max(0,now-last)));last=now;
   if(elapsed>=COVER_MS)markCover();if(elapsed>=REVEAL_MS)markReveal();
   if(elapsed>=DONE)finish();else raf=requestAnimationFrame(tick);
  };
  raf=requestAnimationFrame(tick);
  const visibility=()=>{last=performance.now();if(document.hidden)finish();};
  document.addEventListener('visibilitychange',visibility);
  return()=>{cancelAnimationFrame(raf);document.removeEventListener('visibilitychange',visibility);};
 });
</script>
{#if elapsed<DONE&&radius>0}
<Container>
 <Container alpha={veil}>
  <!-- the next show, seen through the gate (canvas pixels, as Background draws it) -->
  <Container>
   <Sprite key={backdrop} x={scene.x} y={scene.y} width={scene.w} height={scene.h}/>
   <Graphics isMask x={gate.x} y={gate.y} rotation={spin} draw={drawHole}/>
  </Container>
  <MainContainer>
   <Container x={board.x} y={board.y} rotation={spin} alpha={rings}>
    <!-- light welling up from the eye (over the next show's backdrop now, so softer than on the old dark fill) -->
    <Sprite key="fxGlow" anchor={0.5} width={radius*1.6} height={radius*1.6*squash} tint={palette.light} blendMode="add" alpha={.4}/>
    <Sprite key="fxGlow" anchor={0.5} width={radius*.6} height={radius*.6*squash} tint={palette.core} blendMode="add" alpha={.55}/>
    <!-- the whirlpool: the painted ring again, smaller and faster towards the centre -->
    {#each INNER as inner, i (i)}
     <Container rotation={spin*inner.spin}>
      <Sprite key={gold?'mgPortalOut':'mgPortalIn'} anchor={{x:ring.hole.x/ring.width,y:ring.hole.y/ring.height}}
       width={ring.width*ringScale*inner.k} height={ring.height*ringScale*inner.k} alpha={inner.alpha*sharp(inner.k)}/>
     </Container>
    {/each}
    <Sprite key={gold?'mgPortalOut':'mgPortalIn'} anchor={{x:ring.hole.x/ring.width,y:ring.hole.y/ring.height}}
     width={ring.width*ringScale} height={ring.height*ringScale}/>
   </Container>
  </MainContainer>
 </Container>
 <!-- the peak: a painted bloom (soft light, brightest on the board) instead of a flat full-screen flash -->
 {#if bloom>0}
  <Sprite key="fxGlow" anchor={0.5} x={gate.x} y={gate.y} width={Math.hypot(sizes.width,sizes.height)*1.5} height={Math.hypot(sizes.width,sizes.height)*1.5}
   tint={palette.core} blendMode="add" alpha={bloom}/>
 {/if}
</Container>
{/if}
