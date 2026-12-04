<script lang="ts">
 import {onMount} from 'svelte';
 import {Container,Graphics,Sprite} from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import {MainContainer} from 'components-layout';
 import {getContext} from '../game/context';
 import geometry from '../game/artGeometry.json';
 type Props={oncomplete:()=>void;oncover?:()=>void;onreveal?:()=>void;kind?:'portal';tone?:'violet'|'gold'};
 const props:Props=$props(),context=getContext();
 let elapsed=$state(0);
 // Whirlpool gate (天使奧丁 FG_Board_Start Out, research/xinstar-angelodin §5.1): the plaque's
 // Out runs 2.33 s and the scene swaps 1.5 s in (6.5 s -> 8.0 s). A whirlpool opens in the
 // middle of the board inside the painted wave ring (portal_in teal for the way in and the
 // loading screen, portal_out gold for the way out) and grows to fill the screen by 1.4 s; the
 // white flash peaks at 1.5 s and the scene swaps under it, then the flash fades on the new scene.
 const DONE=2330,COVER_MS=1500,REVEAL_MS=1650,GROW_MS=1400;
 const white=$derived(elapsed<1100?0:elapsed<1500?((elapsed-1100)/400)**2:Math.max(0,1-(elapsed-1500)/830)**1.6);
 const sizes=$derived(context.stateLayoutDerived.canvasSizes());
 const board=$derived(context.stateGameDerived.boardLayout());
 const main=$derived(context.stateLayoutDerived.mainLayout());
 const gold=$derived(props.tone==='gold');
 const ring=$derived(gold?geometry.portal.out:geometry.portal.in);
 const squash=$derived(ring.hole.ry/ring.hole.rx);
 // radius in main-container units: from nothing to past every canvas corner (the gate is an
 // ellipse as wide as the ring's hole, so its short axis has to clear the corners too)
 const reach=$derived(Math.hypot(sizes.width,sizes.height)/Math.max(.01,main.scale)/squash);
 const grow=$derived(Math.min(1,elapsed/GROW_MS));
 const radius=$derived(reach*(grow<.35?.12*(grow/.35)**.7:.12+.88*((grow-.35)/.65)**2.2));
 const spin=$derived(elapsed*.0011);
 // Review 2026-11-12 "Poor animations": the inside of the gate was six flat two-tone stripes —
 // the template's hypnosis spiral recoloured, nothing like the painted art round it. Now the
 // hole is deep water lit from its eye, and the delivered wave ring itself is the whirlpool:
 // three smaller copies of it turn ever faster towards the centre, so everything that moves
 // is painted.
 const palette=$derived(gold?{deep:0x8a5a17,light:0xffe3a0,core:0xfff8e8}:{deep:0x232f44,light:0xffd98a,core:0xfff6e0});
 const drawPortal=(g:PixiGraphics)=>{
  g.clear();
  if(elapsed>=COVER_MS+100||radius<=0)return;
  g.circle(0,0,radius).fill(palette.deep);
 };
 const INNER=[{k:.62,spin:1.8,alpha:.95},{k:.38,spin:3.1,alpha:.85},{k:.2,spin:4.6,alpha:.7}];
 // the painted ring hugs the whirlpool's rim: its hole (measured on the art) = the radius
 const ringScale=$derived(radius*1.04/ring.hole.rx);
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
<Container>
 <MainContainer>
  {#if elapsed<COVER_MS+100&&radius>0}
   <Container x={board.x} y={board.y} rotation={spin}>
    <Container scale={{x:1,y:squash}}>
     <Graphics draw={drawPortal}/>
    </Container>
    <!-- light welling up from the eye -->
    <Sprite key="fxGlow" anchor={0.5} width={radius*2.1} height={radius*2.1*squash} tint={palette.light} blendMode="add" alpha={.75}/>
    <Sprite key="fxGlow" anchor={0.5} width={radius*.8} height={radius*.8*squash} tint={palette.core} blendMode="add" alpha={.9}/>
    <!-- the whirlpool: the painted ring again, smaller and faster towards the centre -->
    {#each INNER as inner, i (i)}
     <Container rotation={spin*inner.spin}>
      <Sprite key={gold?'mgPortalOut':'mgPortalIn'} anchor={{x:ring.hole.x/ring.width,y:ring.hole.y/ring.height}}
       width={ring.width*ringScale*inner.k} height={ring.height*ringScale*inner.k} alpha={inner.alpha}/>
     </Container>
    {/each}
    <Sprite key={gold?'mgPortalOut':'mgPortalIn'} anchor={{x:ring.hole.x/ring.width,y:ring.hole.y/ring.height}}
     width={ring.width*ringScale} height={ring.height*ringScale}/>
   </Container>
  {/if}
 </MainContainer>
 <Graphics draw={(g)=>{g.clear();if(white>0)g.rect(-4,-4,sizes.width+8,sizes.height+8).fill({color:0xfff8e8,alpha:white});}}/>
</Container>
